import os
import joblib
import pandas as pd
import shap # used for model interpretability and explanaation
import numpy as np


def load_model(model_path: str = "../artifacts/arms_model.pkl"):
    """
    Load trained ARMS model from disk.
    
    Args:
        model_path (str): Path to saved model file
    
    Returns:
        Model object: Trained model (pipeline or classifier)
    """
    return joblib.load(model_path)


def generate_shap_explanations(model, X):
    """
    Generate SHAP explanations for each student.
    
    This function creates SHAP values that explain model predictions by
    showing how each feature contributes to the prediction.
    
    Args:
        model: Trained sklearn pipeline (with preprocessing + classifier)
        X (pd.DataFrame): Input features
    
    Returns:
        tuple: (shap_values, feature_names)
            - shap_values: SHAP values for dataset
            - feature_names: Feature names after preprocessing
    """
    # Handle both pipeline and non-pipeline models
    if hasattr(model, 'named_steps'):
        # Extract classifier from pipeline
        classifier = model.named_steps.get("classifier", model)
        
        # Handle preprocessing if it exists
        if "preprocessor" in model.named_steps:
            # Transform input features
            X_transformed = model.named_steps["preprocessor"].transform(X)
            # Get feature names after preprocessing
            feature_names = model.named_steps["preprocessor"].get_feature_names_out()
        else:
            # No preprocessing needed
            X_transformed = X
            feature_names = X.columns
    else:
        # Model is not a pipeline
        classifier = model
        X_transformed = X
        feature_names = X.columns

    # Create SHAP explainer (TreeExplainer for tree-based models)
    explainer = shap.TreeExplainer(classifier)
    
    # Compute SHAP values
    shap_values = explainer.shap_values(X_transformed)
    
    return shap_values, feature_names


def generate_teacher_report(model, df, out_path="../reports/teacher_report.csv"):
    """
    Generate teacher-only CSV report with pass/fail status and SHAP insights.
    
    This function creates a comprehensive report that helps teachers understand:
    - Which students are predicted to pass/fail
    - What factors most influence each student's outcome
    - Where to focus interventions
    
    Args:
        model: Trained model pipeline
        df (pd.DataFrame): Raw student dataset
        out_path (str): Path to save teacher report CSV
    
    Returns:
        pd.DataFrame: Report dataframe with insights
    """
    # Define expected numeric features
    numeric_features = ["Assignment", "Classwork", "Attendance", "Test", "Presentation"]
    # Filter to only features that exist in dataset
    available_numeric = [col for col in numeric_features if col in df.columns]
    # Identify categorical features
    categorical_features = [col for col in df.columns if col not in available_numeric + ["Pass"]]
    
    # Prepare features for prediction
    X = df[available_numeric + categorical_features]
    # Prepare true labels
    y_true = df["Pass"].astype(int)

    # Make predictions
    y_pred = model.predict(X)
    # Convert predictions to readable format
    status_pred = pd.Series(y_pred).map({1: "PASS", 0: "FAIL"})

    # Generate SHAP explanations
    shap_values, feature_names = generate_shap_explanations(model, X)

    # Initialize lists for top factors
    top_pos, top_neg = [], []
    
    # For each student, identify top positive and negative factors
    for i in range(len(X)):
        # Handle binary classification SHAP values
        if len(shap_values) == 2:
            # Use class 1 (PASS) SHAP values
            row_values = shap_values[1][i]
        else:
            row_values = shap_values[i]

        # Get indices sorted by SHAP value (most negative to most positive)
        sorted_idx = np.argsort(row_values)
        
        # Identify top negative factor
        neg_feature = feature_names[sorted_idx[0]]
        neg_value = row_values[sorted_idx[0]]
        # Only report if actually negative
        if neg_value < 0:
            top_neg.append(f"{neg_feature} ({neg_value:.2f})")
        else:
            top_neg.append("None")
        
        # Identify top positive factor
        pos_feature = feature_names[sorted_idx[-1]]
        pos_value = row_values[sorted_idx[-1]]
        # Only report if actually positive
        if pos_value > 0:
            top_pos.append(f"{pos_feature} (+{pos_value:.2f})")
        else:
            top_pos.append("None")
    
    # Build report dataframe
    report_df = pd.DataFrame({
        "Student_ID": df.index,
        "Status_True": y_true.map({1: "PASS", 0: "FAIL"}),  # Convert to readable format
        "Status_Pred": status_pred,
        # Include all available numeric features
        **{col: df[col] for col in available_numeric},
        "Top_Positive_Factor": top_pos,
        "Top_Negative_Factor": top_neg,
    })

    # Ensure output directory exists
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    
    # Save report to CSV
    report_df.to_csv(out_path, index=False)
    print(f"✅ Teacher report saved to {out_path}")
    
    return report_df