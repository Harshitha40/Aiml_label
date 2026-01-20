"""
XGBoost Model Training Script for Disease Prediction from Medications

This script:
1. Loads Medicine_Details.csv
2. Creates training data from medication-disease mappings
3. Trains an XGBoost classifier
4. Saves the model for production use
"""

import os
import pandas as pd
import numpy as np
import pickle
import logging
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, classification_report
import xgboost as xgb

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class MedicationDiseaseModelTrainer:
    """Train XGBoost model for disease prediction from medications"""
    
    def __init__(self, csv_path=r'Medicine_Details.csv', model_dir='models'):
        self.csv_path = csv_path
        self.model_dir = model_dir
        self.df = None
        self.vectorizer = None
        self.label_encoder = None
        self.model = None
        
        # Create models directory
        os.makedirs(model_dir, exist_ok=True)
    
    def load_data(self):
        """Load Medicine_Details.csv"""
        try:
            if not os.path.exists(self.csv_path):
                logger.error(f"CSV file not found: {self.csv_path}")
                return False
            
            self.df = pd.read_csv(self.csv_path)
            logger.info(f"Loaded {len(self.df)} medicines from {self.csv_path}")
            logger.info(f"Columns: {list(self.df.columns)}")
            
            return True
        except Exception as e:
            logger.error(f"Error loading CSV: {str(e)}")
            return False
    
    def create_training_data(self):
        """Create training dataset from medicines using their Uses column as disease labels"""
        try:
            training_data = []
            
            for idx, row in self.df.iterrows():
                medicine_name = row.get('Medicine Name', '')
                uses = row.get('Uses', '')
                side_effects = row.get('Side_effects', '')
                composition = row.get('Composition', '')
                
                if pd.isna(uses) or not str(uses).strip():
                    continue
                
                # Combine features
                features = f"{medicine_name} {composition} {side_effects}".lower()
                
                # Use "Uses" column as disease labels - can be multiple diseases separated by commas
                diseases = str(uses).split(',')
                
                for disease in diseases:
                    disease = disease.strip()
                    if disease:
                        training_data.append({
                            'medicine': medicine_name,
                            'features': features,
                            'disease': disease[:50]  # Cap disease name length
                        })
            
            train_df = pd.DataFrame(training_data)
            logger.info(f"Created {len(train_df)} training samples from {len(self.df)} medicines")
            logger.info(f"Unique diseases: {train_df['disease'].nunique()}")
            logger.info(f"Disease distribution:\n{train_df['disease'].value_counts().head(20)}")
            
            return train_df
        
        except Exception as e:
            logger.error(f"Error creating training data: {str(e)}")
            return None
    
    def train_model(self, train_df):
        """Train XGBoost model"""
        try:
            logger.info("=" * 60)
            logger.info("STARTING MODEL TRAINING")
            logger.info("=" * 60)
            
            # Vectorize text features
            logger.info("Vectorizing medicine features...")
            self.vectorizer = TfidfVectorizer(max_features=100, ngram_range=(1, 2))
            X = self.vectorizer.fit_transform(train_df['features'])
            logger.info(f"Feature matrix shape: {X.shape}")
            
            # Encode disease labels
            logger.info("Encoding disease labels...")
            self.label_encoder = LabelEncoder()
            y = self.label_encoder.fit_transform(train_df['disease'])
            logger.info(f"Unique diseases: {len(self.label_encoder.classes_)}")
            logger.info(f"Disease classes: {list(self.label_encoder.classes_[:10])}...")
            
            # Remove rare classes (best practice in ML)
            logger.info("Removing rare disease classes (< 5 samples)...")
            min_samples = 5
            class_counts = pd.Series(y).value_counts()
            valid_classes = class_counts[class_counts >= min_samples].index.values
            
            # Create mask for valid classes
            mask = np.isin(y, valid_classes)
            X = X[mask]
            y = y[mask]
            
            logger.info(f"Classes removed: {len(class_counts) - len(valid_classes)}")
            logger.info(f"Samples removed: {(~mask).sum()}")
            logger.info(f"Remaining diseases: {len(valid_classes)}")
            logger.info(f"Remaining samples: {len(y)}")
            
            # Re-encode labels to be contiguous (0 to num_classes-1)
            # This is necessary because filtering creates gaps in class indices
            logger.info("Re-encoding labels to be contiguous...")
            y_unique = np.unique(y)
            label_mapping = {old_label: new_label for new_label, old_label in enumerate(y_unique)}
            y = np.array([label_mapping[label] for label in y])
            self.num_classes = len(y_unique)
            logger.info(f"Classes re-encoded: {self.num_classes} classes")
            
            # Split data
            logger.info("Splitting data into train/test sets...")
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )
            logger.info(f"Train set size: {X_train.shape[0]}")
            logger.info(f"Test set size: {X_test.shape[0]}")
            
            # Train XGBoost
            logger.info("Training XGBoost classifier...")
            self.model = xgb.XGBClassifier(
                n_estimators=200,
                max_depth=7,
                learning_rate=0.1,
                subsample=0.8,
                colsample_bytree=0.8,
                objective='multi:softprob',
                num_class=self.num_classes,
                random_state=42,
                n_jobs=-1,
                eval_metric='mlogloss'
            )
            
            self.model.fit(
                X_train, y_train,
                eval_set=[(X_test, y_test)],
                verbose=50
            )
            
            # Evaluate model
            logger.info("\n" + "=" * 60)
            logger.info("MODEL EVALUATION")
            logger.info("=" * 60)
            
            y_pred = self.model.predict(X_test)
            
            accuracy = accuracy_score(y_test, y_pred)
            precision = precision_score(y_test, y_pred, average='weighted', zero_division=0)
            recall = recall_score(y_test, y_pred, average='weighted', zero_division=0)
            f1 = f1_score(y_test, y_pred, average='weighted', zero_division=0)
            
            logger.info(f"Accuracy:  {accuracy:.4f}")
            logger.info(f"Precision: {precision:.4f}")
            logger.info(f"Recall:    {recall:.4f}")
            logger.info(f"F1-Score:  {f1:.4f}")
            
            logger.info("\nClassification Report (first 5 classes):")
            y_pred_names = self.label_encoder.inverse_transform(y_pred)
            y_test_names = self.label_encoder.inverse_transform(y_test)
            
            for disease_class in list(self.label_encoder.classes_)[:5]:
                mask = y_test_names == disease_class
                if mask.sum() > 0:
                    class_accuracy = (y_pred_names[mask] == disease_class).mean()
                    logger.info(f"  {disease_class}: {class_accuracy:.2%}")
            
            return True
        
        except Exception as e:
            logger.error(f"Error training model: {str(e)}", exc_info=True)
            return False
    
    def save_model(self):
        """Save model and vectorizer to disk"""
        try:
            if self.model is None or self.vectorizer is None or self.label_encoder is None:
                logger.error("Model not trained yet")
                return False
            
            # Save model
            model_path = os.path.join(self.model_dir, 'xgboost_disease_model.pkl')
            with open(model_path, 'wb') as f:
                pickle.dump(self.model, f)
            logger.info(f"✓ Model saved to {model_path}")
            
            # Save vectorizer
            vectorizer_path = os.path.join(self.model_dir, 'tfidf_vectorizer.pkl')
            with open(vectorizer_path, 'wb') as f:
                pickle.dump(self.vectorizer, f)
            logger.info(f"✓ Vectorizer saved to {vectorizer_path}")
            
            # Save label encoder
            encoder_path = os.path.join(self.model_dir, 'disease_label_encoder.pkl')
            with open(encoder_path, 'wb') as f:
                pickle.dump(self.label_encoder, f)
            logger.info(f"✓ Label encoder saved to {encoder_path}")
            
            logger.info("=" * 60)
            logger.info("MODEL TRAINING COMPLETE")
            logger.info("=" * 60)
            return True
        
        except Exception as e:
            logger.error(f"Error saving model: {str(e)}")
            return False

def main():
    """Main training function"""
    
    # Initialize trainer
    trainer = MedicationDiseaseModelTrainer(
        csv_path='Medicine_Details.csv',
        model_dir='models'
    )
    
    # Load data
    if not trainer.load_data():
        logger.error("Failed to load data")
        return False
    
    # Create training data
    train_df = trainer.create_training_data()
    if train_df is None or len(train_df) == 0:
        logger.error("Failed to create training data")
        return False
    
    # Train model
    if not trainer.train_model(train_df):
        logger.error("Failed to train model")
        return False
    
    # Save model
    if not trainer.save_model():
        logger.error("Failed to save model")
        return False
    
    logger.info("\n✓ XGBoost model trained and saved successfully!")
    logger.info("The model is ready to use in the medication prediction service.")
    return True

if __name__ == "__main__":
    main()
