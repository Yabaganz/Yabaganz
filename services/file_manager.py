import os # access operating system to manage file system, operations, and environment
from pathlib import Path 
import logging
from typing import Optional, List
import re

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Directory Configuration
CERT_DIR = Path("certificates")
ASSETS_DIR = Path("assets")
UPLOADS_DIR = Path("uploads")
TEMP_DIR = Path("temp")

def create_directories():
    """
    Create required directories with proper error handling.
    
    Creates all necessary directories for the application to function.
    Handles errors gracefully and logs creation status.
    """
    directories = [CERT_DIR, ASSETS_DIR, UPLOADS_DIR, TEMP_DIR]
    
    for directory in directories:
        try:
            directory.mkdir(exist_ok=True, parents=True)
            logger.info(f"Directory ensured: {directory}")
        except Exception as e:
            logger.error(f"Failed to create directory {directory}: {e}")
            raise

def find_asset_file(filename: str) -> Optional[Path]:
    """
    Find asset file in multiple possible locations.
    
    Searches for an asset file across multiple directories and file extensions.
    
    Parameters
    ----------
    filename : str
        Name of the asset file to find
        
    Returns
    -------
    Optional[Path]
        Path to the found file, None if not found
    """
    search_paths = [ASSETS_DIR, UPLOADS_DIR, TEMP_DIR]
    extensions = ['.png', '.jpg', '.jpeg', '.gif']
    
    # Try exact filename first
    for search_path in search_paths:
        file_path = search_path / filename
        if file_path.exists():
            return file_path
    
    # Try with different extensions
    base_name = Path(filename).stem
    for search_path in search_paths:
        for ext in extensions:
            file_path = search_path / f"{base_name}{ext}"
            if file_path.exists():
                return file_path
    
    return None

def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to prevent filesystem issues.
    
    Parameters
    ----------
    filename : str
        Original filename
        
    Returns
    -------
    str
        Sanitized filename safe for filesystem use
    """
    # Remove or replace problematic characters
    sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
    sanitized = re.sub(r'[^\w\-_\. ]', '_', sanitized)
    sanitized = re.sub(r'_{2,}', '_', sanitized)  # Replace multiple underscores
    sanitized = sanitized.strip('_. ')  # Remove leading/trailing problematic chars
    
    # Ensure filename isn't too long
    if len(sanitized) > 100:
        sanitized = sanitized[:100]
    
    # Ensure it's not empty
    if not sanitized:
        sanitized = "certificate"
        
    return sanitized

# Initialize directories when module is imported
create_directories()