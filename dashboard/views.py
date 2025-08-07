import json
import logging
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import get_user_model
from django.db.models import Count, Avg, Q, Sum
from django.utils import timezone
from datetime import timedelta, datetime
from django.core.paginator import Paginator

from tickets.models import Complaint, Ticket, Notification, TicketResponseLog
from tickets.gemini_handler import gemini_handler
from tickets.ai_assistant import ai_assistant

User = get_user_model()
logger = logging.getLogger(__name__)

def is_admin(user):
    """Check if user is admin."""
    return user.is_staff or user.is_superuser

@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    """
    Main admin dashboard with comprehensive analytics and ticket management.
    """
    try:
        # Get analytics data
        analytics_data = ai_assistant.get_analytics_data()
        
        # Get recent complaints (all complaints, not just escalated)
        recent_complaints = Complaint.objects.all().order_by('-created_at')[:10]
        
        # Get pending admin complaints (all pending, not just escalated)
        pending_complaints = Complaint.objects.filter(
            status='pending_admin'
        ).order_by('-created_at')
        
        # Get agent performance
        agents = User.objects.filter(is_staff=True, is_active=True).exclude(is_superuser=True)
        agent_stats = []
        
        for agent in agents:
            assigned_tickets = Ticket.objects.filter(assigned_agent=agent)
            resolved_tickets = assigned_tickets.filter(status='resolved')
            
            agent_stats.append({
                'agent': agent,
                'total_assigned': assigned_tickets.count(),
                'resolved': resolved_tickets.count(),
                'pending': assigned_tickets.filter(status__in=['open', 'in_progress']).count(),
                'avg_resolution_time': resolved_tickets.aggregate(
                    avg_time=Avg('resolution_time')
                )['avg_time'] or timedelta(0)
            })
        
        # Get AI performance metrics
        ai_analytics = gemini_handler.get_ai_analytics()
        
        # Get recent notifications
        recent_notifications = Notification.objects.filter(
            recipient=request.user,
            is_read=False
        ).order_by('-created_at')[:5]
        
        # Get complaints by category and priority
        complaints_by_category = Complaint.objects.all().order_by('-created_at')[:10]
        complaints_by_priority = Complaint.objects.all().order_by('-created_at')[:10]
        
        # Get category and priority statistics
        category_stats = Complaint.objects.values('category').annotate(
            count=Count('id')
        ).order_by('-count')
        
        priority_stats = Complaint.objects.values('priority').annotate(
            count=Count('id')
        ).order_by('-count')
        
        context = {
            'analytics': analytics_data,
            'recent_complaints': recent_complaints,
            'pending_complaints': pending_complaints,
            'agent_stats': agent_stats,
            'ai_analytics': ai_analytics,
            'recent_notifications': recent_notifications,
            'total_pending': pending_complaints.count(),
            'total_escalated': Complaint.objects.filter(escalated_to_admin=True).count(),
            'bot_resolved': Complaint.objects.filter(resolved_by_bot=True).count(),
            'human_resolved': Complaint.objects.filter(status='resolved', resolved_by_bot=False).count(),
            # Add the missing variables for the template
            'total_users': User.objects.count(),
            'new_complaints': Complaint.objects.filter(status='new').count(),
            'resolved_complaints': Complaint.objects.filter(status__in=['resolved', 'resolved_by_bot']).count(),
            'pending_complaints_count': pending_complaints.count(),
            # Add category and priority data
            'complaints_by_category': complaints_by_category,
            'complaints_by_priority': complaints_by_priority,
            'category_stats': category_stats,
            'priority_stats': priority_stats
        }
        
        return render(request, 'dashboard/admin_dashboard.html', context)
        
    except Exception as e:
        logger.error(f"Error in admin_dashboard: {str(e)}")
        return render(request, 'dashboard/admin_dashboard.html', {
            'error': 'Error loading dashboard data'
        })

@login_required
@user_passes_test(is_admin)
def admin_analytics(request):
    """
    Detailed analytics page with charts and metrics.
    """
    try:
        # Get date range from request
        days = int(request.GET.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)
        
        # Filter complaints by date range
        complaints = Complaint.objects.filter(created_at__gte=start_date)
        
        # Category distribution
        category_stats = complaints.values('category').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Priority distribution
        priority_stats = complaints.values('priority').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Status distribution
        status_stats = complaints.values('status').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Daily complaint trends
        daily_trends = complaints.extra(
            select={'day': 'date(created_at)'}
        ).values('day').annotate(
            count=Count('id')
        ).order_by('day')
        
        # Agent performance
        agent_performance = Ticket.objects.filter(
            assigned_agent__isnull=False,
            created_at__gte=start_date
        ).values('assigned_agent__username').annotate(
            total_assigned=Count('id'),
            resolved=Count('id', filter=Q(status='resolved')),
            avg_resolution_time=Avg('resolution_time')
        ).order_by('-resolved')
        
        # AI performance over time
        ai_performance = complaints.filter(
            ai_processed_at__isnull=False
        ).extra(
            select={'day': 'date(ai_processed_at)'}
        ).values('day').annotate(
            total_processed=Count('id'),
            bot_resolved=Count('id', filter=Q(resolved_by_bot=True)),
            escalated=Count('id', filter=Q(escalated_to_admin=True))
        ).order_by('day')
        
        # SLA compliance
        total_complaints = complaints.count()
        sla_breached_count = complaints.filter(sla_breached=True).count()
        sla_compliant_count = total_complaints - sla_breached_count
        
        sla_stats = {
            'total': total_complaints,
            'sla_breached': sla_breached_count,
            'sla_compliant': sla_compliant_count
        }
        
        if sla_stats['total'] > 0:
            sla_compliance_rate = (sla_stats['sla_compliant'] / sla_stats['total']) * 100
        else:
            sla_compliance_rate = 100
        
        # Calculate additional metrics
        total_complaints = complaints.count()
        resolved_complaints = complaints.filter(status__in=['resolved', 'resolved_by_bot']).count()
        ai_processed = complaints.filter(ai_processed_at__isnull=False).count()
        ai_resolved = complaints.filter(resolved_by_bot=True).count()
        ai_escalated = complaints.filter(escalated_to_admin=True).count()
        
        # Calculate AI success rate
        if ai_processed > 0:
            ai_success_rate = (ai_resolved / ai_processed) * 100
        else:
            ai_success_rate = 0
        
        # Calculate average resolution time
        resolved_with_time = complaints.filter(
            status__in=['resolved', 'resolved_by_bot'],
            resolution_time__isnull=False
        )
        if resolved_with_time.exists():
            avg_resolution_time = resolved_with_time.aggregate(
                avg_time=Avg('resolution_time')
            )['avg_time'].total_seconds() / 3600  # Convert to hours
        else:
            avg_resolution_time = None
        
        # Time-based statistics
        today = timezone.now().date()
        week_start = today - timedelta(days=today.weekday())
        month_start = today.replace(day=1)
        
        complaints_today = complaints.filter(created_at__date=today).count()
        complaints_week = complaints.filter(created_at__date__gte=week_start).count()
        complaints_month = complaints.filter(created_at__date__gte=month_start).count()
        
        # Agent statistics
        agent_stats = list(agent_performance)
        
        # AI confidence statistics
        ai_confidence_complaints = complaints.filter(ai_confidence__isnull=False)
        if ai_confidence_complaints.exists():
            high_confidence = ai_confidence_complaints.filter(ai_confidence__gte=0.8).count()
            medium_confidence = ai_confidence_complaints.filter(
                ai_confidence__gte=0.6, ai_confidence__lt=0.8
            ).count()
            low_confidence = ai_confidence_complaints.filter(ai_confidence__lt=0.6).count()
            avg_confidence = ai_confidence_complaints.aggregate(
                avg_conf=Avg('ai_confidence')
            )['avg_conf'] * 100
        else:
            high_confidence = 0
            medium_confidence = 0
            low_confidence = 0
            avg_confidence = 0
        
        ai_confidence_stats = {
            'high_confidence': high_confidence,
            'medium_confidence': medium_confidence,
            'low_confidence': low_confidence,
            'avg_confidence': avg_confidence
        }
        
        context = {
            'days': days,
            'category_stats': list(category_stats),
            'priority_stats': list(priority_stats),
            'status_stats': list(status_stats),
            'daily_trends': list(daily_trends),
            'agent_performance': list(agent_performance),
            'ai_performance': list(ai_performance),
            'sla_stats': sla_stats,
            'sla_compliance_rate': sla_compliance_rate,
            'total_complaints': total_complaints,
            'resolved_complaints': resolved_complaints,
            'ai_processed': ai_processed,
            'ai_resolved': ai_resolved,
            'ai_escalated': ai_escalated,
            'ai_success_rate': ai_success_rate,
            'avg_resolution_time': avg_resolution_time,
            'complaints_today': complaints_today,
            'complaints_week': complaints_week,
            'complaints_month': complaints_month,
            'agent_stats': agent_stats,
            'ai_confidence_stats': ai_confidence_stats,
            'sla_breached': sla_breached_count
        }
        
        return render(request, 'dashboard/admin_analytics.html', context)
        
    except Exception as e:
        logger.error(f"Error in admin_analytics: {str(e)}")
        return render(request, 'dashboard/admin_analytics.html', {
            'error': 'Error loading analytics data'
        })

@login_required
@user_passes_test(is_admin)
def admin_tickets(request):
    """
    Ticket management page for admins.
    """
    try:
        # Get filter parameters
        status_filter = request.GET.get('status', '')
        category_filter = request.GET.get('category', '')
        priority_filter = request.GET.get('priority', '')
        assigned_filter = request.GET.get('assigned', '')
        
        # Base queryset - only escalated complaints
        complaints = Complaint.objects.filter(escalated_to_admin=True)
        
        # Apply filters
        if status_filter:
            complaints = complaints.filter(status=status_filter)
        if category_filter:
            complaints = complaints.filter(category=category_filter)
        if priority_filter:
            complaints = complaints.filter(priority=priority_filter)
        if assigned_filter:
            if assigned_filter == 'unassigned':
                complaints = complaints.filter(ticket__assigned_agent__isnull=True)
            else:
                complaints = complaints.filter(ticket__assigned_agent__username=assigned_filter)
        
        # Order by priority and creation date
        complaints = complaints.order_by('-priority', '-created_at')
        
        # Pagination
        paginator = Paginator(complaints, 20)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        
        # Get available agents for assignment
        agents = User.objects.filter(is_staff=True, is_active=True).exclude(is_superuser=True)
        
        # Get filter options
        status_choices = Complaint.STATUS_CHOICES
        category_choices = Complaint.CATEGORY_CHOICES
        priority_choices = Complaint.PRIORITY_CHOICES
        
        context = {
            'page_obj': page_obj,
            'agents': agents,
            'status_choices': status_choices,
            'category_choices': category_choices,
            'priority_choices': priority_choices,
            'current_filters': {
                'status': status_filter,
                'category': category_filter,
                'priority': priority_filter,
                'assigned': assigned_filter
            },
            'total_complaints': complaints.count(),
            'pending_count': complaints.filter(status='pending_admin').count(),
            'in_progress_count': complaints.filter(status='in_progress').count(),
            'resolved_count': complaints.filter(status__in=['resolved', 'resolved_by_bot']).count()
        }
        
        return render(request, 'dashboard/admin_tickets.html', context)
        
    except Exception as e:
        logger.error(f"Error in admin_tickets: {str(e)}")
        return render(request, 'dashboard/admin_tickets.html', {
            'error': 'Error loading tickets'
        })

@login_required
@user_passes_test(is_admin)
def assign_ticket(request, complaint_id):
    """
    Assign a ticket to an agent.
    """
    try:
        if request.method != 'POST':
            return JsonResponse({'success': False, 'error': 'POST method required'})
        
        complaint = get_object_or_404(Complaint, id=complaint_id, escalated_to_admin=True)
        data = json.loads(request.body)
        agent_id = data.get('agent_id')
        
        if not agent_id:
            return JsonResponse({'success': False, 'error': 'Agent ID required'})
        
        agent = get_object_or_404(User, id=agent_id, is_staff=True)
        
        # Get or create ticket
        ticket, created = Ticket.objects.get_or_create(
            complaint=complaint,
            defaults={
                'assigned_agent': agent,
                'status': 'in_progress',
                'assigned_at': timezone.now()
            }
        )
        
        if not created:
            ticket.assigned_agent = agent
            ticket.status = 'in_progress'
            ticket.assigned_at = timezone.now()
            ticket.save()
        
        # Update complaint status
        complaint.status = 'in_progress'
        complaint.save()
        
        # Create notification for agent
        ai_assistant.create_notification(
            user=agent,
            notification_type='ticket_assigned',
            title='New Ticket Assigned',
            message=f'You have been assigned complaint {complaint.reference_number}. Please review and respond.',
            complaint=complaint
        )
        
        # Create notification for user
        ai_assistant.create_notification(
            user=complaint.user,
            notification_type='ticket_assigned',
            title='Complaint Assigned',
            message=f'Your complaint {complaint.reference_number} has been assigned to our support team. You will receive an update shortly.',
            complaint=complaint
        )
        
        return JsonResponse({
            'success': True,
            'message': f'Ticket assigned to {agent.get_full_name() or agent.username}'
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON'})
    except Exception as e:
        logger.error(f"Error in assign_ticket: {str(e)}")
        return JsonResponse({'success': False, 'error': str(e)})

@login_required
@user_passes_test(is_admin)
def respond_to_complaint(request, complaint_id):
    """
    Admin response to a complaint.
    """
    try:
        if request.method != 'POST':
            return JsonResponse({'success': False, 'error': 'POST method required'})
        
        complaint = get_object_or_404(Complaint, id=complaint_id, escalated_to_admin=True)
        data = json.loads(request.body)
        response_text = data.get('response', '').strip()
        is_solution = data.get('is_solution', True)
        
        if not response_text:
            return JsonResponse({'success': False, 'error': 'Response text required'})
        
        # Create admin response
        from tickets.models import AdminResponse
        admin_response = AdminResponse.objects.create(
            complaint=complaint,
            admin=request.user,
            response_text=response_text,
            is_solution=is_solution
        )
        
        # Update complaint status if this is a solution
        if is_solution:
            complaint.status = 'resolved'
            complaint.resolved_at = timezone.now()
            complaint.responded_by = request.user
            complaint.responded_at = timezone.now()
            if complaint.created_at:
                complaint.resolution_time = complaint.resolved_at - complaint.created_at
            complaint.save()
            
            # Update ticket
            if hasattr(complaint, 'ticket'):
                ticket = complaint.ticket
                ticket.status = 'resolved'
                ticket.resolved_at = timezone.now()
                ticket.resolved_by_human = True
                if complaint.created_at:
                    ticket.resolution_time = ticket.resolved_at - complaint.created_at
                ticket.save()
        
        # Create notification for user
        ai_assistant.create_notification(
            user=complaint.user,
            notification_type='admin_response',
            title='Response from Support Team',
            message=f'You have received a response for your complaint {complaint.reference_number}.',
            complaint=complaint
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Response sent successfully',
            'is_solution': is_solution
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON'})
    except Exception as e:
        logger.error(f"Error in respond_to_complaint: {str(e)}")
        return JsonResponse({'success': False, 'error': str(e)})

@login_required
@user_passes_test(is_admin)
def ai_suggestions(request, complaint_id):
    """
    Get AI suggestions for complaint handling.
    """
    try:
        complaint = get_object_or_404(Complaint, id=complaint_id, escalated_to_admin=True)
        
        # Get AI suggestions
        agent_suggestion = ai_assistant.suggest_agent_assignment(complaint)
        escalation_check = ai_assistant.check_escalation_needs(complaint)
        
        # Get similar complaints for reference
        similar_complaints = Complaint.objects.filter(
            category=complaint.category,
            priority=complaint.priority,
            status__in=['resolved', 'resolved_by_bot']
        ).exclude(id=complaint.id).order_by('-created_at')[:3]
        
        suggestions = {
            'agent_suggestion': agent_suggestion,
            'escalation_check': escalation_check,
            'similar_complaints': [
                {
                    'id': c.id,
                    'reference_number': c.reference_number,
                    'title': c.title,
                    'ai_response': c.ai_response,
                    'resolved_by_bot': c.resolved_by_bot,
                    'resolution_time': c.resolution_time
                }
                for c in similar_complaints
            ]
        }
        
        return JsonResponse({
            'success': True,
            'suggestions': suggestions
        })
        
    except Exception as e:
        logger.error(f"Error in ai_suggestions: {str(e)}")
        return JsonResponse({'success': False, 'error': str(e)})

@login_required
@user_passes_test(is_admin)
def notifications_view(request):
    """
    Admin notifications page.
    """
    try:
        notifications = Notification.objects.filter(
            recipient=request.user
        ).order_by('-created_at')
        
        # Mark notifications as read
        unread_notifications = notifications.filter(is_read=False)
        unread_notifications.update(is_read=True)
        
        # Pagination
        paginator = Paginator(notifications, 20)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        
        context = {
            'page_obj': page_obj,
            'total_notifications': notifications.count(),
            'unread_count': unread_notifications.count()
        }
        
        return render(request, 'dashboard/admin_notifications.html', context)
        
    except Exception as e:
        logger.error(f"Error in notifications_view: {str(e)}")
        return render(request, 'dashboard/admin_notifications.html', {
            'error': 'Error loading notifications'
        })

@login_required
@user_passes_test(is_admin)
def export_analytics(request):
    """
    Export analytics data as JSON.
    """
    try:
        days = int(request.GET.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)
        
        complaints = Complaint.objects.filter(created_at__gte=start_date)
        
        # Prepare export data
        export_data = {
            'export_date': timezone.now().isoformat(),
            'date_range': {
                'start': start_date.isoformat(),
                'end': timezone.now().isoformat(),
                'days': days
            },
            'summary': {
                'total_complaints': complaints.count(),
                'resolved_complaints': complaints.filter(status__in=['resolved', 'resolved_by_bot']).count(),
                'bot_resolved': complaints.filter(resolved_by_bot=True).count(),
                'escalated': complaints.filter(escalated_to_admin=True).count(),
                'sla_breached': complaints.filter(sla_breached=True).count()
            },
            'category_distribution': list(complaints.values('category').annotate(count=Count('id'))),
            'priority_distribution': list(complaints.values('priority').annotate(count=Count('id'))),
            'status_distribution': list(complaints.values('status').annotate(count=Count('id'))),
            'ai_performance': gemini_handler.get_ai_analytics()
        }
        
        response = JsonResponse(export_data)
        response['Content-Disposition'] = f'attachment; filename="analytics_export_{timezone.now().strftime("%Y%m%d")}.json"'
        return response
        
    except Exception as e:
        logger.error(f"Error in export_analytics: {str(e)}")
        return JsonResponse({'error': 'Error exporting analytics'}, status=500)

@login_required
@user_passes_test(is_admin)
def drill_down_users(request):
    """
    Display list of all users when clicking on 'Total Users' statistic.
    """
    try:
        users = User.objects.all().order_by('-date_joined')
        
        # Pagination
        paginator = Paginator(users, 20)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        
        context = {
            'page_obj': page_obj,
            'total_users': users.count(),
            'active_users': users.filter(is_active=True).count(),
            'staff_users': users.filter(is_staff=True).count(),
        }
        
        return render(request, 'dashboard/drill_down_users.html', context)
        
    except Exception as e:
        logger.error(f"Error in drill_down_users: {str(e)}")
        return render(request, 'dashboard/drill_down_users.html', {
            'error': 'Error loading users data'
        })

@login_required
@user_passes_test(is_admin)
def drill_down_new_complaints(request):
    """
    Display list of new complaints when clicking on 'New Complaints' statistic.
    """
    try:
        new_complaints = Complaint.objects.filter(status='new').order_by('-created_at')
        
        # Pagination
        paginator = Paginator(new_complaints, 20)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        
        context = {
            'page_obj': page_obj,
            'total_new': new_complaints.count(),
            'today_new': new_complaints.filter(created_at__date=timezone.now().date()).count(),
            'week_new': new_complaints.filter(created_at__gte=timezone.now() - timedelta(days=7)).count(),
        }
        
        return render(request, 'dashboard/drill_down_new_complaints.html', context)
        
    except Exception as e:
        logger.error(f"Error in drill_down_new_complaints: {str(e)}")
        return render(request, 'dashboard/drill_down_new_complaints.html', {
            'error': 'Error loading new complaints data'
        })

@login_required
@user_passes_test(is_admin)
def drill_down_pending_complaints(request):
    """
    Display list of pending complaints when clicking on 'Pending' statistic.
    """
    try:
        pending_complaints = Complaint.objects.filter(status='pending_admin').order_by('-created_at')
        
        # Pagination
        paginator = Paginator(pending_complaints, 20)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        
        context = {
            'page_obj': page_obj,
            'total_pending': pending_complaints.count(),
            'urgent_pending': pending_complaints.filter(priority='urgent').count(),
            'high_pending': pending_complaints.filter(priority='high').count(),
            'escalated_pending': pending_complaints.filter(escalated_to_admin=True).count(),
        }
        
        return render(request, 'dashboard/drill_down_pending_complaints.html', context)
        
    except Exception as e:
        logger.error(f"Error in drill_down_pending_complaints: {str(e)}")
        return render(request, 'dashboard/drill_down_pending_complaints.html', {
            'error': 'Error loading pending complaints data'
        })

@login_required
@user_passes_test(is_admin)
def drill_down_resolved_complaints(request):
    """
    Display list of resolved complaints when clicking on 'Resolved' statistic.
    """
    try:
        resolved_complaints = Complaint.objects.filter(
            status__in=['resolved', 'resolved_by_bot']
        ).order_by('-resolved_at')
        
        # Pagination
        paginator = Paginator(resolved_complaints, 20)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        
        context = {
            'page_obj': page_obj,
            'total_resolved': resolved_complaints.count(),
            'bot_resolved': resolved_complaints.filter(status='resolved_by_bot').count(),
            'human_resolved': resolved_complaints.filter(status='resolved').count(),
            'today_resolved': resolved_complaints.filter(
                resolved_at__date=timezone.now().date()
            ).count(),
            'week_resolved': resolved_complaints.filter(
                resolved_at__gte=timezone.now() - timedelta(days=7)
            ).count(),
        }
        
        return render(request, 'dashboard/drill_down_resolved_complaints.html', context)
        
    except Exception as e:
        logger.error(f"Error in drill_down_resolved_complaints: {str(e)}")
        return render(request, 'dashboard/drill_down_resolved_complaints.html', {
            'error': 'Error loading resolved complaints data'
        })
