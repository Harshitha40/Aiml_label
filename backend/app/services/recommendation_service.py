from .vaccine_service import VaccineService
from .llm_service import LLMService
import json

class RecommendationService:
    
    def __init__(self):
        """Initialize recommendation service with vaccine service"""
        self.vaccine_service = VaccineService()
        self.llm_service = LLMService()
    
    def load_vaccine_data(self):
        """Load vaccine data from VaccineService"""
        return self.vaccine_service.load_vaccine_data()

    def map_vaccines_with_llm(
        self,
        age,
        symptoms,
        predicted_disease,
        vaccine_dataset
    ):
        """
        Map vaccines using LLM based on patient details
        
        Args:
            age: Patient age
            symptoms: List of symptoms or string
            predicted_disease: Predicted disease name
            vaccine_dataset: List of vaccine records
            
        Returns:
            LLM response with vaccine recommendations
        """
        # Convert symptoms to string if it's a list
        symptoms_str = symptoms
        if isinstance(symptoms, list):
            symptoms_str = ", ".join(symptoms) if symptoms else "None"
        
        # Convert vaccine dataset to JSON string if it's a list
        vaccine_json = vaccine_dataset
        if isinstance(vaccine_dataset, list):
            vaccine_json = json.dumps(vaccine_dataset)

        # Use the LLM service to map vaccines
        response = self.llm_service.map_vaccines_for_patient(
            age=age,
            symptoms=symptoms_str,
            predicted_disease=predicted_disease,
            vaccine_data_json=vaccine_json
        )

        return response
