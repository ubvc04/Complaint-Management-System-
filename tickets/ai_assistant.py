import logging
import time
from typing import Dict, Optional, List, Tuple
from django.utils import timezone
from datetime import timedelta
from django.db.models import Count, Avg, Q
from django.core.mail import send_mail
from django.conf import settings

from .models import Complaint, Ticket, Notification, TicketResponseLog, EscalationRule
from users.models import User
from chatbot.gemini_chatbot import get_gemini_response, analyze_complaint_with_gemini
import json

logger = logging.getLogger(__name__)

class AIAssistant:
    """
    Comprehensive AI assistant for complaint management system.
    Handles all Gemini-powered features including chatbot, categorization, 
    prioritization, assignment, escalation, and analytics.
    """

    def __init__(self):
        self.confidence_threshold = 0.5
        self.escalation_hours = {
            'urgent': 1,    # 1 hour
            'high': 4,      # 4 hours
            'medium': 8,    # 8 hours
            'low': 24,      # 24 hours
        }

    def process_chatbot_message(self, user_input: str, user: User, complaint: Complaint = None) -> Dict:
        """
        Process chatbot messages and provide appropriate responses.
        """
        start_time = time.time()
        
        try:
            # Determine message type and process accordingly
            if self._is_faq_query(user_input):
                response = self._handle_faq_query(user_input)
                action_type = 'faq_response'
            elif self._is_status_check(user_input):
                response = self._handle_status_check(user_input, user)
                action_type = 'status_check'
            elif self._is_complaint_submission(user_input):
                response = self._handle_complaint_submission(user_input, user)
                action_type = 'complaint_submission'
            elif self._is_satisfaction_feedback(user_input) and complaint:
                response = self._handle_satisfaction_feedback(user_input, complaint)
                action_type = 'satisfaction_feedback'
            else:
                response = self._handle_general_query(user_input)
                action_type = 'general_query'
            
            processing_time = time.time() - start_time
            
            # Log the interaction
            if complaint:
                self._log_gemini_response(
                    complaint=complaint,
                    user_input=user_input,
                    gemini_response=response.get('message', ''),
                    processed_response=response.get('message', ''),
                    confidence_score=response.get('confidence', 0.0),
                    response_type=action_type,
                    processing_time=processing_time
                )
            
            return response
            
        except Exception as e:
            logger.error(f"Error processing chatbot message: {str(e)}")
            return {
                'message': 'I apologize, but I\'m experiencing technical difficulties. Please try again or contact support.',
                'action_type': 'error',
                'confidence': 0.0
            }

    def analyze_and_categorize_complaint(self, complaint: Complaint) -> Dict:
        """Analyze complaint content and suggest category and priority using Gemini."""
        try:
            prompt = f"""
            Analyze this complaint and provide categorization and prioritization:

            TITLE: {complaint.title}
            MESSAGE: {complaint.message}

            CATEGORIES: ["billing", "technical", "service", "general"]
            PRIORITIES: ["urgent", "high", "medium", "low"]

            URGENCY INDICATORS:
            - "urgent": "not working", "outage", "emergency", "immediately", "broken", "down"
            - "high": "issue", "problem", "error", "failed", "cannot", "blocked"
            - "medium": "question", "inquiry", "request", "help", "how to"
            - "low": "suggestion", "feedback", "general", "information"

            RESPONSE FORMAT (JSON):
            {{
                "category": "technical",
                "category_confidence": 0.9,
                "priority": "high",
                "priority_confidence": 0.85,
                "urgency_indicators": ["not working", "error"],
                "reasoning": "Technical issue affecting functionality"
            }}

            Respond only with valid JSON.
            """
            
            response_text = get_gemini_response(prompt)
            
            try:
                if response_text.startswith('```json'):
                    response_text = response_text.replace('```json', '').replace('```', '').strip()
                elif response_text.startswith('```'):
                    response_text = response_text.replace('```', '').strip()

                result = json.loads(response_text)
                
                return {
                    'category': result.get('category', complaint.category),
                    'category_confidence': result.get('category_confidence', 0.5),
                    'priority': result.get('priority', complaint.priority),
                    'priority_confidence': result.get('priority_confidence', 0.5),
                    'urgency_indicators': result.get('urgency_indicators', []),
                    'reasoning': result.get('reasoning', '')
                }
                
            except json.JSONDecodeError as e:
                logger.error(f"AI Assistant: Failed to parse Gemini JSON for categorization: {e}. Raw: {response_text}")
                return self._fallback_analysis(complaint)

        except Exception as e:
            logger.error(f"AI Assistant: Error in analyze_and_categorize_complaint: {str(e)}")
            return self._fallback_analysis(complaint)

    def suggest_agent_assignment(self, complaint: Complaint) -> Dict:
        """Suggest the best agent for a complaint based on skills and workload."""
        try:
            available_agents = User.objects.filter(
                is_staff=True,
                is_active=True
            ).exclude(is_superuser=True)
            
            if not available_agents.exists():
                return {
                    'suggested_agent': None,
                    'confidence': 0.0,
                    'reasoning': 'No available agents found'
                }
            
            agent_scores = []
            
            for agent in available_agents:
                current_tickets = Ticket.objects.filter(
                    assigned_agent=agent,
                    status__in=['open', 'in_progress']
                ).count()
                
                resolved_tickets = Ticket.objects.filter(
                    assigned_agent=agent,
                    status='resolved'
                ).count()
                
                # Calculate workload and performance scores
                workload_score = max(0, 10 - current_tickets)
                performance_score = min(10, resolved_tickets / 10)
                total_score = workload_score * 0.6 + performance_score * 0.4
                
                agent_scores.append({
                    'agent': agent,
                    'score': total_score,
                    'workload': current_tickets,
                    'resolved_count': resolved_tickets
                })
            
            agent_scores.sort(key=lambda x: x['score'], reverse=True)
            
            if agent_scores:
                best_agent = agent_scores[0]
                return {
                    'suggested_agent': best_agent['agent'],
                    'confidence': min(1.0, best_agent['score'] / 10),
                    'reasoning': f"Best match based on workload ({best_agent['workload']} tickets) and performance ({best_agent['resolved_count']} resolved)"
                }
            
            return {
                'suggested_agent': None,
                'confidence': 0.0,
                'reasoning': 'No suitable agents found'
            }
            
        except Exception as e:
            logger.error(f"AI Assistant: Error in suggest_agent_assignment: {str(e)}")
            return {
                'suggested_agent': None,
                'confidence': 0.0,
                'reasoning': f'Error: {str(e)}'
            }

    def check_escalation_needs(self, complaint: Complaint) -> Dict:
        """Check if a complaint needs escalation based on time and priority."""
        try:
            if complaint.status in ['resolved', 'closed', 'resolved_by_bot']:
                return {
                    'needs_escalation': False,
                    'reason': 'Complaint already resolved'
                }
            
            escalation_hours = self.escalation_hours.get(complaint.priority, 8)
            escalation_threshold = complaint.created_at + timedelta(hours=escalation_hours)
            
            if timezone.now() > escalation_threshold:
                if complaint.status == 'escalated':
                    return {
                        'needs_escalation': False,
                        'reason': 'Already escalated'
                    }
                else:
                    return {
                        'needs_escalation': True,
                        'reason': f'No response within {escalation_hours} hours for {complaint.priority} priority'
                    }
            
            return {
                'needs_escalation': False,
                'reason': 'Within SLA timeframe'
            }
            
        except Exception as e:
            logger.error(f"AI Assistant: Error in check_escalation_needs: {str(e)}")
            return {
                'needs_escalation': False,
                'reason': f'Error: {str(e)}'
            }

    def get_analytics_data(self) -> Dict:
        """Get comprehensive analytics data for admin dashboard."""
        try:
            # Basic counts
            total_complaints = Complaint.objects.count()
            resolved_complaints = Complaint.objects.filter(status__in=['resolved', 'resolved_by_bot']).count()
            open_complaints = Complaint.objects.filter(status__in=['registered', 'in_progress', 'ai_processing']).count()
            escalated_complaints = Complaint.objects.filter(escalated_to_admin=True).count()
            
            # Bot vs human resolution
            bot_resolved = Complaint.objects.filter(resolved_by_bot=True).count()
            human_resolved = Complaint.objects.filter(status='resolved', resolved_by_bot=False).count()
            
            # Category distribution
            category_stats = Complaint.objects.values('category').annotate(
                count=Count('id')
            ).order_by('-count')
            
            # Priority distribution
            priority_stats = Complaint.objects.values('priority').annotate(
                count=Count('id')
            ).order_by('-count')
            
            # Agent performance
            agent_stats = Ticket.objects.filter(
                assigned_agent__isnull=False
            ).values('assigned_agent__username').annotate(
                total_assigned=Count('id'),
                resolved=Count('id', filter=Q(status='resolved')),
                avg_resolution_time=Avg('resolution_time')
            ).order_by('-resolved')
            
            # SLA compliance
            sla_breached = Complaint.objects.filter(sla_breached=True).count()
            sla_compliance_rate = ((total_complaints - sla_breached) / total_complaints * 100) if total_complaints > 0 else 100
            
            # AI confidence distribution
            ai_confidence_stats = {
                'high_confidence': Complaint.objects.filter(bot_confidence__gte=0.8).count(),
                'medium_confidence': Complaint.objects.filter(bot_confidence__gte=0.6, bot_confidence__lt=0.8).count(),
                'low_confidence': Complaint.objects.filter(bot_confidence__lt=0.6).count(),
                'avg_confidence': Complaint.objects.aggregate(Avg('bot_confidence'))['bot_confidence__avg'] or 0
            }
            
            return {
                'total_complaints': total_complaints,
                'resolved_complaints': resolved_complaints,
                'open_complaints': open_complaints,
                'escalated_complaints': escalated_complaints,
                'bot_resolved': bot_resolved,
                'human_resolved': human_resolved,
                'category_stats': list(category_stats),
                'priority_stats': list(priority_stats),
                'agent_stats': list(agent_stats),
                'sla_breached': sla_breached,
                'sla_compliance_rate': sla_compliance_rate,
                'ai_confidence_stats': ai_confidence_stats,
                'resolution_rate': (resolved_complaints / total_complaints * 100) if total_complaints > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"AI Assistant: Error in get_analytics_data: {str(e)}")
            return {}

    def generate_status_update_message(self, complaint: Complaint, status: str) -> str:
        """Generate user-friendly status update messages."""
        messages = {
            'registered': f"Your complaint {complaint.reference_number} has been registered and is being reviewed.",
            'in_progress': f"Your complaint {complaint.reference_number} is now being processed by our team.",
            'under_review': f"Your complaint {complaint.reference_number} is under review by our specialists.",
            'resolved': f"Your complaint {complaint.reference_number} has been resolved successfully!",
            'resolved_by_bot': f"Your complaint {complaint.reference_number} has been resolved by our AI assistant!",
            'escalated': f"Your complaint {complaint.reference_number} has been escalated for priority handling.",
            'pending_admin': f"Your complaint {complaint.reference_number} has been forwarded to our support team.",
            'closed': f"Your complaint {complaint.reference_number} has been closed."
        }
        return messages.get(status, f"Status updated for complaint {complaint.reference_number}")

    def create_notification(self, user: User, notification_type: str, title: str, message: str, complaint: Complaint = None) -> Notification:
        """Create a notification for a user."""
        try:
            notification = Notification.objects.create(
                recipient=user,
                notification_type=notification_type,
                title=title,
                message=message,
                complaint=complaint
            )
            
            # Send email notification if configured
            if hasattr(settings, 'EMAIL_HOST') and settings.EMAIL_HOST:
                try:
                    send_mail(
                        subject=title,
                        message=message,
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[user.email],
                        fail_silently=True
                    )
                    notification.is_email_sent = True
                    notification.save()
                except Exception as e:
                    logger.error(f"Failed to send email notification: {e}")
            
            return notification
            
        except Exception as e:
            logger.error(f"Error creating notification: {e}")
            return None

    def _is_faq_query(self, user_input: str) -> bool:
        """Check if user input is an FAQ query."""
        faq_keywords = ['what is', 'how to', 'how do i', 'can i', 'where is', 'when', 'why', 'help', 'guide', 'tutorial']
        return any(keyword in user_input.lower() for keyword in faq_keywords)

    def _is_status_check(self, user_input: str) -> bool:
        """Check if user input is a status check query."""
        status_keywords = ['status', 'update', 'progress', 'where is', 'track', 'check']
        return any(keyword in user_input.lower() for keyword in status_keywords)

    def _is_complaint_submission(self, user_input: str) -> bool:
        """Check if user input is a complaint submission."""
        complaint_keywords = ['complaint', 'issue', 'problem', 'error', 'broken', 'not working', 'failed']
        return any(keyword in user_input.lower() for keyword in complaint_keywords)

    def _is_satisfaction_feedback(self, user_input: str) -> bool:
        """Check if user input is satisfaction feedback."""
        feedback_keywords = ['yes', 'no', 'satisfied', 'not satisfied', 'happy', 'unhappy', 'good', 'bad', 'okay']
        return any(keyword in user_input.lower() for keyword in feedback_keywords)

    def _handle_faq_query(self, user_input: str) -> Dict:
        """Handle FAQ queries."""
        try:
            prompt = f"""
            You are a helpful customer service AI assistant. Answer this FAQ query:

            USER QUERY: {user_input}

            Provide a helpful, accurate, and friendly response. Include relevant information and steps if applicable.
            Keep the response concise but informative.
            """
            
            response = get_gemini_response(prompt)
            
            return {
                'message': response,
                'action_type': 'faq_response',
                'confidence': 0.8
            }
            
        except Exception as e:
            logger.error(f"Error handling FAQ query: {e}")
            return {
                'message': 'I apologize, but I couldn\'t process your question. Please try rephrasing or contact support.',
                'action_type': 'error',
                'confidence': 0.0
            }

    def _handle_status_check(self, user_input: str, user: User) -> Dict:
        """Handle status check queries."""
        try:
            # Extract reference number if mentioned
            import re
            ref_match = re.search(r'COMP-[A-F0-9]{8}', user_input.upper())
            
            if ref_match:
                reference_number = ref_match.group()
                try:
                    complaint = Complaint.objects.get(reference_number=reference_number, user=user)
                    status_message = self.generate_status_update_message(complaint, complaint.status)
                    
                    return {
                        'message': f"{status_message}\n\nCurrent Status: {complaint.get_status_display()}\nCreated: {complaint.created_at.strftime('%Y-%m-%d %H:%M')}",
                        'action_type': 'status_check',
                        'confidence': 0.9,
                        'complaint_id': complaint.id
                    }
                except Complaint.DoesNotExist:
                    return {
                        'message': f"I couldn't find a complaint with reference number {reference_number}. Please check the reference number or contact support.",
                        'action_type': 'status_check',
                        'confidence': 0.0
                    }
            else:
                # List user's complaints
                user_complaints = Complaint.objects.filter(user=user).order_by('-created_at')[:5]
                
                if user_complaints:
                    message = "Here are your recent complaints:\n\n"
                    for complaint in user_complaints:
                        message += f"• {complaint.reference_number}: {complaint.title} - {complaint.get_status_display()}\n"
                    message += "\nTo check a specific complaint, please provide the reference number."
                else:
                    message = "You don't have any complaints yet. To submit a new complaint, please describe your issue."
                
                return {
                    'message': message,
                    'action_type': 'status_check',
                    'confidence': 0.7
                }
                
        except Exception as e:
            logger.error(f"Error handling status check: {e}")
            return {
                'message': 'I apologize, but I couldn\'t check your complaint status. Please try again or contact support.',
                'action_type': 'error',
                'confidence': 0.0
            }

    def _handle_complaint_submission(self, user_input: str, user: User) -> Dict:
        """Handle complaint submission through chatbot."""
        try:
            prompt = f"""
            Analyze this complaint submission and provide guidance:

            USER COMPLAINT: {user_input}

            Provide a helpful response that:
            1. Acknowledges their issue
            2. Suggests next steps
            3. Offers to help them submit a formal complaint if needed

            Be empathetic and professional.
            """
            
            response = get_gemini_response(prompt)
            
            return {
                'message': f"{response}\n\nTo submit a formal complaint, please visit our complaint submission page or provide more details about your issue.",
                'action_type': 'complaint_submission',
                'confidence': 0.8
            }
            
        except Exception as e:
            logger.error(f"Error handling complaint submission: {e}")
            return {
                'message': 'I understand you have an issue. Please visit our complaint submission page to file a formal complaint.',
                'action_type': 'complaint_submission',
                'confidence': 0.0
            }

    def _handle_satisfaction_feedback(self, user_input: str, complaint: Complaint) -> Dict:
        """Handle user satisfaction feedback."""
        try:
            # Determine if user is satisfied
            satisfied_keywords = ['yes', 'satisfied', 'happy', 'good', 'okay', 'fine', 'resolved', 'fixed']
            not_satisfied_keywords = ['no', 'not satisfied', 'unhappy', 'bad', 'not resolved', 'not fixed', 'still have issue']
            
            user_input_lower = user_input.lower()
            is_satisfied = any(keyword in user_input_lower for keyword in satisfied_keywords)
            is_not_satisfied = any(keyword in user_input_lower for keyword in not_satisfied_keywords)
            
            if is_satisfied:
                complaint.user_feedback_on_ai(True)
                return {
                    'message': 'Thank you for your feedback! Your complaint has been marked as resolved. If you have any other issues, feel free to contact us.',
                    'action_type': 'satisfaction_feedback',
                    'confidence': 0.9
                }
            elif is_not_satisfied:
                complaint.user_feedback_on_ai(False)
                return {
                    'message': 'I understand you\'re not satisfied with the solution. Your complaint has been escalated to our support team. They will contact you shortly.',
                    'action_type': 'satisfaction_feedback',
                    'confidence': 0.9
                }
            else:
                return {
                    'message': 'I\'m not sure if you\'re satisfied with the solution. Please respond with "yes" if you\'re satisfied, or "no" if you need further assistance.',
                    'action_type': 'satisfaction_feedback',
                    'confidence': 0.5
                }
                
        except Exception as e:
            logger.error(f"Error handling satisfaction feedback: {e}")
            return {
                'message': 'I apologize, but I couldn\'t process your feedback. Please try again or contact support.',
                'action_type': 'error',
                'confidence': 0.0
            }

    def _handle_general_query(self, user_input: str) -> Dict:
        """Handle general queries."""
        try:
            prompt = f"""
            You are a helpful customer service AI assistant. Respond to this general query:

            USER QUERY: {user_input}

            Provide a helpful, friendly, and professional response. If the query is about complaints or support, guide them appropriately.
            """
            
            response = get_gemini_response(prompt)
            
            return {
                'message': response,
                'action_type': 'general_query',
                'confidence': 0.7
            }
            
        except Exception as e:
            logger.error(f"Error handling general query: {e}")
            return {
                'message': 'I apologize, but I couldn\'t process your request. Please try again or contact support.',
                'action_type': 'error',
                'confidence': 0.0
            }

    def _fallback_analysis(self, complaint: Complaint) -> Dict:
        """Fallback analysis when AI fails."""
        text = f"{complaint.title} {complaint.message}".lower()
        
        # Category detection
        if any(word in text for word in ['bill', 'payment', 'charge', 'refund']):
            category = 'billing'
        elif any(word in text for word in ['error', 'bug', 'technical', 'system']):
            category = 'technical'
        elif any(word in text for word in ['service', 'support', 'help']):
            category = 'service'
        else:
            category = 'general'
        
        # Priority detection
        if any(word in text for word in ['urgent', 'emergency', 'not working', 'broken']):
            priority = 'urgent'
        elif any(word in text for word in ['issue', 'problem', 'error', 'failed']):
            priority = 'high'
        elif any(word in text for word in ['question', 'inquiry']):
            priority = 'medium'
        else:
            priority = 'low'

        return {
            'category': category,
            'category_confidence': 0.6,
            'priority': priority,
            'priority_confidence': 0.6,
            'urgency_indicators': [],
            'reasoning': 'Fallback analysis based on keywords'
        }

    def _log_gemini_response(self, complaint: Complaint, user_input: str, gemini_response: str, 
                           processed_response: str, confidence_score: float, response_type: str, 
                           processing_time: float) -> None:
        """Log Gemini response for tracking and analytics."""
        try:
            TicketResponseLog.objects.create(
                complaint=complaint,
                user_input=user_input,
                gemini_response=gemini_response,
                processed_response=processed_response,
                confidence_score=confidence_score,
                response_type=response_type,
                processing_time=processing_time
            )
        except Exception as e:
            logger.error(f"Error logging Gemini response: {e}")

# Global instance
ai_assistant = AIAssistant()
