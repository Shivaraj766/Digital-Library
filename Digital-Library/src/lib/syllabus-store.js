import fs from 'fs';
import path from 'path';

const CACHE_DURATION_MS = 5 * 60 * 1000;
const GLOBAL_CACHE_KEY = '__digitalLibrarySyllabusStore';

function getPrimaryDataPath() {
  return process.env.SYLLABUS_DATA_PATH
    ? path.resolve(process.cwd(), process.env.SYLLABUS_DATA_PATH)
    : path.join(process.cwd(), 'public', 'syllabus_final.json');
}

function getEnrichmentDataPath() {
  return path.join(process.cwd(), 'public', 'syllabus.json');
}

function readJsonIfExists(filePath) {
  if (!fs.existsSync(filePath)) {
    return null;
  }
  const raw = fs.readFileSync(filePath, 'utf8');
  return JSON.parse(raw);
}

function normalizeUnit(unit, index, fallbackTopic) {
  const defaultLabel = `Unit ${index + 1}`;

  if (typeof unit === 'string') {
    return {
      name: defaultLabel,
      title: unit || defaultLabel,
      unitPdf: null,
    };
  }

  const label = unit?.name || defaultLabel;
  const topic =
    typeof fallbackTopic === 'string' && fallbackTopic.trim()
      ? fallbackTopic.trim()
      : label;

  return {
    name: label,
    title: unit?.title || topic,
    unitPdf: unit?.unitPdf || null,
  };
}

function normalizeSyllabusTree(primaryData, enrichmentData) {
  const normalized = {};
  let totalSubjects = 0;

  for (const [regulation, universities] of Object.entries(primaryData || {})) {
    normalized[regulation] = {};

    for (const [university, branches] of Object.entries(universities || {})) {
      normalized[regulation][university] = {};

      for (const [branch, years] of Object.entries(branches || {})) {
        normalized[regulation][university][branch] = {};

        for (const [year, semesters] of Object.entries(years || {})) {
          normalized[regulation][university][branch][year] = {};

          for (const [semester, semesterData] of Object.entries(semesters || {})) {
            const enrichmentSubjects =
              enrichmentData?.[regulation]?.[university]?.[branch]?.[year]?.[semester]?.subjects || [];

            const subjects = (semesterData?.subjects || []).map((subject, subjectIndex) => {
              totalSubjects += 1;
              const subjectName = subject?.subjectName || subject?.name || 'Untitled Subject';
              const enrichmentMatch =
                enrichmentSubjects.find((item) => item?.name === subjectName) ||
                enrichmentSubjects[subjectIndex];
              const fallbackTopics = Array.isArray(enrichmentMatch?.unitNames)
                ? enrichmentMatch.unitNames
                : [];

              const rawUnits = Array.isArray(subject?.unitNames) ? subject.unitNames : [];
              const unitNames = rawUnits.map((unit, unitIndex) =>
                normalizeUnit(unit, unitIndex, fallbackTopics[unitIndex]),
              );

              return {
                name: subjectName,
                subjectName,
                subjectSyllabus: subject?.subjectSyllabus || null,
                unitNames,
              };
            });

            normalized[regulation][university][branch][year][semester] = {
              semesterSyllabus: semesterData?.semesterSyllabus || null,
              subjects,
            };
          }
        }
      }
    }
  }

  return { normalized, totalSubjects };
}

function loadStoreIntoMemory() {
  const primaryPath = getPrimaryDataPath();
  const enrichmentPath = getEnrichmentDataPath();

  const primaryStat = fs.statSync(primaryPath);
  const enrichmentStat = fs.existsSync(enrichmentPath) ? fs.statSync(enrichmentPath) : null;

  const primaryData = readJsonIfExists(primaryPath);
  const enrichmentData = enrichmentStat ? readJsonIfExists(enrichmentPath) : null;

  const { normalized, totalSubjects } = normalizeSyllabusTree(primaryData, enrichmentData);
  const loadedAt = Date.now();
  const regulations = Object.keys(normalized);
  const versionStamp = `${Math.trunc(primaryStat.mtimeMs)}-${Math.trunc(enrichmentStat?.mtimeMs || 0)}`;

  const store = {
    data: normalized,
    loadedAt,
    primaryMtimeMs: primaryStat.mtimeMs,
    enrichmentMtimeMs: enrichmentStat?.mtimeMs || 0,
    etag: `"syllabus-${versionStamp}"`,
    lastModified: new Date(primaryStat.mtimeMs).toUTCString(),
    stats: {
      source: path.basename(primaryPath),
      regulations: regulations.length,
      regulationNames: regulations,
      totalSubjects,
    },
  };

  globalThis[GLOBAL_CACHE_KEY] = store;
  return store;
}

export function getSyllabusStore() {
  const cached = globalThis[GLOBAL_CACHE_KEY];
  const primaryPath = getPrimaryDataPath();
  const enrichmentPath = getEnrichmentDataPath();

  if (cached && Date.now() - cached.loadedAt < CACHE_DURATION_MS) {
    try {
      const primaryMtime = fs.statSync(primaryPath).mtimeMs;
      const enrichmentMtime = fs.existsSync(enrichmentPath)
        ? fs.statSync(enrichmentPath).mtimeMs
        : 0;

      if (
        cached.primaryMtimeMs === primaryMtime &&
        cached.enrichmentMtimeMs === enrichmentMtime
      ) {
        return cached;
      }
    } catch {
      return cached;
    }
  }

  return loadStoreIntoMemory();
}

export function getYearSyllabus({ regulation, university, branch, year }) {
  const { data } = getSyllabusStore();
  const yearEntry = data?.[regulation]?.[university]?.[branch]?.[year] || {};

  const semesters = {};
  for (const [semesterKey, semesterValue] of Object.entries(yearEntry)) {
    semesters[semesterKey] = {
      semesterSyllabus: semesterValue?.semesterSyllabus || null,
      subjectCount: semesterValue?.subjects?.length || 0,
    };
  }

  return {
    regulation,
    university,
    branch,
    year,
    semesters,
  };
}

export function getSemesterSubjects({ regulation, university, branch, year, semester }) {
  const { data } = getSyllabusStore();
  const semesterEntry = data?.[regulation]?.[university]?.[branch]?.[year]?.[semester];

  return {
    regulation,
    university,
    branch,
    year,
    semester,
    semesterSyllabus: semesterEntry?.semesterSyllabus || null,
    subjects: semesterEntry?.subjects || [],
  };
}

export function getSubjectUnits({ regulation, university, branch, year, semester, subject }) {
  const { subjects, semesterSyllabus } = getSemesterSubjects({
    regulation,
    university,
    branch,
    year,
    semester,
  });

  const normalizedQuery = subject.trim().toLowerCase();
  const matchedSubject =
    subjects.find((item) => item.name === subject || item.subjectName === subject) ||
    subjects.find(
      (item) => (item.name || item.subjectName || '').trim().toLowerCase() === normalizedQuery,
    );

  return {
    regulation,
    university,
    branch,
    year,
    semester,
    semesterSyllabus,
    subject: matchedSubject?.name || subject,
    subjectSyllabus: matchedSubject?.subjectSyllabus || null,
    unitNames: matchedSubject?.unitNames || [],
  };
}

export function getHealthSummary() {
  const store = getSyllabusStore();
  return {
    ok: true,
    status: 'healthy',
    timestamp: new Date().toISOString(),
    service: 'Digital Library API',
    source: store.stats.source,
    regulations: store.stats.regulations,
    totalSubjects: store.stats.totalSubjects,
    cacheLoadedAt: new Date(store.loadedAt).toISOString(),
  };
}
