'use client';
import DecorativeBackground from '@/components/DecorativeBackground';
import LibraryPageHeader from '@/components/LibraryPageHeader';

import { useState, useEffect } from 'react';
import { useNavigate, useLocation } from '@/lib/navigation';
import Card from '@/components/Card';
import ViewAllSubjects from '../subjects/ViewAllSubjects';
import { FileText, List } from 'lucide-react';
import { apiService } from '@/lib/api';


const Units = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [regulation, setRegulation] = useState('');
  const [university, setUniversity] = useState('');
  const [branch, setBranch] = useState('');
  const [year, setYear] = useState('');
  const [semester, setSemester] = useState('');
  const [subject, setSubject] = useState('');
  const [unitNames, setUnitNames] = useState([]);
  const [subjectSyllabus, setSubjectSyllabus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showSubjectPopup, setShowSubjectPopup] = useState(false);

  useEffect(() => {
    const params = new URLSearchParams(location.search);
    setRegulation(params.get('regulation') || '');
    setUniversity(params.get('university') || '');
    setBranch(params.get('branch') || '');
    setYear(params.get('year') || '');
    setSemester(params.get('semester') || '');
    setSubject(params.get('subject') || '');
  }, [location]);

  useEffect(() => {
    if (!regulation || !university || !branch || !year || !semester || !subject) {
      setUnitNames([]);
      setSubjectSyllabus(null);
      setLoading(false);
      return undefined;
    }

    let isActive = true;
    setLoading(true);

    apiService.getSubjectUnits({
      regulation,
      university,
      branch,
      year,
      semester,
      subject,
    })
      .then((data) => {
        if (!isActive) return;

        if (Array.isArray(data?.unitNames)) {
          setUnitNames(data.unitNames);
          setSubjectSyllabus(data.subjectSyllabus || null);
          return;
        }

        const subjects = data?.[regulation]?.[university]?.[branch]?.[year]?.[semester]?.subjects || [];
        const currentSubject = subjects.find((item) => (item.name || item.subjectName) === subject);
        setUnitNames(currentSubject?.unitNames || []);
        setSubjectSyllabus(currentSubject?.subjectSyllabus || null);
      })
      .catch(() => {
        if (isActive) {
          setUnitNames([]);
          setSubjectSyllabus(null);
        }
      })
      .finally(() => {
        if (isActive) setLoading(false);
      });

    return () => {
      isActive = false;
    };
  }, [regulation, university, branch, year, semester, subject]);

  const handleSyllabusClick = () => {
    if (subjectSyllabus && /^https?:\/\//i.test(subjectSyllabus)) {
      window.open(subjectSyllabus, '_blank', 'noopener,noreferrer');
      return;
    }
    alert('Syllabus overview feature coming soon!');
  };

  const handleUnitClick = (unit) => {
    const pdfUrl = typeof unit === 'object' ? unit?.unitPdf : null;
    if (pdfUrl && /^https?:\/\//i.test(pdfUrl)) {
      window.open(pdfUrl, '_blank', 'noopener,noreferrer');
      return;
    }
    alert('PDF for this unit is coming soon!');
  };

  const handleShowAllSubjects = () => {
    setShowSubjectPopup(true);
  };

  const handleClosePopup = () => {
    setShowSubjectPopup(false);
  };

  const handleSubjectSelect = (selectedSubject) => {
    const currentParams = new URLSearchParams(location.search);
    currentParams.set('subject', selectedSubject.name || selectedSubject);
    navigate(`${location.pathname}?${currentParams.toString()}`);
    setShowSubjectPopup(false);
  };

  return (
    <div className="unitpage-root">
      <DecorativeBackground className="unitpage-bg" dotCount={2} />

      <LibraryPageHeader className="unitpage-header" backButtonClassName="unitpage-back" onBack={() => navigate(-1)} />

      <div className="unitpage-main">
        <div className="unitpage-titlebox">
          <h1>{subject} - Units</h1>
          <p>
            <span className="unitpage-highlight">{regulation}</span> •
            <span className="unitpage-highlight">{university}</span> •
            <span className="unitpage-highlight">{branch}</span> •
            <span className="unitpage-highlight">{year} Year</span> •
            <span className="unitpage-highlight">Semester {semester}</span>
          </p>

          <div className="syllabus-overview-section">
            <button
              className="syllabus-overview-btn"
              onClick={handleSyllabusClick}
            >
              <FileText className="w-5 h-5" />
              View Subject Syllabus Overview
            </button>

            <button
              className="show-subjects-btn"
              onClick={handleShowAllSubjects}
            >
              <List className="w-5 h-5" />
              View All Subjects
            </button>
          </div>
        </div>

        <div className="unitpage-grid">
          {loading ? (
            <div className="loading-message">Loading units...</div>
          ) : unitNames.length > 0 ? (
            unitNames.map((unit, index) => {
              const unitTitle = typeof unit === 'string' ? unit : (unit?.title || unit?.name || `Unit ${index + 1}`);
              const hasExternalPdf = typeof unit === 'object' && /^https?:\/\//i.test(unit?.unitPdf || '');
              return (
                <Card
                  key={index}
                  className="unit-card"
                  onClick={() => handleUnitClick(unit)}
                  title={hasExternalPdf ? 'Open Unit PDF' : undefined}
                >
                  <div className="unit-card-content">
                    <div className="unit-index">{index + 1}</div>
                    <div>
                      <div className="unit-label">Unit {index + 1}</div>
                      <div className="unit-topics">{unitTitle}</div>
                    </div>
                  </div>
                </Card>
              );
            })
          ) : (
            <div className="no-units" style={{ textAlign: 'center', color: '#d1d5db' }}>
              No units available for this subject
            </div>
          )}
        </div>
      </div>

      <ViewAllSubjects
        isOpen={showSubjectPopup}
        onClose={handleClosePopup}
        onSubjectSelect={handleSubjectSelect}
        regulation={regulation}
        university={university}
        branch={branch}
        year={year}
        semester={semester}
      />
    </div>
  );
};

export default Units;
