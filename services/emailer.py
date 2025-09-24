import smtplib # python built in module used for sending email
import re
import time
import logging # used for recording event in a program
from typing import Tuple, Optional
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from email.mime.text import MIMEText
from pathlib import Path # for managing file upload

# Configure logging
logger = logging.getLogger(__name__)

class EmailService:
    """Enhanced email service with advanced features."""
    
    def __init__(self):
        self.smtp_servers = {
            'gmail': ('smtp.gmail.com', 587),
            'outlook': ('smtp.live.com', 587),
            'yahoo': ('smtp.mail.yahoo.com', 587)
        }
        self.default_timeout = 30
        self.max_retries = 3
    
    def detect_email_provider(self, email: str) -> str:
        """Detect email provider from email address."""
        domain = email.split('@')[1].lower()
        
        if 'gmail' in domain:
            return 'gmail'
        elif 'outlook' in domain or 'hotmail' in domain or 'live' in domain:
            return 'outlook'
        elif 'yahoo' in domain:
            return 'yahoo'
        else:
            return 'gmail'  # Default fallback
    
    def validate_email_format(self, email: str) -> bool:
        """Validate email format using regex."""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    
    def send_email(self, receiver_email: str, student_name: str, file_path: str,
                   sender_email: str, sender_password: str,
                   custom_subject: str = None, custom_body: str = None,
                   retry_count: int = 0) -> Tuple[bool, Optional[str]]:
        """
        Send email with certificate attachment and comprehensive error handling.
        
        Parameters
        ----------
        receiver_email : str
            Recipient's email address
        student_name : str
            Name of the student
        file_path : str
            Path to certificate PDF
        sender_email : str
            Sender's email address
        sender_password : str
            Sender's email password/app password
        custom_subject : str, optional
            Custom email subject
        custom_body : str, optional
            Custom email body template
        retry_count : int
            Current retry attempt (for internal use)
            
        Returns
        -------
        tuple[bool, Optional[str]]
            (success_status, error_message)
        """
        try:
            # Validate inputs
            if not self.validate_email_format(receiver_email):
                return False, f"Invalid recipient email format: {receiver_email}"
            
            if not self.validate_email_format(sender_email):
                return False, f"Invalid sender email format: {sender_email}"
            
            if not Path(file_path).exists():
                return False, f"Certificate file not found: {file_path}"
            
            # Create message
            #MIMEMultipart used for crating multipart in email
            msg = MIMEMultipart('mixed')
            msg["From"] = sender_email
            msg["To"] = receiver_email
            
            # Subject
            subject = custom_subject or f"Certificate of Achievement - {student_name}"
            msg["Subject"] = subject
            
            # Email body
            if custom_body:
                body = custom_body.format(student_name=student_name)
            else:
                body = self._create_default_email_body(student_name)
            
            # Attach body
            #MIMEText used for creating plain text in email
            body_part = MIMEText(body, "plain", "utf-8")
            msg.attach(body_part)
            
            # Attach certificate
            try:
                with open(file_path, "rb") as f:
                    cert_data = f.read()
                #MIMEApplication is used to create MIME object (pdf, image, spreedsheet etc)representing content with the major type
                attachment = MIMEApplication(cert_data, _subtype="pdf")
                attachment.add_header(
                    "Content-Disposition",
                    "attachment",
                    filename=f"{student_name}_certificate.pdf"
                )
                msg.attach(attachment)
                
            except Exception as e:
                return False, f"Failed to attach certificate: {e}"
            
            # Detect email provider and get SMTP settings
            provider = self.detect_email_provider(sender_email)
            smtp_host, smtp_port = self.smtp_servers.get(provider, self.smtp_servers['gmail'])
            
            # Send email
            try:
                with smtplib.SMTP(smtp_host, smtp_port, timeout=self.default_timeout) as server:
                    server.starttls()
                    server.login(sender_email, sender_password)
                    server.send_message(msg)
                
                logger.info(f"Email sent successfully to {student_name} ({receiver_email})")
                return True, None
                
            except smtplib.SMTPAuthenticationError as e:
                error_msg = "Authentication failed. Check email credentials or use app password."
                logger.error(f"SMTP Auth error for {receiver_email}: {e}")
                return False, error_msg
                
            except smtplib.SMTPRecipientsRefused as e:
                error_msg = f"Recipient email rejected: {receiver_email}"
                logger.error(f"SMTP Recipients refused: {e}")
                return False, error_msg
                
            except smtplib.SMTPDataError as e:
                error_msg = f"SMTP data error: {e}"
                logger.error(f"SMTP Data error for {receiver_email}: {e}")
                return False, error_msg
                
            except Exception as e:
                error_msg = f"SMTP error: {e}"
                logger.error(f"SMTP error for {receiver_email}: {e}")
                
                # Retry logic
                if retry_count < self.max_retries:
                    logger.info(f"Retrying email send to {receiver_email} (attempt {retry_count + 1})")
                    time.sleep(2 ** retry_count)  # Exponential backoff
                    return self.send_email(
                        receiver_email, student_name, file_path,
                        sender_email, sender_password, custom_subject, custom_body,
                        retry_count + 1
                    )
                
                return False, error_msg
                
        except Exception as e:
            error_msg = f"Unexpected error: {e}"
            logger.error(f"Unexpected error sending email to {receiver_email}: {e}")
            return False, error_msg
    
    def _create_default_email_body(self, student_name: str) -> str:
        """Create default email body template."""
        return f"""Dear {student_name},

Congratulations on your outstanding academic performance!

We are delighted to inform you that you have successfully met all the requirements and have earned your Certificate of Achievement. Your dedication, hard work, and commitment to excellence have been truly commendable.

Please find your personalized certificate attached to this email. This certificate serves as formal recognition of your achievements and can be used for your professional portfolio or academic records.

If you have any questions, please don't hesitate to contact us.

Warm regards,
Automated Report System
"""