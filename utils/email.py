import logging
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.utils import timezone

logger = logging.getLogger(__name__)

def send_ticket_email(ticket, email_type, recipient_email=None, resolver=None):
    """
    Centralized function to send ticket-related emails.
    
    Args:
        ticket: Ticket object
        email_type: Type of email ('new_complaint', 'admin_resolved', 'bot_resolved')
        recipient_email: Email address to send to (optional)
        resolver: User who resolved the ticket (optional)
    """
    try:
        if email_type == 'new_complaint':
            return send_new_complaint_notification(ticket)
        elif email_type == 'admin_resolved':
            return send_admin_resolved_notification(ticket, resolver)
        elif email_type == 'bot_resolved':
            return send_bot_resolved_notification(ticket)
        else:
            logger.error(f"Unknown email type: {email_type}")
            return False
            
    except Exception as e:
        logger.error(f"Error sending {email_type} email: {str(e)}")
        return False

def send_new_complaint_notification(ticket):
    """
    Send notification to admin when a new complaint is created.
    """
    try:
        complaint = ticket.complaint
        admin_email = settings.ADMIN_EMAIL if hasattr(settings, 'ADMIN_EMAIL') else 'admin@example.com'
        
        subject = f'New Complaint Alert - {complaint.get_priority_display()} Priority'
        
        context = {
            'complaint': complaint,
            'ticket': ticket,
            'user_email': complaint.user.email,
            'ticket_id': complaint.reference_number,
            'title': complaint.title,
            'category': complaint.get_category_display(),
            'priority': complaint.get_priority_display(),
            'timestamp': complaint.created_at,
            'admin_email': admin_email
        }
        
        # Render HTML email template
        html_message = render_to_string('emails/new_complaint_admin.html', context)
        plain_message = strip_tags(html_message)
        
        # Send email to admin
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[admin_email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"New complaint notification sent to admin for ticket {complaint.reference_number}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send new complaint notification: {str(e)}")
        return False

def send_admin_resolved_notification(ticket, resolver):
    """
    Send notifications when admin resolves a complaint.
    """
    try:
        complaint = ticket.complaint
        
        # Send confirmation email to admin
        admin_email = settings.ADMIN_EMAIL if hasattr(settings, 'ADMIN_EMAIL') else 'admin@example.com'
        admin_subject = f'Complaint Resolved - {complaint.reference_number}'
        
        admin_context = {
            'complaint': complaint,
            'ticket': ticket,
            'resolver': resolver,
            'ticket_id': complaint.reference_number,
            'title': complaint.title,
            'timestamp': timezone.now(),
            'resolution_time': complaint.resolution_time,
            'is_admin_confirmation': True
        }
        
        admin_html = render_to_string('emails/admin_resolved_confirmation.html', admin_context)
        admin_plain = strip_tags(admin_html)
        
        send_mail(
            subject=admin_subject,
            message=admin_plain,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[admin_email],
            html_message=admin_html,
            fail_silently=False,
        )
        
        # Send notification email to user
        user_subject = f'Your Complaint Has Been Resolved - {complaint.reference_number}'
        
        user_context = {
            'complaint': complaint,
            'ticket': ticket,
            'resolver': resolver,
            'ticket_id': complaint.reference_number,
            'title': complaint.title,
            'timestamp': timezone.now(),
            'resolution_time': complaint.resolution_time,
            'is_user_notification': True
        }
        
        user_html = render_to_string('emails/admin_resolved_user.html', user_context)
        user_plain = strip_tags(user_html)
        
        send_mail(
            subject=user_subject,
            message=user_plain,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[complaint.user.email],
            html_message=user_html,
            fail_silently=False,
        )
        
        logger.info(f"Admin resolution notifications sent for ticket {complaint.reference_number}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send admin resolution notifications: {str(e)}")
        return False

def send_bot_resolved_notification(ticket):
    """
    Send notification when Gemini bot resolves a complaint.
    """
    try:
        complaint = ticket.complaint
        
        subject = f'Issue Resolved by AI Assistant - {complaint.reference_number}'
        
        context = {
            'complaint': complaint,
            'ticket': ticket,
            'ticket_id': complaint.reference_number,
            'title': complaint.title,
            'timestamp': timezone.now(),
            'resolution_time': complaint.resolution_time,
            'ai_confidence': complaint.bot_confidence or complaint.ai_confidence,
            'ai_response': complaint.ai_response
        }
        
        # Render HTML email template
        html_message = render_to_string('emails/bot_resolved.html', context)
        plain_message = strip_tags(html_message)
        
        # Send email to user
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[complaint.user.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Bot resolution notification sent for ticket {complaint.reference_number}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send bot resolution notification: {str(e)}")
        return False

def send_test_notification_email(recipient_email, email_type='test'):
    """
    Send a test email to verify the notification system.
    """
    try:
        subject = f'Test Email - {email_type.title()} Notification System'
        message = f'This is a test email for the {email_type} notification system. If you receive this, the email system is working correctly.'
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            fail_silently=False,
        )
        
        logger.info(f"Test notification email sent to {recipient_email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send test notification email: {str(e)}")
        return False
