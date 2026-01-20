import os
import json
import re
import logging
from typing import Dict, Any, Optional
from groq import Groq
from ..core.config import settings

logger = logging.getLogger(__name__)


class LLMService:
    """
    Service for LLM-based text processing using Groq API
    """
    
    def __init__(self):
        """
        Initialize Groq client
        """
        try:
            if not settings.GROQ_API_KEY:
                raise ValueError("GROQ_API_KEY not found in environment variables")
            
            self.client = Groq(api_key=settings.GROQ_API_KEY)
            self.model = settings.GROQ_MODEL
            logger.info(f"Groq LLM client initialized with model: {self.model}")
        except Exception as e:
            logger.error(f"Error initializing Groq client: {str(e)}")
            raise
    
    def clean_ocr_text(self, ocr_text: str) -> str:
        """
        Clean OCR-extracted text using LLM
        
        Args:
            ocr_text: Raw OCR extracted text
            
        Returns:
            Cleaned and corrected text
        """
        try:
            if not ocr_text or len(ocr_text.strip()) == 0:
                raise ValueError("OCR text is empty")
            
            prompt = f"""You are a medical language expert.

Clean the following OCR-extracted medical text:
- Fix spelling and grammar errors
- Correct medical terminology
- Remove OCR artifacts and noise
- Fix formatting issues
- Do NOT add new information
- Do NOT make assumptions
- Preserve clinical meaning exactly

OCR Text:
{ocr_text}

Provide ONLY the cleaned text without any explanations or additional comments."""

            logger.info("Sending OCR text to Groq for cleaning")
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a medical text processing expert. Clean and correct OCR text while preserving original medical information."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=2048
            )
            
            if not response or not response.choices:
                raise ValueError("Empty response from Groq API")
            
            cleaned_text = response.choices[0].message.content.strip()
            
            if not cleaned_text:
                raise ValueError("Groq returned empty cleaned text")
            
            logger.info("OCR text cleaned successfully")
            return cleaned_text
            
        except Exception as e:
            logger.error(f"Error cleaning OCR text: {str(e)}", exc_info=True)
            raise
    
    def extract_structured_data(self, cleaned_text: str) -> Dict[str, Any]:
        """
        Extract structured medical data from cleaned text
        
        Args:
            cleaned_text: Cleaned medical text
            
        Returns:
            Dictionary containing structured medical information
        """
        try:
            if not cleaned_text or len(cleaned_text.strip()) == 0:
                logger.warning("Cleaned text is empty for data extraction")
                return {}
            
            prompt = f"""You are a medical data extraction expert.

Extract the following information from the medical text below.
Return ONLY a valid JSON object with these fields (use null if information is not available):
{{
    "patient_name": "string or null",
    "age": "string or null",
    "gender": "string or null",
    "symptoms": ["list of symptoms"],
    "diagnosis": "string or null",
    "medications": ["list of medications with dosage"],
    "test_results": ["list of test results"],
    "vital_signs": {{}},
    "doctor_notes": "string or null",
    "date_of_visit": "string or null"
}}

Medical Text:
{cleaned_text}

Return ONLY the JSON object, no additional text."""

            logger.info("Sending cleaned text to Groq for data extraction")
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a medical data extraction expert. Extract structured information from medical text and return valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.2,
                max_tokens=1024
            )
            
            if not response or not response.choices:
                logger.error("Empty response from Groq for data extraction")
                return {}
            
            json_text = response.choices[0].message.content.strip()
            
            if not json_text:
                logger.error("Groq returned empty response for data extraction")
                return {}
            
            # Try to parse JSON
            try:
                # Remove markdown code blocks if present
                if json_text.startswith("```"):
                    json_text = json_text.split("```")[1]
                    if json_text.startswith("json"):
                        json_text = json_text[4:]
                    json_text = json_text.strip()
                
                structured_data = json.loads(json_text)
                logger.info("Structured data extracted successfully")
                return structured_data
            except json.JSONDecodeError as je:
                logger.error(f"Could not parse JSON response from Groq: {str(je)}")
                logger.debug(f"JSON response was: {json_text}")
                return {
                    "patient_name": None,
                    "age": None,
                    "gender": None,
                    "symptoms": [],
                    "diagnosis": None,
                    "medications": [],
                    "test_results": [],
                    "vital_signs": {},
                    "doctor_notes": None,
                    "date_of_visit": None
                }
            
        except Exception as e:
            logger.error(f"Error extracting structured data: {str(e)}", exc_info=True)
            # Return a fallback structure with null values instead of empty dict
            return {
                "patient_name": None,
                "age": None,
                "gender": None,
                "symptoms": [],
                "diagnosis": None,
                "medications": [],
                "test_results": [],
                "vital_signs": {},
                "doctor_notes": f"Data extraction failed: {str(e)}",
                "date_of_visit": None
            }
    
    def generate_medical_summary(self, cleaned_text: str) -> str:
        """
        Generate comprehensive medical summary from cleaned text
        
        Args:
            cleaned_text: Cleaned medical text
            
        Returns:
            Comprehensive medical summary as string
        """
        try:
            if not cleaned_text or len(cleaned_text.strip()) == 0:
                raise ValueError("Cleaned text is empty")
            
            prompt = f"""You are an expert medical AI assistant.

Your task is to generate a comprehensive, well-structured medical summary from the following clinical text.

Guidelines:
- Create a detailed, professional medical summary
- Organize information clearly with proper sections
- Include all relevant medical information (patient details, symptoms, diagnosis, medications, test results, etc.)
- Use proper medical terminology
- Be thorough but concise
- Format the summary in a clear, readable manner
- Do NOT invent any information not present in the text

Clinical Text:
{cleaned_text}

Generate a comprehensive medical summary:"""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a medical AI that generates comprehensive, well-structured medical summaries from clinical text."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=2048
            )
            
            if not response or not response.choices:
                raise ValueError("Empty response from LLM")
            
            summary_text = response.choices[0].message.content.strip()
            
            if not summary_text:
                raise ValueError("LLM returned empty summary")

            logger.info("Successfully generated comprehensive medical summary")
            return summary_text
            
        except Exception as e:
            logger.error(f"Error generating medical summary: {str(e)}", exc_info=True)
            raise

    
    def extract_key_findings(self, summary_text: str) -> str:
        """
        Extract bullet points of key findings from summary
        
        Args:
            summary_text: Generated summary text
            
        Returns:
            Key findings as bullet points
        """
        try:
            if not summary_text or len(summary_text.strip()) == 0:
                raise ValueError("Summary text is empty")
            
            prompt = f"""Extract 3-5 key medical findings from this summary as bullet points.

Summary:
{summary_text}

Provide ONLY the bullet points, one per line, starting with a dash (-)."""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=256
            )
            
            if not response or not response.choices:
                raise ValueError("Empty response from LLM for key findings")
            
            key_findings = response.choices[0].message.content.strip()
            
            if not key_findings:
                raise ValueError("LLM returned empty key findings")
            
            return key_findings
            
        except Exception as e:
            logger.error(f"Error extracting key findings: {str(e)}", exc_info=True)
            raise
    def answer_patient_question(self, patient_context: str, question: str) -> str:
        """
        Answer a question about a patient using their medical history context
        
        Args:
            patient_context: Patient's medical history and visit context
            question: Question to answer
            
        Returns:
            Answer to the question based on patient context
        """
        try:
            if not patient_context or len(patient_context.strip()) == 0:
                raise ValueError("Patient context is empty")
            
            if not question or len(question.strip()) == 0:
                raise ValueError("Question is empty")
            
            prompt = f"""You are a medical AI assistant with access to a patient's medical history.

PATIENT CONTEXT:
{patient_context}

QUESTION: {question}

Based on the patient's medical history and visit records provided above, please answer the question professionally and accurately. 
If the information needed to answer the question is not available in the patient's records, state that clearly.
Do NOT make assumptions beyond what is documented.
Provide a clear, concise medical answer."""

            logger.info(f"Answering patient question via Groq")
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful medical AI assistant. You have access to patient medical records and can answer questions about their health based on documented information."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,
                max_tokens=1024
            )
            
            if not response or not response.choices:
                raise ValueError("Empty response from Groq API")
            
            answer = response.choices[0].message.content.strip()
            
            if not answer:
                raise ValueError("Groq returned empty answer")
            
            logger.info("Question answered successfully")
            return answer
            
        except Exception as e:
            logger.error(f"Error answering patient question: {str(e)}", exc_info=True)
            raise
    def map_vaccines_for_patient(
        self,
        age: int,
        symptoms: str,
        predicted_disease: str,
        vaccine_data_json: str
    ) -> str:
        """
        Use LLM to map patient details to most relevant vaccines from provided dataset
        
        Args:
            age: Patient age
            symptoms: Extracted patient symptoms
            predicted_disease: Disease predicted by ML model
            vaccine_data_json: Available vaccines dataset in JSON format
            
        Returns:
            JSON string with recommended vaccines
        """
        try:
            prompt = f"""You are a medical assistant.

    I will give you:

    1. Patient details and symptoms
    2. Predicted disease from ML model
    3. A list of available vaccines from our dataset

    YOUR TASK:

    - Recommend the most relevant vaccines ONLY from the given list.
    - Do NOT invent new vaccines.
    - Map symptoms and predicted disease to the nearest matching prevention_from_disease field.
    - Consider patient age when mapping.
    - Return answer STRICTLY in JSON format.

    Patient Age: {age}

    Patient Symptoms:
    {symptoms}

    Predicted Disease:
    {predicted_disease}

    Available Vaccines Dataset:
    {vaccine_data_json}

    Return only the most relevant vaccines as:

    {{
    "recommended_vaccines": [
        {{
        "vaccine_name": "...",
        "dosage": "...",
        "reason": "..."
        }}
    ]
    }}"""

            logger.info("Mapping vaccines using LLM")

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a medical AI assistant that maps patient symptoms and diseases to appropriate vaccines from a provided dataset only."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=800
            )

            if not response or not response.choices:
                raise ValueError("Empty response from Groq API")

            result = response.choices[0].message.content.strip()

            if not result:
                raise ValueError("Groq returned empty vaccine mapping")

            logger.info("Vaccine mapping completed successfully")
            logger.debug(f"Raw LLM response: {result}")
            
            # Try to parse JSON, handling markdown code blocks
            try:
                # Remove markdown code blocks if present
                json_text = result
                if "```" in json_text:
                    # Extract JSON from code blocks
                    parts = json_text.split("```")
                    for part in parts:
                        part = part.strip()
                        if part.startswith("json"):
                            part = part[4:].strip()
                        if part.startswith("{") or part.startswith("["):
                            json_text = part
                            break
                
                # Try to extract JSON using regex if still not valid
                if not (json_text.startswith("{") or json_text.startswith("[")):
                    import re
                    json_match = re.search(r'\{.*\}', json_text, re.DOTALL)
                    if json_match:
                        json_text = json_match.group(0)
                    else:
                        # Return empty recommendation if no JSON found
                        logger.warning(f"No valid JSON found in LLM response: {result}")
                        return {"recommended_vaccines": []}
                
                parsed_result = json.loads(json_text)
                return parsed_result
                
            except json.JSONDecodeError as je:
                logger.error(f"Failed to parse JSON from LLM vaccine mapping: {str(je)}")
                logger.error(f"Raw response was: {result}")
                # Return empty recommendations instead of crashing
                return {"recommended_vaccines": []}

        except Exception as e:
            logger.error(f"Error mapping vaccines: {str(e)}", exc_info=True)
            # Return empty recommendations instead of raising
            return {"recommended_vaccines": []}

    def extract_medicines_from_text(self, text: str) -> list:
        """
        Extract medicine names from medical text
        
        Args:
            text: Medical text to extract medicines from
            
        Returns:
            List of medicine names found in text
        """
        try:
            if not text or len(text.strip()) == 0:
                return []
            
            prompt = f"""Extract all medicine/drug names mentioned in the following medical text.

Medical Text:
{text}

Return ONLY a JSON list of medicine names found in the text. Example format:
["Metformin", "Lisinopril", "Aspirin"]

If no medicines are found, return an empty list: []"""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a medical data extraction expert. Extract medicine names from clinical text and return them as a JSON list."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,
                max_tokens=512
            )
            
            if not response or not response.choices:
                logger.warning("Empty response from LLM while extracting medicines")
                return []
            
            medicines_text = response.choices[0].message.content.strip()
            
            # Parse JSON response
            try:
                # Remove markdown code blocks if present
                if "```" in medicines_text:
                    parts = medicines_text.split("```")
                    # Find the JSON part (usually between code blocks)
                    for part in parts:
                        part = part.strip()
                        if part.startswith("json"):
                            part = part[4:].strip()
                        if part.startswith("["):
                            medicines_text = part
                            break
                
                medicines = json.loads(medicines_text)
                if isinstance(medicines, list):
                    return [m.strip() for m in medicines if isinstance(m, str)]
                return []
            except json.JSONDecodeError:
                logger.warning(f"Failed to parse medicines JSON: {medicines_text}")
                return []
            
        except Exception as e:
            logger.warning(f"Error extracting medicines: {str(e)}")
            return []

    def generate_lifestyle_recommendations(self, disease: str, age: int, symptoms: str = None) -> Dict[str, list]:
        """
        Generate personalized diet and exercise recommendations based on patient condition
        
        Args:
            disease: Patient's disease/condition
            age: Patient's age
            symptoms: Optional symptoms list
            
        Returns:
            Dictionary with 'diet' and 'exercises' lists
        """
        try:
            symptoms_text = f"Symptoms: {symptoms}" if symptoms else ""
            
            prompt = f"""You are a medical lifestyle expert.
            
Based on the following patient profile, provide personalized diet and exercise recommendations.

Patient Profile:
- Condition/Disease: {disease}
- Age: {age}
{symptoms_text}

Provide specific, actionable advice.
- Diet: What to eat, what to avoid.
- Exercises: Age-appropriate physical activities.

Return ONLY a valid JSON object with this exact structure:
{{
    "diet": [
        "Concise diet tip 1",
        "Concise diet tip 2",
        "Concise diet tip 3",
        "Concise diet tip 4"
    ],
    "exercises": [
        "Concise exercise tip 1",
        "Concise exercise tip 2",
        "Concise exercise tip 3",
        "Concise exercise tip 4"
    ]
}}
"""
            logger.info(f"Generating lifestyle recommendations for {disease} (Age: {age})")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a medical expert providing personalized lifestyle advice. Return ONLY valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=600
            )
            
            if not response or not response.choices:
                raise ValueError("Empty response from LLM")
            
            result = response.choices[0].message.content.strip()
            
            # Parse JSON
            try:
                # Handle markdown code blocks
                if "```" in result:
                    parts = result.split("```")
                    for part in parts:
                        part = part.strip()
                        if part.startswith("json"):
                            part = part[4:].strip()
                        if part.startswith("{"):
                            result = part
                            break
                            
                data = json.loads(result)
                
                # Validation
                if not isinstance(data, dict):
                    data = {}
                return {
                    "diet": data.get("diet", ["Eat a balanced diet"]),
                    "exercises": data.get("exercises", ["Stay active"])
                }
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse lifestyle JSON: {result}")
                return {
                    "diet": ["Eat a balanced diet rich in vegetables", "Stay hydrated"],
                    "exercises": ["Light walking", "Gentle stretching"]
                }
                
        except Exception as e:
            logger.error(f"Error generating lifestyle recommendations: {str(e)}", exc_info=True)
            return {
                "diet": ["Maintain a healthy balanced diet"],
                "exercises": ["Regular light activity as tolerated"]
            }

    def generate_lifestyle_recommendations(self, disease: str, age: int, symptoms: str = None) -> Dict[str, list]:
        """
        Generate personalized diet and exercise recommendations based on patient condition
        
        Args:
            disease: Patient's disease/condition
            age: Patient's age
            symptoms: Optional symptoms list
            
        Returns:
            Dictionary with 'diet' and 'exercises' lists
        """
        try:
            symptoms_text = f"Symptoms: {symptoms}" if symptoms else ""
            
            prompt = f"""You are a medical lifestyle expert.
            
Based on the following patient profile, provide personalized diet and exercise recommendations.

Patient Profile:
- Condition/Disease: {disease}
- Age: {age}
{symptoms_text}

Provide specific, actionable advice.
- Diet: What to eat, what to avoid.
- Exercises: Age-appropriate physical activities.

Return ONLY a valid JSON object with this exact structure:
{{
    "diet": [
        "Concise diet tip 1",
        "Concise diet tip 2",
        "Concise diet tip 3",
        "Concise diet tip 4"
    ],
    "exercises": [
        "Concise exercise tip 1",
        "Concise exercise tip 2",
        "Concise exercise tip 3",
        "Concise exercise tip 4"
    ]
}}
"""
            logger.info(f"Generating lifestyle recommendations for {disease} (Age: {age})")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a medical expert providing personalized lifestyle advice. Return ONLY valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=600
            )
            
            if not response or not response.choices:
                raise ValueError("Empty response from LLM")
            
            result = response.choices[0].message.content.strip()
            
            # Parse JSON
            try:
                # Handle markdown code blocks
                if "```" in result:
                    parts = result.split("```")
                    for part in parts:
                        part = part.strip()
                        if part.startswith("json"):
                            part = part[4:].strip()
                        if part.startswith("{"):
                            result = part
                            break
                            
                data = json.loads(result)
                
                # Validation
                if not isinstance(data, dict):
                    data = {}
                return {
                    "diet": data.get("diet", ["Eat a balanced diet"]),
                    "exercises": data.get("exercises", ["Stay active"])
                }
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse lifestyle JSON: {result}")
                return {
                    "diet": ["Eat a balanced diet rich in vegetables", "Stay hydrated"],
                    "exercises": ["Light walking", "Gentle stretching"]
                }
                
        except Exception as e:
            logger.error(f"Error generating lifestyle recommendations: {str(e)}", exc_info=True)
            return {
                "diet": ["Maintain a healthy balanced diet"],
                "exercises": ["Regular light activity as tolerated"]
            }
