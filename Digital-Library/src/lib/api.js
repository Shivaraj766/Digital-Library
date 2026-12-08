export const API_ENDPOINTS = {
  syllabus: '/api/syllabus',
  health: '/api/health',
};

const CACHE_TTL_MS = 5 * 60 * 1000;

function buildSyllabusUrl(params = {}) {
  const searchParams = new URLSearchParams();

  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && String(value).trim() !== '') {
      searchParams.set(key, String(value).trim());
    }
  }

  const query = searchParams.toString();
  return query ? `${API_ENDPOINTS.syllabus}?${query}` : API_ENDPOINTS.syllabus;
}

class ApiService {
  constructor() {
    this.cache = new Map();
    this.inFlight = new Map();
  }

  getCachedValue(cacheKey) {
    const cached = this.cache.get(cacheKey);
    if (cached && cached.expiresAt > Date.now()) {
      return cached.data;
    }

    if (cached) {
      this.cache.delete(cacheKey);
    }

    return null;
  }

  async fetchWithCache(url, options = {}) {
    const cacheKey = `${url}_${JSON.stringify(options)}`;
    const cached = this.getCachedValue(cacheKey);
    if (cached !== null) {
      return cached;
    }

    const existingRequest = this.inFlight.get(cacheKey);
    if (existingRequest) {
      return existingRequest;
    }

    const request = this.fetchWithRetry(url, options)
      .then((response) => response.json())
      .then((data) => {
        this.cache.set(cacheKey, { data, expiresAt: Date.now() + CACHE_TTL_MS });
        return data;
      })
      .finally(() => this.inFlight.delete(cacheKey));

    this.inFlight.set(cacheKey, request);
    return request;
  }

  async fetchWithRetry(url, options = {}, maxRetries = 3) {
    for (let i = 0; i < maxRetries; i++) {
      try {
        const response = await fetch(url, {
          ...options,
          headers: {
            'Content-Type': 'application/json',
            ...options.headers,
          },
        });

        if (!response.ok) {
          const error = new Error(`HTTP error! status: ${response.status}`);
          error.status = response.status;
          if (response.status >= 400 && response.status < 500) {
            throw error;
          }
          throw error;
        }

        return response;
      } catch (error) {
        if ((error.status >= 400 && error.status < 500) || i === maxRetries - 1) {
          throw error;
        }

        await new Promise((resolve) => setTimeout(resolve, Math.pow(2, i) * 500));
      }
    }
  }

  async getSyllabusData() {
    return this.fetchWithCache(API_ENDPOINTS.syllabus);
  }

  async getYearSyllabus({ regulation, university, branch, year }) {
    return this.fetchWithCache(
      buildSyllabusUrl({ regulation, university, branch, year }),
    );
  }

  async getSemesterSubjects({ regulation, university, branch, year, semester }) {
    return this.fetchWithCache(
      buildSyllabusUrl({ regulation, university, branch, year, semester }),
    );
  }

  async getSubjectUnits({ regulation, university, branch, year, semester, subject }) {
    return this.fetchWithCache(
      buildSyllabusUrl({ regulation, university, branch, year, semester, subject }),
    );
  }

  preloadData() {
    this.getSyllabusData().catch(() => {});
  }
}

export const apiService = new ApiService();
