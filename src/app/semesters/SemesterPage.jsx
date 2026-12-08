'use client';
import LibraryPageHeader from '@/components/LibraryPageHeader';
import DecorativeBackground from '@/components/DecorativeBackground';

import { useState, useEffect } from 'react';
import { useNavigate, useLocation } from '@/lib/navigation';
import Card from '@/components/Card';
import { Calendar } from 'lucide-react';
import { apiService } from '@/lib/api';
import ErrorBoundary from '@/components/SharedErrorBoundary';

const Semesters = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [regulation, setRegulation] = useState('');
  const [university, setUniversity] = useState('');
  const [branch, setBranch] = useState('');
  const [year, setYear] = useState('');
  const [syllabusData, setSyllabusData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    const params = new URLSearchParams(location.search);
    const reg = params.get('regulation') || '';
    const uni = params.get('university') || '';
    const br = params.get('branch') || '';
    const yr = params.get('year') || '';

    setRegulation(reg);
    setUniversity(uni);
    setBranch(br);
    setYear(yr);
    setError(null);

    if (reg && uni && br && yr) {
      let isActive = true;
      setLoading(true);

      apiService.getYearSyllabus({ regulation: reg, university: uni, branch: br, year: yr })
        .then((data) => {
          if (!isActive) return;

          const yearData = data?.semesters || data?.[reg]?.[uni]?.[br]?.[yr] || {};
          setSyllabusData(yearData);
          setLoading(false);
        })
        .catch((err) => {
          if (!isActive) return;

          console.error('Error loading syllabus data:', err);
          setError(err.message || 'Failed to load data. Please try again.');
          setLoading(false);
        });

      return () => {
        isActive = false;
      };
    }

    setSyllabusData(null);
    setLoading(false);
    return undefined;
  }, [location]);

  // ✅ Use semester "1" and "2" for each year (to match your JSON)
  const getSemestersForYear = () => {
    return ["1", "2"];
  };

  const handleSemesterSelect = (semester) => {
    try {
      navigate(`/subjects?regulation=${regulation}&university=${university}&branch=${branch}&year=${year}&semester=${semester}`);
    } catch (err) {
      console.error('Navigation error:', err);
      setError('Navigation failed. Please try again.');
    }
  };

  const handleSyllabusView = (semester) => {
    try {
      const semesterData = syllabusData?.[semester];
      const syllabusPdf = semesterData?.semesterSyllabus;

      if (syllabusPdf) {
        window.open(syllabusPdf, '_blank');
      } else {
        alert(`Syllabus PDF not found for Semester ${semester}`);
      }
    } catch (err) {
      console.error('Syllabus view error:', err);
      setError('Failed to open syllabus. Please try again.');
    }
  };

  const semesters = getSemestersForYear();

  // Show loading state with progress indicator
  if (loading) {
    return (
      <div className="semesterpage-root">
        <DecorativeBackground className="semesterpage-bg" dotCount={2} />
        <LibraryPageHeader className="semesterpage-header" backButtonClassName="semesterpage-back" onBack={() => navigate(-1)} />
        <div className="semesterpage-main">
          <div className="semesterpage-titlebox">
            <h1>🔄 Loading Semesters...</h1>
            <p>Fetching semester data from server...</p>
            <div style={{
              marginTop: '20px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '10px'
            }}>
              <div style={{
                width: '20px',
                height: '20px',
                border: '3px solid #333',
                borderTop: '3px solid #00ffff',
                borderRadius: '50%',
                animation: 'spin 1s linear infinite'
              }}></div>
              <span>This may take a moment if the server is starting up...</span>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Show error state
  if (error) {
    return (
      <div className="semesterpage-root">
        <DecorativeBackground className="semesterpage-bg" dotCount={2} />
        <LibraryPageHeader className="semesterpage-header" backButtonClassName="semesterpage-back" onBack={() => navigate(-1)} />
        <div className="semesterpage-main">
          <div className="semesterpage-titlebox">
            <h1>Error</h1>
            <p style={{ color: '#ff6b6b' }}>{error}</p>
            <button
              onClick={() => window.location.reload()}
              style={{ marginTop: '10px', padding: '8px 16px', backgroundColor: '#00ffff', color: '#000', border: 'none', borderRadius: '5px', cursor: 'pointer' }}
            >
              Retry
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="semesterpage-root">
      <DecorativeBackground className="semesterpage-bg" dotCount={2} />

      <LibraryPageHeader className="semesterpage-header" backButtonClassName="semesterpage-back" onBack={() => navigate(-1)} />

      <div className="semesterpage-main">
        <div className="semesterpage-titlebox">
          <h1>Select Semester</h1>
          <p>
            <span className="semesterpage-highlight">{regulation}</span> •
            <span className="semesterpage-highlight">{university}</span> •
            <span className="semesterpage-highlight">{branch}</span> •
            <span className="semesterpage-highlight">{year} Year</span>
          </p>
        </div>

        <div className="semesterpage-content">
          <div className="semesterpage-syllabus">
            <h2><span role="img" aria-label="file" className="semesterpage-fileicon">📄</span> Semester Syllabus</h2>
            <div className="semesterpage-syllabus-list">
              {semesters.map((sem) => (
                <Card
                  key={sem}
                  className="syllabus-card"
                  onClick={() => handleSyllabusView(sem)}
                >
                  <div className="syllabus-card-content">
                    <div>
                      <div className="syllabus-title">Semester {sem} Syllabus</div>
                      <div className="syllabus-desc">Complete syllabus for semester {sem}</div>
                    </div>
                    <span className="syllabus-download" role="img" aria-label="download">⬇️</span>
                  </div>
                </Card>
              ))}
            </div>
          </div>

          <div className="semesterpage-semselect">
            <h2><span className="semesterpage-bar"></span> Choose Semester</h2>
            <div className="semesterpage-semgrid">
              {semesters.map((sem) => (
                <Card
                  key={sem}
                  className="sem-card"
                  onClick={() => handleSemesterSelect(sem)}
                >
                  <div className="sem-label">Semester {sem}</div>
                  <div className="sem-desc">{year} Year - Semester {sem}</div>
                  <button
                    className="sem-syllabus-btn"
                    onClick={(e) => {
                      e.stopPropagation();
                      handleSyllabusView(sem);
                    }}
                  >
                    View Syllabus
                  </button>
                </Card>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

// Wrap the component with ErrorBoundary
const SemestersWithErrorBoundary = () => (
  <ErrorBoundary isPageLevel={true}>
    <Semesters />
  </ErrorBoundary>
);

export default SemestersWithErrorBoundary;
