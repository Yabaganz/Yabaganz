import streamlit as st
import pandas as pd
from pathlib import Path # provide an object oriented way to interact with file system path, make crossplatform compatible
from streamlit_option_menu import option_menu
import os
import re
import threading # allow for creating and managing multiple threads execution in a single program
import queue # allow different threads for to safely exchange data
import time
import sys # provide access to the system specific parameter and functions, allowing it for interaction between interpreter and it environment(CLI)
import base64

# Import analysis module
from analysis import run_analysis

# Import enhanced services
from services import CertificateGenerator, EmailService, LoggingService
from utils.pdf_viewer import show_pdf

# Initialize service instances
cert_generator = CertificateGenerator()
email_service = EmailService()
logger_service = LoggingService()

# Define and create necessary directories
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

# Configure Streamlit page
st.set_page_config(page_title="Automated Report System", layout="wide")
st.title("Automated Student Report System")


# -------------------------------------------------------------------
# BACKGROUND TRAINING RESULT CHECKER
# -------------------------------------------------------------------
# Check for completed background training tasks
# This runs on every page load to catch any completed training
if "auto_train_queue" in st.session_state:
    try:
        while True:  # Drain all available results from queue
            result = st.session_state.auto_train_queue.get_nowait()
            if result["success"]:
                st.success(result["message"])
                with st.expander("Training Output"):
                    st.code(result["output"])
            else:
                st.error(result["message"])
                with st.expander("Error Details"):
                    st.code(result["error"])
            # Clear training status after showing result
            if "auto_training_in_progress" in st.session_state:
                del st.session_state.auto_training_in_progress
    except queue.Empty:
        # No results ready yet
        if "auto_training_in_progress" in st.session_state:
            st.warning("Background training still in progress. Results will appear when ready.")


# -------------------------------------------------------------------
# BACKGROUND TRAINING FUNCTION
# -------------------------------------------------------------------
def run_main_py_background(output_queue):
    """
    Run main.py in a background thread and send result to queue.
    
    This function is designed to be run in a separate thread to avoid
    blocking the Streamlit UI during model training.
    
    Args:
        output_queue (queue.Queue): Thread-safe queue to send results back to main thread
    """
    try:
        import subprocess
        
        # Use current Python executable to ensure compatibility with virtual environments
        python_exec = sys.executable
        
        # Execute main.py as a separate process
        result = subprocess.run(
            [python_exec, "main.py"],
            capture_output=True,
            text=True,
            check=True  # Raises CalledProcessError if return code != 0
        )
        
        # Send success result to queue
        output_queue.put({
            "success": True,
            "message": "Model trained and teacher report generated successfully.",
            "output": result.stdout,
            "error": None
        })
    except Exception as e:
        # Send error result to queue
        output_queue.put({
            "success": False,
            "message": "Auto-training failed. Check error details.",
            "output": None,
            "error": str(e)
        })

# -------------------------------------------------------------------
# SECTION: HELPER FUNCTION - SEND CERTIFICATES
# -------------------------------------------------------------------
def _send_certificates(student_df, is_override=False):
    """
    Send certificates to selected students using enhanced EmailService.
    
    Args:
        student_df (pd.DataFrame): DataFrame of students to send certificates to
        is_override (bool): Whether this is an admin override for failed students
    """
    if not st.session_state.get("sender_email") or not st.session_state.get("sender_password"):
        st.error("Please set sender email and password in 'Admin Email Settings'.")
        return

    if len(student_df) == 0:
        st.warning("No students to process.")
        return

    results = []
    total = len(student_df)
    progress_bar = st.progress(0)
    status_text = st.empty()

    for i, (_, row) in enumerate(student_df.iterrows(), start=1):
        name = str(row["Name"])
        email = str(row["Email"])
        avg = row["Average"] if "Average" in row else 0.0

        if not email or "@" not in email:
            results.append({
                "Name": name,
                "Email": email,
                "Average": avg,
                "Status": "Invalid Email"
            })
            status_text.error(f"{name} → Invalid Email")
            continue

        try:
            cert_path = cert_generator.generate_certificate(name, avg)
        except Exception as e:
            results.append({
                "Name": name,
                "Email": email,
                "Average": avg,
                "Status": f"Certificate Generation Error: {str(e)}"
            })
            status_text.error(f"{name} → Certificate Generation Failed")
            continue

        success, error_msg = email_service.send_email(
            receiver_email=email,
            student_name=name,
            file_path=cert_path,
            sender_email=st.session_state["sender_email"],
            sender_password=st.session_state["sender_password"]
        )

        status = "Sent" if success else f"Failed: {error_msg}"
        results.append({
            "Name": name,
            "Email": email,
            "Average": avg,
            "Status": status
        })

        progress_bar.progress(i / total)
        if success:
            status_text.success(f"{name} → Sent")
        else:
            status_text.error(f"{name} → Failed")

    if is_override:
        logger_service.save_override_log(results)
    else:
        passed_only = [r for r in results if "Sent" in r["Status"]]
        logger_service.save_passed_log(passed_only)

    failed = [r for r in results if "Failed" in r["Status"] or "Invalid" in r["Status"]]
    if failed:
        logger_service.save_failed_emails(failed)

    st.subheader("Sending Results")
    results_df = pd.DataFrame(results)
    st.dataframe(results_df, use_container_width=True)

    sent_count = len([r for r in results if "Sent" in r["Status"]])
    st.success(f"{sent_count} / {total} certificates sent successfully!")

# -------------------------------------------------------------------
# SECTION: FILE UPLOAD & COLUMN MAPPING
# -------------------------------------------------------------------
st.header("Upload Student Dataset")
uploaded_file = st.file_uploader("Upload CSV or Excel file", type=["csv", "xlsx"])

df = None
if uploaded_file:
    try:
        # Read file based on extension
        if uploaded_file.name.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        else:
            xls = pd.ExcelFile(uploaded_file)
            df = pd.read_excel(xls, xls.sheet_names[0])
    except Exception as e:
        st.error(f"Error loading file: {e}")
        df = None

    if df is not None:
        # Define comprehensive synonym dictionary for auto-mapping
        synonyms = {
            "Name": [
                "name", "fullname", "full name", "student name", "first name", "last name",
                "student", "candidate name", "learner", "participant", "fname", "lname",
                "student_id", "id", "roll no", "roll number", "reg no", "registration number",
                "studnt name", "studentname", "nom", "nombre",
            ],
            "Email": [
                "email", "e-mail", "mail", "email address", "contact", "contact email",
                "student email", "personal email", "email id", "emailid", "mail id",
                "emal", "e_mail", "correo", "courriel",
            ],
            "Assignment": [
                "assignment", "homework", "hw", "assignments", "task", "tasks", "homework score",
                "assignment grade", "hw avg", "assignment average", "project work", "devoir",
                "tarea", "devoir maison", "home work", "assign", "asgn",
            ],
            "Classwork": [
                "classwork", "class work", "in-class", "activity", "activities", "participation",
                "class participation", "daily work", "seatwork", "worksheet", "class activity",
                "classe", "travail en classe", "actividad", "clase",
            ],
            "Attendance": [
                "attendance", "present", "absent", "attendance %", "attendance percentage",
                "days present", "days absent", "punctuality", "presence", "attendance rate",
                "présence", "asistencia", "attend", "attd", "attd %",
            ],
            "Test": [
                "test", "exam", "quiz", "final exam", "midterm", "assessment", "written test",
                "theory exam", "objective test", "mcq", "final", "midterm exam", "term test",
                "examen", "prueba", "évaluation", "mid-term", "finalexam",
            ],
            "Presentation": [
                "presentation", "project", "demo", "oral exam", "viva", "practical", "lab work",
                "speaking test", "defense", "exhibition", "showcase", "performance task",
                "présentation", "proyecto", "exposé", "oral", "viva voce",
            ],
        }

        # Initialize column mapping dictionary
        column_map = {}
        df_columns_lower = {col.lower().strip(): col for col in df.columns}

        # Auto-map columns using synonyms
        for expected, syn_list in synonyms.items():
            for syn in syn_list:
                if syn in df_columns_lower:
                    column_map[expected] = df_columns_lower[syn]
                    break

        expected_cols = ["Name", "Email", "Assignment", "Classwork", "Attendance", "Test", "Presentation"]
        missing_cols = [col for col in expected_cols if col not in column_map]

        # Manual mapping fallback
        if missing_cols:
            st.warning("Could not auto-map some columns. Please map them manually below.")
            for expected in missing_cols:
                options = [""] + list(df.columns)
                selected = st.selectbox(f"Select column for {expected}", options=options, key=f"map_{expected}")
                if selected:
                    column_map[expected] = selected

        # Proceed only if all required columns are mapped
        if set(expected_cols).issubset(column_map.keys()):
            # Rename columns to standard names
            df = df.rename(columns={v: k for k, v in column_map.items()})

            # Set pass marks
            st.markdown("Set Pass Marks")
            pass_mark_defaults = {
                "Assignment": 50,
                "Classwork": 50,
                "Attendance": 75,
                "Test": 40,
                "Presentation": 30,
                "Average": 60,
            }
            pass_marks = {}
            cols = st.columns(3)
            for i, (key, default) in enumerate(pass_mark_defaults.items()):
                with cols[i % 3]:
                    pass_marks[key] = st.number_input(
                        f"{key} Pass Mark", min_value=0, max_value=100, value=default, key=f"pass_{key}"
                    )

            # Compute Average and Pass/Fail
            score_cols = ["Assignment", "Classwork", "Attendance", "Test", "Presentation"]
            available_score_cols = [col for col in score_cols if col in df.columns]

            if len(available_score_cols) < 5:
                st.warning(f"Only {len(available_score_cols)} score columns available. Adjusting average calculation.")

            df["Average"] = df[available_score_cols].mean(axis=1)

            conditions = []
            for col in available_score_cols:
                if col in pass_marks:
                    conditions.append(df[col] >= pass_marks[col])
            if "Average" in pass_marks:
                conditions.append(df["Average"] >= pass_marks["Average"])

            df["Pass"] = pd.concat(conditions, axis=1).all(axis=1) if conditions else False

            # Save dataset for ML pipeline
            df.to_csv(DATA_DIR / "student_dataset.csv", index=False)
            st.success("Dataset processed and saved for ML/EDA!")

            # === AUTO-RUN main.py in BACKGROUND ===
            st.info("Starting automatic model training and report generation in background.")
            
            # Initialize queue for communication with background thread
            if "auto_train_queue" not in st.session_state:
                st.session_state.auto_train_queue = queue.Queue()

            # Start background thread for training
            thread = threading.Thread(
                target=run_main_py_background,
                args=(st.session_state.auto_train_queue,),
                daemon=True  # Thread will die when main thread dies
            )
            thread.start()
            
            # Set flag to indicate training is in progress
            st.session_state.auto_training_in_progress = True
            st.warning("Training in progress. You can continue using the application. Results will appear when ready.")

            # Show preview and statistics
            st.markdown("Data Preview")
            st.dataframe(df.head(), use_container_width=True)
            st.session_state["dataset"] = df.copy()

            # Display pass/fail count
            passed = int(df["Pass"].sum())
            total = len(df)
            st.info(f"{passed} / {total} students passed ({passed/total:.1%})")

        else:
            st.error("Some required columns are still missing. Please map all required columns.")


# -------------------------------------------------------------------
# SECTION: SIDEBAR NAVIGATION
# -------------------------------------------------------------------
with st.sidebar:
    st.title("Navigation")
    page = option_menu(
        "Main Menu",
        [
            "Admin Email Settings",
            "Data Preview",
            "Performance Analysis",
            "Passed Students",
            "Failed Students",
            "Logs Dashboard",
            "Certificate Template",
            "Predictive Insights",
        ],
        icons=[
            "gear", "table", "bar-chart", "check-circle", "x-circle",
            "book", "file-earmark-image", "graph-up"
        ],
        menu_icon="cast",
        default_index=0,
    )


# -------------------------------------------------------------------
# SECTION: ADMIN EMAIL SETTINGS
# -------------------------------------------------------------------
if page == "Admin Email Settings":
    st.subheader("Admin Email & Branding Settings")

    sender_email = st.text_input("Sender Email", value=st.session_state.get("sender_email", ""))
    sender_password = st.text_input("Sender Password (App Password)", type="password", value=st.session_state.get("sender_password", ""))

    if st.button("Save Email Settings"):
        st.session_state["sender_email"] = sender_email
        st.session_state["sender_password"] = sender_password
        st.success("Email settings saved to session.")

    if st.session_state.get("sender_email"):
        st.info(f"Current sender: {st.session_state['sender_email']}")

    st.markdown("Upload Branding Assets")
    branding_files = {
        "Left Logo": "logo1.png",
        "Right Logo": "logo2.png",
        "Seal": "seal.png",
        "Signature": "signature.png",
    }

    for label, filename in branding_files.items():
        file = st.file_uploader(f"Upload {label}", type=["png", "jpg", "jpeg"], key=filename)
        if file:
            if st.button(f"Save {label}", key=f"btn_{filename}"):
                from services import ASSETS_DIR
                path = ASSETS_DIR / filename
                with open(path, "wb") as f:
                    f.write(file.getbuffer())
                st.success(f"{label} saved to {path}")


# -------------------------------------------------------------------
# SECTION: DATA PREVIEW
# -------------------------------------------------------------------
elif page == "Data Preview":
    if "dataset" in st.session_state:
        st.subheader("Dataset Preview")
        st.dataframe(st.session_state["dataset"], use_container_width=True)
        
        csv = st.session_state["dataset"].to_csv(index=False).encode('utf-8')
        st.download_button(
            "Download Processed Dataset (CSV)",
            csv,
            "processed_student_data.csv",
            "text/csv",
            key='download-csv'
        )
    else:
        st.info("Upload and configure a dataset first.")


# -------------------------------------------------------------------
# SECTION: PERFORMANCE ANALYSIS
# -------------------------------------------------------------------
elif page == "Performance Analysis":
    if "dataset" not in st.session_state:
        st.warning("Upload and configure dataset first.")
    else:
        df = st.session_state["dataset"]
        analysis_results = run_analysis(df)
        st.session_state["passed_students"] = analysis_results["passed_students"]


# -------------------------------------------------------------------
# SECTION: PASSED STUDENTS
# -------------------------------------------------------------------
elif page == "Passed Students":
    if "dataset" not in st.session_state:
        st.warning("Upload and configure dataset first.")
    else:
        df = st.session_state["dataset"]
        passed_students = df[df["Pass"]]

        if passed_students.empty:
            st.info("No students passed based on current criteria.")
        else:
            st.subheader(f"{len(passed_students)} Passed Students")

            df_display = passed_students.copy()
            df_display["Select"] = False
            df_display["Status"] = "Pending"

            edited_df = st.data_editor(
                df_display[["Select", "Name", "Email", "Average", "Status"]],
                use_container_width=True,
                key="passed_editor"
            )

            selected = edited_df[edited_df["Select"]]

            col1, col2 = st.columns(2)
            with col1:
                if st.button("Send Certificates to ALL Passed Students"):
                    _send_certificates(passed_students, is_override=False)
                else:
                    _send_certificates(selected, is_override=False)


# -------------------------------------------------------------------
# SECTION: FAILED STUDENTS
# -------------------------------------------------------------------
elif page == "Failed Students":
    if "dataset" not in st.session_state:
        st.warning("Upload and configure dataset first.")
    else:
        df = st.session_state["dataset"]
        failed_students = df[~df["Pass"]]

        if failed_students.empty:
            st.info("All students passed — nothing to override.")
        else:
            st.subheader(f"{len(failed_students)} Failed Students (Admin Override)")

            df_display = failed_students.copy()
            df_display["Select"] = False
            df_display["Status"] = "Pending"

            edited_df = st.data_editor(
                df_display[["Select", "Name", "Email", "Average", "Status"]],
                use_container_width=True,
                key="failed_editor"
            )

            selected = edited_df[edited_df["Select"]]

            if st.button("Send Certificates to Selected Failed Students"):
                if selected.empty:
                    st.warning("No students selected.")
                else:
                    _send_certificates(selected, is_override=True)
                    st.success("Override certificates sent!")


# -------------------------------------------------------------------
# SECTION: LOGS DASHBOARD
# -------------------------------------------------------------------
elif page == "Logs Dashboard":
    st.subheader("Activity Logs")

    def _show_log(title, path):
        """Helper function to display and download logs"""
        if Path(path).exists():
            st.markdown(f"{title}")
            df_log = pd.read_csv(path)
            st.dataframe(df_log, use_container_width=True)
            st.download_button(
                f"Download {title}",
                df_log.to_csv(index=False).encode('utf-8'),
                os.path.basename(path),
                "text/csv",
                key=f'download-{title}'
            )
        else:
            st.info(f"No {title.lower()} found yet.")

    _show_log("Passed Students Log", DATA_DIR / "passed_log.csv")
    _show_log("Override Log", Path("assets") / "override_log.csv")
    _show_log("Failed Emails Log", "failed_emails.csv")


# -------------------------------------------------------------------
# SECTION: CERTIFICATE TEMPLATE
# -------------------------------------------------------------------

elif page == "Certificate Template":
    st.subheader("Certificate Template Preview")

    if st.button("Show Sample Certificate"):
        with st.spinner("Loading sample certificate..."):
            try:
                # Path to your sample certificate image
                img_path = "assets/sample_certificate.png"  # or .jpg

                st.success("Sample certificate preview")
                st.image(img_path, caption="Sample Certificate", use_container_width=True)

            except Exception as e:
                st.error(f"Failed to load sample certificate image: {e}")


# -------------------------------------------------------------------
# SECTION: PREDICTIVE INSIGHTS
# -------------------------------------------------------------------
elif page == "Predictive Insights":
    st.subheader("Predictive Student Insights (Teacher View)")

    report_path = "reports/teacher_report.csv"
    if Path(report_path).exists():
        df_report = pd.read_csv(report_path)
        st.dataframe(df_report, use_container_width=True)
        
        st.download_button(
            "Download Teacher Insights Report (CSV)",
            df_report.to_csv(index=False).encode('utf-8'),
            "teacher_insights.csv",
            "text/csv",
            key='download-insights'
        )
        
        st.markdown("Sample Insights")
        for i, row in df_report.head(3).iterrows():
            st.markdown(
                f"Student {row['Student_ID']}: "
                f"Positive Factor: {row['Top_Positive_Factor']} | "
                f"Negative Factor: {row['Top_Negative_Factor']}"
            )
    else:
        st.warning("No predictive report found.")
        st.info("Generate one by running: python main.py in your terminal.")


