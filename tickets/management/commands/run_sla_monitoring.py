from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from tickets.models import Complaint, Ticket
from tickets.ai_ticket_manager import ai_ticket_manager
from tickets.notifications import notification_manager
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Monitor SLA compliance and perform automated actions'

    def add_arguments(self, parser):
        parser.add_argument(
            '--check-only',
            action='store_true',
            help='Only check SLA without taking actions',
        )
        parser.add_argument(
            '--escalate',
            action='store_true',
            help='Automatically escalate breached tickets',
        )
        parser.add_argument(
            '--notify',
            action='store_true',
            help='Send notifications for SLA breaches',
        )

    def handle(self, *args, **options):
        self.stdout.write('Starting SLA monitoring...')
        
        check_only = options['check_only']
        escalate = options['escalate']
        notify = options['notify']
        
        # If no specific action is specified, do everything
        if not any([check_only, escalate, notify]):
            check_only = True
            escalate = True
            notify = True
        
        # Check SLA compliance
        sla_results = self.check_sla_compliance()
        
        if check_only:
            self.display_sla_results(sla_results)
        
        if escalate:
            self.escalate_breached_tickets(sla_results['breached_tickets'])
        
        if notify:
            self.send_sla_notifications(sla_results)
        
        self.stdout.write(
            self.style.SUCCESS('SLA monitoring completed successfully.')
        )

    def check_sla_compliance(self):
        """Check SLA compliance for all open tickets."""
        current_time = timezone.now()
        
        # Get all open tickets
        open_tickets = Ticket.objects.filter(
            status__in=['open', 'in_progress', 'under_review']
        ).select_related('complaint')
        
        breached_tickets = []
        warning_tickets = []
        on_track_tickets = []
        
        for ticket in open_tickets:
            sla_status = ticket.get_sla_status()
            
            if sla_status == 'breached':
                breached_tickets.append(ticket)
            elif sla_status == 'critical':
                warning_tickets.append(ticket)
            elif sla_status == 'warning':
                warning_tickets.append(ticket)
            else:
                on_track_tickets.append(ticket)
        
        return {
            'total_tickets': open_tickets.count(),
            'breached_tickets': breached_tickets,
            'warning_tickets': warning_tickets,
            'on_track_tickets': on_track_tickets,
            'breached_count': len(breached_tickets),
            'warning_count': len(warning_tickets),
            'on_track_count': len(on_track_tickets),
        }

    def display_sla_results(self, sla_results):
        """Display SLA monitoring results."""
        self.stdout.write('\n' + '='*50)
        self.stdout.write('SLA COMPLIANCE REPORT')
        self.stdout.write('='*50)
        
        self.stdout.write(f"Total Open Tickets: {sla_results['total_tickets']}")
        self.stdout.write(f"On Track: {sla_results['on_track_count']}")
        self.stdout.write(f"Warning: {sla_results['warning_count']}")
        self.stdout.write(f"Breached: {sla_results['breached_count']}")
        
        if sla_results['breached_tickets']:
            self.stdout.write('\nBREACHED TICKETS:')
            self.stdout.write('-' * 30)
            for ticket in sla_results['breached_tickets']:
                time_breached = timezone.now() - ticket.sla_deadline
                self.stdout.write(
                    f"• {ticket.complaint.reference_number} - "
                    f"{ticket.complaint.title} - "
                    f"Breached {time_breached.days}d {time_breached.seconds//3600}h ago"
                )
        
        if sla_results['warning_tickets']:
            self.stdout.write('\nWARNING TICKETS:')
            self.stdout.write('-' * 30)
            for ticket in sla_results['warning_tickets']:
                time_remaining = ticket.get_time_remaining()
                self.stdout.write(
                    f"• {ticket.complaint.reference_number} - "
                    f"{ticket.complaint.title} - "
                    f"{time_remaining.days}d {time_remaining.seconds//3600}h remaining"
                )

    def escalate_breached_tickets(self, breached_tickets):
        """Automatically escalate breached tickets."""
        escalated_count = 0
        
        for ticket in breached_tickets:
            try:
                # Only escalate if not already escalated
                if ticket.complaint.status != 'escalated':
                    ai_ticket_manager.escalate_ticket(ticket)
                    escalated_count += 1
                    
                    self.stdout.write(
                        self.style.WARNING(
                            f'Escalated ticket {ticket.complaint.reference_number}'
                        )
                    )
                    
            except Exception as e:
                logger.error(f'Error escalating ticket {ticket.id}: {e}')
                self.stdout.write(
                    self.style.ERROR(
                        f'Error escalating ticket {ticket.complaint.reference_number}: {e}'
                    )
                )
        
        if escalated_count > 0:
            self.stdout.write(
                self.style.SUCCESS(
                    f'Successfully escalated {escalated_count} tickets.'
                )
            )

    def send_sla_notifications(self, sla_results):
        """Send notifications for SLA breaches and warnings."""
        # Send notifications for breached tickets
        for ticket in sla_results['breached_tickets']:
            try:
                notification_manager.send_sla_breach_notification(ticket)
                self.stdout.write(
                    f'SLA breach notification sent for {ticket.complaint.reference_number}'
                )
            except Exception as e:
                logger.error(f'Error sending SLA breach notification: {e}')
        
        # Send warnings for critical tickets
        critical_tickets = [t for t in sla_results['warning_tickets'] 
                          if t.get_sla_status() == 'critical']
        
        for ticket in critical_tickets:
            try:
                # Send warning notification
                self.send_critical_warning_notification(ticket)
                self.stdout.write(
                    f'Critical warning sent for {ticket.complaint.reference_number}'
                )
            except Exception as e:
                logger.error(f'Error sending critical warning: {e}')

    def send_critical_warning_notification(self, ticket):
        """Send critical warning notification."""
        try:
            from django.core.mail import send_mail
            from django.conf import settings
            
            subject = f'CRITICAL: SLA Approaching - {ticket.complaint.reference_number}'
            
            message = f"""
            CRITICAL SLA WARNING
            
            Ticket {ticket.complaint.reference_number} is approaching SLA breach.
            
            Details:
            - Title: {ticket.complaint.title}
            - Priority: {ticket.complaint.get_priority_display()}
            - Assigned Agent: {ticket.assigned_agent.get_full_name() if ticket.assigned_agent else 'Unassigned'}
            - Time Remaining: {ticket.get_time_remaining()}
            
            Please take immediate action to prevent SLA breach.
            """
            
            # Send to assigned agent
            if ticket.assigned_agent and ticket.assigned_agent.email:
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[ticket.assigned_agent.email],
                    fail_silently=False,
                )
            
            # Send to all admins
            from users.models import User
            admin_users = User.objects.filter(is_staff=True, is_active=True)
            admin_emails = [admin.email for admin in admin_users if admin.email]
            
            if admin_emails:
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=admin_emails,
                    fail_silently=False,
                )
                
        except Exception as e:
            logger.error(f'Error sending critical warning notification: {e}')
