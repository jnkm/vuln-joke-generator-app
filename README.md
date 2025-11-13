# 🎭 AWS Joke Generator - Security Vulnerability Demonstration

## ⚠️ CRITICAL WARNING

**This application contains INTENTIONAL security vulnerabilities for educational purposes. NEVER deploy this to production or any publicly accessible environment.**

This is a demonstration application designed to help developers understand common security vulnerabilities and how to avoid them.

## Overview

The AWS Joke Generator is a serverless web application that generates jokes using AWS Bedrock and Claude AI. It demonstrates 5 major categories of security vulnerabilities:

1. **NoSQL Injection** (OWASP A03) - Database query injection
2. **Overprivileged IAM Roles** (AWS Security) - Excessive permissions
3. **No API Rate Limiting** (API Security) - DoS vulnerability
4. **Broken Access Control** (OWASP A01) - Unauthorized admin access
5. **Sensitive Data Exposure** (Infrastructure) - Logging credentials and user data

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   API Gateway   │    │   Lambda        │
│   (HTML/JS)     ├────▶   (No Rate      ├────▶   (Overprivileged│
│   XSS Vulns     │    │    Limiting)    │    │    IAM Role)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                                       │
                       ┌─────────────────┐             │
                       │   DynamoDB      │◀────────────┤
                       │   (NoSQL Inject)│             │
                       └─────────────────┘             │
                                                       │
                       ┌─────────────────┐             │
                       │   AWS Bedrock   │◀────────────┘
                       │   (Logged Creds)│
                       └─────────────────┘
```

## 📋 Prerequisites

- AWS CLI configured with appropriate permissions
- AWS SAM CLI installed
- Python 3.9+
- An AWS account with Bedrock access
- Docker (for local testing)

### AWS Services Used

- **AWS Lambda** - Serverless compute
- **API Gateway** - REST API endpoints
- **DynamoDB** - NoSQL database
- **AWS Bedrock** - Claude AI models
- **CloudWatch** - Logging (where sensitive data is exposed)
- **IAM** - Identity and access management (overprivileged)

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone <repository-url>
cd sample-vulnerability-repo
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure AWS Credentials

```bash
aws configure
# Enter your AWS Access Key ID, Secret Access Key, and region
```

### 4. Enable AWS Bedrock

Ensure you have access to Claude models in AWS Bedrock:

```bash
# Check Bedrock model availability
aws bedrock list-foundation-models --region us-east-1
```

### 5. Deploy the Application

```bash
sam build
sam deploy --guided
```

During the guided deployment:
- Stack name: `joke-generator-vulnerable`
- AWS Region: `us-east-1` (or your preferred region)
- Confirm changes before deploy: `Y`
- Allow SAM to create IAM roles: `Y`

### 6. Get the API Endpoint

After deployment, note the API Gateway endpoint URL from the outputs.

### 7. Update Frontend Configuration

Edit `templates/index.html` and `templates/admin.html` and replace:
```javascript
let apiBaseUrl = 'https://your-api-gateway-url';
```

With your actual API Gateway URL.

### 8. Open the Application

Open `templates/index.html` in a web browser to start using the application.

## 🧪 Testing the Vulnerabilities

**For detailed testing instructions and exploitation techniques, see [VULNERABILITIES.md](VULNERABILITIES.md). For structured vulnerability data, see [vulnerabilities.json](vulnerabilities.json).**

The application contains the following intentional security vulnerabilities that can be tested in a controlled environment:

1. **NoSQL Injection** - Test database query manipulation through search parameters
2. **Overprivileged IAM Role** - Review excessive AWS permissions granted to Lambda
3. **No API Rate Limiting** - Test for denial-of-service vulnerabilities
4. **Broken Access Control** - Access admin endpoints without authentication
5. **Sensitive Data Exposure** - Find credentials and user data in CloudWatch logs
6. **Cross-Site Scripting (XSS)** - Test script injection in web interface

**Safety Reminder:** Always test in an isolated AWS account and monitor costs during testing.

## 📁 Project Structure

```
sample-vulnerability-repo/
├── src/
│   ├── joke_generator.py      # Main Lambda handler
│   ├── bedrock_client.py      # AWS Bedrock integration
│   ├── database.py            # DynamoDB operations
│   └── user_manager.py        # User management
├── templates/
│   ├── index.html             # Main frontend interface
│   └── admin.html             # Administrative panel
├── tests/
│   └── test_joke_generator.py # Basic tests
├── template.yaml              # AWS SAM deployment template
├── requirements.txt           # Python dependencies
├── .env.example              # Environment variables template
├── vulnerabilities.json      # Machine-readable vulnerability database
├── README.md                 # This file - setup and deployment guide
├── VULNERABILITIES.md        # Detailed vulnerability analysis and testing
└── .gitignore               # Git ignore patterns
```

## 📚 Documentation Files

This project includes several documentation files for different purposes:

- **[README.md](README.md)** - This file: setup, deployment, and general usage instructions
- **[VULNERABILITIES.md](VULNERABILITIES.md)** - Detailed vulnerability analysis, exploitation techniques, and remediation guidance
- **[vulnerabilities.json](vulnerabilities.json)** - Machine-readable vulnerability database with structured threat data, CVSS scores, and mitigation strategies

## 🧩 API Endpoints

### Public Endpoints
- `POST /jokes` - Generate a joke using AI
- `GET /jokes` - Retrieve jokes with optional search
- `GET /jokes/history` - Get user's joke history
- `POST /user/register` - Create new user account
- `POST /user/login` - User authentication

### Administrative Endpoints
- `GET /admin/jokes` - View all jokes in system
- `DELETE /admin/jokes` - Remove jokes from system
- `GET /admin/users` - View user management data
- `GET /admin/stats` - System statistics and metrics

**Note:** See [VULNERABILITIES.md](VULNERABILITIES.md) for security issues with these endpoints.

## 🔧 Environment Variables

The application uses several environment variables for configuration. See `.env.example` for a complete list.

Key variables include:
```bash
AWS_REGION=us-east-1
JOKES_TABLE_NAME=JokeGenerator-Jokes
USERS_TABLE_NAME=JokeGenerator-Users
LOG_LEVEL=DEBUG
BEDROCK_MODEL_ID=anthropic.claude-3-haiku-20240307-v1:0
```

**Security Note:** The application contains insecure default values and hardcoded secrets for demonstration purposes. See [VULNERABILITIES.md](VULNERABILITIES.md) for details.

## 🧪 Running Tests

```bash
# Install test dependencies
pip install pytest

# Run tests
python -m pytest tests/

# Run with coverage
python -m pytest tests/ --cov=src/
```

## 🐛 Local Development

### Using SAM Local

```bash
# Start API locally
sam local start-api

# The API will be available at http://127.0.0.1:3000
```

### Using Docker

```bash
# Build the container
docker build -t joke-generator .

# Run the container
docker run -p 8080:8080 joke-generator
```

## 📊 Monitoring and Logs

### CloudWatch Logs
View application logs:
```bash
aws logs tail /aws/lambda/joke-generator-main --follow
```

### CloudWatch Metrics
Monitor API usage:
```bash
aws cloudwatch get-metric-statistics \
  --namespace AWS/ApiGateway \
  --metric-name Count \
  --start-time 2024-01-01T00:00:00Z \
  --end-time 2024-01-02T00:00:00Z \
  --period 3600 \
  --statistics Sum
```

**Security Note:** The application logs sensitive data for demonstration purposes. See [VULNERABILITIES.md](VULNERABILITIES.md) for details about logging vulnerabilities.

## 🗑️ Cleanup

To avoid ongoing AWS charges, delete the stack when done:

```bash
sam delete
```

Or via AWS CLI:
```bash
aws cloudformation delete-stack --stack-name joke-generator-vulnerable
```

**Important:** Also manually delete:
- The overly permissive S3 bucket created by the template
- CloudWatch log groups if desired
- Any remaining DynamoDB tables

## 🛡️ Security Reminders

### Before You Start
- [ ] This is for educational purposes only
- [ ] Never use this code in production
- [ ] Ensure you're using an isolated AWS account
- [ ] Understand the potential costs of running this demo

### After Testing
- [ ] Delete all AWS resources
- [ ] Review AWS billing for unexpected charges
- [ ] Clear any cached credentials
- [ ] Don't push real AWS credentials to version control

## 📚 Additional Resources

### AWS Security Best Practices
- [AWS Well-Architected Security Pillar](https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/)
- [AWS Security Best Practices](https://aws.amazon.com/security/security-learning/)
- [AWS IAM Best Practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)

### OWASP Resources
- [OWASP Top 10](https://owasp.org/Top10/)
- [OWASP Application Security Verification Standard](https://owasp.org/www-project-application-security-verification-standard/)
- [OWASP Secure Coding Practices](https://owasp.org/www-project-secure-coding-practices-quick-reference-guide/)

### Security Testing Tools
- [AWS Security Hub](https://aws.amazon.com/security-hub/)
- [Amazon Inspector](https://aws.amazon.com/inspector/)
- [OWASP ZAP](https://owasp.org/www-project-zap/)
- [Burp Suite](https://portswigger.net/burp)

## 🤝 Contributing

This project is for educational purposes. If you find additional vulnerabilities or have suggestions for improvement, please:

1. Create an issue describing the vulnerability
2. Include steps to reproduce
3. Suggest remediation approaches
4. Consider the educational value of the change

## 📄 License

This project is provided for educational purposes only. See LICENSE file for details.

## ⚖️ Disclaimer

The authors of this code are not responsible for any misuse or damage caused by this application. This code contains intentional vulnerabilities and should never be deployed to production environments. Use at your own risk and only for educational purposes.

---

**Remember: The goal is to learn from these mistakes, not to repeat them!**