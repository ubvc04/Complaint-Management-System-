#!/usr/bin/env python3
"""
Setup script for CMS-Bot
This script helps configure the environment for the Complaint Management System.
"""

import os
import sys
import subprocess
from pathlib import Path

def print_banner():
    """Print setup banner."""
    print("🚀 CMS-Bot Setup")
    print("=" * 50)
    print("Complaint Management System with AI Chatbot")
    print("=" * 50)

def check_python_version():
    """Check if Python version is compatible."""
    print("🐍 Checking Python version...")
    if sys.version_info < (3, 11):
        print("❌ Python 3.11+ is required")
        print(f"   Current version: {sys.version}")
        return False
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    return True

def create_env_file():
    """Create .env file from template."""
    print("\n📝 Creating environment configuration...")
    
    env_file = Path(".env")
    if env_file.exists():
        print("⚠️  .env file already exists")
        response = input("   Do you want to overwrite it? (y/N): ")
        if response.lower() != 'y':
            print("   Skipping .env creation")
            return True
    
    env_content = """# Django Configuration
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database Configuration
DATABASE_URL=sqlite:///db.sqlite3

# Email Configuration (Gmail SMTP)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# AI Configuration - Google Gemini
GEMINI_API_KEY=your-gemini-api-key-here

# Admin Configuration
ADMIN_EMAIL=your-admin-email@gmail.com

# Logging Configuration
LOG_LEVEL=INFO
LOG_FILE=error.log
"""
    
    try:
        with open(env_file, 'w') as f:
            f.write(env_content)
        print("✅ .env file created successfully")
        print("   Please update it with your actual credentials")
        return True
    except Exception as e:
        print(f"❌ Failed to create .env file: {e}")
        return False

def install_dependencies():
    """Install Python dependencies."""
    print("\n📦 Installing dependencies...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False

def download_nltk_data():
    """Download NLTK data."""
    print("\n📚 Downloading NLTK data...")
    try:
        subprocess.check_call([sys.executable, "-m", "nltk.downloader", "all"])
        print("✅ NLTK data downloaded successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to download NLTK data: {e}")
        return False

def download_spacy_model():
    """Download SpaCy model."""
    print("\n🔤 Downloading SpaCy model...")
    try:
        subprocess.check_call([sys.executable, "-m", "spacy", "download", "en_core_web_sm"])
        print("✅ SpaCy model downloaded successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to download SpaCy model: {e}")
        return False

def run_migrations():
    """Run Django migrations."""
    print("\n🗄️  Setting up database...")
    try:
        subprocess.check_call([sys.executable, "manage.py", "makemigrations"])
        subprocess.check_call([sys.executable, "manage.py", "migrate"])
        print("✅ Database setup completed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to setup database: {e}")
        return False

def train_models():
    """Train ML models."""
    print("\n🧠 Training ML models...")
    try:
        subprocess.check_call([sys.executable, "ml/train_models.py"])
        print("✅ ML models trained successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to train models: {e}")
        return False

def print_next_steps():
    """Print next steps for the user."""
    print("\n🎉 Setup completed successfully!")
    print("\n📋 Next steps:")
    print("1. Update the .env file with your credentials:")
    print("   - GEMINI_API_KEY: Get from https://makersuite.google.com/app/apikey")
    print("   - EMAIL_HOST_USER: Your Gmail address")
    print("   - EMAIL_HOST_PASSWORD: Gmail app password")
    print("   - ADMIN_EMAIL: Admin email for notifications")
    print("   - SECRET_KEY: Generate a new Django secret key")
    print("\n2. Create a superuser:")
    print("   python manage.py createsuperuser")
    print("\n3. Run the development server:")
    print("   python manage.py runserver")
    print("\n4. Visit: http://localhost:8000")
    print("\n📖 For more information, see README.md")

def main():
    """Main setup function."""
    print_banner()
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Create environment file
    if not create_env_file():
        sys.exit(1)
    
    # Install dependencies
    if not install_dependencies():
        sys.exit(1)
    
    # Download NLTK data
    if not download_nltk_data():
        print("⚠️  NLTK data download failed, but continuing...")
    
    # Download SpaCy model
    if not download_spacy_model():
        print("⚠️  SpaCy model download failed, but continuing...")
    
    # Run migrations
    if not run_migrations():
        sys.exit(1)
    
    # Train models
    if not train_models():
        print("⚠️  Model training failed, but continuing...")
    
    # Print next steps
    print_next_steps()

if __name__ == "__main__":
    main()
