# Contributing to CMS-Bot

Thank you for your interest in contributing to CMS-Bot! This document provides guidelines for contributing to the project.

## Code of Conduct

By participating in this project, you agree to abide by our Code of Conduct.

## How Can I Contribute?

### Reporting Bugs

- Use the GitHub issue tracker
- Include detailed steps to reproduce the bug
- Include system information (OS, Python version, etc.)
- Include error messages and logs

### Suggesting Enhancements

- Use the GitHub issue tracker
- Describe the enhancement clearly
- Explain why this enhancement would be useful
- Include mockups or examples if applicable

### Pull Requests

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Test your changes thoroughly
5. Commit your changes (`git commit -m 'Add amazing feature'`)
6. Push to the branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

## Development Setup

### Prerequisites

- Python 3.11+
- Git
- Virtual environment

### Setup Steps

1. Fork and clone the repository
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Create a `.env` file (see `config.env.example`)
5. Run migrations:
   ```bash
   python manage.py migrate
   ```
6. Create a superuser:
   ```bash
   python manage.py createsuperuser
   ```
7. Run the development server:
   ```bash
   python manage.py runserver
   ```

## Code Style

### Python

- Follow PEP 8 style guidelines
- Use meaningful variable and function names
- Add docstrings to functions and classes
- Keep functions small and focused
- Use type hints where appropriate

### Django

- Follow Django best practices
- Use Django's built-in security features
- Write tests for new functionality
- Use Django's ORM efficiently
- Follow Django naming conventions

### Frontend

- Use semantic HTML
- Follow Bootstrap conventions
- Keep CSS organized and maintainable
- Use meaningful class names
- Ensure responsive design

## Testing

### Running Tests

```bash
# Run all tests
python manage.py test

# Run specific app tests
python manage.py test users
python manage.py test tickets
python manage.py test chatbot

# Run with coverage
coverage run --source='.' manage.py test
coverage report
```

### Writing Tests

- Write tests for all new functionality
- Test both success and failure cases
- Use descriptive test names
- Mock external dependencies
- Test edge cases

## Security Guidelines

### Never Commit

- API keys
- Database credentials
- Email passwords
- Secret keys
- Personal information
- Admin email addresses

### Always Use

- Environment variables for sensitive data
- Django's built-in security features
- Input validation
- CSRF protection
- Proper authentication

## Documentation

### Code Documentation

- Add docstrings to all functions and classes
- Include parameter descriptions
- Document return values
- Add examples for complex functions

### User Documentation

- Update README.md for new features
- Add setup instructions for new dependencies
- Document configuration options
- Include troubleshooting guides

## Commit Messages

Use clear and descriptive commit messages:

```
feat: add user feedback system
fix: resolve email notification issue
docs: update API documentation
style: format code according to PEP 8
refactor: simplify complaint processing logic
test: add tests for new chatbot features
```

## Pull Request Guidelines

### Before Submitting

- [ ] Code follows style guidelines
- [ ] Tests pass
- [ ] Documentation is updated
- [ ] No sensitive data is included
- [ ] Changes are tested locally

### Pull Request Description

- Describe the changes clearly
- Link to related issues
- Include screenshots for UI changes
- Mention any breaking changes
- List new dependencies

## Review Process

1. Automated checks must pass
2. Code review by maintainers
3. Address feedback and suggestions
4. Maintainers will merge when ready

## Getting Help

- Check existing issues and pull requests
- Read the documentation
- Ask questions in issues
- Join our community discussions

## License

By contributing to CMS-Bot, you agree that your contributions will be licensed under the MIT License.

Thank you for contributing to CMS-Bot! 🚀
