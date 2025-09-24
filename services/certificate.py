import os
from pathlib import Path
from datetime import datetime
import re
import logging
from typing import Dict, Any, Optional
from fpdf import FPDF

from .file_manager import CERT_DIR, find_asset_file, sanitize_filename

# Configure logging
logger = logging.getLogger(__name__)

# Assumptions:
# - logger, CERT_DIR, sanitize_filename, and find_asset_file are defined elsewhere in your project.

class CertificateGenerator:
    """Enhanced certificate generation with green-brand styling and premium layout."""

    def __init__(self):
        # Default brand-aware template (green logo friendly)
        self.default_template = {
            "title": "Certificate of Achievement",
            "subtitle": "This is proudly presented to",
            "achievement_text": "For successfully meeting the requirements with an average score of {score:.2f}.",
            "colors": {
                "border": (55, 137, 54),       # Deep green for outer border and title
                "title": (55, 137, 54),        # Deep green title text
                "subtitle": (113, 181, 78),    # Softer green for subtitle
                "name": (0, 0, 0),             # Black for name emphasis
                "body": (51, 51, 51),          # Charcoal for readability
                "highlight": (163, 223, 2)     # Lime accent for lines/accents
            },
            "fonts": {
                "title": ("Times", "B", 40),       # Serif bold for ceremony feel
                "subtitle": ("Times", "I", 22),    # Serif italic for elegance
                "name": ("Times", "B", 32),        # Bold name prominence
                "body": ("Arial", "", 18),         # Clean sans-serif for body
                "footer": ("Arial", "I", 12)       # Subtle footer text
            }
        }

    def add_image_to_pdf(
        self,
        pdf: FPDF,
        image_path: Path,
        x: float,
        y: float,
        width: float,
        max_height: float = None
    ) -> bool:
        """
        Safely add image to PDF with error handling.

        Parameters
        ----------
        pdf : FPDF
            PDF object to add image to.
        image_path : Path
            Path to the image file.
        x, y : float
            Top-left position (in mm) where image will be placed.
        width : float
            Image width (in mm).
        max_height : float, optional
            If provided, constrains image height (maintains aspect ratio if supported).

        Returns
        -------
        bool
            True if image added successfully, False otherwise.
        """
        try:
            if max_height:
                pdf.image(str(image_path), x=x, y=y, w=width, h=max_height)
            else:
                pdf.image(str(image_path), x=x, y=y, w=width)
            return True
        except Exception as e:
            logger.warning(f"Failed to add image {image_path}: {e}")
            return False

    def generate_certificate(
        self,
        student_name: str,
        avg_score: float,
        template_config: Dict[str, Any] = None,
        custom_fields: Dict[str, str] = None
    ) -> str:
        """
        Generate a professional PDF certificate with brand styling.

        Parameters
        ----------
        student_name : str
            Full name of the student.
        avg_score : float
            Average performance score.
        template_config : dict, optional
            Custom template configuration to override defaults.
        custom_fields : dict, optional
            Additional fields (e.g., Course, Instructor) rendered in the body.

        Returns
        -------
        str
            Filesystem path to the generated certificate PDF.

        Raises
        ------
        Exception
            If any step in certificate creation fails.
        """
        try:
            # Merge provided template overrides with defaults (shallow merge)
            config = self.default_template.copy()
            if template_config:
                config.update(template_config)

            # Sanitize name for filesystem-safe filename
            safe_name = sanitize_filename(student_name)

            # Initialize A4 landscape canvas (297 x 210 mm)
            pdf = FPDF("L", "mm", "A4")
            pdf.add_page()

            # 1) Decorative border (outer + inner with corner flourishes)
            self._create_certificate_border(pdf, config["colors"]["border"])

            # 2) Logos and branding in top corners (render logos before text)
            self._add_branding_elements(pdf)

            # 3) Title
            self._add_certificate_title(pdf, config)

            # 4) Subtitle
            self._add_subtitle(pdf, config)

            # 5) Student name (centered with underline)
            self._add_student_name(pdf, student_name, config)

            # 6) Achievement text (centered multi-line body)
            achievement_text = config["achievement_text"].format(
                score=avg_score,
                student_name=student_name,
                **(custom_fields or {})
            )
            self._add_achievement_text(pdf, achievement_text, config)

            # 7) Optional extra fields (e.g., Course: DS101)
            if custom_fields:
                self._add_custom_fields(pdf, custom_fields, config)

            # 8) Footer with signature line, date, and seal
            self._add_certificate_footer(pdf, config)

            # Build unique filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = CERT_DIR / f"{safe_name}_certificate_{timestamp}.pdf"

            # Write PDF to disk
            pdf.output(str(filename))

            logger.info(f"Certificate generated successfully: {filename}")
            return str(filename)

        except Exception as e:
            logger.error(f"Certificate generation failed for {student_name}: {e}")
            raise Exception(f"Failed to generate certificate: {e}")

    def _create_certificate_border(self, pdf: FPDF, border_color: tuple):
        """
        Draw a premium double border with green accent corner flourishes.

        Layout
        ------
        - Outer thick border (deep green).
        - Inner thin border (lime highlight).
        - Corner 'L' flourishes (lime).
        """
        # Outer thick border
        pdf.set_line_width(3.0)
        pdf.set_draw_color(*border_color)
        pdf.rect(10, 10, 277, 190)

        # Inner thin accent border
        pdf.set_line_width(1.0)
        pdf.set_draw_color(*self.default_template["colors"]["highlight"])
        pdf.rect(15, 15, 267, 180)

        # Corner flourishes for a premium touch
        pdf.set_draw_color(*self.default_template["colors"]["highlight"])
        corner_size = 12
        corners = [(15, 15), (282, 15), (15, 195), (282, 195)]
        for x, y in corners:
            pdf.line(x, y, x + corner_size, y)
            pdf.line(x, y, x, y + corner_size)

    def _add_branding_elements(self, pdf: FPDF):
        """
        Place both logos at the top corners if available.

        Notes
        -----
        - Left logo: (25, 20), width=40
        - Right logo: (232, 20), width=40
        - No 'break' so both render if found.
        """
        branding_elements = [
            {"filename": "logo1.png", "position": (25, 20), "width": 40},
            {"filename": "logo2.png", "position": (232, 20), "width": 40}
        ]
        for element in branding_elements:
            asset_path = find_asset_file(element["filename"])
            if asset_path:
                self.add_image_to_pdf(
                    pdf,
                    asset_path,
                    element["position"][0],
                    element["position"][1],
                    element["width"]
                )

    def _add_certificate_title(self, pdf: FPDF, config: dict):
        """
        Render the main title, centered, with a lime underline.

        Visual
        ------
        - Title y = 60 for balance under logos.
        - Underline at y = 80 in highlight color.
        """
        pdf.set_xy(0, 60)
        font_info = config["fonts"]["title"]
        pdf.set_font(font_info[0], font_info[1], font_info[2])
        pdf.set_text_color(*config["colors"]["title"])
        pdf.cell(0, 20, config["title"], ln=True, align="C")

        # Decorative underline (lime highlight)
        pdf.set_line_width(2.0)
        pdf.set_draw_color(*config["colors"]["highlight"])
        pdf.line(85, 80, 212, 80)

    def _add_subtitle(self, pdf: FPDF, config: dict):
        """
        Render the subtitle under the title in softer green.
        """
        pdf.set_xy(0, 95)
        font_info = config["fonts"]["subtitle"]
        pdf.set_font(font_info[0], font_info[1], font_info[2])
        pdf.set_text_color(*config["colors"]["subtitle"])
        pdf.cell(0, 15, config["subtitle"], ln=True, align="C")

    def _add_student_name(self, pdf: FPDF, student_name: str, config: dict):
        """
        Render the student's name centered with a lime underline.

        Layout
        ------
        - Name baseline around y ~ 115 to leave room for underline at y=135.
        """
        pdf.set_xy(0, 115)
        font_info = config["fonts"]["name"]
        pdf.set_font(font_info[0], font_info[1], font_info[2])
        pdf.set_text_color(*config["colors"]["name"])

        # Center name by computing text width and setting x accordingly
        name_width = pdf.get_string_width(student_name)
        name_x = (297 - name_width) / 2
        pdf.set_x(name_x)
        pdf.cell(name_width, 20, student_name, ln=True, align="C")

        # Decorative underline for emphasis
        pdf.set_line_width(1.5)
        pdf.set_draw_color(*config["colors"]["highlight"])
        pdf.line(name_x - 5, 135, name_x + name_width + 5, 135)

    def _add_achievement_text(self, pdf: FPDF, achievement_text: str, config: dict):
        """
        Render the centered achievement paragraph.

        Notes
        -----
        - Uses multi_cell for wrapping.
        - Width = remaining page area (217mm) with 40mm side margins.
        """
        pdf.set_xy(40, 150)
        font_info = config["fonts"]["body"]
        pdf.set_font(font_info[0], font_info[1], font_info[2])
        pdf.set_text_color(*config["colors"]["body"])
        pdf.multi_cell(217, 10, achievement_text, align="C")

    def _add_custom_fields(self, pdf: FPDF, custom_fields: dict, config: dict):
        """
        Render any additional custom fields below the achievement text.

        Behavior
        --------
        - Skips fields already used in main text (score, student_name).
        - Slightly smaller font for secondary details.
        """
        y_position = 180
        font_info = config["fonts"]["body"]
        pdf.set_font(font_info[0], "", font_info[2] - 2)
        pdf.set_text_color(*config["colors"]["body"])

        for field_name, field_value in custom_fields.items():
            if field_name not in ["score", "student_name"]:
                pdf.set_xy(50, y_position)
                pdf.cell(0, 8, f"{field_name}: {field_value}", ln=True, align="C")
                y_position += 10

    def _add_certificate_footer(self, pdf: FPDF, config: dict):
        """
        Render footer with date (right), signature line (left), and optional seal,
        all positioned inside the decorative border.
        """
        # Footer font
        font_info = config["fonts"]["footer"]
        pdf.set_font(font_info[0], font_info[1], font_info[2])
        pdf.set_text_color(*config["colors"]["body"])

        # Date (right side) — moved up to fit inside border
        current_date = datetime.now().strftime("%B %d, %Y")
        pdf.set_xy(200, 175)  # was 180
        pdf.cell(0, 10, f"Date: {current_date}", ln=False, align="R")

        # Signature line (lime accent) — moved up
        pdf.set_draw_color(*config["colors"]["highlight"])
        pdf.line(40, 180, 110, 180)  # was y=185
        pdf.set_xy(40, 182)          # was 187
        pdf.cell(70, 8, "Authorized Signature", ln=False, align="C")

        # Optional signature image — moved up
        signature_path = find_asset_file("signature.png")
        if signature_path:
            self.add_image_to_pdf(pdf, signature_path, 40, 160, 70)  # was y=165

        # Optional official seal — moved up and left
        seal_path = find_asset_file("seal.png")
        if seal_path:
            self.add_image_to_pdf(pdf, seal_path, 225, 140, 45)  # was (230, 150, 50)
