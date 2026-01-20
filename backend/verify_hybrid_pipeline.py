import os
import sys
import logging
import json

# Mock missing dependencies before imports
import sys
import os
from unittest.mock import MagicMock

# Add current directory to path so we can import app
sys.path.append(os.getcwd())

# Mock cv2 and paddleocr which are not needed for this test but trigger import errors
sys.modules["cv2"] = MagicMock()
sys.modules["paddleocr"] = MagicMock()
sys.modules["fitz"] = MagicMock()
sys.modules["paddlepaddle"] = MagicMock()

# Mock core config to avoid environment errors
class MockSettings:
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "mock_key")
    GROQ_MODEL = "llama3-8b-8192"
    APP_NAME = "Healthcare AI System"
    APP_VERSION = "1.0.0"
    CORS_ORIGINS = ["*"]
    UPLOAD_DIR = "uploads"
    DB_URL = "sqlite:///./test.db"
    HOST = "0.0.0.0"
    PORT = 8000
    DEBUG = True

sys.modules["app.core.config"] = MagicMock()
from app.core.config import settings
settings.GROQ_API_KEY = os.getenv("GROQ_API_KEY", "mock_key")
settings.GROQ_MODEL = "llama3-8b-8192"

from app.services.ml_service import MLService
from app.services.llm_service import LLMService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_ml_hazard_prediction():
    print("\n--- Testing ML Hazard Prediction ---")
    ml = MLService()
    
    # Sample cardiac case
    insights = {
        "age": 56,
        "gender": "male",
        "symptoms": ["chest pain", "shortness of breath"],
        "medications": ["aspirin", "atorvastatin"]
    }
    
    report = ml.predict_hazard_risk(insights)
    print(f"Hazard Report: {json.dumps(report, indent=2)}")
    
    assert report['category'] == "Cardiac" or report['predicted_disease'] != "Unknown"
    assert report['numeric_features']['age'] == 56
    assert report['numeric_features']['chest_pain'] == 1
    assert report['numeric_features']['aspirin_present'] == 1
    print("✓ ML Hazard Prediction test passed")
    return report

def test_llm_clinical_narrative(hazard_report):
    print("\n--- Testing LLM Clinical Narrative ---")
    llm = LLMService()
    
    cleaned_text = """
    Patient presents with acute chest pain and shortness of breath. 
    Has a history of hypertension. 
    Prescribed Aspirin 75mg once daily and Atorvastatin 20mg at night.
    """
    
    summary = llm.generate_medical_summary(cleaned_text, hazard_report=hazard_report)
    print(f"Generated Summary:\n{summary}")
    
    assert "Cardiac" in summary or "heart" in summary.lower()
    print("✓ LLM Clinical Narrative test passed")

if __name__ == "__main__":
    try:
        hazard_report = test_ml_hazard_prediction()
        test_llm_clinical_narrative(hazard_report)
        print("\n✨ All tests passed successfully!")
    except Exception as e:
        print(f"\n❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
