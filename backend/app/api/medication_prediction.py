from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List, Optional
import logging

from ..core.database import get_db
from ..services.medication_prediction_service import MedicationPredictionService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/medication-predict", tags=["Medication Prediction"])

# Initialize service
medication_service = MedicationPredictionService()


class MedicationPredictionRequest:
    """Request model for medication prediction"""
    def __init__(self, medications: Optional[List[str]] = None, patient_id: Optional[str] = None):
        self.medications = medications or []
        self.patient_id = patient_id


@router.post("/disease-from-medications")
async def predict_disease_from_medications(
    medications: List[str],
    db: Session = Depends(get_db)
):
    """
    Predict disease risk based on prescribed medications
    
    Args:
        medications: List of medication names
        
    Returns:
        Disease prediction with confidence and reasoning
    """
    try:
        if not medications or len(medications) == 0:
            raise HTTPException(status_code=400, detail="At least one medication is required")
        
        logger.info(f"Predicting disease from {len(medications)} medications")
        
        result = medication_service.predict_disease_from_medications(medications)
        
        return {
            "status": "success",
            "prediction": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error predicting disease: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error predicting disease: {str(e)}")


@router.post("/disease-with-fallback/{patient_id}")
async def predict_disease_with_fallback(
    patient_id: str,
    medications: Optional[List[str]] = None,
    db: Session = Depends(get_db)
):
    """
    Predict disease with fallback logic
    
    Uses medications if provided, otherwise extracts from patient history
    Falls back to medical history analysis if confidence is low
    
    Args:
        patient_id: Patient ID
        medications: Optional list of medications
        
    Returns:
        Disease prediction with fallback reasoning if needed
    """
    try:
        logger.info(f"Predicting disease for patient {patient_id}")
        
        result = medication_service.predict_with_fallback(
            db=db,
            patient_id=patient_id,
            medications=medications
        )
        
        return {
            "status": "success",
            "patient_id": patient_id,
            "prediction": result
        }
        
    except Exception as e:
        logger.error(f"Error in disease prediction with fallback: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error during prediction: {str(e)}")


@router.get("/medication-details/{medication_name}")
async def get_medication_details(medication_name: str):
    """
    Get details about a medication from the dataset
    
    Args:
        medication_name: Name of the medication
        
    Returns:
        Medication details including uses, side effects, composition
    """
    try:
        if medication_service.medication_data is None or medication_service.medication_data.empty:
            raise HTTPException(status_code=500, detail="Medication data not available")
        
        med_data = medication_service.medication_data[
            medication_service.medication_data['Medicine Name'].str.contains(
                medication_name, case=False, na=False
            )
        ]
        
        if med_data.empty:
            raise HTTPException(status_code=404, detail=f"Medication '{medication_name}' not found")
        
        med = med_data.iloc[0]
        
        return {
            "status": "success",
            "medication": {
                "name": med['Medicine Name'],
                "composition": med['Composition'],
                "uses": med['Uses'],
                "side_effects": med['Side_effects'],
                "manufacturer": med['Manufacturer'],
                "excellent_review": float(med['Excellent Review %']) if pd.notna(med['Excellent Review %']) else 0,
                "average_review": float(med['Average Review %']) if pd.notna(med['Average Review %']) else 0,
                "poor_review": float(med['Poor Review %']) if pd.notna(med['Poor Review %']) else 0,
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching medication details: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error fetching details: {str(e)}")


@router.post("/extract-medications/{patient_id}")
async def extract_medications_from_patient(
    patient_id: str,
    db: Session = Depends(get_db)
):
    """
    Extract medications mentioned in patient's medical history and visits
    
    Args:
        patient_id: Patient ID
        
    Returns:
        List of extracted medications
    """
    try:
        medications = medication_service._extract_medications_from_patient(db, patient_id)
        
        return {
            "status": "success",
            "patient_id": patient_id,
            "medications_found": len(medications),
            "medications": medications
        }
        
    except Exception as e:
        logger.error(f"Error extracting medications: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error extracting medications: {str(e)}")


import pandas as pd
