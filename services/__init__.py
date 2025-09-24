#centralized services for certificate generation, emailll deliveryand logging
import re
from .certificate import CertificateGenerator
from .emailer import EmailService
from .logger import LoggingService

from .file_manager import CERT_DIR, ASSETS_DIR, UPLOADS_DIR, TEMP_DIR, create_directories, find_asset_file, sanitize_filename

# initialize directories when package is imported

create_directories()
__all__ = [
    'CertificateGenerator',
    'EmailServices',
    'LoggingService',
    'CERT_DIR',
    'ASSETS_DIR',
    'UPLOADS_DIR',
    'TEMP_DIR',
    'create_directories',
    'find_asset_file',
    'sanitize_filename'
]