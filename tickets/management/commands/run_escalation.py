from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from tickets.models import Complaint
from users.models import User
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Escalate complaints that are older than 24 hours and not resolved'

    def handle(self, *args, **options):
        self.stdout.write('Starting complaint escalation check...')
        
        # Find complaints older than 24 hours that are not resolved or escalated
        cutoff_time = timezone.now() - timedelta(hours=24)
        old_complaints = Complaint.objects.filter(
            created_at__lt=cutoff_time,
            status__in=['registered', 'in_progress', 'under_review']
        )
        
        escalated_count = 0
        
        for complaint in old_complaints:
            try:
                # Escalate the complaint
                complaint.escalate()
                escalated_count += 1
                
                # Send email notification to user
                self.send_escalation_email(complaint)
                
                # Send notification to admin/agents
                self.notify_admin(complaint)
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Escalated complaint {complaint.reference_number}'
                    )
                )
                
            except Exception as e:
                logger.error(f'Error escalating complaint {complaint.id}: {e}')
                self.stdout.write(
                    self.style.ERROR(
                        f'Error escalating complaint {complaint.id}: {e}'
                    )
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Escalation complete. {escalated_count} complaints escalated.'
            )
        )
    
    def send_escalation_email(self, complaint):
        """Send escalation email to user"""
        try:
            subject = f'Complaint Escalated - {complaint.reference_number}'
            message = f"""
            Dear {complaint.user.get_full_name() or complaint.user.username},
            
            Your complaint (Reference: {complaint.reference_number}) has been escalated 
            due to the time elapsed since submission. Our team will prioritize 
            this issue and provide an update soon.
            
            Complaint Details:
            - Title: {complaint.title}
            - Category: {complaint.get_category_display()}
            - Priority: {complaint.get_priority_display()}
            - Status: {complaint.get_status_display()}
            
            Thank you for your patience.
            
            Best regards,
            Complaint Management System
            """
            
            complaint.user.email_user(subject, message)
            logger.info(f'Escalation email sent to {complaint.user.email}')
            
        except Exception as e:
            logger.error(f'Error sending escalation email: {e}')
    
    def notify_admin(self, complaint):
        """Notify admin/agents about escalated complaint"""
        try:
            # Get all admin and agent users
            admin_users = User.objects.filter(
                user_type__in=['admin', 'agent'],
                is_active=True
            )
            
            subject = f'Complaint Escalated - {complaint.reference_number}'
            message = f"""
            A complaint has been automatically escalated:
            
            Reference: {complaint.reference_number}
            User: {complaint.user.get_full_name() or complaint.user.username}
            Title: {complaint.title}
            Category: {complaint.get_category_display()}
            Priority: {complaint.get_priority_display()}
            Created: {complaint.created_at}
            
            Please review and take appropriate action.
            """
            
            for admin in admin_users:
                try:
                    admin.email_user(subject, message)
                except Exception as e:
                    logger.error(f'Error notifying admin {admin.email}: {e}')
                    
        except Exception as e:
            logger.error(f'Error notifying admins: {e}')
