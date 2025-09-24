# ================================================================
# EDA Notebook for Automated Report Management System (ARMS)
# ================================================================
# Purpose:
# - Explore and analyze the student dataset
# - Visualize patterns in Assignment, Classwork, Test, Attendance, Presentation
# - Detect trends influencing pass/fail outcomes
# - Generate per-student summary insights
# ================================================================

# ======================
# 1. Setup & Imports
# ======================
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

# for feature importance
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

# Set style
sns.set(style="whitegrid", palette="muted", font_scale=1.1)


# ======================
# 2. Load Dataset
# ======================
# Adjust path to your dataset
data_path = "./data/student_dataset.csv"
df = pd.read_csv(data_path)

print("Dataset loaded successfully!")
print("Shape:", df.shape)
df.head()


# ======================
# 3. Basic Info & Summary
# ======================
print("\n--- Info ---")
print(df.info())

print("\n--- Description ---")
numeric_cols = ["Assignment", "Classwork", "Attendance", "Test", "Presentation", "Average"]
available_numeric = [col for col in numeric_cols if col in df.columns]
print(df[available_numeric].describe().T)

print("\n--- Missing Values ---")
print(df.isnull().sum())


# ======================
# 4. Exploratory Visualizations
# ======================

# Pass/Fail distribution
if "Pass" in df.columns:
    plt.figure(figsize=(5,5))
    pass_counts = df["Pass"].value_counts().rename({True: "PASS", False: "FAIL"})
    sns.barplot(x=pass_counts.index, y=pass_counts.values, palette="Set2")
    plt.title("Pass/Fail Distribution")
    plt.ylabel("Count")
    plt.show()

# Attendance distribution
if "Attendance" in df.columns:
    plt.figure(figsize=(6,5))
    sns.histplot(df["Attendance"], bins=20, kde=True, color="green")
    plt.title("Attendance Distribution")
    plt.xlabel("Attendance (%)")
    plt.show()

# Test score distribution
if "Test" in df.columns:
    plt.figure(figsize=(6,5))
    sns.histplot(df["Test"], bins=20, kde=True, color="orange")
    plt.title("Test Score Distribution")
    plt.xlabel("Test Score")
    plt.show()

# Assignment distribution
if "Assignment" in df.columns:
    plt.figure(figsize=(6,5))
    sns.histplot(df["Assignment"], bins=20, kde=True, color="blue")
    plt.title("Assignment Score Distribution")
    plt.xlabel("Assignment Score")
    plt.show()

# Correlation heatmap
plt.figure(figsize=(10,7))
corr_cols = [col for col in ["Assignment", "Classwork", "Attendance", "Test", "Presentation", "Average"] if col in df.columns]
sns.heatmap(df[corr_cols].corr(), annot=True, cmap="coolwarm", fmt=".2f")
plt.title("Correlation Heatmap")
plt.show()


# ======================
# 5. Performance Insights
# ======================
if "Pass" in df.columns:
    # Convert Pass to categorical for grouping
    df["Pass_Label"] = df["Pass"].map({True: "PASS", False: "FAIL"})
    group_cols = [col for col in ["Assignment", "Classwork", "Attendance", "Test", "Presentation", "Average"] if col in df.columns]
    avg_scores = df.groupby("Pass_Label")[group_cols].mean()
    print("\n--- Average Scores by Outcome ---")
    print(avg_scores.round(2))

    avg_scores.plot(kind="bar", figsize=(10,6), colormap="Set3")
    plt.title("Average Performance by Pass/Fail Status")
    plt.ylabel("Average Score")
    plt.xticks(rotation=0)
    plt.legend(title="Metric", bbox_to_anchor=(1.05, 1), loc='upper left')
    plt.tight_layout()
    plt.show()


# ======================# 6. Feature Importance (ML-based Insight)
# ======================
if "Pass" in df.columns:
    feature_cols = [col for col in ["Assignment", "Classwork", "Attendance", "Test", "Presentation"] if col in df.columns]
    X = df[feature_cols]
    y = df["Pass"].astype(int)  # True→1, False→0

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42, stratify=y)

    rf = RandomForestClassifier(n_estimators=100, random_state=42, class_weight="balanced")
    rf.fit(X_train, y_train)

    importances = pd.Series(rf.feature_importances_, index=X.columns).sort_values(ascending=False)
    print("\n--- Feature Importances ---")
    print(importances)

    importances.plot(kind="barh", figsize=(8,6), color="teal")
    plt.title("Feature Importance (Random Forest)")
    plt.xlabel("Importance Score")
    plt.tight_layout()
    plt.show()



# ======================
# 7. Student Summary Generator
# ======================
def generate_student_summary(df):
    """
    Generate a per-student summary of performance insights.
    """
    summaries = []

    for idx, row in df.iterrows():
        student_name = row.get("Name", f"Student_{idx}")
        assignment = row.get("Assignment", np.nan)
        classwork = row.get("Classwork", np.nan)
        test = row.get("Test", np.nan)
        attendance = row.get("Attendance", np.nan)
        presentation = row.get("Presentation", np.nan)
        avg = row.get("Average", np.nan)
        passed = row.get("Pass", False)

        summary = f"""
Student: {student_name}
- Assignment: {assignment if not pd.isna(assignment) else 'N/A'}
- Classwork: {classwork if not pd.isna(classwork) else 'N/A'}
- Test: {test if not pd.isna(test) else 'N/A'}
- Attendance: {attendance if not pd.isna(attendance) else 'N/A'}%
- Presentation: {presentation if not pd.isna(presentation) else 'N/A'}
- Overall Average: {avg:.2f} if not pd.isna(avg) else 'N/A'
- Status: {"PASS" if passed else " FAIL"}
"""

        # Insightful notes
        notes = []
        if not pd.isna(test) and test < 40:
            notes.append("Low test score")
        if not pd.isna(attendance) and attendance < 70:
            notes.append(" Poor attendance")
        if not pd.isna(assignment) and assignment > 70 and not pd.isna(test) and test < 50:
            notes.append(" Strong assignments but weak test performance")
        if not pd.isna(avg) and avg >= 80:
            notes.append(" High achiever")

        if notes:
            summary += "\n🔍 Notes: " + "; ".join(notes)

        summaries.append(summary.strip())

    return summaries

# Generate summaries
if "Name" in df.columns or "Pass" in df.columns:
    student_summaries = generate_student_summary(df)

    # Preview first 3 student summaries
    print("\n--- Sample Student Summaries ---")
    for s in student_summaries[:3]:
        print(s)
        print("-" * 50)


# ======================
# 8. Save EDA Results
# ======================
output_path = "./reports/student_summaries.txt"
os.makedirs("./reports", exist_ok=True)

with open(output_path, "w", encoding="utf-8") as f:
    for s in student_summaries:
        f.write(s + "\n\n")

print(f"\n Student summaries saved to {output_path}")


# ======================
# 9. Export Visualizations (Optional)
# ======================
# Uncomment to save figures
"""
figures = [manager.canvas.figure for manager in plt._pylab_helpers.Gcf.get_all_fig_managers()]
for i, fig in enumerate(figures):
    fig.savefig(f"./reports/figure_{i+1}.png", dpi=300, bbox_inches='tight')
print("✅ All figures saved to ./reports/")
"""