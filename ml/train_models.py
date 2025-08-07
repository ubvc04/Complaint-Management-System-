"""
Machine Learning Model Training for Complaint Management System

This script trains models for complaint categorization and priority prediction.
"""

import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
import joblib
import logging
from pathlib import Path
import os

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Define paths
BASE_DIR = Path(__file__).resolve().parent
MODELS_DIR = BASE_DIR / 'models'
DATA_DIR = BASE_DIR / 'data'

# Create directories if they don't exist
MODELS_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)


def create_sample_data():
    """Create sample training data for the models."""
    
    # Sample complaints with categories and priorities
    sample_data = [
        # Billing complaints
        {"text": "I was charged twice for the same service", "category": "billing", "priority": "high"},
        {"text": "My bill is incorrect and I need a refund", "category": "billing", "priority": "high"},
        {"text": "I was overcharged for my subscription", "category": "billing", "priority": "medium"},
        {"text": "I need help understanding my bill", "category": "billing", "priority": "low"},
        {"text": "I want to cancel my subscription", "category": "billing", "priority": "medium"},
        
        # Technical complaints
        {"text": "The website is not working properly", "category": "technical", "priority": "high"},
        {"text": "I can't log into my account", "category": "technical", "priority": "high"},
        {"text": "The app keeps crashing", "category": "technical", "priority": "high"},
        {"text": "The system is very slow", "category": "technical", "priority": "medium"},
        {"text": "I need help with the interface", "category": "technical", "priority": "low"},
        
        # Service complaints
        {"text": "The customer service was terrible", "category": "service", "priority": "high"},
        {"text": "The representative was rude to me", "category": "service", "priority": "high"},
        {"text": "I waited on hold for 2 hours", "category": "service", "priority": "medium"},
        {"text": "The service quality has declined", "category": "service", "priority": "medium"},
        {"text": "I have a general question", "category": "service", "priority": "low"},
        
        # Product complaints
        {"text": "The product arrived damaged", "category": "product", "priority": "high"},
        {"text": "The item is defective", "category": "product", "priority": "high"},
        {"text": "The product doesn't work as advertised", "category": "product", "priority": "medium"},
        {"text": "I need a replacement", "category": "product", "priority": "medium"},
        {"text": "The product quality is poor", "category": "product", "priority": "low"},
        
        # General complaints
        {"text": "I have a general inquiry", "category": "general", "priority": "low"},
        {"text": "I need information about your services", "category": "general", "priority": "low"},
        {"text": "Can you help me with something", "category": "general", "priority": "low"},
        {"text": "I have a question", "category": "general", "priority": "low"},
        {"text": "I need assistance", "category": "general", "priority": "low"},
        
        # Urgent complaints
        {"text": "URGENT: System is down and I can't work", "category": "technical", "priority": "urgent"},
        {"text": "EMERGENCY: I lost all my data", "category": "technical", "priority": "urgent"},
        {"text": "CRITICAL: Security breach detected", "category": "technical", "priority": "urgent"},
        {"text": "IMMEDIATE: Service outage affecting customers", "category": "service", "priority": "urgent"},
        {"text": "ASAP: Payment system not working", "category": "billing", "priority": "urgent"},
    ]
    
    # Create more variations
    variations = []
    for item in sample_data:
        # Add variations with different wording
        base_text = item["text"]
        category = item["category"]
        priority = item["priority"]
        
        variations.append(item)
        
        # Add some variations
        if "charged" in base_text.lower():
            variations.append({
                "text": f"I was billed incorrectly for {base_text.split('for')[-1] if 'for' in base_text else 'the service'}",
                "category": category,
                "priority": priority
            })
        
        if "website" in base_text.lower():
            variations.append({
                "text": f"The site is not loading properly",
                "category": category,
                "priority": priority
            })
        
        if "customer service" in base_text.lower():
            variations.append({
                "text": f"Support team was unhelpful",
                "category": category,
                "priority": priority
            })
    
    return variations


def train_category_model(data):
    """Train the category classification model."""
    logger.info("Training category classification model...")
    
    # Prepare data
    texts = [item["text"] for item in data]
    categories = [item["category"] for item in data]
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        texts, categories, test_size=0.2, random_state=42, stratify=categories
    )
    
    # Create and fit vectorizer
    vectorizer = TfidfVectorizer(
        max_features=1000,
        stop_words='english',
        ngram_range=(1, 2),
        min_df=1,
        max_df=0.9
    )
    
    X_train_vectorized = vectorizer.fit_transform(X_train)
    X_test_vectorized = vectorizer.transform(X_test)
    
    # Train classifier
    classifier = RandomForestClassifier(
        n_estimators=100,
        random_state=42,
        class_weight='balanced'
    )
    
    classifier.fit(X_train_vectorized, y_train)
    
    # Evaluate
    y_pred = classifier.predict(X_test_vectorized)
    accuracy = accuracy_score(y_test, y_pred)
    
    logger.info(f"Category model accuracy: {accuracy:.3f}")
    logger.info("\nCategory Classification Report:")
    logger.info(classification_report(y_test, y_pred))
    
    # Save models
    joblib.dump(vectorizer, MODELS_DIR / 'category_vectorizer.pkl')
    joblib.dump(classifier, MODELS_DIR / 'category_classifier.pkl')
    
    logger.info("Category model saved successfully")
    
    return vectorizer, classifier, accuracy


def train_priority_model(data):
    """Train the priority classification model."""
    logger.info("Training priority classification model...")
    
    # Prepare data
    texts = [item["text"] for item in data]
    priorities = [item["priority"] for item in data]
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        texts, priorities, test_size=0.2, random_state=42, stratify=priorities
    )
    
    # Create and fit vectorizer
    vectorizer = TfidfVectorizer(
        max_features=1000,
        stop_words='english',
        ngram_range=(1, 2),
        min_df=1,
        max_df=0.9
    )
    
    X_train_vectorized = vectorizer.fit_transform(X_train)
    X_test_vectorized = vectorizer.transform(X_test)
    
    # Train classifier
    classifier = RandomForestClassifier(
        n_estimators=100,
        random_state=42,
        class_weight='balanced'
    )
    
    classifier.fit(X_train_vectorized, y_train)
    
    # Evaluate
    y_pred = classifier.predict(X_test_vectorized)
    accuracy = accuracy_score(y_test, y_pred)
    
    logger.info(f"Priority model accuracy: {accuracy:.3f}")
    logger.info("\nPriority Classification Report:")
    logger.info(classification_report(y_test, y_pred))
    
    # Save models
    joblib.dump(vectorizer, MODELS_DIR / 'priority_vectorizer.pkl')
    joblib.dump(classifier, MODELS_DIR / 'priority_classifier.pkl')
    
    logger.info("Priority model saved successfully")
    
    return vectorizer, classifier, accuracy


def test_models():
    """Test the trained models with sample texts."""
    logger.info("Testing trained models...")
    
    # Load models
    try:
        category_vectorizer = joblib.load(MODELS_DIR / 'category_vectorizer.pkl')
        category_classifier = joblib.load(MODELS_DIR / 'category_classifier.pkl')
        priority_vectorizer = joblib.load(MODELS_DIR / 'priority_vectorizer.pkl')
        priority_classifier = joblib.load(MODELS_DIR / 'priority_classifier.pkl')
    except FileNotFoundError:
        logger.error("Models not found. Please train the models first.")
        return
    
    # Test texts
    test_texts = [
        "I was charged twice for the same service and need a refund immediately",
        "The website is not working and I can't access my account",
        "The customer service representative was very rude to me",
        "I have a general question about your services",
        "The system crashed and I lost all my data",
        "I need help with my billing statement",
        "URGENT: System is down and I can't work",
        "The product arrived damaged",
    ]
    
    logger.info("\n" + "="*60)
    logger.info("MODEL TESTING RESULTS")
    logger.info("="*60)
    
    for text in test_texts:
        # Predict category
        text_vectorized = category_vectorizer.transform([text])
        category_pred = category_classifier.predict(text_vectorized)[0]
        category_prob = max(category_classifier.predict_proba(text_vectorized)[0])
        
        # Predict priority
        text_vectorized = priority_vectorizer.transform([text])
        priority_pred = priority_classifier.predict(text_vectorized)[0]
        priority_prob = max(priority_classifier.predict_proba(text_vectorized)[0])
        
        logger.info(f"\nText: {text}")
        logger.info(f"Category: {category_pred} (confidence: {category_prob:.3f})")
        logger.info(f"Priority: {priority_pred} (confidence: {priority_prob:.3f})")
        logger.info("-" * 40)


def main():
    """Main training function."""
    logger.info("Starting ML model training...")
    
    # Create sample data
    logger.info("Creating sample training data...")
    data = create_sample_data()
    
    # Save sample data
    df = pd.DataFrame(data)
    df.to_csv(DATA_DIR / 'complaints.csv', index=False)
    logger.info(f"Sample data saved to {DATA_DIR / 'complaints.csv'}")
    
    # Train models
    logger.info(f"Training with {len(data)} samples...")
    
    category_vectorizer, category_classifier, category_accuracy = train_category_model(data)
    priority_vectorizer, priority_classifier, priority_accuracy = train_priority_model(data)
    
    # Test models
    test_models()
    
    logger.info("\n" + "="*60)
    logger.info("TRAINING COMPLETED")
    logger.info("="*60)
    logger.info(f"Category Model Accuracy: {category_accuracy:.3f}")
    logger.info(f"Priority Model Accuracy: {priority_accuracy:.3f}")
    logger.info(f"Models saved to: {MODELS_DIR}")
    logger.info("="*60)


if __name__ == "__main__":
    main()
