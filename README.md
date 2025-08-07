# CMS-Bot: Intelligent Complaint Management System

A comprehensive, production-grade Complaint Management System with an intelligent AI chatbot and automated ticketing system. Built with Django and powered by Google Gemini AI for intelligent complaint processing and resolution.

## 🚀 Features

- **AI-Powered Chatbot**: Powered by Google Gemini AI for intelligent conversation and problem resolution
- **Intelligent Complaint Management**: AI-powered categorization and prioritization
- **User Authentication**: Secure registration and login system
- **Real-time Status Tracking**: Monitor complaint progress with detailed analytics
- **Admin Dashboard**: Comprehensive analytics and management tools
- **Responsive UI**: Modern, responsive design with dark/light mode
- **Email Notifications**: Automated email notifications for status updates
- **SLA Monitoring**: Automated service level agreement monitoring
- **Feedback System**: User feedback collection and analysis

## 🛠️ Technology Stack

- **Backend**: Django 5.2.5
- **Database**: SQLite (development) / PostgreSQL (production)
- **AI Model**: Google Gemini AI
- **ML Libraries**: Scikit-learn, spaCy, NLTK
- **Frontend**: Bootstrap 5, Custom CSS/JS
- **Deployment**: Gunicorn
- **Email**: SMTP (Gmail)

## 📋 Prerequisites

- Python 3.11+
- Virtual environment
- Google Gemini API key
- Gmail account (for email notifications)

## 🚀 Quick Setup

### 1. Clone and Setup Environment

```bash
# Clone the repository
git clone <repository-url>
cd CMS-bot

# Create virtual environment
python3.11 -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 2. Install Dependencies

```bash
# Install all dependencies
pip install -r requirements.txt

# Download NLTK data
python -m nltk.downloader all

# Download SpaCy model
python -m spacy download en_core_web_sm
```

### 3. Environment Configuration

Create a `.env` file in the project root:

```bash
# Django Configuration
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
```

### 4. Database Setup

```bash
# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser (optional)
python manage.py createsuperuser
```

### 5. Train AI Models

```bash
# Train complaint categorization and priority models
python ml/train_models.py
```

### 6. Run the Application

```bash
# Start the development server
python manage.py runserver

# Or run with Gunicorn for production-like environment
gunicorn complaint_system.wsgi:application
```

## 🤖 AI Chatbot Features

The system uses Google Gemini AI for:

- **Intelligent Conversations**: Natural language understanding and generation
- **Context Awareness**: Remembers conversation history
- **Intent Recognition**: Automatically detects user intentions
- **Complaint Analysis**: Categorizes and prioritizes issues
- **Direct Problem Solving**: Resolves common issues without ticket creation
- **Smart Escalation**: Routes complex issues to human admins

### AI Capabilities

- **Technical Support**: WiFi, password, app, and website issues
- **Billing Assistance**: Refunds, duplicate charges, payment methods
- **Account Management**: Profile updates, settings, access issues
- **Status Inquiries**: Complaint tracking and updates
- **General Inquiries**: Service information and guidance

## 📊 System Architecture

```
CMS-bot/
├── complaint_system/     # Django settings
├── users/               # User authentication
├── tickets/             # Complaint & ticket management
├── chatbot/             # AI chatbot integration
│   ├── gemini_chatbot.py # Gemini AI integration
│   └── views.py         # Chatbot API endpoints
├── ml/                  # Machine learning models
│   ├── train_models.py  # Model training scripts
│   └── predictor.py     # Prediction utilities
├── dashboard/           # Admin dashboard
├── notifications/       # Email notification system
├── templates/           # HTML templates
├── static/              # CSS, JS, images
└── requirements.txt     # Dependencies
```

## 🎯 Usage

### For Users

1. **Register/Login**: Create an account or sign in
2. **Chat with AI**: Use the chatbot for immediate assistance
3. **Submit Complaints**: Create tickets when needed
4. **Track Progress**: Monitor complaint status
5. **Get Updates**: Receive email notifications on progress
6. **Provide Feedback**: Rate resolution quality

### For Administrators

1. **Dashboard Access**: View analytics and manage tickets
2. **AI Insights**: Review AI categorization and prioritization
3. **User Management**: Manage user accounts and permissions
4. **System Monitoring**: Track performance and escalations
5. **SLA Management**: Monitor service level agreements
6. **Email Management**: Configure notification settings

## 🧠 AI Model Training

### Training Data

The system uses ML models for:

1. **Category Predictor**: Classifies complaints into categories
2. **Priority Predictor**: Determines issue priority levels

### Training Process

```bash
# Train models with your data
python ml/train_models.py

# Models are automatically saved and loaded
```

### Customization

- Add training data to `ml/data/complaints.csv`
- Modify feature extraction in `ml/predictor.py`
- Adjust model parameters in `ml/train_models.py`

## 🔒 Security Features

- **Secure Authentication**: Django's built-in security
- **CSRF Protection**: Cross-site request forgery protection
- **Input Validation**: Comprehensive form validation
- **Environment Variables**: Secure credential management
- **Data Privacy**: Configurable data retention policies

## 🚀 Deployment

### Local Production

```bash
# Collect static files
python manage.py collectstatic

# Run with Gunicorn
gunicorn complaint_system.wsgi:application --bind 0.0.0.0:8000
```

### Production Considerations

- Use PostgreSQL for production database
- Configure proper logging
- Set up SSL certificates
- Use environment variables for secrets
- Monitor system resources
- Set up automated backups

## 🐛 Troubleshooting

### Common Issues

1. **API Key Errors**
   ```bash
   # Ensure GEMINI_API_KEY is set in .env file
   # Verify API key is valid and has proper permissions
   ```

2. **Email Configuration**
   ```bash
   # Check Gmail app password settings
   # Verify EMAIL_HOST_USER and EMAIL_HOST_PASSWORD
   ```

3. **Database Errors**
   ```bash
   # Reset database if needed
   rm db.sqlite3
   python manage.py makemigrations
   python manage.py migrate
   ```

### Logs

Check `error.log` for detailed error information:

```bash
tail -f error.log
```

## 📈 Performance

### System Performance

- **Response Time**: ~1-3 seconds per AI response
- **Concurrent Users**: Handles multiple users simultaneously
- **Database**: Optimized queries with proper indexing
- **Caching**: Response caching for improved performance

### Optimization Tips

- Use production database (PostgreSQL)
- Configure proper logging levels
- Implement response caching
- Monitor memory usage
- Use CDN for static files

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🆘 Support

For issues and questions:

1. Check the troubleshooting section
2. Review error logs
3. Create an issue in the repository
4. Contact the development team

## 🔧 Configuration Files

- `.env` - Environment variables (create from template)
- `config.env.example` - Example configuration
- `requirements.txt` - Python dependencies
- `Procfile` - Deployment configuration

---

**Note**: This system requires a Google Gemini API key for AI functionality. Ensure you have proper API access and quotas configured.
