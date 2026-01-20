#!/usr/bin/env python3
"""
Test script to verify vaccine service and API integration
"""

import sys
import json
from app.services.vaccine_service import VaccineService

def test_vaccine_service():
    print("=" * 60)
    print("Testing Vaccine Service Integration")
    print("=" * 60)
    
    try:
        # Initialize service
        print("\n1. Initializing VaccineService...")
        service = VaccineService()
        print(f"   ✓ Service initialized")
        print(f"   ✓ Loaded {len(service.vaccines_df)} vaccine records")
        
        # Test disease normalization
        test_diseases = [
            "Hypertension",
            "hypertension",
            "Diabetes",
            "COVID-19",
            "Asthma",
            "Respiratory disease",
            "Unknown Disease XYZ"
        ]
        
        print("\n2. Testing disease name normalization...")
        for disease in test_diseases:
            normalized, is_exact = service.normalize_disease_name(disease)
            print(f"   '{disease}' → '{normalized}' (exact: {is_exact})")
        
        # Test vaccine recommendations
        print("\n3. Testing vaccine recommendations...")
        test_cases = [
            {"age": 45, "disease": "Hypertension"},
            {"age": 25, "disease": "COVID-19"},
            {"age": 65, "disease": "Diabetes"},
            {"age": 12, "disease": "Measles"},
            {"age": 50, "disease": "Unknown Condition"}
        ]
        
        for case in test_cases:
            age = case["age"]
            disease = case["disease"]
            print(f"\n   Testing: Age {age}, Disease '{disease}'")
            
            result = service.recommend_vaccines(age, disease)
            
            print(f"   Status: {result.get('status')}")
            print(f"   Found vaccines: {result.get('count', 0)}")
            
            if result.get('vaccines'):
                print(f"   Vaccines:")
                for vaccine in result['vaccines'][:2]:
                    print(f"     • {vaccine['vaccine_name']}")
                    print(f"       Score: {vaccine['age_match_score']:.2f} ({vaccine.get('confidence', int(vaccine['age_match_score']*100))}%)")
            
            if result.get('reasoning'):
                print(f"   Reasoning: {result['reasoning'][:100]}...")
        
        print("\n" + "=" * 60)
        print("✓ All tests completed successfully!")
        print("=" * 60)
        return True
        
    except Exception as e:
        print(f"\n✗ Error during testing: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_vaccine_service()
    sys.exit(0 if success else 1)
