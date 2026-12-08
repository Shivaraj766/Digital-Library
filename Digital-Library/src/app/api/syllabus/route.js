import {
  getSemesterSubjects,
  getSubjectUnits,
  getSyllabusStore,
  getYearSyllabus,
} from '@/lib/syllabus-store';

const CACHE_HEADERS = {
  'Cache-Control': 'public, max-age=300, stale-while-revalidate=600',
};

function buildCacheHeaders(store, source) {
  return {
    ...CACHE_HEADERS,
    ETag: store.etag,
    'Last-Modified': store.lastModified,
    'X-Syllabus-Source': source,
  };
}

function selectPayload(params, store) {
  const regulation = params.get('regulation')?.trim() || '';
  const university = params.get('university')?.trim() || '';
  const branch = params.get('branch')?.trim() || '';
  const year = params.get('year')?.trim() || '';
  const semester = params.get('semester')?.trim() || '';
  const subject = params.get('subject')?.trim() || '';

  const hasAnyFilter = Boolean(regulation || university || branch || year || semester || subject);

  if (!hasAnyFilter) {
    return { payload: store.data };
  }

  if (!regulation || !university || !branch || !year) {
    return {
      error: 'Missing required query parameters: regulation, university, branch, and year.',
      status: 400,
    };
  }

  if (subject && !semester) {
    return {
      error: 'Missing required query parameter: semester is required when subject is provided.',
      status: 400,
    };
  }

  if (subject) {
    return {
      payload: getSubjectUnits({ regulation, university, branch, year, semester, subject }),
    };
  }

  if (semester) {
    return {
      payload: getSemesterSubjects({ regulation, university, branch, year, semester }),
    };
  }

  return {
    payload: getYearSyllabus({ regulation, university, branch, year }),
  };
}

export async function GET(request) {
  const remoteUrl = process.env.SYLLABUS_API_URL?.trim();

  if (remoteUrl) {
    try {
      const targetUrl = new URL('/', remoteUrl);
      request.nextUrl.searchParams.forEach((value, key) => {
        targetUrl.searchParams.set(key, value);
      });

      const response = await fetch(targetUrl, {
        next: { revalidate: 300 },
        signal: AbortSignal.timeout(5000),
      });

      if (response.ok) {
        return Response.json(await response.json(), {
          headers: {
            ...CACHE_HEADERS,
            'X-Syllabus-Source': 'remote-backend',
          },
        });
      }
    } catch (error) {
      console.warn('Remote syllabus backend unavailable; using local syllabus store.', error);
    }
  }

  try {
    const store = getSyllabusStore();
    const headers = buildCacheHeaders(store, store.stats.source);

    if (request.headers.get('if-none-match') === store.etag) {
      return new Response(null, { status: 304, headers });
    }

    const selection = selectPayload(request.nextUrl.searchParams, store);
    if (selection.error) {
      return Response.json({ error: selection.error }, { status: selection.status });
    }

    return Response.json(selection.payload, { headers });
  } catch (error) {
    console.error('Failed to load syllabus data:', error);
    return Response.json(
      {
        error: 'Syllabus data not available',
        message: 'Please try again in a few moments',
      },
      { status: 500 },
    );
  }
}
