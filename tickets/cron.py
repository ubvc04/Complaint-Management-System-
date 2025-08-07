from django_cron import CronJobBase, Schedule
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
import logging

from .models import Complaint, Ticket
from users.models import User

logger = logging.getLogger(__name__)


class EscalationCronJob(CronJobBase):
    """Cron job to escalate unresolved complaints."""
    
    schedule = Schedule(run_every_mins=10)  # Run every 10 minutes
    code = 'tickets.escalation_cron_job'
    
    def do(self):
        """Execute the escalation logic."""
        try:
            # Get complaints that are older than 24 hours and not resolved
            escalation_threshold = timezone.now() - timezone.timedelta(hours=24)
            unresolved_complaints = Complaint.objects.filter(
                status__in=['registered', 'in_progress'],
                created_at__lt=escalation_threshold
            ).exclude(status='resolved')
            
            escalated_count = 0
            
            for complaint in unresolved_complaints:
                # Check if already escalated
                if complaint.status != 'escalated':
                    complaint.escalate()
                    escalated_count += 1
                    
                    # Send notification email to user
                    self.send_escalation_notification(complaint)
                    
                    # Send notification to admin/agents
                    self.send_admin_notification(complaint)
            
            if escalated_count > 0:
                logger.info(f"Escalated {escalated_count} complaints")
            
        except Exception as e:
            logger.error(f"Escalation cron job failed: {e}")
    
    def send_escalation_notification(self, complaint):
        """Send escalation notification to user."""
        try:
            subject = f"Complaint Escalated - {complaint.reference_number}"
            message = f"""
            Dear {complaint.user.get_full_name() or complaint.user.username},
            
            Your complaint (Reference: {complaint.reference_number}) has been escalated due to extended processing time.
            
            Complaint Details:
            - Title: {complaint.title}
            - Category: {complaint.get_category_display()}
            - Priority: {complaint.get_priority_display()}
            - Created: {complaint.created_at.strftime('%Y-%m-%d %H:%M')}
            
            We apologize for the delay and assure you that this matter is being handled with priority.
            
            Best regards,
            Complaint Management System
            """
            
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [complaint.user.email],
                fail_silently=True,
            )
            
        except Exception as e:
            logger.error(f"Failed to send escalation notification: {e}")
    
    def send_admin_notification(self, complaint):
        """Send notification to admin/agents about escalated complaint."""
        try:
            # Get admin users
            admin_users = User.objects.filter(
                user_type__in=['admin', 'agent'],
                is_active=True
            )
            
            if admin_users.exists():
                subject = f"Complaint Escalated - {complaint.reference_number}"
                message = f"""
                A complaint has been automatically escalated:
                
                Reference: {complaint.reference_number}
                User: {complaint.user.get_full_name() or complaint.user.username}
                Title: {complaint.title}
                Category: {complaint.get_category_display()}
                Priority: {complaint.get_priority_display()}
                Created: {complaint.created_at.strftime('%Y-%m-%d %H:%M')}
                
                Please review and take appropriate action.
                """
                
                admin_emails = [user.email for user in admin_users if user.email]
                
                if admin_emails:
                    send_mail(
                        subject,
                        message,
                        settings.DEFAULT_FROM_EMAIL,
                        admin_emails,
                        fail_silently=True,
                    )
                    
        except Exception as e:
            logger.error(f"Failed to send admin notification: {e}")


class SLACronJob(CronJobBase):
    """Cron job to check SLA breaches."""
    
    schedule = Schedule(run_every_mins=30)  # Run every 30 minutes
    code = 'tickets.sla_cron_job'
    
    def do(self):
        """Check for SLA breaches."""
        try:
            # Get tickets with SLA deadlines
            tickets_with_sla = Ticket.objects.filter(
                sla_deadline__isnull=False,
                sla_breached=False
            )
            
            breached_count = 0
            
            for ticket in tickets_with_sla:
                if ticket.is_overdue:
                    ticket.sla_breached = True
                    ticket.save()
                    breached_count += 1
                    
                    # Send SLA breach notification
                    self.send_sla_breach_notification(ticket)
            
            if breached_count > 0:
                logger.info(f"Marked {breached_count} tickets as SLA breached")
                
        except Exception as e:
            logger.error(f"SLA cron job failed: {e}")
    
    def send_sla_breach_notification(self, ticket):
        """Send SLA breach notification."""
        try:
            subject = f"SLA Breached - {ticket.complaint.reference_number}"
            message = f"""
            SLA has been breached for the following ticket:
            
            Complaint Reference: {ticket.complaint.reference_number}
            Assigned Agent: {ticket.assigned_agent.get_full_name() if ticket.assigned_agent else 'Unassigned'}
            SLA Deadline: {ticket.sla_deadline.strftime('%Y-%m-%d %H:%M')}
            Current Time: {timezone.now().strftime('%Y-%m-%d %H:%M')}
            
            Immediate attention required.
            """
            
            # Send to assigned agent
            if ticket.assigned_agent and ticket.assigned_agent.email:
                send_mail(
                    subject,
                    message,
                    settings.DEFAULT_FROM_EMAIL,
                    [ticket.assigned_agent.email],
                    fail_silently=True,
                )
            
            # Send to admin users
            admin_users = User.objects.filter(user_type='admin', is_active=True)
            admin_emails = [user.email for user in admin_users if user.email]
            
            if admin_emails:
                send_mail(
                    subject,
                    message,
                    settings.DEFAULT_FROM_EMAIL,
                    admin_emails,
                    fail_silently=True,
                )
                
        except Exception as e:
            logger.error(f"Failed to send SLA breach notification: {e}")
