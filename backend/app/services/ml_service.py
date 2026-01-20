import joblib
import logging
import os
import numpy as np

logger = logging.getLogger(__name__)

class MLService:
    """
    Advanced ML Service for disease risk prediction and feature extraction.
    Combines XGBoost predictions with heuristic category mapping and numeric features.
    """

    DISEASE_CATEGORY_MAP = {
        'Cardiac': [
            'heart attack', 'hypertension', 'cardiovascular disease', 
            'coronary artery disease', 'heart failure', 'angina', 
            'myocardial infarction', 'atrial fibrillation', 'edema'
        ],
        'Respiratory': [
            'asthma', 'copd', 'pneumonia', 'bronchitis', 
            'lung cancer', 'respiratory disease', 'cough', 'allergic rhinitis'
        ],
        'Gastrointestinal': [
            'gerd', 'peptic ulcer', 'gastritis', 'acid reflux',
            'inflammatory bowel disease', 'gastroenteritis', 'peptic ulcer disease'
        ],
        'Neurological': [
            'alzheimer\'s disease', 'migraine', 'stroke', 
            'parkinson\'s disease', 'epilepsy', 'brain tumor'
        ],
        'Metabolic': [
            'obesity', 'dyslipidemia', 'metabolic syndrome', 'anemia'
        ],
        'Diabetic': [
            'diabetes', 'diabetic ketoacidosis', 'type 2 diabetes', 'type 1 diabetes'
        ],
        'Infectious': [
            'bacterial infection', 'viral infection', 'infection', 'fever'
        ],
        'Oncology': [
            'cancer', 'breast cancer', 'kidney cancer', 'tumor'
        ]
    }

    def __init__(self):
        self.model = None
        self.vectorizer = None
        self.encoder = None
        self.models_available = False
        
        try:
            # Corrected model paths based on file system check
            model_path = "models/xgboost_disease_model.pkl"
            vectorizer_path = "models/tfidf_vectorizer.pkl"
            encoder_path = "models/disease_label_encoder.pkl"

            if all(os.path.exists(p) for p in [model_path, vectorizer_path, encoder_path]):
                self.model = joblib.load(model_path)
                self.vectorizer = joblib.load(vectorizer_path)
                self.encoder = joblib.load(encoder_path)
                self.models_available = True
                logger.info("✓ ML models loaded successfully from models/")
            else:
                logger.warning("ML model files not found in 'models/'. Defaulting to rule-based logic.")
                self.models_available = False
        except Exception as e:
            logger.warning(f"Error loading ML models: {str(e)}. Falling back to rule-based logic.")
            self.models_available = False

    def _extract_numeric_features(self, insights: dict) -> dict:
        """
        Extract numeric features from insights dictionary.
        Handles both string and list inputs for symptoms/medications.
        """
        try:
            # Age extraction
            age_raw = insights.get('age')
            age = 0
            if isinstance(age_raw, (int, float)):
                age = int(age_raw)
            elif isinstance(age_raw, str):
                import re
                nums = re.findall(r'\d+', age_raw)
                if nums:
                    age = int(nums[0])

            # Gender extraction
            gender = str(insights.get('gender', '')).lower()
            is_female = 1 if 'female' in gender or gender == 'f' or 'woman' in gender else 0

            # Symptom/Medication flags (handle lists and strings)
            def normalize_list(val):
                if isinstance(val, list):
                    return [str(x).lower() for x in val]
                elif isinstance(val, str):
                    return [val.lower()]
                return []

            symptoms = normalize_list(insights.get('symptoms', []))
            medications = normalize_list(insights.get('medications', []))
            
            # Check for high-risk symptoms
            chest_pain_keywords = ['chest pain', 'angina', 'substernal', 'ischemic', 'cardiac origin', 'epigastric pain']
            chest_pain = 1 if any(any(k in s for k in chest_pain_keywords) for s in symptoms) else 0
            
            # Check for specific medications
            aspirin_keywords = ['aspirin', 'ecosprin', 'nitrate', 'nitroglycerin', 'morphine']
            aspirin_present = 1 if any(any(k in m for k in aspirin_keywords) for m in medications) else 0

            return {
                "age": age,
                "is_female": is_female,
                "chest_pain": chest_pain,
                "aspirin_present": aspirin_present,
                "medication_count": len(medications)
            }
        except Exception as e:
            logger.error(f"Error extracting numeric features: {str(e)}")
            return {"age": 0, "is_female": 0, "chest_pain": 0, "aspirin_present": 0, "medication_count": 0}

    def _get_category(self, disease: str) -> str:
        """Map specific disease to a general category"""
        disease_lower = disease.lower()
        for category, diseases in self.DISEASE_CATEGORY_MAP.items():
            if any(d in disease_lower for d in diseases):
                return category
        return "General / Other"

    def predict_hazard_risk(self, insights: dict) -> dict:
        """
        Predict disease category, risk level, and extract numeric features.
        Combines XGBoost (if available) with heuristic category mapping.
        """
        numeric_features = self._extract_numeric_features(insights)
        
        predicted_disease = "Unknown"
        confidence = 0.0
        prediction_method = "Rule-based"

        # 1. Try XGBoost Prediction (Text-based)
        if self.models_available:
            try:
                # Combine symptoms and medications for text vectorization
                symptoms_text = " ".join(str(s) for s in insights.get('symptoms', []))
                meds_text = " ".join(str(m) for m in insights.get('medications', []))
                combined_text = (symptoms_text + " " + meds_text).strip()
                
                if combined_text:
                    vec = self.vectorizer.transform([combined_text])
                    pred = self.model.predict(vec)
                    prob = self.model.predict_proba(vec).max()
                    
                    predicted_disease = self.encoder.inverse_transform(pred)[0]
                    confidence = round(float(prob), 3)
                    prediction_method = "XGBoost"
            except Exception as e:
                logger.warning(f"XGBoost prediction failed: {str(e)}")

        # 2. Map to Category
        category = self._get_category(predicted_disease)
        
        # 3. Calculate Risk Level
        # Combine confidence with numeric flags
        risk_score = confidence
        if numeric_features['chest_pain']: risk_score += 0.4
        if numeric_features['age'] > 60: risk_score += 0.2
        if numeric_features['aspirin_present']: risk_score += 0.1
        
        risk_level = "Low"
        if risk_score > 0.7:
            risk_level = "High"
        elif risk_score > 0.4:
            risk_level = "Medium"

        return {
            "category": category,
            "predicted_disease": predicted_disease,
            "risk_level": risk_level,
            "risk_score": round(min(risk_score, 1.0), 3),
            "numeric_features": numeric_features,
            "method": prediction_method
        }

    def predict_from_medicines(self, medicines_list):
        """Deprecated: Use predict_hazard_risk for better context"""
        if not medicines_list: return None
        return self.predict_hazard_risk({"medications": medicines_list})

