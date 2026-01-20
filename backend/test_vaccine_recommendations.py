"""
Test script to verify vaccine recommendations work correctly
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.vaccine_service import VaccineService

def test_vaccine_recommendations():
    """Test vaccine recommendation for different diseases"""
    
    vs = VaccineService()
    
    # Test cases
    test_cases = [
        {"age": 25, "disease": "influenza", "expected_vaccines": ["Influenza"]},
        {"age": 5, "disease": "measles", "expected_vaccines": ["Measles", "MMR"]},
        {"age": 30, "disease": "covid-19", "expected_vaccines": ["COVID-19 Vaccine"]},
        {"age": 10, "disease": "tuberculosis", "expected_vaccines": ["BCG"]},
    ]
    
    print("=" * 60)
    print("VACCINE RECOMMENDATION TEST")
    print("=" * 60)
    
    for test in test_cases:
        age = test["age"]
        disease = test["disease"]
        
        print(f"\nTest: Age {age}, Disease: {disease}")
        print("-" * 40)
        
        result = vs.recommend_vaccines(age=age, disease=disease)
        
        print(f"Status: {result['status']}")
        print(f"Count: {result['count']}")
        print(f"Normalized Disease: {result.get('normalized_disease', 'N/A')}")
        
        if result['vaccines']:
            print(f"Vaccines Found:")
            for vaccine in result['vaccines'][:3]:
                print(f"  - {vaccine['vaccine_name']} (Age: {vaccine['recommended_age']}, Match: {vaccine['age_match_score']:.2f})")
        else:
            print("  No vaccines found")
        
        print(f"Reasoning: {result['reasoning'][:100]}...")
    
    print("\n" + "=" * 60)
    print("TEST COMPLETED")
    print("=" * 60)

if __name__ == "__main__":
    test_vaccine_recommendations()
