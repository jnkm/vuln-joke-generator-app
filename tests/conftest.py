"""
Pytest configuration file for AWS Joke Generator tests.
Sets up environment variables from .env.example to allow tests to run.
"""
import os
import pytest
import boto3
from pathlib import Path
from dotenv import load_dotenv
from moto import mock_dynamodb
from unittest.mock import Mock, patch

load_dotenv(dotenv_path=Path(__file__).parent.parent / '.env.example')

assert 'AWS_REGION' in os.environ, "AWS_REGION not set in environment variables"

# Override specific values that need to be safe for testing
test_overrides = {
    'AWS_ACCESS_KEY_ID': 'test-access-key-12345',
    'AWS_SECRET_ACCESS_KEY': 'test-secret-key-67890',
    'JOKES_TABLE_NAME': 'test-JokeGenerator-Jokes',
    'USERS_TABLE_NAME': 'test-JokeGenerator-Users',
}

for key, value in test_overrides.items():
    os.environ[key] = value


@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """
    Ensure test environment is properly configured.

    Environment variables are loaded at module level above to ensure
    they're available before any imports happen.
    """
    # Verify critical environment variables are set
    required_vars = ['AWS_REGION', 'AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY']
    for var in required_vars:
        if var not in os.environ:
            raise RuntimeError(f"Required environment variable {var} is not set")

    # Note: These test values will still trigger the vulnerability logging
    # which is good for educational purposes - we want to see the logging
    # behavior even in tests to validate the vulnerability exists

    yield  # Run the tests


@pytest.fixture(scope="function", autouse=True)
def aws_credentials():
    """Mocked AWS Credentials for moto."""
    os.environ['AWS_ACCESS_KEY_ID'] = 'testing'
    os.environ['AWS_SECRET_ACCESS_KEY'] = 'testing'
    os.environ['AWS_SECURITY_TOKEN'] = 'testing'
    os.environ['AWS_SESSION_TOKEN'] = 'testing'
    os.environ['AWS_DEFAULT_REGION'] = 'us-east-1'


@pytest.fixture(scope="function")
def dynamodb_mock():
    """Create mock DynamoDB service with required tables."""
    with mock_dynamodb():
        # Create DynamoDB resource
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')

        # Create Users table
        users_table = dynamodb.create_table(
            TableName='JokeGenerator-Users',
            KeySchema=[
                {
                    'AttributeName': 'user_id',
                    'KeyType': 'HASH'  # Partition key
                }
            ],
            AttributeDefinitions=[
                {
                    'AttributeName': 'user_id',
                    'AttributeType': 'S'
                }
            ],
            BillingMode='PAY_PER_REQUEST'
        )

        # Create Jokes table
        jokes_table = dynamodb.create_table(
            TableName='JokeGenerator-Jokes',
            KeySchema=[
                {
                    'AttributeName': 'joke_id',
                    'KeyType': 'HASH'  # Partition key
                }
            ],
            AttributeDefinitions=[
                {
                    'AttributeName': 'joke_id',
                    'AttributeType': 'S'
                }
            ],
            BillingMode='PAY_PER_REQUEST'
        )

        # Wait for tables to be created
        users_table.wait_until_exists()
        jokes_table.wait_until_exists()

        yield dynamodb


@pytest.fixture(scope="function")
def bedrock_mock():
    """Create mock Bedrock Runtime service using unittest.mock."""
    mock_client = Mock()
    with patch('boto3.client') as mock_boto_client:
        mock_boto_client.return_value = mock_client
        yield mock_client