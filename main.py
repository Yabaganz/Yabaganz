import os
import pandas as pd
from modules import training, reporting


def main():
    """
    Main function to execute the ML pipeline.
    
    This function:
    1. Defines file paths for data, model, and report
    2. Checks if model exists, trains if not
    3. Generates teacher insights report
    4. Displays sample of report
    """
    # Define file paths
    data_path = "./data/student_dataset.csv"
    model_path = "./artifacts/arms_model.pkl"
    report_path = "./reports/teacher_report.csv"

    # Validate that dataset exists
    if not os.path.exists(data_path):
        print("Dataset not found. Upload data via Streamlit app first.")
        return

    # === STEP 1: MODEL TRAINING (SMART) ===
    if os.path.exists(model_path):
        # Load existing model if it exists
        print(f"Using existing model at {model_path}")
        model = training.load_model(model_path)
    else:
        # Train new model if none exists
        print("Training model (no saved model found)...")
        results = training.train_model(data_path, model_out=model_path)
        print("Training complete")
        print("Accuracy:", results["accuracy"])
        print(results["report"])
        # Load the newly trained model
        model = training.load_model(model_path)

    # === STEP 2: GENERATE TEACHER REPORT ===
    print("\nGenerating teacher report...")
    # Load dataset
    df = pd.read_csv(data_path)
    # Generate report with SHAP explanations
    report_df = reporting.generate_teacher_report(model, df, out_path=report_path)

    # Display sample of generated report
    print("Report generated:")
    print(report_df.head())


# Execute main function when script is run directly
if __name__ == "__main__":
    main()

"""
This script orchestrates the complete ML pipeline:
1. Checks if model exists, trains if not
2. Generates teacher insights report using SHAP

Workflow:
- Loads student dataset
- Trains model only if not already trained
- Generates explainable AI report for teachers
- Saves results to reports directory

Usage:
    python main.py
"""