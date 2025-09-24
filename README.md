# Automated Student Report & Certificate System

> **Generate, Analyze, and Email Certificates Automatically — with Built-in Predictive Analytics**

A powerful **Streamlit-based web app** that helps schools, bootcamps, and training centers:
- ✅ Upload student performance data (CSV/Excel)
- ✅ Auto-analyze scores with charts and stats
- ✅ Generate beautiful PDF certificates
- ✅ Email certificates directly to students
- ✅ Override and send certificates to failed students (admin mode)
- ✅ Log all actions for audit and retry
- ✅ **Auto-train ML models** after every upload
- ✅ **Generate teacher insights** with SHAP explainability
- ✅ **Background processing** — UI stays responsive during training

Built for **non-technical users** with a clean UI, yet **developer-friendly** with modular code, threading, and Docker support.

![System Architecture](https://via.placeholder.com/800x400?text=System+Architecture+Diagram)  
*System automatically trains models and generates insights after data upload*

---

## 🌟 Features

| Feature | Description |
|--------|-------------|
| 📥 Smart Upload | Auto-maps columns like “email”, “e-mail”, “mail”, etc. Supports “Full Name”, “Last Name”, and more |
| 📊 Performance Analysis | Descriptive stats + distribution charts for all score types |
| 🖼️ Branding Support | Upload your own logos, seal, and signature |
| 📄 Certificate Generator | Beautiful A4 landscape PDFs with borders, logos, and dynamic text |
| 📧 Bulk Emailing | Send to all passed students with progress bar |
| ✅ Selective Resend | Choose specific students to email (great for retries) |
| ⚠️ Admin Override | Send certificates to failed students manually |
| 📂 Logging & Audit | Passed, failed, and override logs saved as CSV |
| 🔄 Retry Failed Emails | Built-in retry system for failed deliveries |
| 📦 Export All | Download all certificates + logs as a ZIP file |
| 🔐 Secret Management | Supports `.streamlit/secrets.toml` for secure credentials |
| 🐳 Docker Ready | One-click containerization for easy deployment |
| 🧠 **Auto ML Training** | **Automatically trains model after every dataset upload** |
| 📈 **Predictive Insights** | Generates teacher reports with SHAP explanations of why students pass/fail |
| ⚡ **Background Processing** | Training runs in background — user can keep using app |

---

## 🚀 Live Demo

👉 Try the live version:  
🔗 [Deploy on Streamlit Community Cloud](https://share.streamlit.io/) *(after pushing to GitHub)*

---

## 🛠️ Installation & Setup

### Prerequisites

- Python 3.9+
- pip

### Step 1: Clone or Download

```bash
git clone https://github.com/yourusername/student-report-system.git
cd student-report-system