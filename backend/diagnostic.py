#!/usr/bin/env python3
"""
Diagnostic script to check for common import and configuration errors
"""

import os
import sys
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def check_python_version():
    """Check Python version"""
    print("\n" + "="*60)
    print("PYTHON VERSION CHECK")
    print("="*60)
    version = sys.version
    print(f"✓ Python version: {version}")
    return True

def check_env_file():
    """Check if .env file exists and has required keys"""
    print("\n" + "="*60)
    print("ENVIRONMENT FILE CHECK")
    print("="*60)
    
    env_file = ".env"
    if not os.path.exists(env_file):
        print(f"✗ .env file not found at {env_file}")
        return False
    
    print(f"✓ .env file found")
    
    required_keys = [
        "DATABASE_URL",
        "GROQ_API_KEY",
        "GROQ_MODEL"
    ]
    
    with open(env_file, 'r') as f:
        content = f.read()
    
    missing_keys = []
    for key in required_keys:
        if key in content:
            print(f"✓ {key} is set")
        else:
            print(f"✗ {key} is missing")
            missing_keys.append(key)
    
    return len(missing_keys) == 0

def check_imports():
    """Check if all required packages can be imported"""
    print("\n" + "="*60)
    print("DEPENDENCY IMPORT CHECK")
    print("="*60)
    
    required_packages = {
        'fastapi': 'FastAPI',
        'sqlalchemy': 'SQLAlchemy',
        'pydantic': 'Pydantic',
        'groq': 'Groq',
        'pandas': 'Pandas',
        'numpy': 'NumPy',
        'xgboost': 'XGBoost',
        'sklearn': 'scikit-learn',
        'uvicorn': 'Uvicorn'
    }
    
    failed = []
    for package, name in required_packages.items():
        try:
            __import__(package)
            print(f"✓ {name}")
        except ImportError as e:
            print(f"✗ {name}: {str(e)}")
            failed.append(name)
    
    return len(failed) == 0

def check_app_imports():
    """Check if app modules can be imported"""
    print("\n" + "="*60)
    print("APP MODULE IMPORT CHECK")
    print("="*60)
    
    try:
        print("Checking app.core.config...")
        from app.core.config import settings
        print("✓ app.core.config imported successfully")
    except Exception as e:
        print(f"✗ Error importing app.core.config: {str(e)}")
        return False
    
    try:
        print("Checking app.services...")
        from app.services import llm_service, ml_service
        print("✓ app.services imported successfully")
    except Exception as e:
        print(f"✗ Error importing app.services: {str(e)}")
        return False
    
    try:
        print("Checking app.api.medication_prediction...")
        from app.api.medication_prediction import router
        print("✓ app.api.medication_prediction imported successfully")
    except Exception as e:
        print(f"✗ Error importing app.api.medication_prediction: {str(e)}")
        return False
    
    try:
        print("Checking main module...")
        import main
        print("✓ main module imported successfully")
    except Exception as e:
        print(f"✗ Error importing main: {str(e)}")
        return False
    
    return True

def check_models():
    """Check if ML model files exist"""
    print("\n" + "="*60)
    print("ML MODEL FILES CHECK")
    print("="*60)
    
    model_files = [
        "models/disease_xgb.pkl",
        "models/vectorizer.pkl",
        "models/label_encoder.pkl"
    ]
    
    found = []
    missing = []
    for model_file in model_files:
        if os.path.exists(model_file):
            print(f"✓ {model_file} found")
            found.append(model_file)
        else:
            print(f"⚠ {model_file} not found (optional - will use fallback)")
            missing.append(model_file)
    
    return True  # Not critical if missing

def check_uploads_dir():
    """Check if uploads directory exists"""
    print("\n" + "="*60)
    print("UPLOADS DIRECTORY CHECK")
    print("="*60)
    
    upload_dir = "uploads"
    if os.path.exists(upload_dir):
        print(f"✓ {upload_dir} directory exists")
        return True
    else:
        print(f"⚠ {upload_dir} directory doesn't exist - creating it...")
        try:
            os.makedirs(upload_dir, exist_ok=True)
            print(f"✓ {upload_dir} directory created")
            return True
        except Exception as e:
            print(f"✗ Error creating {upload_dir}: {str(e)}")
            return False

def main():
    """Run all checks"""
    print("\n")
    print("█" * 60)
    print("█ HEALTHCARE AI SYSTEM - DIAGNOSTIC CHECK")
    print("█" * 60)
    
    checks = [
        ("Python Version", check_python_version),
        ("Environment File", check_env_file),
        ("Dependencies", check_imports),
        ("App Modules", check_app_imports),
        ("ML Models", check_models),
        ("Uploads Directory", check_uploads_dir),
    ]
    
    results = {}
    for name, check_func in checks:
        try:
            result = check_func()
            results[name] = result
        except Exception as e:
            print(f"\n✗ Error during {name} check: {str(e)}")
            results[name] = False
    
    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {name}")
    
    print(f"\nTotal: {passed}/{total} checks passed")
    
    if passed == total:
        print("\n✓ All checks passed! System is ready to start.")
        print("\nStart the application with:")
        print("  uvicorn main:app --reload")
    else:
        print("\n✗ Some checks failed. Please fix the issues above.")
    
    print("\n" + "█" * 60 + "\n")

if __name__ == "__main__":
    main()
