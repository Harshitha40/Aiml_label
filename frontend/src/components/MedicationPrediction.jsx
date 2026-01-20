import React, { useState, useEffect } from 'react';
import '../styles/MedicationPrediction.css';

import '../styles/MedicationPrediction.css';

const cleanText = (text) => {
  if (!text) return '';
  return text.replace(/[*#_`\[\]]/g, '').trim();
};

const MedicationPrediction = ({ patientId }) => {
  const [medications, setMedications] = useState([]);
  const [newMedication, setNewMedication] = useState('');
  const [prediction, setPrediction] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [usePatientData, setUsePatientData] = useState(false);
  const [modelStatus, setModelStatus] = useState('checking');
  const [xgboostAvailable, setXgboostAvailable] = useState(false);

  // Auto-load medications from patient data on mount
  useEffect(() => {
    if (patientId) {
      loadPatientMedications();
    }
  }, [patientId]);

  const loadPatientMedications = async () => {
    setLoading(true);
    try {
      const { extractMedicationsFromPatient } = await import('../services/api');
      const data = await extractMedicationsFromPatient(patientId);

      if (data.medications && data.medications.length > 0) {
        setMedications(data.medications);
        setUsePatientData(true);
        // Auto-predict after loading medications
        setTimeout(() => {
          predictDiseaseAuto(data.medications);
        }, 500);
      }
    } catch (err) {
      console.log('Could not auto-load medications:', err.message);
    } finally {
      setLoading(false);
    }
  };

  const predictDiseaseAuto = async (meds) => {
    setLoading(true);
    setError(null);
    setPrediction(null);

    try {
      const { predictDiseaseFromMedications } = await import('../services/api');
      const data = await predictDiseaseFromMedications(meds);

      setPrediction(data.prediction);
      setXgboostAvailable(data.prediction.method === 'xgboost');
    } catch (err) {
      setError(err.message || 'Error making prediction');
    } finally {
      setLoading(false);
    }
  };

  const addMedication = () => {
    if (newMedication.trim()) {
      setMedications([...medications, newMedication.trim()]);
      setNewMedication('');
      setError(null);
    }
  };

  const removeMedication = (index) => {
    setMedications(medications.filter((_, i) => i !== index));
  };

  const predictFromMedications = async () => {
    if (medications.length === 0) {
      setError('Please add at least one medication');
      return;
    }

    await predictDiseaseAuto(medications);
  };

  const predictWithFallback = async () => {
    setLoading(true);
    setError(null);
    setPrediction(null);

    try {
      const { predictDiseaseWithFallback } = await import('../services/api');
      const data = await predictDiseaseWithFallback(
        patientId,
        medications.length > 0 ? medications : null
      );

      setPrediction(data.prediction);
    } catch (err) {
      setError(err.message || 'Error making prediction');
    } finally {
      setLoading(false);
    }
  };

  const extractMedicationsFromPatientData = async () => {
    setLoading(true);
    setError(null);

    try {
      const { extractMedicationsFromPatient } = await import('../services/api');
      const data = await extractMedicationsFromPatient(patientId);

      setMedications(data.medications);
      setError(null);
    } catch (err) {
      setError(err.message || 'Error extracting medications');
    } finally {
      setLoading(false);
    }
  };

  const getRiskColor = (confidence) => {
    if (confidence < 0.33) return '#10b981'; // green
    if (confidence < 0.67) return '#f59e0b'; // amber
    return '#ef4444'; // red
  };

  const getRiskLevel = (confidence) => {
    if (confidence < 0.33) return 'low';
    if (confidence < 0.67) return 'moderate';
    return 'high';
  };

  return (
    <div className="medication-prediction">
      <div className="prediction-container">
        <h3>💊 Disease Prediction from Medications</h3>

        <div className="input-section">
          <div className="medication-input">
            <input
              type="text"
              value={newMedication}
              onChange={(e) => setNewMedication(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && addMedication()}
              placeholder="Enter medication name (e.g., Aspirin, Amoxicillin)"
              disabled={loading}
            />
            <button onClick={addMedication} disabled={loading}>
              Add
            </button>
          </div>

          {patientId && (
            <button
              onClick={extractMedicationsFromPatientData}
              disabled={loading}
              className="extract-btn"
            >
              📋 Extract from Patient History
            </button>
          )}
        </div>

        <div className="medication-list">
          <h4>Added Medications ({medications.length})</h4>
          {medications.length === 0 ? (
            <p className="no-items">No medications added yet</p>
          ) : (
            <ul>
              {medications.map((med, idx) => (
                <li key={idx}>
                  <span>{med}</span>
                  <button
                    onClick={() => removeMedication(idx)}
                    disabled={loading}
                    className="remove-btn"
                  >
                    ✕
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="prediction-buttons">
          <button
            onClick={predictFromMedications}
            disabled={loading || medications.length === 0}
            className="primary-btn"
          >
            {loading ? 'Predicting...' : '🎯 Predict Disease'}
          </button>

          {patientId && (
            <button
              onClick={predictWithFallback}
              disabled={loading}
              className="secondary-btn"
            >
              {loading ? 'Analyzing...' : '🔄 Predict with Fallback'}
            </button>
          )}
        </div>

        {error && <div className="error-message">{error}</div>}

        {prediction && (
          <div className="prediction-result">
            <div className="result-header">
              <h4>🔬 Disease Risk Analysis</h4>
              <span className={`method-badge ${prediction.method}`}>
                {prediction.method === 'xgboost' ? '🤖 XGBoost ML Model' : '📋 Rule-Based'}
              </span>
            </div>

            <div className="primary-disease-card">
              <div className="disease-title">Primary Disease Risk</div>
              <div className="disease-name">{prediction.predicted_disease}</div>
              <div className="confidence-bar">
                <div
                  className="confidence-fill"
                  style={{
                    width: `${prediction.confidence * 100}%`,
                    backgroundColor: getRiskColor(prediction.confidence),
                  }}
                />
              </div>
              <div className="confidence-text">
                Risk Level: {(prediction.confidence * 100).toFixed(1)}%
              </div>
              <div className={`risk-badge risk-${getRiskLevel(prediction.confidence)}`}>
                {getRiskLevel(prediction.confidence).toUpperCase()} RISK
              </div>
            </div>

            {prediction.top_diseases && prediction.top_diseases.length > 1 && (
              <div className="top-diseases">
                <h5>💊 Associated Disease Risks</h5>
                <div className="disease-grid">
                  {prediction.top_diseases.slice(0, 5).map((item, idx) => (
                    <div key={idx} className="disease-item">
                      <div className="disease-name-small">{item.disease}</div>
                      <div className="mini-confidence-bar">
                        <div
                          className="mini-confidence-fill"
                          style={{
                            width: `${item.confidence * 100}%`,
                            backgroundColor: getRiskColor(item.confidence),
                          }}
                        />
                      </div>
                      <div className="disease-percentage">
                        {(item.confidence * 100).toFixed(1)}%
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="reasoning-section">
              <h5>📝 Reasoning</h5>
              <p>{cleanText(prediction.reasoning)}</p>
            </div>

            {prediction.fallback_reasoning && (
              <div className="fallback-section">
                <h5>⚠️ Fallback Reasoning</h5>
                <p>{cleanText(prediction.fallback_reasoning)}</p>
              </div>
            )}

            {prediction.medications_analyzed && (
              <div className="medications-analyzed">
                <h5>Medications Analyzed</h5>
                <ul>
                  {prediction.medications_analyzed.map((med, idx) => (
                    <li key={idx}>{med}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default MedicationPrediction;
