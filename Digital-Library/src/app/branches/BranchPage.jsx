'use client';
import DecorativeBackground from '@/components/DecorativeBackground';
import LibraryPageHeader from '@/components/LibraryPageHeader';

import { useState, useEffect } from 'react';
import { useNavigate, useLocation } from '@/lib/navigation';
import Card from '@/components/Card';

const branches = [
  { code: 'CSE', name: 'Computer Science & Engineering' },
  { code: 'ECE', name: 'Electronics & Communication Engineering' },
  { code: 'EEE', name: 'Electrical & Electronics Engineering' },
  { code: 'MECH', name: 'Mechanical Engineering' },
  { code: 'CE', name: 'Civil Engineering' }
];

const Branches = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [regulation, setRegulation] = useState('');
  const [university, setUniversity] = useState('');

  useEffect(() => {
    const params = new URLSearchParams(location.search);
    setRegulation(params.get('regulation') || '');
    setUniversity(params.get('university') || '');
  }, [location]);

  const handleBranchSelect = (branchCode) => {
    navigate(`/years?regulation=${regulation}&university=${university}&branch=${branchCode}`);
  };

  return (
    <div className="branchpage-root">
      {/* Animated Background */}
      <DecorativeBackground className="branchpage-bg" dotCount={3} />

      {/* Header */}
      <LibraryPageHeader className="branchpage-header" backButtonClassName="branchpage-back" onBack={() => navigate('/')} />

      {/* Main Content */}
      <div className="branchpage-main">
        <div className="branchpage-titlebox">
          <h1>Select Branch</h1>
          <p>
            <span className="branchpage-highlight">{regulation}</span>
            {' • '}
            <span className="branchpage-highlight">{university}</span>
          </p>
        </div>
        <div className="branchpage-grid">
          {branches.map((branch) => (
            <Card
              key={branch.code}
              className="branch-card"
              onClick={() => handleBranchSelect(branch.code)}
            >
              <div className="branch-code">{branch.code}</div>
              <div className="branch-name">{branch.name}</div>
            </Card>
          ))}
        </div>
      </div>
    </div>
  );
};

export default Branches;
