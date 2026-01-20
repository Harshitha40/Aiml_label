import React, { useState, useEffect } from 'react';
import '../styles/VaccineCure.css';

const VaccineCure = ({ visitId, patientAge, predictedDisease }) => {
  const [vaccines, setVaccines] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [recommendations, setRecommendations] = useState(null);
  const [lifestyle, setLifestyle] = useState(null);

  // Auto-load vaccine recommendations when component mounts
  useEffect(() => {
    if (visitId && patientAge && predictedDisease) {
      loadVaccineRecommendations();
    }
  }, [visitId, patientAge, predictedDisease]);

  const loadVaccineRecommendations = async () => {
    setLoading(true);
    setError(null);

    try {
      if (!visitId || !patientAge || !predictedDisease) {
        throw new Error('Missing required data: visitId, age, or disease');
      }

      const { recommendVaccines } = await import('../services/api');
      const data = await recommendVaccines(visitId, patientAge, predictedDisease);

      console.log('Vaccine response:', data);

      if (data.status === 'success') {
        // Handle both new and old formats
        const recs = data.recommendations || data.llm_recommendations;

        if (recs) {
          setRecommendations(recs);
          setVaccines(recs.vaccines || []);
          setLifestyle(data.lifestyle || null);
        } else {
          throw new Error('No recommendations found in response');
        }
      } else {
        throw new Error('Invalid response format from vaccine API');
      }
    } catch (err) {
      const errorMsg = err.message || 'Error loading vaccine recommendations';
      setError(errorMsg);
      console.error('Vaccine fetch error:', err);
      setRecommendations(null);
      setVaccines([]);
      setLifestyle(null);
    } finally {
      setLoading(false);
    }
  };

  const getAgeMatchColor = (score) => {
    if (score >= 0.9) return '#10b981'; // Green - Perfect match
    if (score >= 0.7) return '#f59e0b'; // Amber - Good match
    return '#ef4444'; // Red - Not recommended yet
  };

  const getAgeMatchLabel = (score) => {
    if (score >= 0.9) return 'Recommended Now';
    if (score >= 0.7) return 'Can Administer';
    return 'Not Yet';
  };

  if (loading) {
    return (
      <div className="vaccine-cure">
        <div className="loading">Loading vaccine recommendations...</div>
      </div>
    );
  }

  return (
    <div className="vaccine-cure">
      <div className="cure-container">
        <h3>💉 Vaccine Recommendations & Cure</h3>

        {error && <div className="error-message">{error}</div>}

        {!predictedDisease || !patientAge ? (
          <div className="info-message">
            💊 No disease predicted yet. Please go to the Disease Prediction tab first to see
            vaccine recommendations.
          </div>
        ) : (
          <>
            {/* Disease & Age Summary */}
            <div className="disease-age-summary">
              <div className="summary-card">
                <div className="summary-label">Predicted Disease</div>
                <div className="summary-value">{predictedDisease}</div>
              </div>
              <div className="summary-card">
                <div className="summary-label">Patient Age</div>
                <div className="summary-value">{patientAge} years</div>
              </div>
              <div className="summary-card">
                <div className="summary-label">Vaccines Found</div>
                <div className="summary-value">{vaccines.length}</div>
              </div>
            </div>

            {/* Recommendations Reasoning */}
            {recommendations && (
              <div className="reasoning-section">
                <h5>📋 Recommendation Reasoning</h5>
                <p>{recommendations.reasoning}</p>
              </div>
            )}

            {/* Vaccines List */}
            {vaccines.length > 0 ? (
              <div className="vaccines-section">
                <h4>Recommended Vaccines</h4>
                <div className="vaccines-grid">
                  {vaccines.map((vaccine, idx) => (
                    <div key={idx} className="vaccine-card">
                      <div className="vaccine-header">
                        <div className="vaccine-name">{vaccine.vaccine_name}</div>
                        <span
                          className="age-match-badge"
                          style={{
                            backgroundColor: getAgeMatchColor(vaccine.age_match_score),
                          }}
                        >
                          {getAgeMatchLabel(vaccine.age_match_score)}
                        </span>
                      </div>

                      <div className="vaccine-details">
                        <div className="detail-row">
                          <span className="detail-label">Dosage:</span>
                          <span className="detail-value">{vaccine.dosage || 'Standard dose'}</span>
                        </div>
                        <div className="detail-row">
                          <span className="detail-label">Reason:</span>
                          <span className="detail-value">{vaccine.reason}</span>
                        </div>
                        <div className="detail-row">
                          <span className="detail-label">Recommended Age:</span>
                          <span className="detail-value">{vaccine.recommended_age} years</span>
                        </div>
                      </div>

                      <div className="age-match-bar">
                        <div className="age-match-label">Age Match Score</div>
                        <div className="confidence-bar">
                          <div
                            className="confidence-fill"
                            style={{
                              width: `${(vaccine.confidence || vaccine.age_match_score * 100)}%`,
                              backgroundColor: getAgeMatchColor(vaccine.age_match_score),
                            }}
                          />
                        </div>
                        <div className="percentage">
                          {vaccine.confidence ? vaccine.confidence : (vaccine.age_match_score * 100).toFixed(0)}%
                        </div>
                      </div>

                      <div className="vaccine-notes">
                        <p>✓ Consult healthcare provider for vaccination schedule</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="no-vaccines">
                <h4>No Specific Vaccines Found</h4>
                <p>No vaccines are directly mapped to this disease.</p>
                <p>Please consult a healthcare provider for personalized vaccination advice.</p>
              </div>
            )}

            {/* Personalized Lifestyle or General Tips */}
            {lifestyle ? (
              <div className="lifestyle-section">
                <div className="lifestyle-column diet-column">
                  <h4>🥗 Personalized Diet</h4>
                  <ul className="lifestyle-list">
                    {lifestyle.diet && lifestyle.diet.map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                </div>
                <div className="lifestyle-column exercise-column">
                  <h4>🏃 Recommended Lifestyle & Exercise</h4>
                  <ul className="lifestyle-list">
                    {lifestyle.exercises && lifestyle.exercises.map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                </div>
              </div>
            ) : (
              <div className="prevention-tips">
                <h4>🛡️ General Prevention Tips</h4>
                <div className="tips-grid">
                  <div className="tip-card">
                    <div className="tip-icon">💧</div>
                    <div className="tip-title">Stay Hydrated</div>
                    <p>Drink plenty of water daily to boost immune system</p>
                  </div>
                  <div className="tip-card">
                    <div className="tip-icon">😴</div>
                    <div className="tip-title">Get Rest</div>
                    <p>Sleep 7-9 hours daily for proper immune function</p>
                  </div>
                  <div className="tip-card">
                    <div className="tip-icon">🏃</div>
                    <div className="tip-title">Exercise</div>
                    <p>Regular physical activity strengthens immunity</p>
                  </div>
                  <div className="tip-card">
                    <div className="tip-icon">🥗</div>
                    <div className="tip-title">Healthy Diet</div>
                    <p>Eat nutritious foods rich in vitamins and minerals</p>
                  </div>
                </div>
              </div>
            )}

            {/* Important Notice */}
            <div className="important-notice">
              <h5>⚠️ Important Notice</h5>
              <p>
                This is an AI-generated recommendation based on predicted disease and age. Always consult
                with your healthcare provider or a qualified medical professional before getting vaccinated.
                They will consider your complete medical history, allergies, and current medications.
              </p>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default VaccineCure;
