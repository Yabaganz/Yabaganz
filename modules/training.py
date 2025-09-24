import os
import joblib # used for model persistence (save/ load model)
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score


def build_preprocessing_pipeline(numeric_features, categorical_features):
    """
    Create preprocessing pipeline for ARMS dataset.
    
    This function builds a comprehensive preprocessing pipeline that:
    - Imputes missing values
    - Scales numeric features
    - Encodes categorical features
    
    Args:
        numeric_features (list): List of numeric column names
        categorical_features (list): List of categorical column names
    
    Returns:
        ColumnTransformer: Configured preprocessing pipeline
    """
    # Define pipeline for numeric features
    numeric_transformer = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="mean")),  # Fill missing with mean
        ("scaler", StandardScaler())  # Scale to zero mean, unit variance
    ])
    
    # Define pipeline for categorical features (if any exist)
    if categorical_features:
        categorical_transformer = Pipeline(steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),  # Fill missing with mode
            ("encoder", OneHotEncoder(handle_unknown="ignore"))  # One-hot encode categories
        ])
        # Combine transformers
        transformers = [
            ("num", numeric_transformer, numeric_features),
            ("cat", categorical_transformer, categorical_features)
        ]
    else:
        # Only numeric features
        transformers = [
            ("num", numeric_transformer, numeric_features)
        ]
    
    # Create and return ColumnTransformer
    preprocessor = ColumnTransformer(transformers=transformers)
    return preprocessor


def train_model(data_path: str, model_out: str = "../artifacts/arms_model.pkl"):
    """
    Train ARMS classification model.
    
    This function:
    - Loads and prepares dataset
    - Splits data into train/test sets
    - Builds preprocessing + classification pipeline
    - Trains RandomForest classifier
    - Evaluates model performance
    - Saves trained pipeline to disk
    
    Args:
        data_path (str): Path to CSV dataset
        model_out (str): Path to save trained model pipeline
    
    Returns:
        dict: Training results including accuracy and classification report
    """
    # Load dataset
    df = pd.read_csv(data_path)
    
    # Define feature columns based on your system's column names
    base_numeric = ["Assignment", "Classwork", "Attendance", "Test"]
    optional_numeric = ["Presentation"]
    # Only use features that exist in the dataset
    numeric_features = [col for col in base_numeric + optional_numeric if col in df.columns]
    # Categorical features are any remaining columns (excluding target)
    categorical_features = [col for col in df.columns if col not in numeric_features + ["Pass"]]

    # Prepare features (X) and target (y)
    X = df[numeric_features + categorical_features]
    y = df["Pass"].astype(int)  # Convert boolean to int (True→1, False→0)

    # Split data into train/test sets with stratification
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, 
        test_size=0.2, 
        random_state=42, 
        stratify=y  # Maintain class distribution
    )
    
    # Build preprocessing pipeline
    preprocessor = build_preprocessing_pipeline(numeric_features, categorical_features)
    
    # Create complete pipeline (preprocessing + classifier)
    clf = Pipeline(steps=[
        ("preprocessor", preprocessor),
        ("classifier", RandomForestClassifier(
            n_estimators=200, 
            random_state=42, 
            class_weight="balanced"  # Handle imbalanced classes
        ))
    ])
    
    # Train the model
    clf.fit(X_train, y_train)
    
    # Evaluate model performance
    y_pred = clf.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    report = classification_report(y_test, y_pred, target_names=["Failed", "Passed"])
    
    # Ensure output directory exists
    os.makedirs(os.path.dirname(model_out), exist_ok=True)
    
    # Save trained pipeline
    joblib.dump(clf, model_out)
    print(f"✅ Model saved to {model_out}")
    
    # Return performance metrics
    return {"accuracy": acc, "report": report}


def load_model(model_path: str = "../artifacts/arms_model.pkl"):
    """
    Load a trained ARMS model from disk.
    
    Args:
        model_path (str): Path to saved model file
    
    Returns:
        sklearn Pipeline: Trained model pipeline (preprocessor + classifier)
    """
    return joblib.load(model_path)

    """
ARMS Training Module
====================
This module handles the complete machine learning pipeline:
- Data preprocessing (imputation, scaling, encoding)
- Model training with RandomForest
- Model evaluation
- Model persistence

Features:
- Handles both numeric and categorical features
- Uses pipeline for reproducible preprocessing
- Balances class weights for imbalanced datasets
- Saves complete pipeline (preprocessor + classifier)
"""