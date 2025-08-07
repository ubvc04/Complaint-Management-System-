import json
import logging
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.utils import timezone

from tickets.models import Complaint
from tickets.gemini_handler import gemini_handler
from tickets.ai_assistant import ai_assistant

User = get_user_model()
logger = logging.getLogger(__name__)

@login_required
def chatbot_view(request):
    """
    Main chatbot interface view.
    Only accessible to regular users (not admins).
    """
    if request.user.is_staff or request.user.is_superuser:
        return JsonResponse({
            'error': 'Admins cannot access the chatbot interface'
        }, status=403)
    
    # Get user's recent complaints for context
    recent_complaints = Complaint.objects.filter(
        user=request.user
    ).order_by('-created_at')[:5]
    
    context = {
        'recent_complaints': recent_complaints,
        'user': request.user
    }
    
    return render(request, 'chatbot/chatbot.html', context)

@login_required
@require_http_methods(["POST"])
def chatbot_message(request):
    """
    Handle chatbot messages and provide AI responses.
    """
    try:
        if request.user.is_staff or request.user.is_superuser:
            return JsonResponse({
                'success': False,
                'error': 'Admins cannot use the chatbot'
            }, status=403)
        
        data = json.loads(request.body)
        user_message = data.get('message', '').strip()
        complaint_id = data.get('complaint_id')
        
        if not user_message:
            return JsonResponse({
                'success': False,
                'error': 'Message cannot be empty'
            }, status=400)
        
        # Get complaint if specified
        complaint = None
        if complaint_id:
            try:
                complaint = get_object_or_404(Complaint, id=complaint_id, user=request.user)
            except:
                return JsonResponse({
                    'success': False,
                    'error': 'Invalid complaint ID'
                }, status=400)
        
        # Process message with Gemini AI
        result = gemini_handler.handle_chatbot_interaction(
            user_input=user_message,
            user=request.user,
            complaint=complaint
        )
        
        if result['success']:
            return JsonResponse({
                'success': True,
                'response': result['response'],
                'action_type': result.get('action_type', 'general'),
                'confidence': result.get('confidence', 0.0),
                'timestamp': timezone.now().isoformat()
            })
        else:
            return JsonResponse({
                'success': False,
                'error': result.get('error', 'Unknown error occurred')
            }, status=500)
            
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON format'
        }, status=400)
    except Exception as e:
        logger.error(f"Error in chatbot_message: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Internal server error'
        }, status=500)

@login_required
@require_http_methods(["POST"])
def submit_complaint_via_chatbot(request):
    """
    Submit a new complaint through the chatbot interface.
    """
    try:
        if request.user.is_staff or request.user.is_superuser:
            return JsonResponse({
                'success': False,
                'error': 'Admins cannot submit complaints'
            }, status=403)
        
        data = json.loads(request.body)
        title = data.get('title', '').strip()
        message = data.get('message', '').strip()
        category = data.get('category', 'general')
        priority = data.get('priority', 'medium')
        
        if not title or not message:
            return JsonResponse({
                'success': False,
                'error': 'Title and message are required'
            }, status=400)
        
        # Create the complaint
        complaint = Complaint.objects.create(
            user=request.user,
            title=title,
            message=message,
            category=category,
            priority=priority,
            status='registered'
        )
        
        # Process with AI
        ai_result = gemini_handler.process_complaint(complaint)
        
        if ai_result['success']:
            return JsonResponse({
                'success': True,
                'complaint_id': complaint.id,
                'reference_number': complaint.reference_number,
                'status': ai_result['status'],
                'message': ai_result['message'],
                'ai_response': ai_result.get('solution', ''),
                'needs_feedback': ai_result['status'] == 'ai_processing'
            })
        else:
            return JsonResponse({
                'success': False,
                'error': ai_result.get('message', 'Error processing complaint')
            }, status=500)
            
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON format'
        }, status=400)
    except Exception as e:
        logger.error(f"Error in submit_complaint_via_chatbot: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Internal server error'
        }, status=500)

@login_required
@require_http_methods(["GET"])
def get_complaint_status(request, complaint_id):
    """
    Get status of a specific complaint.
    """
    try:
        complaint = get_object_or_404(Complaint, id=complaint_id, user=request.user)
        
        return JsonResponse({
            'success': True,
            'complaint': {
                'id': complaint.id,
                'reference_number': complaint.reference_number,
                'title': complaint.title,
                'status': complaint.status,
                'status_display': complaint.get_status_display(),
                'category': complaint.category,
                'priority': complaint.priority,
                'created_at': complaint.created_at.isoformat(),
                'ai_response': complaint.ai_response,
                'ai_confidence': complaint.ai_confidence,
                'resolved_by_bot': complaint.resolved_by_bot,
                'escalated_to_admin': complaint.escalated_to_admin,
                'user_satisfied': complaint.user_satisfied,
                'needs_feedback': complaint.status == 'ai_processing'
            }
        })
        
    except Exception as e:
        logger.error(f"Error in get_complaint_status: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Error retrieving complaint status'
        }, status=500)

@login_required
@require_http_methods(["GET"])
def get_user_complaints(request):
    """
    Get list of user's complaints for chatbot context.
    """
    try:
        complaints = Complaint.objects.filter(
            user=request.user
        ).order_by('-created_at')[:10]
        
        complaint_list = []
        for complaint in complaints:
            complaint_list.append({
                'id': complaint.id,
                'reference_number': complaint.reference_number,
                'title': complaint.title,
                'status': complaint.status,
                'status_display': complaint.get_status_display(),
                'category': complaint.category,
                'priority': complaint.priority,
                'created_at': complaint.created_at.isoformat(),
                'ai_response': complaint.ai_response,
                'resolved_by_bot': complaint.resolved_by_bot,
                'needs_feedback': complaint.status == 'ai_processing'
            })
        
        return JsonResponse({
            'success': True,
            'complaints': complaint_list
        })
        
    except Exception as e:
        logger.error(f"Error in get_user_complaints: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Error retrieving complaints'
        }, status=500)

@login_required
@require_http_methods(["POST"])
def chatbot_feedback(request, complaint_id):
    """
    Handle user feedback on AI solution through chatbot.
    """
    try:
        complaint = get_object_or_404(Complaint, id=complaint_id, user=request.user)
        
        if complaint.status != 'ai_processing':
            return JsonResponse({
                'success': False,
                'error': 'Complaint is not in AI processing state'
            }, status=400)
        
        data = json.loads(request.body)
        user_message = data.get('message', '').strip()
        
        if not user_message:
            return JsonResponse({
                'success': False,
                'error': 'Feedback message is required'
            }, status=400)
        
        # Process feedback with AI
        result = gemini_handler.handle_chatbot_interaction(
            user_input=user_message,
            user=request.user,
            complaint=complaint
        )
        
        if result['success']:
            return JsonResponse({
                'success': True,
                'response': result['response'],
                'action_type': result.get('action_type', 'general'),
                'complaint_status': complaint.status,
                'needs_further_assistance': complaint.status == 'pending_admin'
            })
        else:
            return JsonResponse({
                'success': False,
                'error': result.get('error', 'Error processing feedback')
            }, status=500)
            
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON format'
        }, status=400)
    except Exception as e:
        logger.error(f"Error in chatbot_feedback: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Internal server error'
        }, status=500)

@login_required
@require_http_methods(["GET"])
def chatbot_analytics(request):
    """
    Get chatbot usage analytics for the user.
    """
    try:
        if request.user.is_staff or request.user.is_superuser:
            return JsonResponse({
                'success': False,
                'error': 'Admins cannot access user analytics'
            }, status=403)
        
        # Get user's complaint statistics
        total_complaints = Complaint.objects.filter(user=request.user).count()
        resolved_complaints = Complaint.objects.filter(
            user=request.user,
            status__in=['resolved', 'resolved_by_bot']
        ).count()
        bot_resolved = Complaint.objects.filter(
            user=request.user,
            resolved_by_bot=True
        ).count()
        escalated_complaints = Complaint.objects.filter(
            user=request.user,
            escalated_to_admin=True
        ).count()
        
        # Get recent AI interactions
        recent_ai_responses = Complaint.objects.filter(
            user=request.user,
            ai_response__isnull=False
        ).exclude(ai_response='').order_by('-ai_processed_at')[:5]
        
        ai_interactions = []
        for complaint in recent_ai_responses:
            ai_interactions.append({
                'complaint_id': complaint.id,
                'reference_number': complaint.reference_number,
                'ai_response': complaint.ai_response[:100] + '...' if len(complaint.ai_response) > 100 else complaint.ai_response,
                'confidence': complaint.ai_confidence,
                'processed_at': complaint.ai_processed_at.isoformat() if complaint.ai_processed_at else None,
                'user_satisfied': complaint.user_satisfied
            })
        
        return JsonResponse({
            'success': True,
            'analytics': {
                'total_complaints': total_complaints,
                'resolved_complaints': resolved_complaints,
                'bot_resolved': bot_resolved,
                'escalated_complaints': escalated_complaints,
                'resolution_rate': (resolved_complaints / total_complaints * 100) if total_complaints > 0 else 0,
                'bot_resolution_rate': (bot_resolved / total_complaints * 100) if total_complaints > 0 else 0,
                'recent_ai_interactions': ai_interactions
            }
        })
        
    except Exception as e:
        logger.error(f"Error in chatbot_analytics: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Error retrieving analytics'
        }, status=500)

@login_required
@require_http_methods(["GET"])
def chatbot_help(request):
    """
    Get help information for chatbot usage.
    """
    help_info = {
        'commands': [
            {
                'command': 'Check status',
                'description': 'Ask about the status of your complaints',
                'examples': ['What is the status of my complaint?', 'Check status of COMP-12345678']
            },
            {
                'command': 'Submit complaint',
                'description': 'Submit a new complaint through the chatbot',
                'examples': ['I have a technical issue', 'Submit a complaint about billing']
            },
            {
                'command': 'FAQ',
                'description': 'Ask general questions about our services',
                'examples': ['How do I reset my password?', 'What are your business hours?']
            },
            {
                'command': 'Feedback',
                'description': 'Provide feedback on AI solutions',
                'examples': ['Yes, I\'m satisfied', 'No, I need more help']
            }
        ],
        'features': [
            'AI-powered complaint analysis',
            'Automatic categorization and prioritization',
            'Real-time status updates',
            'Instant AI solutions for common issues',
            'Seamless escalation to human support'
        ]
    }
    
    return JsonResponse({
        'success': True,
        'help': help_info
    })

@login_required
@require_http_methods(["GET"])
def model_status(request):
    """
    Get AI model status information.
    """
    try:
        if request.user.is_staff or request.user.is_superuser:
            return JsonResponse({
                'success': False,
                'error': 'Admins cannot access model status'
            }, status=403)
        
        # Check if Gemini API is available
        try:
            from chatbot.gemini_chatbot import get_gemini_response
            # Test with a simple prompt
            test_response = get_gemini_response("Hello")
            
            model_info = {
                'available': True,
                'model_name': 'gemini-2.0-flash',
                'fallback_mode': False,
                'response_time': 'fast'
            }
        except Exception as e:
            logger.warning(f"Gemini API not available: {e}")
            model_info = {
                'available': False,
                'model_name': 'gemini-2.0-flash',
                'fallback_mode': True,
                'response_time': 'slow'
            }
        
        return JsonResponse({
            'success': True,
            'model_info': model_info
        })
        
    except Exception as e:
        logger.error(f"Error in model_status: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Error checking model status'
        }, status=500)
