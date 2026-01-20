import os
import pandas as pd
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)


class VaccineService:
    """
    Service for vaccine recommendation based on patient age and predicted disease
    """
    
    VACCINE_CSV_PATH = "synthetic_vaccination_data.csv"
    
    # Disease to vaccine mapping
    DISEASE_VACCINE_MAP = {
        'tuberculosis': ['BCG'],
        'hepatitis b': ['Hepatitis B'],
        'diphtheria': ['DTP', 'DTaP Booster', 'DTP Booster', 'Tdap Booster'],
        'tetanus': ['DTP', 'DTP Booster', 'Tetanus', 'Tetanus Booster', 'Tdap Booster'],
        'pertussis': ['DTP', 'DTaP Booster', 'DTP Booster', 'Tdap Booster'],
        'poliomyelitis': ['Polio (IPV)', 'Polio Booster'],
        'measles': ['Measles', 'MMR'],
        'mumps': ['MMR'],
        'rubella': ['MMR'],
        'hepatitis a': ['Hepatitis A'],
        'haemophilus influenzae': ['Hib'],
        'rotavirus': ['Rotavirus'],
        'severe diarrhea': ['Rotavirus'],
        'typhoid': ['Typhoid'],
        'typhoid fever': ['Typhoid'],
        'human papillomavirus': ['HPV'],
        'seasonal flu': ['Influenza'],
        'covid-19': ['COVID-19 Vaccine', 'COVID-19 Booster'],
        'pneumonia': ['Pneumococcal Vaccine'],
        'herpes zoster': ['Shingles Vaccine'],
        'shingles': ['Shingles Vaccine'],
        # Additional disease mappings
        'bacterial infection': ['DTP', 'Tetanus'],
        'viral infection': ['MMR', 'Influenza', 'COVID-19 Vaccine'],
        'infection': ['DTP', 'Tetanus', 'Influenza'],
        'fever': ['Influenza'],
        'respiratory disease': ['Influenza', 'Pneumococcal Vaccine'],
        'cardiovascular disease': ['Influenza', 'Pneumococcal Vaccine'],
        'diabetes': ['Influenza', 'Pneumococcal Vaccine'],
        'hypertension': ['Influenza', 'Pneumococcal Vaccine'],
        'allergy': ['Influenza'],
        'asthma': ['Influenza', 'Pneumococcal Vaccine'],
        'copd': ['Influenza', 'Pneumococcal Vaccine'],
        'cancer': ['HPV'],
        'heart disease': ['Influenza', 'Pneumococcal Vaccine'],
        'kidney disease': ['Influenza', 'Pneumococcal Vaccine'],
    }
    
    def __init__(self):
        """Initialize vaccine service"""
        self.vaccines_df = None
        self.load_vaccine_data()
    
    def load_vaccine_data(self):
        """Load vaccine data from CSV and convert to records"""
        try:
            if os.path.exists(self.VACCINE_CSV_PATH):
                self.vaccines_df = pd.read_csv(self.VACCINE_CSV_PATH)
            else:
                backend_path = os.path.join(
                    os.path.dirname(__file__), 
                    '..', '..', 
                    'synthetic_vaccination_data.csv'
                )
                if os.path.exists(backend_path):
                    self.vaccines_df = pd.read_csv(backend_path)
                else:
                    logger.warning(f"Vaccine CSV not found at {self.VACCINE_CSV_PATH}")
                    self.vaccines_df = pd.DataFrame()
            
            if not self.vaccines_df.empty:
                logger.info(f"Loaded {len(self.vaccines_df)} vaccine records")

                # NEW PART ADDED
                return self.vaccines_df.to_dict(orient="records")

            return []

        except Exception as e:
            logger.error(f"Error loading vaccine data: {str(e)}")
            self.vaccines_df = pd.DataFrame()
            return []

    
    def normalize_disease_name(self, disease: str):
        """
        Normalize disease name and find best match from mapping
        Returns: (normalized_disease_name, is_exact_match)
        """
        if not disease:
            return "", False
        
        disease_lower = disease.lower().strip()
        
        # Direct match
        if disease_lower in self.DISEASE_VACCINE_MAP:
            return disease_lower, True
        
        # Partial matches - check if disease contains or is contained in mapped diseases
        for mapped_disease in self.DISEASE_VACCINE_MAP.keys():
            if disease_lower in mapped_disease or mapped_disease in disease_lower:
                return mapped_disease, False
            # Check for key terms
            if any(term in disease_lower for term in mapped_disease.split()):
                return mapped_disease, False
        
        # Fallback - treat as symptom and suggest common preventive vaccines
        return disease_lower, False
    
    def recommend_vaccines(self, age: int, disease: str) -> Dict[str, Any]:
        """
        Recommend vaccines based on patient age and predicted disease
        
        Args:
            age: Patient age in years
            disease: Predicted disease name
            
        Returns:
            Dictionary with vaccine recommendations
        """
        try:
            if self.vaccines_df.empty:
                return {
                    'vaccines': [],
                    'age': age,
                    'disease': disease,
                    'reasoning': 'Vaccine database not available',
                    'status': 'error'
                }
            
            # Normalize disease name
            normalized_disease, is_exact = self.normalize_disease_name(disease)
            
            # Get vaccines for the disease
            recommended_vaccines = self.DISEASE_VACCINE_MAP.get(normalized_disease, [])
            
            # If no vaccines found, add preventive vaccines for general health
            if not recommended_vaccines:
                logger.warning(f"No specific vaccines found for '{disease}', using general vaccines")
                recommended_vaccines = ['Influenza', 'Pneumococcal Vaccine', 'COVID-19 Vaccine']
            # Filter vaccines by age
            age_appropriate_vaccines = []
            
            for vaccine_name in recommended_vaccines:
                vaccine_records = self.vaccines_df[
                    self.vaccines_df['vaccine_name'].str.lower() == vaccine_name.lower()
                ]
                
                if not vaccine_records.empty:
                    # Get the record closest to patient's age
                    vaccine_records = vaccine_records.copy()
                    vaccine_records['age_diff'] = abs(vaccine_records['age'] - age)
                    best_record = vaccine_records.loc[vaccine_records['age_diff'].idxmin()]
                    
                    age_match_score = self._calculate_age_match_score(int(best_record['age']), age)
                    age_appropriate_vaccines.append({
                        'vaccine_name': best_record['vaccine_name'],
                        'dosage': best_record['dosage'],
                        'prevention': best_record['prevention_from_disease'],
                        'recommended_age': int(best_record['age']),
                        'age_match_score': age_match_score,
                        'confidence': int(age_match_score * 100)  # Convert to percentage
                    })
            
            # Sort by age match score
            age_appropriate_vaccines.sort(
                key=lambda x: x['age_match_score'], 
                reverse=True
            )
            
            return {
                'vaccines': age_appropriate_vaccines,
                'age': age,
                'disease': disease,
                'normalized_disease': normalized_disease,
                'count': len(age_appropriate_vaccines),
                'reasoning': self._generate_vaccine_reasoning(
                    disease, 
                    normalized_disease,
                    age, 
                    age_appropriate_vaccines,
                    is_exact
                ),
                'status': 'success'
            }
            
        except Exception as e:
            logger.error(f"Error recommending vaccines: {str(e)}")
            return {
                'vaccines': [],
                'age': age,
                'disease': disease,
                'reasoning': f'Error: {str(e)}',
                'status': 'error'
            }
    
    def _calculate_age_match_score(self, vaccine_age: int, patient_age: int) -> float:
        """
        Calculate how well the vaccine age matches patient age
        Higher score = better match
        """
        if vaccine_age == patient_age:
            return 1.0
        elif vaccine_age < patient_age:
            # Patient is older than recommended age
            # Still eligible but adjust score
            age_diff = patient_age - vaccine_age
            if age_diff <= 5:
                return 0.9
            elif age_diff <= 10:
                return 0.8
            else:
                return 0.7
        else:
            # Patient is younger than recommended age
            # Not yet eligible
            age_diff = vaccine_age - patient_age
            if age_diff <= 1:
                return 0.95
            elif age_diff <= 3:
                return 0.8
            else:
                return 0.5
    
    def _generate_vaccine_reasoning(
        self, 
        disease: str,
        normalized_disease: str,
        age: int, 
        vaccines: List[Dict],
        is_exact: bool = False
    ) -> str:
        """Generate reasoning for vaccine recommendations"""
        if not vaccines:
            return f"No vaccines found for '{disease}' at age {age}. " \
                   f"General preventive vaccination recommended. " \
                   f"Consult a healthcare provider for personalized recommendations."
        
        vaccine_names = [v['vaccine_name'] for v in vaccines[:3]]
        vaccines_str = ', '.join(vaccine_names)
        
        return f"Based on predicted condition '{disease}' and patient age {age}, " \
               f"recommended vaccines: {vaccines_str}. " \
               f"Age-appropriate administration is important for vaccine efficacy. " \
               f"Follow your healthcare provider's vaccination schedule."
    
    def get_all_vaccines_by_age(self, age: int) -> Dict[str, Any]:
        """Get all vaccines recommended for a specific age"""
        try:
            if self.vaccines_df.empty:
                return {'vaccines': [], 'age': age, 'status': 'error'}
            
            # Get vaccines for this age or close to it
            age_vaccines = self.vaccines_df[
                (self.vaccines_df['age'] >= age - 2) & 
                (self.vaccines_df['age'] <= age + 2)
            ].drop_duplicates(subset=['vaccine_name']).to_dict('records')
            
            return {
                'vaccines': age_vaccines,
                'age': age,
                'count': len(age_vaccines),
                'status': 'success'
            }
        except Exception as e:
            logger.error(f"Error getting vaccines by age: {str(e)}")
            return {'vaccines': [], 'age': age, 'status': 'error'}
