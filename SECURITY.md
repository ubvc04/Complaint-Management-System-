# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |

## Reporting a Vulnerability

If you discover a security vulnerability within this project, please send an email to the project maintainers. All security vulnerabilities will be promptly addressed.

## Security Best Practices

### Environment Variables

This project uses environment variables to store sensitive configuration. Never commit the following to version control:

- API Keys (Gemini, etc.)
- Database credentials
- Email credentials
- Secret keys
- Admin email addresses

### Required Environment Variables

Create a `.env` file in the project root with the following variables:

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

### Security Checklist

Before deploying to production:

- [ ] Change the default Django secret key
- [ ] Set `DEBUG=False` in production
- [ ] Configure proper `ALLOWED_HOSTS`
- [ ] Use HTTPS in production
- [ ] Set up proper database credentials
- [ ] Configure email credentials securely
- [ ] Set up proper logging
- [ ] Review and update admin email addresses
- [ ] Ensure API keys have proper permissions
- [ ] Set up proper backup procedures

### API Key Security

- Never hardcode API keys in source code
- Use environment variables for all API keys
- Regularly rotate API keys
- Use the minimum required permissions for API keys
- Monitor API key usage for unusual activity

### Database Security

- Use strong database passwords
- Limit database access to necessary users only
- Regularly backup database
- Use connection encryption (SSL/TLS)
- Keep database software updated

### Email Security

- Use app-specific passwords for Gmail
- Enable 2-factor authentication on email accounts
- Use TLS encryption for email transmission
- Regularly review email access logs

### Code Security

- Keep all dependencies updated
- Use HTTPS for all external communications
- Validate all user inputs
- Use Django's built-in security features
- Implement proper authentication and authorization

### Deployment Security

- Use environment-specific configuration files
- Set up proper firewall rules
- Use secure hosting providers
- Implement proper monitoring and logging
- Regular security audits

## File Security

The following files should never be committed to version control:

- `.env` files
- `db.sqlite3` (database files)
- `*.log` files
- API key files
- Certificate files
- Backup files

These are already included in the `.gitignore` file.

## Updates and Patches

- Regularly update Django and all dependencies
- Monitor security advisories for used packages
- Apply security patches promptly
- Test updates in development before production

## Contact

For security-related issues, please contact the project maintainers through the repository issues page.
