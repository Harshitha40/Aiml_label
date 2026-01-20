import React, { useEffect, useState } from 'react';
import ChatAssistant from './ChatAssistant';
import MedicationPrediction from './MedicationPrediction';
import VaccineCure from './VaccineCure';
import '../styles/SummaryView.css';

const cleanText = (text) => {
  if (!text) return '';
  return text.replace(/[*#_`\[\]]/g, '').trim();
};

const SummaryView = ({ visitId, onBack }) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState('summary');

  useEffect(() => {
    const fetchSummary = async () => {
      try {
        const { getSummary } = await import('../services/api');
        const result = await getSummary(visitId);

        // Ensure extracted_data is a proper object, not a string
        if (result.extracted_data && typeof result.extracted_data === 'string') {
          try {
            // Handle massive JSON parsing edge cases
            let cleanJson = result.extracted_data;
            if (cleanJson.startsWith('```json')) {
              cleanJson = cleanJson.replace(/^```json/, '').replace(/```$/, '');
            }
            result.extracted_data = JSON.parse(cleanJson);
          } catch (e) {
            console.error('Failed to parse extracted_data string:', e);
            console.log('Raw data:', result.extracted_data);
            // Fallback: try to recover partial data or keep as string (which will display in raw view)
          }
        }

        setData(result);
      } catch (err) {
        setError(err.response?.data?.detail || 'Failed to fetch summary');
      } finally {
        setLoading(false);
      }
    };

    fetchSummary();
  }, [visitId]);

  if (loading) {
    return (
      <div className="summary-view">
        <div className="loading">Loading summary...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="summary-view">
        <div className="error">{error}</div>
        <button onClick={onBack} className="back-button">
          ← Back to Upload
        </button>
      </div>
    );
  }

  return (
    <div className="summary-view">
      <div className="summary-header">
        <button onClick={onBack} className="back-button">
          ← Upload New Record
        </button>
        <div className="header-info">
          <h2>Medical Record Summary</h2>
          <div className="visit-info">
            <span className="badge">Visit ID: {visitId}</span>
            <span className="badge status-badge">{data.status}</span>
          </div>
        </div>
      </div>

      <div className="tabs">
        <button
          className={`tab ${activeTab === 'summary' ? 'active' : ''}`}
          onClick={() => setActiveTab('summary')}
        >
          📋 Summary
        </button>
        <button
          className={`tab ${activeTab === 'comparison' ? 'active' : ''}`}
          onClick={() => setActiveTab('comparison')}
        >
          🔄 Original vs Cleaned
        </button>
        <button
          className={`tab ${activeTab === 'extracted' ? 'active' : ''}`}
          onClick={() => setActiveTab('extracted')}
        >
          📊 Extracted Data
        </button>
        <button
          className={`tab ${activeTab === 'chat' ? 'active' : ''}`}
          onClick={() => setActiveTab('chat')}
        >
          💬 Chat Assistant
        </button>
        <button
          className={`tab ${activeTab === 'medication' ? 'active' : ''}`}
          onClick={() => setActiveTab('medication')}
        >
          💊 Disease Prediction
        </button>
        <button
          className={`tab ${activeTab === 'cure' ? 'active' : ''}`}
          onClick={() => setActiveTab('cure')}
        >
          💉 Vaccine & Cure
        </button>
      </div>

      <div className="tab-content">
        {activeTab === 'summary' && (
          <div className="summary-content">
            <div className="summary-section">
              <h3>Medical Summary</h3>
              <div className="summary-text" style={{ whiteSpace: 'pre-wrap' }}>
                {cleanText(data.summary) || 'No summary available'}
              </div>
            </div>

            {data.key_findings && (
              <div className="summary-section key-findings">
                <h3>Key Findings</h3>
                <div className="findings-text" style={{ whiteSpace: 'pre-wrap' }}>
                  {cleanText(data.key_findings)}
                </div>
              </div>
            )}

            {data.extracted_data && (
              <div className="summary-section quick-info">
                <h3>Quick Information</h3>
                <div className="info-grid">
                  {data.extracted_data.patient_name && (
                    <div className="info-item">
                      <span className="label">Patient:</span>
                      <span className="value">{data.extracted_data.patient_name}</span>
                    </div>
                  )}
                  {data.extracted_data.age && (
                    <div className="info-item">
                      <span className="label">Age:</span>
                      <span className="value">{data.extracted_data.age}</span>
                    </div>
                  )}
                  {data.extracted_data.gender && (
                    <div className="info-item">
                      <span className="label">Gender:</span>
                      <span className="value">{data.extracted_data.gender}</span>
                    </div>
                  )}
                  {data.extracted_data.diagnosis && (
                    <div className="info-item">
                      <span className="label">Diagnosis:</span>
                      <span className="value">{data.extracted_data.diagnosis}</span>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'comparison' && (
          <div className="comparison-view">
            <div className="text-panel">
              <h3>Original OCR Text</h3>
              <div className="text-content ocr-text">
                {data.ocr_text || 'No OCR text available'}
              </div>
              {data.ocr_confidence && (
                <div className="confidence">
                  Confidence: {data.ocr_confidence}
                </div>
              )}
            </div>

            <div className="divider"></div>

            <div className="text-panel">
              <h3>Cleaned Text</h3>
              <div className="text-content cleaned-text">
                {data.cleaned_text || 'No cleaned text available'}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'extracted' && (
          <div className="extracted-data">
            {data.extracted_data && Object.keys(data.extracted_data).length > 0 ? (
              <div className="data-sections">
                {/* Patient Information Section */}
                {(data.extracted_data.patient_name || data.extracted_data.age || data.extracted_data.gender) && (
                  <div className="data-section patient-info">
                    <h4>👤 Patient Information</h4>
                    <div className="info-grid">
                      {data.extracted_data.patient_name && (
                        <div className="info-item">
                          <span className="label">Name:</span>
                          <span className="value">{data.extracted_data.patient_name}</span>
                        </div>
                      )}
                      {data.extracted_data.age && (
                        <div className="info-item">
                          <span className="label">Age:</span>
                          <span className="value">{data.extracted_data.age}</span>
                        </div>
                      )}
                      {data.extracted_data.gender && (
                        <div className="info-item">
                          <span className="label">Gender:</span>
                          <span className="value">{data.extracted_data.gender}</span>
                        </div>
                      )}
                      {data.extracted_data.date_of_visit && (
                        <div className="info-item">
                          <span className="label">Visit Date:</span>
                          <span className="value">{data.extracted_data.date_of_visit}</span>
                        </div>
                      )}
                    </div>
                  </div>
                )}

                {/* Symptoms Section */}
                {data.extracted_data.symptoms && (
                  <div className="data-section">
                    <h4>🩺 Symptoms</h4>
                    <ul className="data-list">
                      {Array.isArray(data.extracted_data.symptoms) ? (
                        data.extracted_data.symptoms.map((symptom, idx) => (
                          <li key={idx}>
                            {typeof symptom === 'object' ? JSON.stringify(symptom).replace(/[{"}]/g, '').replace(/,/g, ', ') : symptom}
                          </li>
                        ))
                      ) : (
                        <li>{String(data.extracted_data.symptoms)}</li>
                      )}
                    </ul>
                  </div>
                )}

                {/* Diagnosis Section */}
                {data.extracted_data.diagnosis && (
                  <div className="data-section">
                    <h4>🔬 Diagnosis</h4>
                    <p className="diagnosis-text">{data.extracted_data.diagnosis}</p>
                  </div>
                )}

                {/* Medications Section */}
                {data.extracted_data.medications && (
                  <div className="data-section">
                    <h4>💊 Medications</h4>
                    <ul className="data-list">
                      {Array.isArray(data.extracted_data.medications) ? (
                        data.extracted_data.medications.map((med, idx) => (
                          <li key={idx}>
                            {typeof med === 'object' ? JSON.stringify(med).replace(/[{"}]/g, '').replace(/,/g, ', ') : med}
                          </li>
                        ))
                      ) : (
                        <li>{String(data.extracted_data.medications)}</li>
                      )}
                    </ul>
                  </div>
                )}

                {/* Test Results Section */}
                {data.extracted_data.test_results && (
                  <div className="data-section">
                    <h4>🧪 Test Results</h4>
                    <ul className="data-list">
                      {Array.isArray(data.extracted_data.test_results) ? (
                        data.extracted_data.test_results.map((test, idx) => (
                          <li key={idx}>
                            {typeof test === 'object' ? JSON.stringify(test).replace(/[{"}]/g, '').replace(/,/g, ', ') : test}
                          </li>
                        ))
                      ) : (
                        <li>{String(data.extracted_data.test_results)}</li>
                      )}
                    </ul>
                  </div>
                )}

                {/* Vital Signs Section */}
                {data.extracted_data.vital_signs && Object.keys(data.extracted_data.vital_signs).length > 0 && (
                  <div className="data-section">
                    <h4>❤️ Vital Signs</h4>
                    <div className="info-grid">
                      {Object.entries(data.extracted_data.vital_signs).map(([key, value]) => (
                        <div className="info-item" key={key}>
                          <span className="label">{key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}:</span>
                          <span className="value">{value}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Doctor's Notes Section */}
                {data.extracted_data.doctor_notes && (
                  <div className="data-section">
                    <h4>📝 Doctor's Notes</h4>
                    <p className="notes-text">{data.extracted_data.doctor_notes}</p>
                  </div>
                )}

                {/* Full JSON View */}
                <div className="data-section json-section">
                  <h4>📄 Complete Extracted Data (JSON)</h4>
                  <pre className="json-data">
                    {JSON.stringify(data.extracted_data, null, 2)}
                  </pre>
                </div>
              </div>
            ) : (
              <div className="no-data">
                <div className="no-data-icon">📊</div>
                <h3>No Extracted Data Available</h3>
                <p>The system was unable to extract structured data from this medical record.</p>
                <p>This could happen if:</p>
                <ul>
                  <li>The document text was unclear or incomplete</li>
                  <li>The cleaning process hasn't been completed yet</li>
                  <li>The document doesn't contain standard medical information</li>
                </ul>
              </div>
            )}
          </div>
        )}

        {activeTab === 'chat' && (
          <div className="chat-tab-content">
            <ChatAssistant visitId={visitId} />
          </div>
        )}

        {activeTab === 'medication' && (
          <div className="medication-tab-content">
            <MedicationPrediction patientId={data?.patient_id} />
          </div>
        )}

        {activeTab === 'cure' && (
          <div className="cure-tab-content">
            <VaccineCure
              visitId={visitId}
              patientAge={data?.patient_age}
              predictedDisease={data?.predicted_disease}
            />
          </div>
        )}
      </div>
    </div>
  );
};

export default SummaryView;
