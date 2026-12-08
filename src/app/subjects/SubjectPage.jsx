'use client';
import DecorativeBackground from '@/components/DecorativeBackground';
import LibraryPageHeader from '@/components/LibraryPageHeader';

import { useState, useEffect } from 'react';
import { useNavigate, useLocation } from '@/lib/navigation';
import Card from '@/components/Card';
import { apiService } from '@/lib/api';

const Subjects = () => {
  const navigate = useNavigate();
  const location = useLocation();

  const [regulation, setRegulation] = useState('');
  const [university, setUniversity] = useState('');
  const [branch, setBranch] = useState('');
  const [year, setYear] = useState('');
  const [semester, setSemester] = useState('');
  const [subjects, setSubjects] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const params = new URLSearchParams(location.search);

    const reg = params.get('regulation') || '';
    const uni = params.get('university') || '';
    const br = params.get('branch') || '';
    const yr = params.get('year') || '';
    const sem = params.get('semester') || '';

    setRegulation(reg);
    setUniversity(uni);
    setBranch(br);
    setYear(yr);
    setSemester(sem);

    if (!reg || !uni || !br || !yr || !sem) {
      setSubjects([]);
      setLoading(false);
      return undefined;
    }

    let isActive = true;
    setLoading(true);

    apiService
      .getSemesterSubjects({
        regulation: reg,
        university: uni,
        branch: br,
        year: yr,
        semester: sem,
      })
      .then((data) => {
        if (!isActive) return;
        const resolvedSubjects =
          data?.subjects || data?.[reg]?.[uni]?.[br]?.[yr]?.[sem]?.subjects || [];
        setSubjects(resolvedSubjects);
      })
      .catch((error) => {
        if (!isActive) return;
        console.error('Error loading subjects:', error);
        setSubjects([]);
      })
      .finally(() => {
        if (isActive) setLoading(false);
      });

    return () => {
      isActive = false;
    };
  }, [location]);

  // 📥 Fetch subjects based on resolved path in JSON
  const handleSubjectSelect = (subjectName) => {
    navigate(
      `/units?regulation=${regulation}&university=${university}&branch=${branch}&year=${year}&semester=${semester}&subject=${encodeURIComponent(
        subjectName
      )}`
    );
  };

  if (loading) {
    return (
      <div className="subjectpage-root">
        <div className="subjectpage-main">
          <div className="loading-message" style={{ color: '#22d3ee', textAlign: 'center', fontSize: '1.2rem' }}>
            Loading subjects...
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="subjectpage-root">
      {/* Animated Background */}
      <DecorativeBackground className="subjectpage-bg" dotCount={2} />

      {/* Header */}
      <LibraryPageHeader className="subjectpage-header" backButtonClassName="subjectpage-back" onBack={() => navigate(-1)} />

      {/* Main Content */}
      <div className="subjectpage-main">
        <div className="subjectpage-titlebox">
          <h1>Subject List</h1>
          <p>
            <span className="subjectpage-highlight">{regulation}</span> •
            <span className="subjectpage-highlight">{university}</span> •
            <span className="subjectpage-highlight">{branch}</span> •
            <span className="subjectpage-highlight">{year} Year</span> •
            <span className="subjectpage-highlight">Semester {semester}</span>
          </p>
        </div>

        <div className="subjectpage-grid">
          {subjects.length > 0 ? (
            subjects.map((subject, index) => {
              const subjectTitle = subject.name || subject.subjectName || '';
              return (
                <Card key={subjectTitle || index} className="subject-card" onClick={() => handleSubjectSelect(subjectTitle)}>
                  <div className="subject-card-content">
                    <div className="subject-index">{String(index + 1).padStart(2, '0')}</div>
                    <div>
                      <div className="subject-code">{subjectTitle}</div>
                      <div className="subject-name">
                        {subject.unitNames ? `${subject.unitNames.length} Units Available` : 'Coming Soon'}
                      </div>
                      <div className="subject-desc">Click to view units</div>
                    </div>
                  </div>
                </Card>
              );
            })
          ) : (
            <div className="no-subjects" style={{ gridColumn: '1 / -1', textAlign: 'center', color: '#d1d5db' }}>
              No subjects available for this combination
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Subjects;
