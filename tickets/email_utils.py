import logging
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags

logger = logging.getLogger(__name__)

def send_complaint_notification(complaint, recipient_email, notification_type='ticket_created'):
    """
    Send email notification when a complaint is submitted or updated.
    
    Args:
        complaint: Complaint object
        recipient_email: Email address to send notification to
        notification_type: Type of notification (ticket_created, ticket_updated, etc.)
    """
    try:
        # Prepare email content based on notification type
        if notification_type == 'ticket_created':
            subject = f'Complaint Submitted - Reference: {complaint.reference_number}'
            context = {
                'complaint': complaint,
                'reference_number': complaint.reference_number,
                'title': complaint.title,
                'category': complaint.get_category_display(),
                'priority': complaint.get_priority_display(),
                'created_at': complaint.created_at,
                'message': complaint.message,
            }
            template_name = 'emails/ticket_created.html'
        elif notification_type == 'ticket_updated':
            subject = f'Complaint Updated - Reference: {complaint.reference_number}'
            context = {
                'complaint': complaint,
                'reference_number': complaint.reference_number,
                'status': complaint.get_status_display(),
                'updated_at': complaint.updated_at,
            }
            template_name = 'emails/ticket_updated.html'
        elif notification_type == 'admin_response':
            subject = f'Admin Response - Reference: {complaint.reference_number}'
            context = {
                'complaint': complaint,
                'reference_number': complaint.reference_number,
                'admin_response': complaint.admin_response,
                'responded_at': complaint.responded_at,
            }
            template_name = 'emails/admin_response.html'
        else:
            subject = f'Complaint Notification - Reference: {complaint.reference_number}'
            context = {
                'complaint': complaint,
                'reference_number': complaint.reference_number,
            }
            template_name = 'emails/general_notification.html'
        
        # Render HTML email template
        html_message = render_to_string(template_name, context)
        plain_message = strip_tags(html_message)
        
        # Send email
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Email notification sent successfully to {recipient_email} for complaint {complaint.reference_number}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send email notification to {recipient_email} for complaint {complaint.reference_number}: {str(e)}")
        return False

def send_admin_alert(complaint, admin_email):
    """
    Send alert to admin when a new complaint is submitted.
    """
    try:
        subject = f'New Complaint Alert - {complaint.get_priority_display()} Priority'
        context = {
            'complaint': complaint,
            'reference_number': complaint.reference_number,
            'priority': complaint.get_priority_display(),
            'category': complaint.get_category_display(),
            'user_email': complaint.user.email,
            'created_at': complaint.created_at,
        }
        
        html_message = render_to_string('emails/admin_alert.html', context)
        plain_message = strip_tags(html_message)
        
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[admin_email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Admin alert sent successfully to {admin_email} for complaint {complaint.reference_number}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send admin alert to {admin_email} for complaint {complaint.reference_number}: {str(e)}")
        return False

def send_test_email(recipient_email):
    """
    Send a test email to verify SMTP configuration.
    """
    try:
        subject = 'Test Email from Complaint Management System'
        message = 'Hello! This is a test email to confirm SMTP is working properly.'
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            fail_silently=False,
        )
        
        logger.info(f"Test email sent successfully to {recipient_email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send test email to {recipient_email}: {str(e)}")
        return False
