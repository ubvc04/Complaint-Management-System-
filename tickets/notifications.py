"""
Comprehensive Notification System for Complaint Management System
Handles email, SMS, and in-app notifications for all system events
"""

import logging
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone
from .models import Complaint, ComplaintUpdate
from .ai_assistant import ai_assistant

logger = logging.getLogger(__name__)

class NotificationManager:
    """Manages notifications for complaint status updates."""
    
    @staticmethod
    def send_email_notification(user_email: str, subject: str, message: str, complaint: Complaint = None):
        """Send email notification."""
        try:
            if not settings.EMAIL_HOST_USER:
                logger.warning("Email settings not configured. Skipping email notification.")
                return False
            
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[user_email],
                fail_silently=True
            )
            logger.info(f"Email notification sent to {user_email}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending email notification: {str(e)}")
            return False
    
    @staticmethod
    def send_complaint_created_notification(complaint: Complaint):
        """Send notification when complaint is created."""
        try:
            subject = f"Complaint Registered - {complaint.reference_number}"
            message = f"""
            Dear {complaint.user.get_full_name() or complaint.user.username},
            
            Your complaint has been successfully registered.
            
            Reference Number: {complaint.reference_number}
            Title: {complaint.title}
            Category: {complaint.get_category_display()}
            Priority: {complaint.get_priority_display()}
            
            We will review your complaint and respond within the appropriate timeframe.
            
            Thank you for contacting us.
            
            Best regards,
            Support Team
            """
            
            NotificationManager.send_email_notification(
                complaint.user.email,
                subject,
                message,
                complaint
            )
            
        except Exception as e:
            logger.error(f"Error sending complaint created notification: {str(e)}")
    
    @staticmethod
    def send_status_update_notification(complaint: Complaint, new_status: str, admin_user=None):
        """Send notification when complaint status changes."""
        try:
            status_message = ai_assistant.generate_status_update_message(complaint, new_status)
            
            subject = f"Status Update - {complaint.reference_number}"
            message = f"""
            Dear {complaint.user.get_full_name() or complaint.user.username},
            
            {status_message}
            
            Reference Number: {complaint.reference_number}
            Title: {complaint.title}
            New Status: {complaint.get_status_display()}
            
            {f'Updated by: {admin_user.get_full_name() or admin_user.username}' if admin_user else ''}
            
            Thank you for your patience.
            
            Best regards,
            Support Team
            """
            
            NotificationManager.send_email_notification(
                complaint.user.email,
                subject,
                message,
                complaint
            )
            
        except Exception as e:
            logger.error(f"Error sending status update notification: {str(e)}")
    
    @staticmethod
    def send_ai_response_notification(complaint: Complaint):
        """Send notification when AI provides a response."""
        try:
            subject = f"AI Response - {complaint.reference_number}"
            message = f"""
            Dear {complaint.user.get_full_name() or complaint.user.username},
            
            Our AI assistant has analyzed your complaint and provided a solution.
            
            Reference Number: {complaint.reference_number}
            Title: {complaint.title}
            
            AI Response:
            {complaint.ai_response}
            
            Please review the solution and let us know if you're satisfied.
            
            Thank you.
            
            Best regards,
            Support Team
            """
            
            NotificationManager.send_email_notification(
                complaint.user.email,
                subject,
                message,
                complaint
            )
            
        except Exception as e:
            logger.error(f"Error sending AI response notification: {str(e)}")
    
    @staticmethod
    def send_escalation_notification(complaint: Complaint):
        """Send notification when complaint is escalated."""
        try:
            subject = f"Complaint Escalated - {complaint.reference_number}"
            message = f"""
            Dear {complaint.user.get_full_name() or complaint.user.username},
            
            Your complaint has been escalated for priority handling.
            
            Reference Number: {complaint.reference_number}
            Title: {complaint.title}
            Priority: {complaint.get_priority_display()}
            
            A senior support agent will review your case and respond shortly.
            
            Thank you for your patience.
            
            Best regards,
            Support Team
            """
            
            NotificationManager.send_email_notification(
                complaint.user.email,
                subject,
                message,
                complaint
            )
            
        except Exception as e:
            logger.error(f"Error sending escalation notification: {str(e)}")
    
    @staticmethod
    def send_resolution_notification(complaint: Complaint, admin_user=None):
        """Send notification when complaint is resolved."""
        try:
            subject = f"Complaint Resolved - {complaint.reference_number}"
            message = f"""
            Dear {complaint.user.get_full_name() or complaint.user.username},
            
            Your complaint has been successfully resolved!
            
            Reference Number: {complaint.reference_number}
            Title: {complaint.title}
            Resolution Time: {complaint.resolution_time}
            
            {f'Resolved by: {admin_user.get_full_name() or admin_user.username}' if admin_user else 'Resolved by: AI Assistant'}
            
            Thank you for using our service.
            
            Best regards,
            Support Team
            """
            
            NotificationManager.send_email_notification(
                complaint.user.email,
                subject,
                message,
                complaint
            )
            
        except Exception as e:
            logger.error(f"Error sending resolution notification: {str(e)}")
    
    @staticmethod
    def send_sla_breach_notification(complaint: Complaint):
        """Send notification when SLA is breached."""
        try:
            subject = f"SLA Breach Alert - {complaint.reference_number}"
            message = f"""
            Dear {complaint.user.get_full_name() or complaint.user.username},
            
            We apologize, but we have exceeded our service level agreement for your complaint.
            
            Reference Number: {complaint.reference_number}
            Title: {complaint.title}
            Priority: {complaint.get_priority_display()}
            
            Your complaint has been escalated for immediate attention.
            
            We sincerely apologize for the delay and appreciate your patience.
            
            Best regards,
            Support Team
            """
            
            NotificationManager.send_email_notification(
                complaint.user.email,
                subject,
                message,
                complaint
            )
            
        except Exception as e:
            logger.error(f"Error sending SLA breach notification: {str(e)}")

# Global instance
notification_manager = NotificationManager()
