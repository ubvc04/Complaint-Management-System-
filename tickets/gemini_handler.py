import logging
import time
from typing import Dict, Optional
from django.utils import timezone
from django.db import transaction
from django.db.models import Avg

from .models import Complaint, Ticket, Notification, TicketResponseLog
from users.models import User
from chatbot.gemini_chatbot import analyze_complaint_with_gemini, get_gemini_response
from .ai_assistant import ai_assistant

logger = logging.getLogger(__name__)

class GeminiHandler:
    """Enhanced Gemini AI handler for complaint processing and user feedback."""

    def __init__(self):
        self.confidence_threshold = 0.5
        self.max_response_length = 1000

    def process_complaint(self, complaint: Complaint) -> Dict:
        """
        Process a new complaint with Gemini AI.
        This is the main entry point for AI processing.
        """
        try:
            logger.info(f"Processing complaint {complaint.reference_number} with Gemini AI")
            
            # Analyze complaint with Gemini
            analysis_result = analyze_complaint_with_gemini(
                complaint_text=f"{complaint.title}: {complaint.message}",
                category=complaint.category,
                priority=complaint.priority
            )
            
            confidence = analysis_result.get('confidence', 0.0)
            can_solve = analysis_result.get('can_solve', False)
            solution = analysis_result.get('solution', '')
            
            # Log the analysis
            self._log_analysis(complaint, analysis_result)
            
            # Update complaint with AI analysis
            complaint.ai_response = solution
            complaint.ai_confidence = confidence
            complaint.bot_confidence = confidence  # Also update the new bot_confidence field
            complaint.ai_processed_at = timezone.now()
            complaint.bot_solution_provided = True
            
            # Determine next action based on confidence and ability to solve
            if confidence >= self.confidence_threshold and can_solve:
                # AI can handle this - provide solution and ask for feedback
                complaint.status = 'ai_processing'
                complaint.save()
                
                # Create notification for user
                ai_assistant.create_notification(
                    user=complaint.user,
                    notification_type='ticket_created',
                    title='AI Response Available',
                    message=f'Our AI assistant has analyzed your complaint {complaint.reference_number} and provided a solution. Please review and let us know if you\'re satisfied.',
                    complaint=complaint
                )
                
                return {
                    'success': True,
                    'status': 'ai_processing',
                    'message': 'Complaint processed by AI. User feedback requested.',
                    'confidence': confidence,
                    'solution': solution
                }
            else:
                # AI cannot handle this - escalate to admin
                complaint.status = 'pending_admin'
                complaint.escalated_to_admin = True
                complaint.escalation_flag = True
                complaint.escalated_at = timezone.now()
                complaint.escalation_reason = f"AI confidence too low ({confidence:.2f}) or cannot solve"
                complaint.save()
                
                # Create notification for admin
                self._notify_admin_of_escalation(complaint)
                
                return {
                    'success': True,
                    'status': 'pending_admin',
                    'message': 'Complaint escalated to admin due to low AI confidence.',
                    'confidence': confidence,
                    'reason': 'Low confidence or cannot solve'
                }
                
        except Exception as e:
            logger.error(f"Error processing complaint with Gemini: {str(e)}")
            # Fallback: escalate to admin
            complaint.status = 'pending_admin'
            complaint.escalated_to_admin = True
            complaint.escalation_flag = True
            complaint.escalated_at = timezone.now()
            complaint.escalation_reason = f"AI processing error: {str(e)}"
            complaint.save()
            
            return {
                'success': False,
                'status': 'pending_admin',
                'message': f'Error processing complaint: {str(e)}',
                'error': str(e)
            }

    def process_user_satisfaction(self, complaint: Complaint, user_satisfied: bool) -> Dict:
        """
        Process user feedback on AI solution.
        This handles the satisfaction dialog flow.
        """
        try:
            logger.info(f"Processing user satisfaction for complaint {complaint.reference_number}: {user_satisfied}")
            
            if complaint.status != 'ai_processing':
                return {
                    'success': False,
                    'message': 'Complaint is not in AI processing state'
                }
            
            if user_satisfied:
                # User is satisfied - mark as resolved by bot
                with transaction.atomic():
                    complaint.user_satisfied = True
                    complaint.user_feedback_at = timezone.now()
                    complaint.status = 'resolved_by_bot'
                    complaint.resolved_by_bot = True
                    complaint.is_solved_by_bot = True
                    complaint.resolved_at = timezone.now()
                    complaint.escalated_to_admin = False
                    
                    if complaint.created_at:
                        complaint.resolution_time = complaint.resolved_at - complaint.created_at
                    
                    complaint.save()
                    
                    # Update associated ticket
                    if hasattr(complaint, 'ticket'):
                        ticket = complaint.ticket
                        ticket.status = 'resolved'
                        ticket.resolved_at = timezone.now()
                        ticket.resolved_by_bot = True
                        if complaint.created_at:
                            ticket.resolution_time = ticket.resolved_at - complaint.created_at
                        ticket.save()
                
                # Create success notification
                ai_assistant.create_notification(
                    user=complaint.user,
                    notification_type='ticket_resolved',
                    title='Complaint Resolved',
                    message=f'Your complaint {complaint.reference_number} has been successfully resolved by our AI assistant. Thank you for your feedback!',
                    complaint=complaint
                )
                
                return {
                    'success': True,
                    'status': 'resolved_by_bot',
                    'message': 'Complaint resolved by AI. Thank you for your feedback!'
                }
            else:
                # User is not satisfied - escalate to admin
                with transaction.atomic():
                    complaint.user_satisfied = False
                    complaint.user_feedback_at = timezone.now()
                    complaint.status = 'pending_admin'
                    complaint.escalated_to_admin = True
                    complaint.escalation_flag = True
                    complaint.escalated_at = timezone.now()
                    complaint.escalation_reason = "User not satisfied with AI solution"
                    complaint.save()
                    
                    # Update associated ticket
                    if hasattr(complaint, 'ticket'):
                        ticket = complaint.ticket
                        ticket.status = 'escalated'
                        ticket.save()
                
                # Notify admin of escalation
                self._notify_admin_of_escalation(complaint)
                
                # Create notification for user
                ai_assistant.create_notification(
                    user=complaint.user,
                    notification_type='ticket_escalated',
                    title='Complaint Escalated',
                    message=f'Your complaint {complaint.reference_number} has been escalated to our support team. They will contact you shortly.',
                    complaint=complaint
                )
                
                return {
                    'success': True,
                    'status': 'pending_admin',
                    'message': 'Complaint escalated to support team. They will contact you shortly.'
                }
                
        except Exception as e:
            logger.error(f"Error processing user satisfaction: {str(e)}")
            return {
                'success': False,
                'message': f'Error processing feedback: {str(e)}'
            }

    def handle_chatbot_interaction(self, user_input: str, user: User, complaint: Complaint = None) -> Dict:
        """
        Handle chatbot interactions with Gemini AI.
        This provides the main chatbot functionality.
        """
        try:
            logger.info(f"Processing chatbot interaction for user {user.username}")
            
            # Use AI assistant to process the message
            response = ai_assistant.process_chatbot_message(user_input, user, complaint)
            
            return {
                'success': True,
                'response': response.get('message', ''),
                'action_type': response.get('action_type', 'general'),
                'confidence': response.get('confidence', 0.0)
            }
            
        except Exception as e:
            logger.error(f"Error handling chatbot interaction: {str(e)}")
            return {
                'success': False,
                'response': 'I apologize, but I\'m experiencing technical difficulties. Please try again or contact support.',
                'error': str(e)
            }

    def auto_escalate_old_complaints(self) -> Dict:
        """
        Automatically escalate complaints that have been pending too long.
        This should be run periodically (e.g., via cron job).
        """
        try:
            escalation_threshold = timezone.now() - timezone.timedelta(hours=24)  # 24 hours
            
            old_complaints = Complaint.objects.filter(
                status__in=['registered', 'in_progress', 'ai_processing'],
                created_at__lt=escalation_threshold,
                escalated_to_admin=False
            )
            
            escalated_count = 0
            
            for complaint in old_complaints:
                complaint.status = 'pending_admin'
                complaint.escalated_to_admin = True
                complaint.escalation_flag = True
                complaint.escalated_at = timezone.now()
                complaint.escalation_reason = "Auto-escalated due to time threshold"
                complaint.save()
                
                # Notify admin
                self._notify_admin_of_escalation(complaint)
                
                # Notify user
                ai_assistant.create_notification(
                    user=complaint.user,
                    notification_type='ticket_escalated',
                    title='Complaint Escalated',
                    message=f'Your complaint {complaint.reference_number} has been escalated to our support team for faster resolution.',
                    complaint=complaint
                )
                
                escalated_count += 1
            
            return {
                'success': True,
                'escalated_count': escalated_count,
                'message': f'Escalated {escalated_count} old complaints'
            }
            
        except Exception as e:
            logger.error(f"Error in auto-escalation: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }

    def get_ai_analytics(self) -> Dict:
        """
        Get analytics data about AI performance.
        """
        try:
            total_processed = Complaint.objects.filter(ai_processed_at__isnull=False).count()
            bot_resolved = Complaint.objects.filter(resolved_by_bot=True).count()
            escalated = Complaint.objects.filter(escalated_to_admin=True).count()
            
            if total_processed > 0:
                resolution_rate = (bot_resolved / total_processed) * 100
                escalation_rate = (escalated / total_processed) * 100
            else:
                resolution_rate = 0
                escalation_rate = 0
            
            # Average confidence
            avg_confidence = Complaint.objects.filter(
                bot_confidence__isnull=False
            ).aggregate(avg_confidence=Avg('bot_confidence'))['avg_confidence'] or 0
            
            # User satisfaction
            satisfied_count = Complaint.objects.filter(user_satisfied=True).count()
            total_feedback = Complaint.objects.filter(user_satisfied__isnull=False).count()
            satisfaction_rate = (satisfied_count / total_feedback * 100) if total_feedback > 0 else 0
            
            return {
                'total_processed': total_processed,
                'bot_resolved': bot_resolved,
                'escalated': escalated,
                'resolution_rate': resolution_rate,
                'escalation_rate': escalation_rate,
                'avg_confidence': avg_confidence,
                'satisfaction_rate': satisfaction_rate,
                'total_feedback': total_feedback
            }
            
        except Exception as e:
            logger.error(f"Error getting AI analytics: {str(e)}")
            return {}

    def _log_analysis(self, complaint: Complaint, analysis_result: Dict) -> None:
        """Log the AI analysis for tracking."""
        try:
            TicketResponseLog.objects.create(
                complaint=complaint,
                user_input=f"{complaint.title}: {complaint.message}",
                gemini_response=str(analysis_result),
                processed_response=analysis_result.get('solution', ''),
                confidence_score=analysis_result.get('confidence', 0.0),
                category_suggestion=analysis_result.get('category_suggestion'),
                priority_suggestion=analysis_result.get('priority_suggestion'),
                can_solve=analysis_result.get('can_solve', False),
                response_type='complaint_analysis'
            )
        except Exception as e:
            logger.error(f"Error logging analysis: {e}")

    def _notify_admin_of_escalation(self, complaint: Complaint) -> None:
        """Notify admin users of escalated complaints."""
        try:
            admin_users = User.objects.filter(is_staff=True, is_active=True)
            
            for admin in admin_users:
                ai_assistant.create_notification(
                    user=admin,
                    notification_type='ticket_escalated',
                    title='Complaint Escalated',
                    message=f'Complaint {complaint.reference_number} has been escalated and requires your attention.',
                    complaint=complaint
                )
        except Exception as e:
            logger.error(f"Error notifying admin of escalation: {e}")

    def suggest_agent_assignment(self, complaint: Complaint) -> Dict:
        """Suggest agent assignment using AI assistant."""
        return ai_assistant.suggest_agent_assignment(complaint)

    def check_escalation_needs(self, complaint: Complaint) -> Dict:
        """Check if complaint needs escalation using AI assistant."""
        return ai_assistant.check_escalation_needs(complaint)

    def get_analytics_data(self) -> Dict:
        """Get comprehensive analytics data using AI assistant."""
        return ai_assistant.get_analytics_data()

# Global instance
gemini_handler = GeminiHandler()
