"""
AI Prediction Module for Complaint Management System

This module provides functions to predict complaint category and priority
using the trained machine learning models.
"""

import joblib
import logging
from pathlib import Path
import re

logger = logging.getLogger(__name__)

# Define paths
BASE_DIR = Path(__file__).resolve().parent
MODELS_DIR = BASE_DIR / 'models'

# Global variables to store loaded models
_category_vectorizer = None
_category_classifier = None
_priority_vectorizer = None
_priority_classifier = None


class CategoryPredictor:
    """Class for predicting complaint categories."""
    
    def __init__(self):
        """Initialize the category predictor."""
        self.vectorizer = None
        self.classifier = None
        self.load_models()
    
    def load_models(self):
        """Load the category prediction models."""
        global _category_vectorizer, _category_classifier
        
        try:
            if _category_vectorizer is None:
                _category_vectorizer = joblib.load(MODELS_DIR / 'category_vectorizer.pkl')
                logger.info("Category vectorizer loaded successfully")
            
            if _category_classifier is None:
                _category_classifier = joblib.load(MODELS_DIR / 'category_classifier.pkl')
                logger.info("Category classifier loaded successfully")
            
            self.vectorizer = _category_vectorizer
            self.classifier = _category_classifier
            
        except FileNotFoundError as e:
            logger.error(f"Category model files not found: {e}")
            logger.error("Please run 'python ml/train_models.py' to train the models first")
        except Exception as e:
            logger.error(f"Error loading category models: {e}")
    
    def predict(self, text: str) -> str:
        """Predict category for given text."""
        if not self.vectorizer or not self.classifier:
            return 'general'  # Default fallback
        
        try:
            # Preprocess text
            processed_text = preprocess_text(text)
            
            if not processed_text:
                return 'general'
            
            # Transform text using vectorizer
            text_vectorized = self.vectorizer.transform([processed_text])
            
            # Predict category
            prediction = self.classifier.predict(text_vectorized)[0]
            
            # Get prediction probability
            probabilities = self.classifier.predict_proba(text_vectorized)[0]
            max_probability = max(probabilities)
            
            # If confidence is too low, return general
            if max_probability < 0.3:
                logger.info(f"Low confidence ({max_probability:.3f}) for category prediction, using 'general'")
                return 'general'
            
            logger.info(f"Category prediction: {prediction} (confidence: {max_probability:.3f})")
            return prediction
            
        except Exception as e:
            logger.error(f"Error predicting category: {e}")
            return 'general'


class PriorityPredictor:
    """Class for predicting complaint priorities."""
    
    def __init__(self):
        """Initialize the priority predictor."""
        self.vectorizer = None
        self.classifier = None
        self.load_models()
    
    def load_models(self):
        """Load the priority prediction models."""
        global _priority_vectorizer, _priority_classifier
        
        try:
            if _priority_vectorizer is None:
                _priority_vectorizer = joblib.load(MODELS_DIR / 'priority_vectorizer.pkl')
                logger.info("Priority vectorizer loaded successfully")
            
            if _priority_classifier is None:
                _priority_classifier = joblib.load(MODELS_DIR / 'priority_classifier.pkl')
                logger.info("Priority classifier loaded successfully")
            
            self.vectorizer = _priority_vectorizer
            self.classifier = _priority_classifier
            
        except FileNotFoundError as e:
            logger.error(f"Priority model files not found: {e}")
            logger.error("Please run 'python ml/train_models.py' to train the models first")
        except Exception as e:
            logger.error(f"Error loading priority models: {e}")
    
    def predict(self, text: str) -> str:
        """Predict priority for given text."""
        if not self.vectorizer or not self.classifier:
            return 'medium'  # Default fallback
        
        try:
            # Preprocess text
            processed_text = preprocess_text(text)
            
            if not processed_text:
                return 'medium'
            
            # Transform text using vectorizer
            text_vectorized = self.vectorizer.transform([processed_text])
            
            # Predict priority
            prediction = self.classifier.predict(text_vectorized)[0]
            
            # Get prediction probability
            probabilities = self.classifier.predict_proba(text_vectorized)[0]
            max_probability = max(probabilities)
            
            # If confidence is too low, return medium
            if max_probability < 0.3:
                logger.info(f"Low confidence ({max_probability:.3f}) for priority prediction, using 'medium'")
                return 'medium'
            
            logger.info(f"Priority prediction: {prediction} (confidence: {max_probability:.3f})")
            return prediction
            
        except Exception as e:
            logger.error(f"Error predicting priority: {e}")
            return 'medium'


def load_models():
    """Load trained models from disk."""
    global _category_vectorizer, _category_classifier, _priority_vectorizer, _priority_classifier
    
    try:
        if _category_vectorizer is None:
            _category_vectorizer = joblib.load(MODELS_DIR / 'category_vectorizer.pkl')
            logger.info("Category vectorizer loaded successfully")
        
        if _category_classifier is None:
            _category_classifier = joblib.load(MODELS_DIR / 'category_classifier.pkl')
            logger.info("Category classifier loaded successfully")
        
        if _priority_vectorizer is None:
            _priority_vectorizer = joblib.load(MODELS_DIR / 'priority_vectorizer.pkl')
            logger.info("Priority vectorizer loaded successfully")
        
        if _priority_classifier is None:
            _priority_classifier = joblib.load(MODELS_DIR / 'priority_classifier.pkl')
            logger.info("Priority classifier loaded successfully")
            
        return True
        
    except FileNotFoundError as e:
        logger.error(f"Model files not found: {e}")
        logger.error("Please run 'python ml/train_models.py' to train the models first")
        return False
    except Exception as e:
        logger.error(f"Error loading models: {e}")
        return False


def preprocess_text(text):
    """Preprocess text for prediction."""
    if not text:
        return ""
    
    # Convert to lowercase and remove extra whitespace
    processed = text.lower().strip()
    
    # Remove special characters but keep spaces
    processed = re.sub(r'[^\w\s]', '', processed)
    
    return processed


def predict_category(text):
    """Predict complaint category."""
    if not load_models():
        return 'general'  # Default fallback
    
    try:
        # Preprocess text
        processed_text = preprocess_text(text)
        
        if not processed_text:
            return 'general'
        
        # Transform text using vectorizer
        text_vectorized = _category_vectorizer.transform([processed_text])
        
        # Predict category
        prediction = _category_classifier.predict(text_vectorized)[0]
        
        # Get prediction probability
        probabilities = _category_classifier.predict_proba(text_vectorized)[0]
        max_probability = max(probabilities)
        
        # If confidence is too low, return general
        if max_probability < 0.3:
            logger.info(f"Low confidence ({max_probability:.3f}) for category prediction, using 'general'")
            return 'general'
        
        logger.info(f"Category prediction: {prediction} (confidence: {max_probability:.3f})")
        return prediction
        
    except Exception as e:
        logger.error(f"Error predicting category: {e}")
        return 'general'


def predict_priority(text):
    """Predict complaint priority."""
    if not load_models():
        return 'medium'  # Default fallback
    
    try:
        # Preprocess text
        processed_text = preprocess_text(text)
        
        if not processed_text:
            return 'medium'
        
        # Transform text using vectorizer
        text_vectorized = _priority_vectorizer.transform([processed_text])
        
        # Predict priority
        prediction = _priority_classifier.predict(text_vectorized)[0]
        
        # Get prediction probability
        probabilities = _priority_classifier.predict_proba(text_vectorized)[0]
        max_probability = max(probabilities)
        
        # If confidence is too low, return medium
        if max_probability < 0.3:
            logger.info(f"Low confidence ({max_probability:.3f}) for priority prediction, using 'medium'")
            return 'medium'
        
        logger.info(f"Priority prediction: {prediction} (confidence: {max_probability:.3f})")
        return prediction
        
    except Exception as e:
        logger.error(f"Error predicting priority: {e}")
        return 'medium'


def predict_complaint(text):
    """
    Predict both category and priority for a complaint.
    
    Args:
        text (str): The complaint text
        
    Returns:
        tuple: (category, priority)
    """
    category = predict_category(text)
    priority = predict_priority(text)
    
    return category, priority


def get_prediction_confidence(text, prediction_type='category'):
    """
    Get prediction confidence scores.
    
    Args:
        text (str): The complaint text
        prediction_type (str): 'category' or 'priority'
        
    Returns:
        dict: Prediction probabilities for each class
    """
    if not load_models():
        return {}
    
    try:
        processed_text = preprocess_text(text)
        
        if prediction_type == 'category':
            text_vectorized = _category_vectorizer.transform([processed_text])
            probabilities = _category_classifier.predict_proba(text_vectorized)[0]
            classes = _category_classifier.classes_
        elif prediction_type == 'priority':
            text_vectorized = _priority_vectorizer.transform([processed_text])
            probabilities = _priority_classifier.predict_proba(text_vectorized)[0]
            classes = _priority_classifier.classes_
        else:
            return {}
        
        # Create confidence dictionary
        confidence_dict = dict(zip(classes, probabilities))
        
        return confidence_dict
        
    except Exception as e:
        logger.error(f"Error getting prediction confidence: {e}")
        return {}


def analyze_complaint(text):
    """
    Comprehensive complaint analysis.
    
    Args:
        text (str): The complaint text
        
    Returns:
        dict: Analysis results including predictions and confidence scores
    """
    category, priority = predict_complaint(text)
    category_confidence = get_prediction_confidence(text, 'category')
    priority_confidence = get_prediction_confidence(text, 'priority')
    
    analysis = {
        'text': text,
        'predicted_category': category,
        'predicted_priority': priority,
        'category_confidence': category_confidence,
        'priority_confidence': priority_confidence,
        'category_confidence_score': category_confidence.get(category, 0),
        'priority_confidence_score': priority_confidence.get(priority, 0),
    }
    
    return analysis


# Test function for development
def test_predictions():
    """Test the prediction functions with sample texts."""
    test_texts = [
        "I was charged twice for the same service and need a refund immediately",
        "The website is not working and I can't access my account",
        "The customer service representative was very rude to me",
        "I have a general question about your services",
        "The system crashed and I lost all my data",
        "I need help with my billing statement",
    ]
    
    print("Testing AI Predictions:")
    print("=" * 50)
    
    for text in test_texts:
        analysis = analyze_complaint(text)
        print(f"\nText: {text}")
        print(f"Predicted Category: {analysis['predicted_category']} (confidence: {analysis['category_confidence_score']:.3f})")
        print(f"Predicted Priority: {analysis['predicted_priority']} (confidence: {analysis['priority_confidence_score']:.3f})")
        print("-" * 30)


if __name__ == "__main__":
    test_predictions()
