"""
This module provides comprehensive analysis of student performance data.
It generates descriptive statistics, visualizations, and identifies passed students.

Features:
- Descriptive statistics for all score columns
- Histograms with KDE for score distributions
- Pass/fail counts and summaries
- Returns structured results for downstream use

Returns:
    dict: {
        "passed_students": DataFrame of passed students or None,
        "summary_stats": DataFrame of descriptive statistics,
        "counts": dict with passed/failed counts
    }
"""

import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st
import pandas as pd


def plot_distribution(df: pd.DataFrame, col: str) -> None:
    """
    Plot histogram with KDE curve for a numeric column.
    
    This function creates a visual representation of the distribution of scores
    for a specific assessment type (e.g., Assignment, Test, Attendance).
    
    Args:
        df (pd.DataFrame): The input dataframe containing student data
        col (str): Name of the column to plot (e.g., "Test", "Attendance")
    
    Returns:
        None: Displays plot directly in Streamlit app
    
    Behavior:
        - Shows warning if column doesn't exist
        - Shows warning if no valid numeric data found
        - Creates clean, styled histogram with KDE curve
    """
    # Check if column exists in dataframe
    if col not in df.columns:
        st.warning(f"⚠️ Column '{col}' not found in dataset.")
        return

    # Convert to numeric and drop NaN values
    data = pd.to_numeric(df[col], errors="coerce").dropna()
    if data.empty:
        st.warning(f"⚠️ No valid numeric data in column '{col}'.")
        return

    # Create figure with appropriate size
    fig, ax = plt.subplots(figsize=(8, 5))
    
    # Create histogram with KDE curve
    sns.histplot(
        data, 
        bins=10, 
        kde=True, 
        edgecolor="black", 
        ax=ax, 
        color="skyblue"
    )
    
    # Style the plot
    ax.set_title(f"{col} Score Distribution", fontsize=13, weight="bold")
    ax.set_xlabel("Score", fontsize=11)
    ax.set_ylabel("Frequency", fontsize=11)
    ax.grid(True, linestyle="--", alpha=0.6)
    
    # Display in Streamlit
    st.pyplot(fig, clear_figure=True)


def run_analysis(df: pd.DataFrame) -> dict:
    """
    Run comprehensive performance analysis on student dataset.
    
    This function performs complete analysis including:
    - Descriptive statistics for all score columns
    - Pass/fail counts and summary
    - Distribution plots for each score type
    - Display of passed students
    
    Args:
        df (pd.DataFrame): Processed student dataset with standard column names
            Expected columns: Assignment, Classwork, Attendance, Test, Presentation, Average, Pass
    
    Returns:
        dict: Dictionary containing analysis results
            {
                "passed_students": DataFrame of passed students or None,
                "summary_stats": DataFrame of descriptive statistics,
                "counts": {"passed": int, "failed": int}
            }
    
    Displays:
        - Descriptive statistics table
        - Download button for statistics
        - Pass/fail summary with colored formatting
        - Expandable distribution plots for each score type
        - Table of passed students (if Pass column exists)
    """
    # Set section header
    st.subheader("Performance Analysis Dashboard")

    # Define expected score columns
    score_cols = ["Assignment", "Classwork", "Attendance", "Test", "Presentation", "Average"]
    
    # Filter to only columns that exist in the dataset
    available_cols = [c for c in score_cols if c in df.columns]

    # Handle case where no score columns are available
    if not available_cols:
        st.error("No score columns available for analysis.")
        return {
            "passed_students": None, 
            "summary_stats": pd.DataFrame(), 
            "counts": {"passed": 0, "failed": 0}
        }

    # === SECTION 1: Descriptive Statistics ===
    st.markdown("### Descriptive Statistics")
    
    # Generate and display descriptive statistics
    summary_stats = df[available_cols].describe().T.round(2)
    st.dataframe(summary_stats, use_container_width=True)

    # Provide download option for statistics
    st.download_button(
        "📥 Download Summary Stats (CSV)",
        summary_stats.to_csv().encode("utf-8"),
        "performance_summary.csv",
        "text/csv",
        key="download-summary"
    )

    # === SECTION 2: Pass/Fail Counts ===
    # Initialize counts dictionary
    counts = {"passed": 0, "failed": 0}
    
    # Calculate and display pass/fail counts if Pass column exists
    if "Pass" in df.columns:
        counts["passed"] = int(df["Pass"].sum())
        counts["failed"] = len(df) - counts["passed"]
        
        # Display with colored, bold formatting
        st.markdown(
            f"<h4>Outcome Summary</h4>"
            f"<p><span style='color:green; font-weight:bold'>✅ Passed: {counts['passed']}</span> | "
            f"<span style='color:red; font-weight:bold'>❌ Failed: {counts['failed']}</span></p>",
            unsafe_allow_html=True
        )

    # === SECTION 3: Score Distributions ===
    st.markdown("### Detailed Score Distributions")
    
    # Create expandable section for each score type
    for col in available_cols:
        with st.expander(f"{col} Distribution", expanded=False):
            plot_distribution(df, col)

    # === SECTION 4: Passed Students Preview ===
    passed_students = None
    if "Pass" in df.columns:
        # Get passed students and sort by average (descending)
        passed_students = df[df["Pass"]].sort_values("Average", ascending=False)
        
        # Display header
        st.markdown("### Passed Students (Sorted by Average)")
        
        # Define columns to display (Name + all available score columns)
        display_cols = ["Name"] + [c for c in available_cols if c != "Name"]
        
        # Display dataframe
        st.dataframe(passed_students[display_cols], use_container_width=True)

    # Return structured results for downstream use
    return {
        "passed_students": passed_students,
        "summary_stats": summary_stats,
        "counts": counts,
    }