"""
Verify Lifestyle Recommendations Logic
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.llm_service import LLMService

def test_lifestyle_recommendations():
    """Test generating personalized lifestyle recommendations"""
    
    llm_service = LLMService()
    
    test_cases = [
        {"disease": "Type 2 Diabetes", "age": 55, "symptoms": "Frequent urination, thirst"},
        {"disease": "Hypertension", "age": 45, "symptoms": "Headache, dizziness"},
        {"disease": "Influenza", "age": 25, "symptoms": "Fever, cough"}
    ]
    
    print("=" * 60)
    print("TESTING LIFESTYLE RECOMMENDATIONS")
    print("=" * 60)
    
    for case in test_cases:
        print(f"\nCondition: {case['disease']} (Age: {case['age']})")
        print(f"Symptoms: {case['symptoms']}")
        print("-" * 40)
        
        try:
            result = llm_service.generate_lifestyle_recommendations(
                disease=case['disease'],
                age=case['age'],
                symptoms=case['symptoms']
            )
            
            print("DIET:")
            for tip in result.get('diet', []):
                print(f"  🥗 {tip}")
                
            print("\nEXERCISES:")
            for tip in result.get('exercises', []):
                print(f"  🏃 {tip}")
                
        except Exception as e:
            print(f"ERROR: {e}")
            
    print("\n" + "=" * 60)
    print("TEST COMPLETED")
    print("=" * 60)

if __name__ == "__main__":
    test_lifestyle_recommendations()
