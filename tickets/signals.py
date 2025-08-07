import logging
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from datetime import timedelta

from .models import Complaint, Ticket, Notification, EscalationRule
from .ai_assistant import ai_assistant
from .email_utils import send_complaint_notification, send_admin_alert, send_test_email
from utils.email import send_ticket_email
from users.models import User

logger = logging.getLogger(__name__)

@receiver(post_save, sender=Complaint)
def complaint_post_save(sender, instance, created, **kwargs):
    """
    Handle post-save actions for complaints.
    """
    try:
        if created:
            # New complaint created
            handle_new_complaint(instance)
        else:
            # Existing complaint updated
            handle_complaint_update(instance)
    except Exception as e:
        logger.error(f"Error in complaint_post_save signal: {str(e)}")

@receiver(post_save, sender=Ticket)
def ticket_post_save(sender, instance, created, **kwargs):
    """
    Handle post-save actions for tickets.
    """
    try:
        if created:
            # New ticket created
            handle_new_ticket(instance)
        else:
            # Existing ticket updated
            handle_ticket_update(instance)
    except Exception as e:
        logger.error(f"Error in ticket_post_save signal: {str(e)}")

def handle_new_complaint(complaint):
    """
    Handle new complaint creation.
    """
    try:
        logger.info(f"Starting AI processing for new complaint {complaint.reference_number}")
        
        # Process complaint with Gemini AI
        from .gemini_handler import gemini_handler
        ai_result = gemini_handler.process_complaint(complaint)
        
        logger.info(f"AI processing result for {complaint.reference_number}: {ai_result}")
        
        # Create notification for user
        ai_assistant.create_notification(
            user=complaint.user,
            notification_type='ticket_created',
            title='Complaint Registered',
            message=f'Your complaint {complaint.reference_number} has been registered successfully. We will process it shortly.',
            complaint=complaint
        )
        
        # Create notification for admins (only if escalated)
        if complaint.escalated_to_admin:
            admin_users = complaint.user.__class__.objects.filter(is_staff=True, is_active=True)
            for admin in admin_users:
                ai_assistant.create_notification(
                    user=admin,
                    notification_type='ticket_created',
                    title='New Complaint Received',
                    message=f'New complaint {complaint.reference_number} has been registered by {complaint.user.username}.',
                    complaint=complaint
                )
        
        # Send email notification to user
        send_complaint_notification(
            complaint=complaint,
            recipient_email=complaint.user.email,
            notification_type='ticket_created'
        )
        
        # Send admin alert for high priority complaints
        if complaint.priority in ['urgent', 'high']:
            admin_users = User.objects.filter(is_staff=True, is_active=True)
            for admin in admin_users:
                if admin.email:
                    send_admin_alert(complaint, admin.email)
        
        logger.info(f"New complaint {complaint.reference_number} processed successfully with AI")
        
    except Exception as e:
        logger.error(f"Error handling new complaint: {str(e)}")
        # Ensure complaint is escalated to admin if AI processing fails
        complaint.status = 'pending_admin'
        complaint.escalated_to_admin = True
        complaint.save(update_fields=['status', 'escalated_to_admin'])

def handle_complaint_update(complaint):
    """
    Handle complaint status updates.
    """
    try:
        # Check if status changed
        if hasattr(complaint, '_original_status'):
            old_status = complaint._original_status
            new_status = complaint.status
            
            if old_status != new_status:
                handle_status_change(complaint, old_status, new_status)
        
        # Check for SLA breach
        if complaint.sla_breached and not getattr(complaint, '_sla_notified', False):
            handle_sla_breach(complaint)
            complaint._sla_notified = True
        
        # Check for escalation
        if complaint.escalated_to_admin and not getattr(complaint, '_escalation_notified', False):
            handle_escalation(complaint)
            complaint._escalation_notified = True
        
        # Check for resolution
        if complaint.status in ['resolved', 'resolved_by_bot'] and not getattr(complaint, '_resolution_notified', False):
            handle_resolution(complaint)
            complaint._resolution_notified = True
            
    except Exception as e:
        logger.error(f"Error handling complaint update: {str(e)}")

def handle_status_change(complaint, old_status, new_status):
    """
    Handle complaint status changes.
    """
    try:
        # Create notification for user
        status_message = get_status_change_message(complaint, old_status, new_status)
        
        ai_assistant.create_notification(
            user=complaint.user,
            notification_type='ticket_in_progress',
            title=f'Complaint Status Updated - {complaint.reference_number}',
            message=status_message,
            complaint=complaint
        )
        
        # Send email notification
        send_complaint_notification(
            complaint=complaint,
            recipient_email=complaint.user.email,
            notification_type='ticket_updated'
        )
        
        logger.info(f"Status change notification sent for complaint {complaint.reference_number}")
        
    except Exception as e:
        logger.error(f"Error handling status change: {str(e)}")

def handle_sla_breach(complaint):
    """
    Handle SLA breach notifications.
    """
    try:
        # Create notification for admins
        admin_users = complaint.user.__class__.objects.filter(is_staff=True, is_active=True)
        for admin in admin_users:
            ai_assistant.create_notification(
                user=admin,
                notification_type='sla_breach',
                title='SLA Breach Alert',
                message=f'Complaint {complaint.reference_number} has breached SLA. Immediate attention required.',
                complaint=complaint
            )
        
        # Create notification for user
        ai_assistant.create_notification(
            user=complaint.user,
            notification_type='sla_breach',
            title='SLA Breach Notification',
            message=f'Your complaint {complaint.reference_number} has exceeded the expected resolution time. We apologize for the delay and are working to resolve it.',
            complaint=complaint
        )
        
        # Send email to admins
        admin_emails = [admin.email for admin in admin_users if admin.email]
        if admin_emails:
            send_email_notification(
                recipient=admin_emails,
                subject=f'SLA Breach Alert - {complaint.reference_number}',
                message=f'''
                SLA BREACH ALERT
                
                Complaint {complaint.reference_number} has breached SLA.
                
                Details:
                - User: {complaint.user.username}
                - Priority: {complaint.get_priority_display()}
                - Created: {complaint.created_at}
                - SLA Deadline: {complaint.sla_deadline}
                - Breach Time: {complaint.sla_breach_time}
                
                Immediate attention required.
                '''
            )
        
        logger.info(f"SLA breach notification sent for complaint {complaint.reference_number}")
        
    except Exception as e:
        logger.error(f"Error handling SLA breach: {str(e)}")

def handle_escalation(complaint):
    """
    Handle escalation notifications.
    """
    try:
        # Create notification for admins
        admin_users = complaint.user.__class__.objects.filter(is_staff=True, is_active=True)
        for admin in admin_users:
            ai_assistant.create_notification(
                user=admin,
                notification_type='ticket_escalated',
                title='Complaint Escalated',
                message=f'Complaint {complaint.reference_number} has been escalated and requires your attention.',
                complaint=complaint
            )
        
        # Create notification for user
        ai_assistant.create_notification(
            user=complaint.user,
            notification_type='ticket_escalated',
            title='Complaint Escalated',
            message=f'Your complaint {complaint.reference_number} has been escalated to our support team for expert review.',
            complaint=complaint
        )
        
        # Send email notification to user
        send_complaint_notification(
            complaint=complaint,
            recipient_email=complaint.user.email,
            notification_type='ticket_updated'
        )
        
        logger.info(f"Escalation notification sent for complaint {complaint.reference_number}")
        
    except Exception as e:
        logger.error(f"Error handling escalation: {str(e)}")

def handle_resolution(complaint):
    """
    Handle resolution notifications.
    """
    try:
        # Create notification for user
        resolution_message = get_resolution_message(complaint)
        
        ai_assistant.create_notification(
            user=complaint.user,
            notification_type='ticket_resolved',
            title='Complaint Resolved',
            message=resolution_message,
            complaint=complaint
        )
        
        # Get the ticket for this complaint
        ticket = Ticket.objects.filter(complaint=complaint).first()
        
        if ticket:
            # Send appropriate email notification based on resolver
            if complaint.resolved_by_bot:
                # Bot resolved the complaint
                send_ticket_email(ticket, 'bot_resolved')
                logger.info(f"Bot resolution email notification sent for {complaint.reference_number}")
            else:
                # Admin resolved the complaint
                # Get the admin user who resolved it (you might need to track this)
                resolver = getattr(complaint, 'resolved_by', None)
                send_ticket_email(ticket, 'admin_resolved', resolver=resolver)
                logger.info(f"Admin resolution email notification sent for {complaint.reference_number}")
        
        logger.info(f"Resolution notification sent for complaint {complaint.reference_number}")
        
    except Exception as e:
        logger.error(f"Error handling resolution: {str(e)}")

def handle_new_ticket(ticket):
    """
    Handle new ticket creation.
    """
    try:
        # Create notification for assigned agent
        if ticket.assigned_agent:
            ai_assistant.create_notification(
                user=ticket.assigned_agent,
                notification_type='ticket_assigned',
                title='New Ticket Assigned',
                message=f'You have been assigned complaint {ticket.complaint.reference_number}. Please review and respond.',
                complaint=ticket.complaint
            )
        
        logger.info(f"New ticket notification sent for complaint {ticket.complaint.reference_number}")
        
    except Exception as e:
        logger.error(f"Error handling new ticket: {str(e)}")

def handle_ticket_update(ticket):
    """
    Handle ticket updates.
    """
    try:
        # Check if assignment changed
        if hasattr(ticket, '_original_assigned_agent'):
            old_agent = ticket._original_assigned_agent
            new_agent = ticket.assigned_agent
            
            if old_agent != new_agent and new_agent:
                # Notify new agent
                ai_assistant.create_notification(
                    user=new_agent,
                    notification_type='ticket_assigned',
                    title='Ticket Reassigned',
                    message=f'Complaint {ticket.complaint.reference_number} has been reassigned to you.',
                    complaint=ticket.complaint
                )
        
        logger.info(f"Ticket update processed for complaint {ticket.complaint.reference_number}")
        
    except Exception as e:
        logger.error(f"Error handling ticket update: {str(e)}")

def get_status_change_message(complaint, old_status, new_status):
    """
    Get appropriate message for status change.
    """
    status_messages = {
        'registered': 'Your complaint has been registered and is being reviewed.',
        'in_progress': 'Your complaint is now being processed by our team.',
        'under_review': 'Your complaint is under review by our specialists.',
        'resolved': 'Your complaint has been resolved successfully!',
        'resolved_by_bot': 'Your complaint has been resolved by our AI assistant!',
        'escalated': 'Your complaint has been escalated for priority handling.',
        'pending_admin': 'Your complaint has been forwarded to our support team.',
        'closed': 'Your complaint has been closed.'
    }
    
    return status_messages.get(new_status, f'Status updated to {complaint.get_status_display()}')

def get_resolution_message(complaint):
    """
    Get appropriate message for resolution.
    """
    if complaint.resolved_by_bot:
        return f'Your complaint has been successfully resolved by our AI assistant. Resolution time: {complaint.resolution_time}'
    else:
        return f'Your complaint has been successfully resolved by our support team. Resolution time: {complaint.resolution_time}'

def send_email_notification(recipient, subject, message):
    """
    Send email notification.
    """
    try:
        if hasattr(settings, 'EMAIL_HOST') and settings.EMAIL_HOST:
            if isinstance(recipient, list):
                # Multiple recipients
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=recipient,
                    fail_silently=True
                )
            else:
                # Single recipient
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[recipient],
                    fail_silently=True
                )
            
            logger.info(f"Email notification sent: {subject}")
        else:
            logger.warning("Email settings not configured, skipping email notification")
            
    except Exception as e:
        logger.error(f"Error sending email notification: {str(e)}")

# Store original values for comparison
@receiver(pre_save, sender=Complaint)
def complaint_pre_save(sender, instance, **kwargs):
    """
    Store original values before saving for comparison.
    """
    try:
        if instance.pk:
            original = Complaint.objects.get(pk=instance.pk)
            instance._original_status = original.status
            instance._original_escalated_to_admin = original.escalated_to_admin
            instance._original_sla_breached = original.sla_breached
            instance._original_resolved_by_bot = original.resolved_by_bot
    except Complaint.DoesNotExist:
        pass
    except Exception as e:
        logger.error(f"Error in complaint_pre_save: {str(e)}")

@receiver(pre_save, sender=Ticket)
def ticket_pre_save(sender, instance, **kwargs):
    """
    Store original values before saving for comparison.
    """
    try:
        if instance.pk:
            original = Ticket.objects.get(pk=instance.pk)
            instance._original_assigned_agent = original.assigned_agent
    except Ticket.DoesNotExist:
        pass
    except Exception as e:
        logger.error(f"Error in ticket_pre_save: {str(e)}")

# Auto-escalation signal (can be called periodically)
def auto_escalate_old_complaints():
    """
    Automatically escalate complaints that have been pending too long.
    This should be called periodically (e.g., via cron job).
    """
    try:
        # Get escalation rules
        escalation_rules = EscalationRule.objects.filter(is_active=True)
        
        for rule in escalation_rules:
            # Find complaints that match the rule criteria
            escalation_threshold = timezone.now() - timedelta(hours=rule.escalation_hours)
            
            old_complaints = Complaint.objects.filter(
                priority=rule.priority,
                status__in=['registered', 'in_progress'],
                created_at__lt=escalation_threshold,
                escalated_to_admin=False
            )
            
            for complaint in old_complaints:
                # Escalate the complaint
                complaint.status = 'pending_admin'
                complaint.escalated_to_admin = True
                complaint.escalation_flag = True
                complaint.escalated_at = timezone.now()
                complaint.escalation_reason = f"Auto-escalated after {rule.escalation_hours} hours"
                complaint.save()
                
                # Create notification
                ai_assistant.create_notification(
                    user=rule.escalate_to,
                    notification_type='ticket_escalated',
                    title='Auto-Escalated Complaint',
                    message=f'Complaint {complaint.reference_number} has been auto-escalated after {rule.escalation_hours} hours.',
                    complaint=complaint
                )
                
                logger.info(f"Auto-escalated complaint {complaint.reference_number}")
        
        logger.info("Auto-escalation process completed")
        
    except Exception as e:
        logger.error(f"Error in auto-escalation: {str(e)}")

@receiver(post_save, sender=Complaint)
def create_notification_on_escalation(sender, instance, created, **kwargs):
    """
    Create notifications when complaints are escalated to admin.
    """
    # Check if this is an escalation (not a new complaint creation)
    if not created and instance.escalated_to_admin and instance.status == 'pending_admin':
        # Get all admin users
        admin_users = User.objects.filter(is_staff=True, is_active=True)
        
        for admin in admin_users:
            # Check if notification already exists for this admin and complaint
            existing_notification = Notification.objects.filter(
                recipient=admin,
                complaint=instance,
                notification_type='ticket_escalated'
            ).first()
            
            if not existing_notification:
                # Create notification for admin
                Notification.objects.create(
                    recipient=admin,
                    notification_type='ticket_escalated',
                    title=f'Complaint Escalated - {instance.reference_number}',
                    message=f'Complaint {instance.reference_number} has been escalated to admin for review. '
                           f'User: {instance.user.get_full_name() or instance.user.username}, '
                           f'Title: {instance.title}, '
                           f'Category: {instance.get_category_display()}, '
                           f'Priority: {instance.get_priority_display()}.',
                    complaint=instance
                )

@receiver(post_save, sender=Complaint)
def create_notification_on_status_change(sender, instance, created, **kwargs):
    """
    Create notifications for status changes.
    """
    if not created:  # Only for existing complaints
        # Get the previous state
        if hasattr(instance, '_state') and instance._state.fields_cache:
            old_status = instance._state.fields_cache.get('status')
        else:
            # Fallback: try to get from database
            try:
                old_instance = Complaint.objects.get(id=instance.id)
                old_status = old_instance.status
            except Complaint.DoesNotExist:
                old_status = None
        
        # Only create notification if status actually changed
        if old_status and old_status != instance.status:
            # Create notification for user
            Notification.objects.create(
                recipient=instance.user,
                notification_type='ticket_in_progress',
                title=f'Complaint Status Updated - {instance.reference_number}',
                message=f'Your complaint {instance.reference_number} status has been updated to: {instance.get_status_display()}.',
                complaint=instance
            )
            
            # Create notification for admins if status is resolved
            if instance.status in ['resolved', 'resolved_by_bot']:
                admin_users = User.objects.filter(is_staff=True, is_active=True)
                for admin in admin_users:
                    Notification.objects.create(
                        recipient=admin,
                        notification_type='ticket_resolved',
                        title=f'Complaint Resolved - {instance.reference_number}',
                        message=f'Complaint {instance.reference_number} has been resolved. '
                               f'User: {instance.user.get_full_name() or instance.user.username}, '
                               f'Title: {instance.title}.',
                        complaint=instance
                    )

@receiver(post_save, sender=Complaint)
def create_notification_on_complaint_creation(sender, instance, created, **kwargs):
    """
    Create notifications when new complaints are created.
    """
    if created:
        # Create notification for user
        Notification.objects.create(
            recipient=instance.user,
            notification_type='ticket_created',
            title='Complaint Registered',
            message=f'Your complaint {instance.reference_number} has been successfully registered. '
                   f'We will review it and get back to you soon.',
            complaint=instance
        )
        
        # Create notification for admins
        admin_users = User.objects.filter(is_staff=True, is_active=True)
        for admin in admin_users:
            Notification.objects.create(
                recipient=admin,
                notification_type='ticket_created',
                title=f'New Complaint Received - {instance.reference_number}',
                message=f'New complaint received: {instance.reference_number}. '
                       f'User: {instance.user.get_full_name() or instance.user.username}, '
                       f'Title: {instance.title}, '
                       f'Category: {instance.get_category_display()}, '
                       f'Priority: {instance.get_priority_display()}.',
                complaint=instance
            )
        
        # Send email notification to admin about new complaint
        try:
            # Get the ticket for this complaint
            ticket = Ticket.objects.filter(complaint=instance).first()
            if ticket:
                send_ticket_email(ticket, 'new_complaint')
                logger.info(f"New complaint email notification sent to admin for {instance.reference_number}")
        except Exception as e:
            logger.error(f"Failed to send new complaint email notification: {str(e)}")
