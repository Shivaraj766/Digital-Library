'use client';
import DecorativeBackground from '@/components/DecorativeBackground';
import LibraryPageHeader from '@/components/LibraryPageHeader';

import { useState, useEffect } from 'react';
import { useNavigate, useLocation } from '@/lib/navigation';
import Card from '@/components/Card';

const years = [
  { year: '1st Year', value: '1' },
  { year: '2nd Year', value: '2' },
  { year: '3rd Year', value: '3' },
  { year: '4th Year', value: '4' }
];

const Years = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [regulation, setRegulation] = useState('');
  const [university, setUniversity] = useState('');
  const [branch, setBranch] = useState('');

  useEffect(() => {
    const params = new URLSearchParams(location.search);
    setRegulation(params.get('regulation') || '');
    setUniversity(params.get('university') || '');
    setBranch(params.get('branch') || '');
  }, [location]);

  const handleYearSelect = (yearValue) => {
    navigate(`/semesters?regulation=${regulation}&university=${university}&branch=${branch}&year=${yearValue}`);
  };

  return (
    <div className="yearpage-root">
      {/* Animated Background */}
      <DecorativeBackground className="yearpage-bg" dotCount={2} />

      {/* Header */}
      <LibraryPageHeader className="yearpage-header" backButtonClassName="yearpage-back" onBack={() => navigate(-1)} />

      {/* Main Content */}
      <div className="yearpage-main">
        <div className="yearpage-titlebox">
          <h1>Select Academic Year</h1>
          <p>
            <span className="yearpage-highlight">{regulation}</span> •
            <span className="yearpage-highlight">{university}</span> •
            <span className="yearpage-highlight">{branch}</span>
          </p>
        </div>
        <div className="yearpage-grid">
          {years.map((yearItem) => (
            <Card
              key={yearItem.value}
              className="year-card"
              onClick={() => handleYearSelect(yearItem.value)}
            >
              <div className="year-label">{yearItem.year}</div>
              <div className="year-desc">Academic Year</div>
            </Card>
          ))}
        </div>
      </div>
    </div>
  );
};

export default Years;
