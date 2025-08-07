from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from django.urls import reverse_lazy
from django.db.models import Q
from django.core.paginator import Paginator
from django.utils import timezone
import json
import logging

from .models import Complaint, Ticket, ComplaintUpdate, ComplaintResponse
from .forms import ComplaintForm, TicketUpdateForm, ComplaintStatusUpdateForm, ComplaintSearchForm, ComplaintResponseForm
from .email_utils import send_test_email

logger = logging.getLogger(__name__)

def home_view(request):
    """Home page view - no sensitive data for non-authenticated users."""
    if request.user.is_authenticated:
        if request.user.is_staff:
            # Admin sees all complaints
            all_complaints = Complaint.objects.all()
            context = {
                'total_complaints': all_complaints.count(),
                'resolved_complaints': all_complaints.filter(status='resolved').count(),
                'pending_complaints': all_complaints.exclude(status='resolved').count(),
                'escalated_complaints': all_complaints.filter(status='escalated').count(),
                'is_authenticated': True,
            }
        else:
            # Regular users see only their own complaints
            user_complaints = Complaint.objects.filter(user=request.user)
            context = {
                'total_complaints': user_complaints.count(),
                'resolved_complaints': user_complaints.filter(status='resolved').count(),
                'pending_complaints': user_complaints.exclude(status='resolved').count(),
                'is_authenticated': True,
            }
    else:
        # No sensitive data for non-authenticated users
        context = {
            'is_authenticated': False,
        }
    return render(request, 'tickets/home.html', context)

@login_required
def complaint_list_view(request):
    """List all complaints for the current user."""
    # Ensure user can only see their own complaints
    complaints = Complaint.objects.filter(user=request.user)
    
    # Search and filter
    form = ComplaintSearchForm(request.GET)
    if form.is_valid():
        search = form.cleaned_data.get('search')
        status = form.cleaned_data.get('status')
        category = form.cleaned_data.get('category')
        priority = form.cleaned_data.get('priority')
        
        if search:
            complaints = complaints.filter(
                Q(title__icontains=search) | 
                Q(message__icontains=search) | 
                Q(reference_number__icontains=search)
            )
        if status:
            complaints = complaints.filter(status=status)
        if category:
            complaints = complaints.filter(category=category)
        if priority:
            complaints = complaints.filter(priority=priority)
    
    # Pagination
    paginator = Paginator(complaints, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'complaints': page_obj,
        'form': form,
    }
    return render(request, 'tickets/complaint_list.html', context)

@login_required
def admin_complaint_list_view(request):
    """Admin view to list all complaints."""
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('tickets:complaint_list')
    
    # Show all complaints for admin
    complaints = Complaint.objects.all().select_related('user', 'ticket')
    
    # Search and filter
    form = ComplaintSearchForm(request.GET)
    if form.is_valid():
        search = form.cleaned_data.get('search')
        status = form.cleaned_data.get('status')
        category = form.cleaned_data.get('category')
        priority = form.cleaned_data.get('priority')
        
        if search:
            complaints = complaints.filter(
                Q(title__icontains=search) | 
                Q(message__icontains=search) | 
                Q(reference_number__icontains=search) |
                Q(user__username__icontains=search) |
                Q(user__email__icontains=search)
            )
        if status:
            complaints = complaints.filter(status=status)
        if category:
            complaints = complaints.filter(category=category)
        if priority:
            complaints = complaints.filter(priority=priority)
    
    # Pagination
    paginator = Paginator(complaints, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'complaints': page_obj,
        'form': form,
        'is_admin': True,
        'status_choices': Complaint.STATUS_CHOICES,
        'category_choices': Complaint.CATEGORY_CHOICES,
        'priority_choices': Complaint.PRIORITY_CHOICES,
    }
    response = render(request, 'dashboard/admin_complaints_list.html', context)
    response.context_data = context
    return response

@login_required
def complaint_detail_view(request, complaint_id):
    """Detail view for a specific complaint - only for the complaint owner."""
    complaint = get_object_or_404(Complaint, id=complaint_id, user=request.user)
    
    # Temporarily disable responses until migration is complete
    # responses = complaint.responses.filter(is_public=True).order_by('created_at')
    responses = []
    
    context = {
        'complaint': complaint,
        'responses': responses,
    }
    return render(request, 'tickets/complaint_detail.html', context)

@login_required
def admin_complaint_detail_view(request, complaint_id):
    """Admin detail view for any complaint."""
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('tickets:complaint_list')
    
    complaint = get_object_or_404(Complaint, id=complaint_id)
    
    # Temporarily disable responses until migration is complete
    # responses = complaint.responses.all().order_by('created_at')
    responses = []
    
    # Handle status update
    if request.method == 'POST':
        status_form = ComplaintStatusUpdateForm(request.POST)
        if status_form.is_valid():
            old_status = complaint.status
            new_status = status_form.cleaned_data['status']
            message = status_form.cleaned_data['message']
            
            complaint.status = new_status
            complaint.save()
            
            # Create update record
            ComplaintUpdate.objects.create(
                complaint=complaint,
                status=new_status,
                message=message
            )
            
            messages.success(request, f'Complaint status updated to {complaint.get_status_display()}')
            return redirect('tickets:admin_complaint_detail', complaint_id=complaint.id)
    else:
        status_form = ComplaintStatusUpdateForm()
    
    context = {
        'complaint': complaint,
        'responses': responses,
        'status_form': status_form,
        'is_admin': True,
    }
    return render(request, 'tickets/admin_complaint_detail.html', context)

@login_required
def complaint_create_view(request):
    """Create a new complaint. Gemini processing is handled by Django signals."""
    if request.method == 'POST':
        form = ComplaintForm(request.POST, request.FILES)
        if form.is_valid():
            complaint = form.save(commit=False)
            complaint.user = request.user
            
            # Save the complaint - Gemini processing will be triggered by signals
            complaint.save()
            
            messages.success(request, f'Complaint submitted successfully! Reference: {complaint.reference_number}')
            messages.info(request, 'Our AI assistant is analyzing your complaint. You will receive a response shortly.')
            return redirect('tickets:complaint_detail', complaint_id=complaint.id)
    else:
        form = ComplaintForm()
    
    context = {'form': form}
    return render(request, 'tickets/complaint_form.html', context)

@login_required
def complaint_delete_view(request, complaint_id):
    """Delete a complaint (only for the complaint owner)."""
    complaint = get_object_or_404(Complaint, id=complaint_id, user=request.user)
    
    if request.method == 'POST':
        # Check if complaint can be deleted (not resolved or in progress)
        if complaint.status in ['resolved', 'in_progress']:
            messages.error(request, 'Cannot delete complaints that are resolved or in progress.')
            return redirect('tickets:complaint_detail', complaint_id=complaint.id)
        
        # Delete the complaint
        complaint.delete()
        messages.success(request, 'Complaint deleted successfully!')
        return redirect('tickets:complaint_list')
    
    context = {'complaint': complaint}
    return render(request, 'tickets/complaint_delete_confirm.html', context)

@login_required
def admin_response_view(request, complaint_id):
    """Admin view to respond to a complaint."""
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('tickets:complaint_list')
    
    complaint = get_object_or_404(Complaint, id=complaint_id)
    
    if request.method == 'POST':
        form = ComplaintResponseForm(request.POST)
        if form.is_valid():
            # Create AdminResponse object manually since form is not ModelForm
            from .models import AdminResponse
            response = AdminResponse.objects.create(
                complaint=complaint,
                admin=request.user,
                response_text=form.cleaned_data['message'],
                is_solution=form.cleaned_data.get('is_solution', True),
                is_internal_note=form.cleaned_data.get('is_internal_note', False)
            )
            
            # Update complaint status if this is a solution
            if form.cleaned_data.get('is_solution', True):
                complaint.status = 'resolved'
                complaint.resolved_at = timezone.now()
                complaint.responded_by = request.user
                complaint.responded_at = timezone.now()
                if complaint.created_at:
                    complaint.resolution_time = complaint.resolved_at - complaint.created_at
                complaint.save()
            
            messages.success(request, 'Response submitted successfully!')
            return redirect('tickets:admin_complaint_detail', complaint_id=complaint.id)
    else:
        form = ComplaintResponseForm()
    
    context = {
        'complaint': complaint,
        'form': form,
    }
    return render(request, 'tickets/admin_response.html', context)

@login_required
def ticket_update_view(request, ticket_id):
    """Update ticket assignment."""
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('tickets:complaint_list')
    
    ticket = get_object_or_404(Ticket, id=ticket_id)
    
    if request.method == 'POST':
        form = TicketUpdateForm(request.POST, instance=ticket)
        if form.is_valid():
            form.save()
            messages.success(request, 'Ticket updated successfully!')
            return redirect('tickets:admin_complaint_detail', complaint_id=ticket.complaint.id)
    else:
        form = TicketUpdateForm(instance=ticket)
    
    context = {
        'ticket': ticket,
        'form': form,
    }
    return render(request, 'tickets/ticket_update.html', context)

def complaint_status_view(request):
    """Search for complaint status by reference number - no authentication required."""
    reference_number = request.GET.get('reference_number', '')
    complaint = None
    responses = None
    
    if reference_number:
        try:
            complaint = Complaint.objects.get(reference_number=reference_number.upper())
            # Get responses for this complaint
            responses = ComplaintResponse.objects.filter(complaint=complaint, is_public=True).order_by('-created_at')
        except Complaint.DoesNotExist:
            messages.error(request, 'Complaint not found with the provided reference number.')
    
    context = {
        'complaint': complaint,
        'responses': responses,
        'reference_number': reference_number,
    }
    return render(request, 'tickets/status.html', context)

@csrf_exempt
def chatbot_webhook(request):
    """Webhook for chatbot integration."""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            message = data.get('message', '')
            user_id = data.get('user_id')
            
            # Simple chatbot logic (OpenRouter AI integration)
            response = {
                'message': f'Thank you for your message: "{message}". Our team will review it shortly.',
                'status': 'received'
            }
            
            return JsonResponse(response)
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

def complaint_status_api(request, reference_number):
    """API endpoint for complaint status - no authentication required."""
    try:
        complaint = Complaint.objects.get(reference_number=reference_number.upper())
        data = {
            'reference_number': complaint.reference_number,
            'status': complaint.status,
            'title': complaint.title,
            'created_at': complaint.created_at.isoformat(),
        }
        return JsonResponse(data)
    except Complaint.DoesNotExist:
        return JsonResponse({'error': 'Complaint not found'}, status=404)

@login_required
@require_http_methods(["POST"])
def ai_feedback_view(request, complaint_id):
    """Handle user feedback on AI response."""
    logger.info(f"AI feedback view called for complaint {complaint_id} by user {request.user.username}")
    
    try:
        # Log request details
        logger.info(f"Request method: {request.method}")
        logger.info(f"Request user: {request.user.username}")
        logger.info(f"Request user is authenticated: {request.user.is_authenticated}")
        logger.info(f"Request body: {request.body}")
        
        complaint = get_object_or_404(Complaint, id=complaint_id, user=request.user)
        logger.info(f"Found complaint: {complaint.reference_number}, status: {complaint.status}")
        
        # Check if complaint is in AI processing state
        if complaint.status != 'ai_processing':
            logger.warning(f"Complaint {complaint.reference_number} is not in ai_processing state. Current status: {complaint.status}")
            return JsonResponse({
                'success': False,
                'error': f'Complaint is not in AI processing state. Current status: {complaint.get_status_display()}'
            }, status=400)
        
        data = json.loads(request.body)
        user_satisfied = data.get('satisfied', False)
        logger.info(f"User satisfaction: {user_satisfied}")
        
        # Process feedback using Gemini handler
        from .gemini_handler import gemini_handler
        result = gemini_handler.process_user_satisfaction(complaint, user_satisfied)
        logger.info(f"Gemini handler result: {result}")
        
        if result['success']:
            return JsonResponse({
                'success': True,
                'message': result['message'],
                'status': result['status']
            })
        else:
            return JsonResponse({
                'success': False,
                'error': result['message']
            }, status=500)
            
    except Complaint.DoesNotExist:
        logger.error(f"Complaint {complaint_id} not found for user {request.user.username}")
        return JsonResponse({
            'success': False,
            'error': 'Complaint not found'
        }, status=404)
    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error: {e}")
        return JsonResponse({
            'success': False,
            'error': f'Invalid JSON format: {str(e)}'
        }, status=400)
    except Exception as e:
        logger.error(f"Error processing AI feedback: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return JsonResponse({
            'success': False,
            'error': f'Internal server error: {str(e)}'
        }, status=500)

def send_test_email_view(request):
    """Test email functionality to verify SMTP configuration."""
    if request.method == 'POST':
        try:
            # Get email from form or use default
            recipient_email = request.POST.get('email', 'admin@example.com')
            
            # Send test email
            success = send_test_email(recipient_email)
            
            if success:
                messages.success(request, f'Test email sent successfully to {recipient_email}')
            else:
                messages.error(request, f'Failed to send test email to {recipient_email}')
                
        except Exception as e:
            messages.error(request, f'Error sending test email: {str(e)}')
            logger.error(f"Error in send_test_email_view: {str(e)}")
    
    return render(request, 'tickets/test_email.html')
