import os
import json
import logging
import numpy as np
import pandas as pd
import pickle
from typing import Dict, Any, List, Tuple, Optional
from datetime import datetime
from sqlalchemy.orm import Session
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score, precision_score, recall_score, f1_score
from sklearn.preprocessing import LabelEncoder
from sklearn.feature_extraction.text import TfidfVectorizer

from ..models.patient import Patient
from ..models.visit import Visit
from ..models.summary import Summary
from ..models.cleaned_text import CleanedText
from ..services.ml_service import MLService

logger = logging.getLogger(__name__)


class MedicationPredictionService:
    """
    Service for disease risk prediction based on prescribed medications
    Uses medication-symptom mapping and XGBoost for disease prediction
    """
    
    MODEL_PATH = "models"
    MEDICATION_MODEL_FILE = "medication_disease_model.pkl"
    VECTORIZER_FILE = "medication_vectorizer.pkl"
    MEDICATION_DATA_FILE = "medication_data.pkl"
    
    # Medication to Disease mapping from dataset
    MEDICATION_DISEASE_MAP = {
        'Bevacizumab': ['Cancer', 'Lung Cancer', 'Kidney Cancer', 'Brain Tumor'],
        'Amoxycillin': ['Bacterial Infection'],
        'Azithromycin': ['Bacterial Infection'],
        'Ranitidine': ['GERD', 'Peptic Ulcer', 'Acid Reflux'],
        'Fexofenadine': ['Allergy', 'Allergic Rhinitis'],
        'Pheniramine': ['Allergy', 'Respiratory Disease'],
        'Donepezil': ["Alzheimer's Disease"],
        'Salbutamol': ['Asthma', 'COPD'],
        'Levosalbutamol': ['Asthma', 'COPD', 'Respiratory Disease'],
        'Clonidine': ['Hypertension'],
        'Spironolactone': ['Hypertension', 'Heart Failure', 'Edema'],
        'Anastrozole': ['Breast Cancer'],
        'Ticagrelor': ['Cardiovascular Disease', 'Heart Attack Risk', 'Stroke Risk'],
        'Vitamin D3': ['Vitamin D Deficiency', 'Osteoporosis'],
        'Alfuzosin': ['Benign Prostatic Hyperplasia'],
        'Aceclofenac': ['Pain', 'Arthritis'],
        'Paracetamol': ['Pain', 'Fever'],
        'Montelukast': ['Asthma', 'Allergy'],
    }
    
    # Symptom to Disease mapping
    SYMPTOM_DISEASE_MAP = {
        'bleeding': ['Cancer', 'Cardiovascular Disease', 'Hemophilia'],
        'headache': ['Migraine', 'Hypertension', 'Stress'],
        'nausea': ['GERD', 'Gastroenteritis', 'Cancer', 'Pregnancy'],
        'diarrhea': ['Gastroenteritis', 'IBS', 'Infection'],
        'fever': ['Infection', 'Bacterial Infection', 'Viral Infection'],
        'cough': ['Asthma', 'COPD', 'Respiratory Disease', 'Pneumonia'],
        'rash': ['Allergy', 'Dermatitis', 'Viral Infection'],
        'dizziness': ['Hypertension', 'Cardiovascular Disease', 'Vertigo'],
        'vomiting': ['Gastritis', 'GERD', 'Infection'],
        'chest pain': ['Cardiovascular Disease', 'Heart Attack', 'Angina'],
        'shortness of breath': ['Asthma', 'COPD', 'Heart Failure'],
        'joint pain': ['Arthritis', 'Rheumatoid Arthritis'],
        'weakness': ['Anemia', 'Cancer', 'Diabetes'],
        'weight loss': ["Alzheimer's", 'Cancer', 'Diabetes'],
        'insomnia': ["Alzheimer's", 'Anxiety', 'Stress'],
        'sedation': ['Anxiety', 'Insomnia'],
    }
    
    def __init__(self):
        """Initialize medication prediction service"""
        os.makedirs(self.MODEL_PATH, exist_ok=True)
        self.model = None
        self.vectorizer = None
        self.medication_data = None
        self.disease_encoder = LabelEncoder()
        self.use_xgboost = False
        self.ml_service = MLService()
        self.load_medication_data()
        self.load_xgboost_model()
    
    def load_xgboost_model(self):
        """Load pre-trained XGBoost model if available"""
        try:
            model_path = os.path.join(self.MODEL_PATH, 'xgboost_disease_model.pkl')
            vectorizer_path = os.path.join(self.MODEL_PATH, 'tfidf_vectorizer.pkl')
            encoder_path = os.path.join(self.MODEL_PATH, 'disease_label_encoder.pkl')
            
            # Check if all model files exist
            if all(os.path.exists(p) for p in [model_path, vectorizer_path, encoder_path]):
                with open(model_path, 'rb') as f:
                    self.model = pickle.load(f)
                with open(vectorizer_path, 'rb') as f:
                    self.vectorizer = pickle.load(f)
                with open(encoder_path, 'rb') as f:
                    self.disease_encoder = pickle.load(f)
                
                self.use_xgboost = True
                logger.info("✓ XGBoost model loaded successfully")
                logger.info(f"  - Diseases: {len(self.disease_encoder.classes_)}")
            else:
                logger.warning("XGBoost model files not found. Using rule-based predictions.")
                logger.warning("To train the model, run: python train_xgboost_model.py")
                self.use_xgboost = False
        except Exception as e:
            logger.warning(f"Error loading XGBoost model: {str(e)}. Using rule-based predictions.")
            self.use_xgboost = False
    
    
    def load_medication_data(self):
        """Load medication dataset from CSV"""
        try:
            # Load medication data
            csv_path = os.path.join(os.path.dirname(__file__), '../../..', 'Medicine_Details.csv')
            if os.path.exists(csv_path):
                self.medication_data = pd.read_csv(csv_path)
                logger.info(f"Loaded medication dataset: {len(self.medication_data)} medicines")
            else:
                logger.warning(f"Medication dataset not found at {csv_path}")
                self.medication_data = pd.DataFrame()
        except Exception as e:
            logger.error(f"Error loading medication data: {str(e)}")
            self.medication_data = pd.DataFrame()
    
    def extract_medication_features(self, medications: List[str]) -> Dict[str, Any]:
        """
        Extract features from a list of medications
        
        Args:
            medications: List of medication names
            
        Returns:
            Dictionary with extracted features
        """
        features = {
            'medication_count': len(medications),
            'disease_keywords': [],
            'symptom_keywords': [],
            'medication_vector': np.zeros(10),
            'disease_probabilities': {}
        }
        
        if not medications:
            return features
        
        try:
            # Extract diseases mentioned in medication uses
            disease_mentions = {}
            symptom_mentions = {}
            
            for med in medications:
                # Find in medication data
                med_data = self.medication_data[
                    self.medication_data['Medicine Name'].str.contains(med, case=False, na=False)
                ]
                
                if not med_data.empty:
                    # Extract uses (diseases)
                    uses = med_data['Uses'].iloc[0]
                    if pd.notna(uses):
                        uses_lower = uses.lower()
                        for symptom, diseases in self.SYMPTOM_DISEASE_MAP.items():
                            if symptom in uses_lower:
                                for disease in diseases:
                                    symptom_mentions[disease] = symptom_mentions.get(disease, 0) + 1
                    
                    # Extract side effects (symptoms)
                    side_effects = med_data['Side_effects'].iloc[0]
                    if pd.notna(side_effects):
                        se_lower = side_effects.lower()
                        for symptom, diseases in self.SYMPTOM_DISEASE_MAP.items():
                            if symptom in se_lower:
                                for disease in diseases:
                                    disease_mentions[disease] = disease_mentions.get(disease, 0) + 1
                
                # Check against known medication mappings
                for med_key, diseases in self.MEDICATION_DISEASE_MAP.items():
                    if med_key.lower() in med.lower():
                        for disease in diseases:
                            disease_mentions[disease] = disease_mentions.get(disease, 0) + 2
            
            # Combine disease and symptom mentions
            features['disease_keywords'] = list(disease_mentions.keys())
            features['symptom_keywords'] = list(symptom_mentions.keys())
            
            # Calculate disease probabilities
            if disease_mentions:
                total = sum(disease_mentions.values())
                for disease, count in disease_mentions.items():
                    features['disease_probabilities'][disease] = count / total
            
            logger.info(f"Extracted features from {len(medications)} medications")
            
        except Exception as e:
            logger.error(f"Error extracting medication features: {str(e)}")
        
        return features
    
    def predict_disease_from_medications(
        self,
        medications: List[str],
        patient_summary: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Predict disease risk based on prescribed medications
        Uses XGBoost model if available, falls back to rule-based predictions
        
        Args:
            medications: List of medication names
            patient_summary: Optional patient demographic info
            
        Returns:
            Dictionary with disease predictions and confidence scores
        """
        try:
            # If XGBoost model is available, use it
            if self.use_xgboost and self.model and self.vectorizer:
                return self._predict_with_xgboost(medications)
            else:
                # Fall back to rule-based prediction
                return self._predict_rule_based(medications)
        
        except Exception as e:
            logger.error(f"Error predicting disease from medications: {str(e)}", exc_info=True)
            return {
                'predicted_disease': 'Prediction Error',
                'confidence': 0.0,
                'top_diseases': [],
                'reasoning': f'Error during prediction: {str(e)}',
                'fallback': True,
                'method': 'error'
            }
    
    def _predict_with_xgboost(self, medications: List[str]) -> Dict[str, Any]:
        """
        Predict using trained XGBoost model
        
        Args:
            medications: List of medication names
            
        Returns:
            Dictionary with predictions
        """
        try:
            # Combine medication names into text
            med_text = " ".join(medications).lower()
            
            # Vectorize using the trained vectorizer
            X = self.vectorizer.transform([med_text])
            
            # Get predictions
            y_pred = self.model.predict(X)[0]
            y_proba = self.model.predict_proba(X)[0]
            
            # Decode disease label
            predicted_disease = self.disease_encoder.inverse_transform([y_pred])[0]
            confidence = float(np.max(y_proba))
            
            # Get top 5 predictions
            top_5_indices = np.argsort(y_proba)[-5:][::-1]
            top_diseases = []
            for idx in top_5_indices:
                disease = self.disease_encoder.inverse_transform([idx])[0]
                conf = float(y_proba[idx])
                top_diseases.append({'disease': disease, 'confidence': conf})
            
            result = {
                'predicted_disease': predicted_disease,
                'confidence': confidence,
                'top_diseases': top_diseases,
                'medications_analyzed': medications,
                'reasoning': f"XGBoost prediction: {predicted_disease} ({confidence:.0%} confidence) based on medications: {', '.join(medications[:3])}",
                'fallback': False,
                'method': 'xgboost'
            }
            
            logger.info(f"[XGBoost] Predicted: {predicted_disease} ({confidence:.0%})")
            return result
        
        except Exception as e:
            logger.error(f"Error in XGBoost prediction: {str(e)}")
            # Fall back to rule-based
            return self._predict_rule_based(medications)
    
    def _predict_rule_based(self, medications: List[str]) -> Dict[str, Any]:
        """
        Rule-based prediction using medication-disease mappings
        
        Args:
            medications: List of medication names
            
        Returns:
            Dictionary with predictions
        """
        try:
            # Extract features from medications
            features = self.extract_medication_features(medications)
            
            # If no features extracted, return empty
            if not features['disease_keywords']:
                logger.warning("No diseases found in medication data")
                return {
                    'predicted_disease': 'Unknown',
                    'confidence': 0.0,
                    'top_diseases': [],
                    'reasoning': 'Insufficient medication data for prediction',
                    'fallback': True,
                    'method': 'rule-based'
                }
            
            # Sort by probability
            sorted_diseases = sorted(
                features['disease_probabilities'].items(),
                key=lambda x: x[1],
                reverse=True
            )
            
            # Get top prediction
            top_disease, top_confidence = sorted_diseases[0]
            
            result = {
                'predicted_disease': top_disease,
                'confidence': float(top_confidence),
                'top_diseases': [
                    {'disease': d, 'confidence': float(c)} 
                    for d, c in sorted_diseases[:5]
                ],
                'medications_analyzed': medications,
                'reasoning': self._generate_reasoning(
                    top_disease, 
                    medications, 
                    features
                ),
                'fallback': False,
                'method': 'rule-based'
            }
            
            logger.info(f"[Rule-Based] Predicted: {top_disease} with confidence {top_confidence:.2%}")
            return result
            
        except Exception as e:
            logger.error(f"Error in rule-based prediction: {str(e)}")
            return {
                'predicted_disease': 'Prediction Error',
                'confidence': 0.0,
                'top_diseases': [],
                'reasoning': f'Error during prediction: {str(e)}',
                'fallback': True,
                'method': 'error'
            }
    
    def _generate_reasoning(
        self,
        disease: str,
        medications: List[str],
        features: Dict[str, Any]
    ) -> str:
        """Generate human-readable reasoning for prediction"""
        try:
            reasoning = f"Based on {len(medications)} prescribed medications:\n"
            
            # List medications
            med_text = ", ".join(medications[:5])
            if len(medications) > 5:
                med_text += f" and {len(medications)-5} more"
            reasoning += f"- Medications: {med_text}\n"
            
            # List associated symptoms
            if features['symptom_keywords']:
                symptoms_text = ", ".join(features['symptom_keywords'][:3])
                reasoning += f"- Associated symptoms: {symptoms_text}\n"
            
            # Disease likelihood
            reasoning += f"- Predicted disease: {disease}\n"
            reasoning += f"- Confidence: {features['disease_probabilities'].get(disease, 0):.0%}"
            
            return reasoning
        except Exception as e:
            logger.error(f"Error generating reasoning: {str(e)}")
            return "Unable to generate reasoning"
    
    def predict_with_fallback(
        self,
        db: Session,
        patient_id: str,
        medications: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Predict disease with fallback logic
        
        Uses MLService.predict_hazard_risk if structured JSON is available.
        Otherwise falls back to medication-based or keyword-based prediction.
        
        Args:
            db: Database session
            patient_id: Patient ID
            medications: Optional list of medications
            
        Returns:
            Disease prediction with fallback reasoning
        """
        try:
            # 1. Try to get latest structured JSON data
            latest_cleaned = db.query(CleanedText).join(Visit).filter(
                Visit.patient_id == patient_id
            ).order_by(Visit.visit_date.desc()).first()
            
            if latest_cleaned and latest_cleaned.extracted_data:
                extracted = latest_cleaned.extracted_data
                if isinstance(extracted, str):
                    try:
                        extracted = json.loads(extracted)
                    except:
                        pass
                
                if isinstance(extracted, dict) and (extracted.get('symptoms') or extracted.get('medications')):
                    logger.info(f"Using MLService.predict_hazard_risk for patient {patient_id} via structured JSON")
                    hazard_report = self.ml_service.predict_hazard_risk(extracted)
                    
                    # Map hazard report to local format
                    return {
                        'predicted_disease': hazard_report['predicted_disease'],
                        'confidence': hazard_report['risk_score'],
                        'reasoning': f"Advanced ML analysis: Risk Level {hazard_report['risk_level']}. " + 
                                     f"Category: {hazard_report['category']}. " +
                                     f"Indicators: {json.dumps(hazard_report['numeric_features'])}",
                        'risk_level': hazard_report['risk_level'],
                        'category': hazard_report['category'],
                        'method': hazard_report['method'],
                        'is_advanced': True
                    }

            # 2. Traditional medication-based prediction
            if not medications:
                medications = self._extract_medications_from_patient(db, patient_id)
            
            if not medications:
                logger.warning(f"No medications found for patient {patient_id}, falling back to keyword logic")
                return self._fallback_prediction(db, patient_id)
            
            # Primary prediction from medications
            prediction = self.predict_disease_from_medications(medications)
            
            # If confidence is low, use fallback
            if prediction['confidence'] < 0.5 and not prediction.get('fallback'):
                fallback_pred = self._fallback_prediction(db, patient_id)
                prediction['fallback_reasoning'] = fallback_pred.get('reasoning', '')
                prediction['fallback_used'] = True
            
            return prediction
            
        except Exception as e:
            logger.error(f"Error in predict_with_fallback: {str(e)}", exc_info=True)
            return self._fallback_prediction(db, patient_id)
    
    def _extract_medications_from_patient(self, db: Session, patient_id: str) -> List[str]:
        """
        Extract medications from patient's medical history, visit summaries,
        and structured JSON data if available.
        
        Args:
            db: Database session
            patient_id: Patient ID
            
        Returns:
            List of extracted medication names
        """
        try:
            medications = []
            
            # 1. Try to extract from the latest structured JSON data (CleanedText)
            # This is the most accurate source
            latest_cleaned = db.query(CleanedText).join(Visit).filter(
                Visit.patient_id == patient_id
            ).order_by(Visit.visit_date.desc()).first()
            
            if latest_cleaned and latest_cleaned.extracted_data:
                extracted = latest_cleaned.extracted_data
                if isinstance(extracted, str):
                    try:
                        extracted = json.loads(extracted)
                    except:
                        pass
                
                if isinstance(extracted, dict):
                    # Check 'medications' key
                    meds = extracted.get('medications', [])
                    if isinstance(meds, list):
                        for m in meds:
                            # If it's a string with details, try to extract just the name
                            m_str = str(m).split('(')[0].split(' - ')[0].strip()
                            if m_str and m_str not in medications:
                                medications.append(m_str)
                    elif isinstance(meds, str):
                        medications.append(meds)
            
            if medications:
                logger.info(f"Extracted {len(medications)} medications from structured JSON for patient {patient_id}")
                return medications

            # 2. Fallback to medical history
            patient = db.query(Patient).filter(Patient.patient_id == patient_id).first()
            if patient and patient.medical_history:
                med_history_lower = patient.medical_history.lower()
                for med_key in self.MEDICATION_DISEASE_MAP.keys():
                    if med_key.lower() in med_history_lower and med_key not in medications:
                        medications.append(med_key)
            
            # 3. Fallback to visit summaries (keyword matching)
            visits = db.query(Visit).filter(Visit.patient_id == patient_id).all()
            for visit in visits:
                summaries = db.query(Summary).filter(Summary.visit_id == visit.visit_id).all()
                for summary in summaries:
                    if summary.summary_text:
                        summary_lower = summary.summary_text.lower()
                        for med_key in self.MEDICATION_DISEASE_MAP.keys():
                            if med_key.lower() in summary_lower and med_key not in medications:
                                medications.append(med_key)
            
            logger.info(f"Extracted {len(medications)} medications for patient {patient_id} via fallback matching")
            return medications
            
        except Exception as e:
            logger.error(f"Error extracting medications: {str(e)}", exc_info=True)
            return []
    
    def _fallback_prediction(
        self,
        db: Session,
        patient_id: str
    ) -> Dict[str, Any]:
        """
        Fallback prediction using patient medical history and visit summaries
        
        Args:
            db: Database session
            patient_id: Patient ID
            
        Returns:
            Disease prediction based on extracted insights
        """
        try:
            patient = db.query(Patient).filter(Patient.patient_id == patient_id).first()
            if not patient:
                return {
                    'predicted_disease': 'Unknown',
                    'confidence': 0.0,
                    'reasoning': 'Patient not found',
                    'fallback': True
                }
            
            disease_mentions = {}
            
            # Analyze medical history
            if patient.medical_history:
                history_lower = patient.medical_history.lower()
                for symptom, diseases in self.SYMPTOM_DISEASE_MAP.items():
                    if symptom in history_lower:
                        for disease in diseases:
                            disease_mentions[disease] = disease_mentions.get(disease, 0) + 1
            
            # Analyze visit summaries
            visits = db.query(Visit).filter(Visit.patient_id == patient_id).all()
            for visit in visits:
                summaries = db.query(Summary).filter(Summary.visit_id == visit.visit_id).all()
                for summary in summaries:
                    if summary.summary_text:
                        text_lower = summary.summary_text.lower()
                        for symptom, diseases in self.SYMPTOM_DISEASE_MAP.items():
                            if symptom in text_lower:
                                for disease in diseases:
                                    disease_mentions[disease] = disease_mentions.get(disease, 0) + 1
                    
                    if summary.key_findings:
                        findings_lower = summary.key_findings.lower()
                        for symptom, diseases in self.SYMPTOM_DISEASE_MAP.items():
                            if symptom in findings_lower:
                                for disease in diseases:
                                    disease_mentions[disease] = disease_mentions.get(disease, 0) + 1
            
            if not disease_mentions:
                return {
                    'predicted_disease': 'Unknown',
                    'confidence': 0.0,
                    'reasoning': 'No medical information found to make prediction',
                    'fallback': True
                }
            
            # Get top prediction
            sorted_diseases = sorted(
                disease_mentions.items(),
                key=lambda x: x[1],
                reverse=True
            )
            
            top_disease, mentions = sorted_diseases[0]
            confidence = mentions / sum(disease_mentions.values())
            
            return {
                'predicted_disease': top_disease,
                'confidence': float(confidence),
                'top_diseases': [
                    {'disease': d, 'confidence': float(c/sum(disease_mentions.values()))}
                    for d, c in sorted_diseases[:5]
                ],
                'reasoning': f'Based on patient medical history and visit summaries. Found {mentions} mentions of {top_disease} indicators.',
                'fallback': True
            }
            
        except Exception as e:
            logger.error(f"Error in fallback prediction: {str(e)}", exc_info=True)
            return {
                'predicted_disease': 'Error',
                'confidence': 0.0,
                'reasoning': f'Fallback prediction error: {str(e)}',
                'fallback': True
            }
