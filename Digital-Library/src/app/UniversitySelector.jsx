'use client';

import { useState } from 'react';
import Card from '@/components/Card';
import { useNavigate } from '@/lib/navigation';

const regulations = ['R20', 'R22', 'R23'];
const universities = [
  { code: 'JNTUA', name: 'JNTU Anantapur', regulations: ['R20', 'R23'] },
  { code: 'JNTUH', name: 'JNTU Hyderabad', regulations: ['R22'] },
  { code: 'JNTUK', name: 'JNTU Kakinada', regulations: ['R23'] },
  { code: 'JNTUGV', name: 'JNTU Gurajada Vizianagaram', regulations: ['R23'] },
];

export default function UniversitySelector() {
  const [selectedRegulation, setSelectedRegulation] = useState('');
  const navigate = useNavigate();

  function selectUniversity(universityCode) {
    if (!selectedRegulation) {
      window.alert('Please select a regulation first');
      return;
    }

    const university = universities.find(({ code }) => code === universityCode);
    if (!university?.regulations.includes(selectedRegulation)) {
      window.alert(
        `${selectedRegulation} is not available for ${universityCode}. Available regulations: ${university?.regulations.join(', ') ?? 'none'}`,
      );
      return;
    }

    const params = new URLSearchParams({ regulation: selectedRegulation, university: universityCode });
    navigate(`/branches?${params.toString()}`);
  }

  return (
    <div className="homepage-select">
      <div className="select-section">
        <h2>Select Regulation</h2>
        <div className="select-row">
          {regulations.map((regulation) => (
            <Card
              key={regulation}
              className={`reg-card${selectedRegulation === regulation ? ' selected' : ''}`}
              onClick={() => setSelectedRegulation(regulation)}
            >
              <div className="reg-label">{regulation}</div>
            </Card>
          ))}
        </div>
      </div>

      <div className="select-section">
        <h2>JNTU Universities</h2>
        <div className="select-grid">
          {universities.map((university) => {
            const isUnavailable = selectedRegulation && !university.regulations.includes(selectedRegulation);

            return (
              <Card
                key={university.code}
                className={`uni-card${isUnavailable ? ' disabled' : ''}`}
                onClick={() => selectUniversity(university.code)}
              >
                <div className="uni-code">{university.code}</div>
                <div className="uni-name">{university.name}</div>
                <div className="uni-regulations">
                  <span className="regulations-label">Available: </span>
                  {university.regulations.map((regulation, index) => (
                    <span
                      key={regulation}
                      className={`regulation-tag${selectedRegulation === regulation ? ' active' : ''}`}
                    >
                      {regulation}{index < university.regulations.length - 1 ? ', ' : ''}
                    </span>
                  ))}
                </div>
                {!selectedRegulation && <div className="uni-warning-badge">Select regulation first</div>}
                {isUnavailable && (
                  <div className="uni-warning-badge unavailable">{selectedRegulation} not available</div>
                )}
              </Card>
            );
          })}
        </div>
      </div>
    </div>
  );
}
