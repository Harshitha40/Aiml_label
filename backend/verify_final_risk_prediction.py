import os
import sys
import logging
import json
from unittest.mock import MagicMock

# Add current directory to path
sys.path.append(os.getcwd())

# Mock dependencies to avoid import errors
sys.modules["cv2"] = MagicMock()
sys.modules["paddleocr"] = MagicMock()
sys.modules["fitz"] = MagicMock()
sys.modules["paddlepaddle"] = MagicMock()
sys.modules["app.core.config"] = MagicMock()

from app.services.medication_prediction_service import MedicationPredictionService
from app.models.cleaned_text import CleanedText
from app.models.visit import Visit

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_enhanced_prediction_with_json():
    print("\n--- Testing Enhanced ML Risk Prediction ---")
    mps = MedicationPredictionService()
    
    # Mock database session
    db = MagicMock()
    
    # User's sample data
    sample_json = {
      "patient_name": "Rogers, Pamela",
      "age": "56",
      "gender": "female",
      "symptoms": [
        "chest pains", "shortness of breath", "dyspnea", "epigastric pain",
        "lower back pain", "lumbosacral back pain"
      ],
      "diagnosis": "angina pectoris",
      "medications": [
        "ibuprofen (Advil) QOD for headache", "aspirin", "nitrates", "morphine"
      ]
    }
    
    # Mock Visit and CleanedText
    mock_visit = MagicMock(spec=Visit)
    mock_visit.visit_id = "VIS_SAMPLE"
    mock_visit.patient_id = "PAT_PAMELA"
    
    mock_cleaned = MagicMock(spec=CleanedText)
    mock_cleaned.extracted_data = sample_json
    
    # Mock query chain: db.query(CleanedText).join(Visit).filter(...).order_by(...).first()
    db.query.return_value.join.return_value.filter.return_value.order_by.return_value.first.return_value = mock_cleaned
    
    # Run prediction
    result = mps.predict_with_fallback(db, "PAT_PAMELA")
    
    print("\nPrediction Results:")
    print(json.dumps(result, indent=2))
    
    # Assertions
    assert result['is_advanced'] is True
    assert result['category'] == 'Cardiac'
    assert result['risk_level'] == 'High'
    assert 'angina' in result['predicted_disease'].lower() or result['predicted_disease'] == 'Unknown'
    
    # Check reasoning contains numeric features
    assert "chest_pain\": 1" in result['reasoning']
    assert "aspirin_present\": 1" in result['reasoning']
    
    print("\n✓ Enhanced Prediction tests passed!")

if __name__ == "__main__":
    try:
        test_enhanced_prediction_with_json()
        print("\n✨ ML pipeline verification successful!")
    except Exception as e:
        print(f"\n❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
