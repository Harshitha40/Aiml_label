# Machine Learning Model Guide

This document provides a comprehensive overview of the Machine Learning model used in the Healthcare AI System for disease risk prediction.

## 1. Dataset

The model is trained on a comprehensive pharmaceutical dataset.

- **Source File**: `backend/Medicine_Details.csv`
- **Description**: A catalog of medicines detailing their composition, uses, and side effects.
- **Size**: ~4.3 MB containing thousands of medicine records.

### Data Processing
The raw CSV is processed to create a supervised learning dataset:

| Column | Usage | Description |
|--------|-------|-------------|
| **Medicine Name** | Feature | Name of the drug (e.g., "Aspirin") |
| **Composition** | Feature | Chemical variants (e.g., "Acetylsalicylic acid") |
| **Side_effects** | Feature | Potential adverse effects |
| **Uses** | **Target** | The medical condition treated (Disease Label) |

**Feature Engineering**:
- Text features (`Medicine Name` + `Composition` + `Side_effects`) are concatenated into a single string.
- Target labels (`Uses`) are split (e.g., "Fever, Pain" becomes two samples: "Fever" and "Pain") and cleaned.
- Rare disease classes (< 5 samples) are removed to reduce noise.

---

## 2. Model Architecture

The system uses **XGBoost (Extreme Gradient Boosting)**, a powerful ensemble learning algorithm known for high performance on structured text data.

### Pipeline Components

1.  **Text Vectorization (TF-IDF)**
    -   Converts raw text features into numerical vectors.
    -   **Parameters**: `max_features=100`, `ngram_range=(1, 2)` (Unigrams and Bigrams).
    -   *Purpose*: Captures key medical keywords like "pain", "infection", "acid", etc.

2.  **Label Encoding**
    -   Maps disease string names to integer IDs for the model.

3.  **XGBoost Classifier**
    -   **Algorithm**: Gradient Boosted Decision Trees.
    -   **Objective**: `multi:softprob` (Multi-class classification with probability output).
    -   **Key Hyperparameters**:
        -   `n_estimators=200`: Number of boosting rounds (trees).
        -   `max_depth=7`: Maximum depth of each tree (captures complex interactions).
        -   `learning_rate=0.1`: Step size shrinkage to prevent overfitting.

---

## 3. Training Process

The training logic is encapsulated in `backend/train_xgboost_model.py`.

### Steps:
1.  **Load & Clean**: Reads CSV, validates columns, filters missing values.
2.  **Pre-process**:
    -   Tokenizes text.
    -   Encodes labels.
    -   Balances classes by dropping rare diseases.
3.  **Split**: 80% Training Data / 20% Testing Data (Stratified split).
4.  **Train**: Fits the XGBoost model on the training set.
5.  **Evaluate**: Calculates Accuracy, Precision, Recall, and F1-Score on the test set.
6.  **Save**: Serializes the trained artifacts to `backend/models/`:
    -   `xgboost_disease_model.pkl` (The Model)
    -   `tfidf_vectorizer.pkl` (The Vectorizer)
    -   `disease_label_encoder.pkl` (The Label Map)

---

## 4. How It Works (Inference)

The inference logic resides in `backend/app/services/ml_service.py`.

### Prediction Workflow
When a new patient report is analyzed:

1.  **Feature Extraction**:
    -   The system takes **Symptoms** and **Medications** extracted from the patient's OCR text.
    -   These are combined into a single text string (matches training format).

2.  **Vectorization**:
    -   The saved `TfidfVectorizer` transforms this new text into a numerical vector.

3.  **Model Prediction**:
    -   XGBoost predicts the most likely **Disease** and a **Confidence Score** (Probability).
    -   *Example*: Input "Chest pain, Aspirin" -> Predicted: "Angina Pectoris" (85% confidence).

4.  **Risk Assessment (Hybrid Logic)**:
    -   The ML prediction is combined with **Heuristic Rules** for a final Risk Score.
    -   **Rule Adjustments**:
        -   `+0.4` risk if Chest Pain is present (Critical keyword).
        -   `+0.2` risk if Age > 60.
        -   `+0.1` risk if Aspirin is used.
    -   **Final Output**: Disease Name + Risk Level (Low/Medium/High) + Category (Cardiac/Respiratory/etc.).

---

## 5. How to Retrain

To update the model with new data (e.g., updated `Medicine_Details.csv`):

1.  Place the updated CSV in `backend/`.
2.  Run the training script:
    ```bash
    cd backend
    python train_xgboost_model.py
    ```
3.  The `models/` folder will be automatically updated with the new artifacts.
4.  Restart the backend server to load the new model.
