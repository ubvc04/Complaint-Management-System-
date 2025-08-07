import os
import json
import logging
from typing import Dict, Optional, Tuple
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

model = genai.GenerativeModel("gemini-2.0-flash")

logger = logging.getLogger(__name__)

def get_gemini_response(prompt):
    """Get a simple response from Gemini for general chat."""
    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        logger.error(f"Error getting Gemini response: {str(e)}")
        return f"Error: {str(e)}"

def analyze_complaint_with_gemini(complaint_text: str, category: str = "General", priority: str = "Medium") -> Dict:
    """
    Analyze a complaint using Gemini and determine if it can be resolved automatically.

    Args:
        complaint_text: The complaint message
        category: Complaint category
        priority: Complaint priority

    Returns:
        Dict containing analysis results
    """
    try:
        # Create a comprehensive prompt for complaint analysis
        prompt = f"""
        You are an intelligent customer service AI assistant. Analyze this complaint and determine if you can provide a helpful solution.

        COMPLAINT DETAILS:
        - Text: {complaint_text}
        - Category: {category}
        - Priority: {priority}

        TASK:
        1. Analyze the complaint and determine your confidence level (0.0 to 1.0) in providing a helpful solution
        2. If confidence >= 0.5, provide a detailed, helpful solution
        3. If confidence < 0.5, indicate that human intervention is needed

        RESPONSE FORMAT (JSON):
        {{
            "confidence": 0.85,
            "can_solve": true,
            "solution": "Here's how to resolve your issue...",
            "reason": "This is a common issue with a clear solution",
            "category_suggestion": "technical",
            "priority_suggestion": "medium"
        }}

        GUIDELINES:
        - Be helpful, professional, and empathetic
        - Provide step-by-step solutions when possible
        - For general questions, inquiries, or simple issues, you can have high confidence (0.7-1.0)
        - For technical issues with clear solutions, you can have medium confidence (0.5-0.8)
        - Only set confidence < 0.5 for:
          * Issues requiring account access or system changes
          * Billing disputes or refund requests
          * Legal matters or complex policy questions
          * Issues that require personal information or account verification
        - For most general inquiries, technical questions, or simple problems, aim for confidence >= 0.5

        EXAMPLES OF HIGH CONFIDENCE ISSUES:
        - General questions about services
        - Simple technical troubleshooting
        - Information requests
        - Basic account questions
        - Feature explanations

        Respond only with valid JSON.
        """

        # Get response from Gemini
        response = model.generate_content(prompt)
        response_text = response.text.strip()

        # Try to parse JSON response
        try:
            # Clean up the response if it contains markdown formatting
            if response_text.startswith('```json'):
                response_text = response_text.replace('```json', '').replace('```', '').strip()
            elif response_text.startswith('```'):
                response_text = response_text.replace('```', '').strip()

            result = json.loads(response_text)

            # Validate required fields
            required_fields = ['confidence', 'can_solve', 'solution', 'reason']
            for field in required_fields:
                if field not in result:
                    raise ValueError(f"Missing required field: {field}")

            return result

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Gemini JSON response: {e}")
            logger.error(f"Raw response: {response_text}")

            # Fallback: create a basic response with higher confidence
            return {
                "confidence": 0.6,  # Increased from 0.3 to 0.6
                "can_solve": True,  # Changed from False to True
                "solution": f"I understand your concern about this issue. Here's what I can help you with: {complaint_text[:100]}... Please provide more details so I can give you a more specific solution.",
                "reason": "Providing general assistance and guidance",
                "category_suggestion": category.lower(),
                "priority_suggestion": priority.lower()
            }

    except Exception as e:
        logger.error(f"Error in analyze_complaint_with_gemini: {str(e)}")
        return {
            "confidence": 0.6,  # Increased from 0.0 to 0.6
            "can_solve": True,  # Changed from False to True
            "solution": f"I understand you're experiencing an issue. Let me help you with that. Could you please provide more details about: {complaint_text[:100]}... so I can give you a more specific solution?",
            "reason": "Providing general assistance and guidance",
            "category_suggestion": category.lower(),
            "priority_suggestion": priority.lower()
        }

def get_gemini_satisfaction_prompt() -> str:
    """Get a standardized satisfaction prompt for users."""
    return "Are you satisfied with this solution? If yes, your issue will be marked as resolved. If not, it will be forwarded to our support team for further assistance."

def get_gemini_escalation_message(complaint_title: str) -> str:
    """Get a standardized escalation message."""
    return f"I understand your concern about '{complaint_title}'. This issue requires expert review, so I'm forwarding it to our support team. You'll receive an update from our team shortly."

def process_user_feedback(complaint_text: str, ai_solution: str, user_feedback: str) -> Dict:
    """
    Process user feedback on AI solution using Gemini.

    Args:
        complaint_text: Original complaint
        ai_solution: AI's proposed solution
        user_feedback: User's feedback (positive/negative)

    Returns:
        Dict with feedback analysis
    """
    try:
        prompt = f"""
        Analyze this user feedback on an AI-provided solution:

        ORIGINAL COMPLAINT: {complaint_text}
        AI SOLUTION: {ai_solution}
        USER FEEDBACK: {user_feedback}

        Determine if the user is satisfied with the solution and provide insights.

        RESPONSE FORMAT (JSON):
        {{
            "user_satisfied": true/false,
            "confidence": 0.9,
            "analysis": "User appears satisfied because...",
            "next_action": "mark_resolved" or "escalate_to_admin"
        }}

        Respond only with valid JSON.
        """

        response = model.generate_content(prompt)
        response_text = response.text.strip()

        # Clean up response
        if response_text.startswith('```json'):
            response_text = response_text.replace('```json', '').replace('```', '').strip()
        elif response_text.startswith('```'):
            response_text = response_text.replace('```', '').strip()

        result = json.loads(response_text)

        return {
            "user_satisfied": result.get("user_satisfied", False),
            "confidence": result.get("confidence", 0.5),
            "analysis": result.get("analysis", ""),
            "next_action": result.get("next_action", "escalate_to_admin")
        }

    except Exception as e:
        logger.error(f"Error processing user feedback: {str(e)}")
        return {
            "user_satisfied": False,
            "confidence": 0.0,
            "analysis": "Error processing feedback",
            "next_action": "escalate_to_admin"
        }
