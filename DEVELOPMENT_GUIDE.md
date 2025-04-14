# ValTarobot Development Guidelines

This document provides essential information for developers working on the ValTarobot project.

## Build/Configuration Instructions

### Environment Setup

1. **Required Environment Variables**:
   ```
   TELEGRAM_TOKEN - Your Telegram bot token
   OPENAI_API_KEY - Your OpenAI API key
   AWS_ACCESS_KEY_ID - AWS access key
   AWS_SECRET_ACCESS_KEY - AWS secret key
   AWS_REGION - AWS region (e.g., us-east-1)
   STRIPE_SECRET_KEY - Optional, for payment processing
   ```

2. **Local Development Setup**:
   ```bash
   # Clone the repository
   git clone <repository-url>
   cd ValTarobot
   
   # Create and activate virtual environment
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   
   # Install dependencies
   pip install -r requirements-lambda.txt  # For Lambda deployment
   # or
   pip install -r requirements-eb.txt      # For Elastic Beanstalk deployment
   # or
   pip install -r requirements-lightsail.txt  # For Lightsail deployment
   ```

3. **Database Initialization**:
   ```bash
   # Initialize DynamoDB tables
   make init-tables
   
   # Load initial data
   make init-cards    # Load Tarot cards
   make init-texts    # Load bot texts
   make init-prompts  # Create sample OpenAI prompts
   
   # Or initialize everything at once
   make init-database
   ```

### Deployment Options

The project supports multiple deployment options:

1. **AWS Lambda Deployment**:
   ```bash
   # Deploy with webhook update
   make deploy-full API_ID=<api-id>
   
   # Deploy code only (no webhook update)
   make deploy-code-only
   ```

2. **AWS Lightsail Deployment**:
   ```bash
   # Manual deployment
   ./deploy_to_lightsail.sh
   
   # Or using GitHub Actions (see DEPLOY_INSTRUCTIONS.md)
   ```

3. **Webhook Configuration**:
   ```bash
   # Set up webhook
   python setup_webhook.py --domain your-domain.com
   
   # Get webhook info
   python setup_webhook.py --info
   
   # Delete webhook
   python setup_webhook.py --delete
   ```

## Testing Information

### Test Configuration

The project uses pytest for testing. The test configuration is defined in `pytest.ini`, which includes:
- Custom markers like `asyncio` for asynchronous tests

### Running Tests

1. **Run All Tests with Coverage**:
   ```bash
   python run_tests.py
   ```
   This will:
   - Run all tests in the `tests/` directory
   - Generate a coverage report in HTML format
   - Display a summary of test results

2. **Run Specific Tests**:
   ```bash
   # Run a specific test file
   python -m pytest tests/test_utils.py -v
   
   # Run a specific test function
   python -m pytest tests/test_utils.py::test_function_name -v
   
   # Run tests with a specific marker
   python -m pytest -m asyncio
   ```

### Adding New Tests

1. **Test File Structure**:
   - Place test files in the `tests/` directory
   - Name test files with the prefix `test_`
   - Name test functions with the prefix `test_`

2. **Test Example**:
   Here's a simple test example:

   ```python
   import pytest
   from datetime import datetime, timezone, timedelta
   
   # Function to test
   def format_reading_time_until_next(last_reading):
       """Format time until next daily reading is available."""
       now = datetime.now(last_reading.tzinfo)
       next_available = last_reading + timedelta(days=1)
       
       time_remaining = next_available - now
       
       hours, remainder = divmod(time_remaining.total_seconds(), 3600)
       minutes, seconds = divmod(remainder, 60)
       
       return f"{int(hours)}h {int(minutes)}m"
   
   # Test function
   def test_format_reading_time_until_next():
       """Test the time formatting function."""
       now = datetime.now(timezone.utc)
       last_reading = now - timedelta(hours=20)
       
       formatted_time = format_reading_time_until_next(last_reading)
       
       # Extract hours from the formatted time
       hours = int(formatted_time.split('h')[0])
       
       # Check that the hours are approximately 4 (allowing for small variations)
       assert 3 <= hours <= 4, f"Expected around 4 hours, got {formatted_time}"
   ```

3. **Using Test Fixtures**:
   - Common test fixtures are defined in `tests/conftest.py`
   - Available fixtures include:
     - `aws_credentials`: Sets up test AWS credentials
     - `dynamodb`: Creates a mock DynamoDB client
     - `sql_engine` and `db_session`: For SQLAlchemy compatibility

## Additional Development Information

### Project Structure

- **Core Components**:
  - `bot.py`: Main Telegram bot implementation
  - `handlers.py`: Message and command handlers
  - `dynamo_models.py`: DynamoDB models
  - `gpt_handler.py`: OpenAI integration
  - `utils.py`: Utility functions

- **Database**:
  - The project uses AWS DynamoDB for data storage
  - Some legacy code may still use SQLAlchemy

### Code Style and Conventions

1. **Python Version**: The project is compatible with Python 3.8+

2. **Error Handling**:
   - Use try/except blocks for operations that might fail
   - Log errors with appropriate severity levels
   - Provide user-friendly error messages

3. **Logging**:
   - Use the standard Python logging module
   - Log important events at appropriate levels (INFO, WARNING, ERROR)

4. **AWS Integration**:
   - Use boto3 for AWS services
   - Use pynamodb for DynamoDB models

### Debugging

1. **Lambda Logs**:
   ```bash
   # Check recent logs
   make check-logs
   
   # Analyze logs for the last 24 hours
   make analyze-logs
   
   # Create a log dashboard
   make create-log-dashboard
   ```

2. **Lightsail Logs**:
   ```bash
   # Bot logs
   sudo journalctl -u tarot-bot.service
   
   # Admin logs
   sudo journalctl -u tarot-admin.service
   ```

3. **Local Testing**:
   - Use the `test_lambda_locally.py` script to test Lambda functions locally
   - Use the `test_telegram_api.py` script to test Telegram API integration

### Common Issues and Solutions

1. **DynamoDB Connection Issues**:
   - Verify AWS credentials and region
   - Check IAM permissions
   - Run `python check_dynamodb_connection.py` to test connectivity

2. **Webhook Problems**:
   - Ensure the domain has a valid SSL certificate
   - Check webhook info with `python setup_webhook.py --info`
   - Try deleting and recreating the webhook

3. **OpenAI API Issues**:
   - Verify the API key is valid
   - Check for rate limiting or quota issues
   - Test with `python test_gpt_handler.py`