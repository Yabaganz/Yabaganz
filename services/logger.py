import pandas as pd
from pathlib import Path
from datetime import datetime
import logging
from typing import List, Dict, Any

from .file_manager import ASSETS_DIR

"""
Logging Service
===============
Centralized logging service for the application with structured logging.
"""

# Configure logging
logger = logging.getLogger(__name__)

class LoggingService:
    """Centralized logging service for the application."""
    
    @staticmethod # decorator used for utility function in a class that does not need access to instances 
    def save_log(entries: List[Dict[str, Any]], log_name: str) -> None:
        """
        Save log entries to CSV file.
        
        Parameters
        ----------
        entries : List[Dict[str, Any]]
            List of log entries as dictionaries
        log_name : str
            Name of log file (e.g., "passed_log.csv")
        """
        log_path = ASSETS_DIR / log_name
        df = pd.DataFrame(entries)
        df["Timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        if log_path.exists():
            df.to_csv(log_path, mode="a", header=False, index=False)
        else:
            df.to_csv(log_path, index=False)
        logger.info(f"Log saved to {log_path}")
    
    @staticmethod
    def save_override_log(entries: List[Dict[str, Any]]) -> None:
        """
        Save admin override logs.
        
        Parameters
        ----------
        entries : List[Dict[str, Any]]
            List of override log entries
        """
        LoggingService.save_log(entries, "override_log.csv")
    
    @staticmethod
    def save_passed_log(entries: List[Dict[str, Any]]) -> None:
        """
        Save passed student logs.
        
        Parameters
        ----------
        entries : List[Dict[str, Any]]
            List of passed log entries
        """
        LoggingService.save_log(entries, "passed_log.csv")
    
    @staticmethod
    def save_failed_emails(results: List[Dict[str, Any]], filename: str = "failed_emails.csv") -> bool:
        """
        Save failed email attempts.
        
        Parameters
        ----------
        results : List[Dict[str, Any]]
            List of email sending results
        filename : str
            Name of output file
            
        Returns
        -------
        bool
            True if any failures were logged, False otherwise
        """
        failed_records = [r for r in results if "Failed" in str(r.get("Status", ""))]
        if failed_records:
            df = pd.DataFrame(failed_records)
            df.to_csv(filename, index=False)
            logger.info(f"Saved {len(failed_records)} failed emails to {filename}")
            return True
        return False
    
    @staticmethod
    def load_failed_emails(filename: str = "failed_emails.csv") -> pd.DataFrame:
        """
        Load failed email attempts.
        
        Parameters
        ----------
        filename : str
            Name of input file
            
        Returns
        -------
        pd.DataFrame
            DataFrame of failed emails, or empty DataFrame if file doesn't exist
        """
        path = Path(filename)
        if path.exists():
            return pd.read_csv(path)
        return pd.DataFrame()