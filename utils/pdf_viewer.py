"""
PDF Viewer Module
=================
This module displays PDF files inline within the Streamlit application.

Features:
- Converts PDF to base64 encoding
- Embeds PDF in iframe for inline display
- Handles errors gracefully
- Configurable size

Dependencies:
    base64 - For encoding PDF file
    streamlit.components.v1 - For rendering HTML components
"""

import base64
import streamlit.components.v1 as components
from pathlib import Path


def show_pdf(file_path: str):
    """
    Display a PDF inline inside Streamlit app.
    
    This function:
    - Reads PDF file as binary
    - Encodes to base64
    - Creates HTML iframe with embedded PDF
    - Renders in Streamlit using components.html
    
    Args:
        file_path (str): Path to PDF file to display
    
    Behavior:
        - Displays PDF in 700x500 iframe
        - Shows error message if PDF cannot be displayed
        - Uses Streamlit components for rendering
    """
    try:
        # Open and read PDF file as binary
        with open(file_path, "rb") as f:
            # Encode to base64
            base64_pdf = base64.b64encode(f.read()).decode('utf-8')
        
        # Create HTML iframe with embedded PDF
        pdf_display = f'<iframe src="data:application/pdf;base64,{base64_pdf}" width="700" height="500"></iframe>'
        
        # Render in Streamlit
        components.html(pdf_display, height=550)
    except Exception as e:
        # Handle and display error
        print(f"Failed to display PDF: {e}")