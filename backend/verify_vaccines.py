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

from app.services.vaccine_service import VaccineService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_vaccine_recommendations():
    print("\n--- Testing Vaccine Recommendations ---")
    vs = VaccineService()
    
    # Test cardiac mapping
    res = vs.recommend_vaccines(45, "hypertension")
    print(f"Hypertension (45y) result: {res['count']} vaccines found")
    assert any("Influenza" in v['vaccine_name'] for v in res['vaccines'])
    assert any("Pneumococcal" in v['vaccine_name'] for v in res['vaccines'])
    
    # Test respiratory mapping
    res = vs.recommend_vaccines(60, "asthma")
    print(f"Asthma (60y) result: {res['count']} vaccines found")
    assert any("Influenza" in v['vaccine_name'] for v in res['vaccines'])
    
    # Test infant mapping
    res = vs.recommend_vaccines(0, "tuberculosis")
    print(f"Tuberculosis (0y) result: {res['count']} vaccines found")
    assert any("BCG" in v['vaccine_name'] for v in res['vaccines'])
    
    # Test unknown disease fallback
    res = vs.recommend_vaccines(30, "mystery disease")
    print(f"Unknown disease result: {res['count']} vaccines found")
    assert res['count'] > 0
    assert "Influenza" in [v['vaccine_name'] for v in res['vaccines']]
    
    print("✓ Vaccine Service tests passed")

if __name__ == "__main__":
    try:
        test_vaccine_recommendations()
        print("\n✨ Vaccine verification successful!")
    except Exception as e:
        print(f"\n❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
