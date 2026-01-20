from fastapi import APIRouter, HTTPException
from typing import Optional
import logging
import json

from ..services.vaccine_service import VaccineService
from ..services.llm_service import LLMService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/vaccines", tags=["Vaccines"])

# Initialize services
vaccine_service = VaccineService()
llm_service = LLMService()


@router.post("/recommend/{patient_id}")
async def recommend_vaccines(
    patient_id: str,
    age: int,
    disease: Optional[str] = None,
    symptoms: Optional[str] = None
):
    """
    Recommend vaccines based on age and disease using the VaccineService
    """
    try:
        if not disease:
            raise HTTPException(status_code=400, detail="Disease name is required")
        
        logger.info(f"Recommending vaccines for disease: '{disease}', age: {age}")
        
        # Use VaccineService to get disease-specific vaccine recommendations
        recommendations = vaccine_service.recommend_vaccines(age=age, disease=disease)
        
        if recommendations['status'] == 'error':
            logger.error(f"Error from vaccine service: {recommendations.get('reasoning')}")
            raise HTTPException(status_code=500, detail=recommendations.get('reasoning', 'Error getting recommendations'))
        
        logger.info(f"Found {recommendations['count']} vaccines for {disease}")
        
        # Get personalized lifestyle recommendations
        try:
            lifestyle = llm_service.generate_lifestyle_recommendations(
                disease=disease,
                age=age,
                symptoms=symptoms
            )
        except Exception as e:
            logger.error(f"Failed to generate lifestyle recommendations: {e}")
            lifestyle = None

        return {
            "status": "success",
            "patient_id": patient_id,
            "disease": disease,
            "age": age,
            "recommendations": recommendations,
            "lifestyle": lifestyle
        }

    except HTTPException:
        raise

    except Exception as e:
        logger.error(f"Error recommending vaccines: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@router.get("/by-age/{age}")
async def get_vaccines_by_age(age: int):
    """
    Get all vaccines recommended for a specific age
    
    Args:
        age: Patient age in years
        
    Returns:
        List of vaccines recommended for this age
    """
    try:
        logger.info(f"Getting vaccines for age {age}")
        
        result = vaccine_service.get_all_vaccines_by_age(age)
        
        return {
            "status": "success",
            "age": age,
            "vaccines": result.get('vaccines', [])
        }
        
    except Exception as e:
        logger.error(f"Error getting vaccines by age: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
