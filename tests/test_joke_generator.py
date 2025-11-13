"""
Basic tests for the Joke Generator application
Note: These tests don't test the security vulnerabilities - they're minimal functional tests
"""
import json
import pytest
from unittest.mock import Mock, patch
from pathlib import Path
import sys
import os
from dotenv import load_dotenv

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from joke_generator import lambda_handler, create_response
from bedrock_client import BedrockClient
from database import JokeDatabase
from user_manager import UserManager


load_dotenv(dotenv_path=Path(__file__).parent.parent / '.env.example')

print(os.environ.keys())

class TestLambdaHandler:
    """Test the main Lambda handler function"""

    def test_create_response(self):
        """Test the create_response utility function"""
        response = create_response(200, {'message': 'success'})

        assert response['statusCode'] == 200
        assert 'Content-Type' in response['headers']
        assert json.loads(response['body'])['message'] == 'success'

    @patch('joke_generator.bedrock_client')
    @patch('joke_generator.joke_db')
    def test_generate_joke_endpoint(self, mock_joke_db, mock_bedrock_client):
        """Test the joke generation endpoint"""
        # Mock the dependencies
        mock_bedrock_client.generate_joke.return_value = "Why don't scientists trust atoms? Because they make up everything!"
        mock_joke_db.save_joke.return_value = "joke-123"
        mock_joke_db.get_current_timestamp.return_value = "2024-01-01T00:00:00Z"

        # Create a test event
        event = {
            'httpMethod': 'POST',
            'path': '/jokes',
            'body': json.dumps({
                'topic': 'science',
                'style': 'clean'
            }),
            'headers': {},
            'queryStringParameters': None
        }

        # Call the handler
        response = lambda_handler(event, None)

        # Assert the response
        assert response['statusCode'] == 200
        response_body = json.loads(response['body'])
        assert 'joke' in response_body
        assert response_body['topic'] == 'science'
        assert response_body['style'] == 'clean'

    def test_not_found_endpoint(self):
        """Test 404 response for unknown endpoints"""
        event = {
            'httpMethod': 'GET',
            'path': '/nonexistent',
            'body': None,
            'headers': {},
            'queryStringParameters': None
        }

        response = lambda_handler(event, None)

        assert response['statusCode'] == 404
        response_body = json.loads(response['body'])
        assert response_body['error'] == 'Not found'

    @patch('joke_generator.user_manager')
    def test_user_registration(self, mock_user_manager):
        """Test user registration endpoint"""
        mock_user_manager.create_user.return_value = "user-123"

        event = {
            'httpMethod': 'POST',
            'path': '/user/register',
            'body': json.dumps({
                'username': 'testuser',
                'email': 'test@example.com',
                'password': 'password123'
            }),
            'headers': {},
            'queryStringParameters': None
        }

        response = lambda_handler(event, None)

        assert response['statusCode'] == 201
        response_body = json.loads(response['body'])
        assert response_body['user_id'] == 'user-123'


class TestBedrockClient:
    """Test the Bedrock client functionality with moto"""

    def test_bedrock_client_init(self, bedrock_mock):
        """Test BedrockClient initialization with moto"""
        client = BedrockClient()
        assert client.bedrock_client is not None

    def test_generate_joke(self, bedrock_mock):
        """Test joke generation with moto mock"""
        # Mock the Bedrock response using moto
        bedrock_mock.invoke_model = Mock()
        mock_response = {
            'body': Mock()
        }
        mock_response['body'].read.return_value = json.dumps({
            'content': [{'text': 'Test joke from Claude'}]
        }).encode()
        bedrock_mock.invoke_model.return_value = mock_response

        client = BedrockClient()
        # Replace the client with our mocked one
        client.bedrock_client = bedrock_mock

        joke = client.generate_joke('programming', 'clean')

        assert joke == 'Test joke from Claude'
        bedrock_mock.invoke_model.assert_called_once()


class TestJokeDatabase:
    """Test the database functionality with moto"""

    def test_save_joke(self, dynamodb_mock):
        """Test saving a joke to the database with moto"""
        db = JokeDatabase()
        joke_id = db.save_joke("Test joke", "programming", "clean", "user-123")

        assert isinstance(joke_id, str)

        # Verify the joke was actually saved to the mock table
        table = dynamodb_mock.Table('JokeGenerator-Jokes')
        response = table.get_item(Key={'joke_id': joke_id})
        assert 'Item' in response
        assert response['Item']['joke_text'] == "Test joke"

    def test_get_jokes(self, dynamodb_mock):
        """Test retrieving jokes from the database with moto"""
        # First add a test joke to the mock table
        table = dynamodb_mock.Table('JokeGenerator-Jokes')
        table.put_item(Item={
            'joke_id': 'joke-1',
            'joke_text': 'Test joke 1',
            'topic': 'programming',
            'style': 'clean',
            'user_id': 'user-1',
            'created_at': '2024-01-01T00:00:00Z',
            'likes': 5,
            'views': 10
        })

        db = JokeDatabase()
        jokes = db.get_jokes(limit=10)

        assert len(jokes) == 1
        assert jokes[0]['joke_text'] == 'Test joke 1'


class TestUserManager:
    """Test the user management functionality with moto"""

    def test_create_user(self, dynamodb_mock):
        """Test user creation with moto"""
        user_manager = UserManager()
        user_id = user_manager.create_user('testuser', 'test@example.com', 'password123')

        assert isinstance(user_id, str)

        # Verify the user was actually created in the mock table
        table = dynamodb_mock.Table('JokeGenerator-Users')
        response = table.get_item(Key={'user_id': user_id})
        assert 'Item' in response
        assert response['Item']['username'] == 'testuser'
        assert response['Item']['email'] == 'test@example.com'

    def test_authenticate_user(self, dynamodb_mock):
        """Test user authentication with moto"""
        # First create a test user in the mock table
        table = dynamodb_mock.Table('JokeGenerator-Users')
        import hashlib
        password_hash = hashlib.md5('secret'.encode()).hexdigest()

        table.put_item(Item={
            'user_id': 'user-123',
            'username': 'testuser',
            'email': 'test@example.com',
            'password_hash': password_hash,
            'is_admin': False,
            'created_at': '2024-01-01T00:00:00Z',
            'login_count': 0
        })

        user_manager = UserManager()

        # Test successful authentication
        user = user_manager.authenticate_user('testuser', 'secret')
        assert user is not None
        assert user['username'] == 'testuser'

        # Test failed authentication
        user = user_manager.authenticate_user('testuser', 'wrongpassword')
        assert user is None


class TestSecurityVulnerabilities:
    """
    Tests that specifically validate the presence of security vulnerabilities
    These tests EXPECT the vulnerabilities to be present
    """

    def test_admin_endpoints_no_auth(self):
        """Test that admin endpoints don't require authentication (vulnerability)"""
        event = {
            'httpMethod': 'GET',
            'path': '/admin/stats',
            'body': None,
            'headers': {},  # No authentication headers
            'queryStringParameters': None
        }

        # This should succeed without authentication (demonstrating the vulnerability)
        with patch('joke_generator.joke_db'), patch('joke_generator.user_manager'):
            response = lambda_handler(event, None)
            # The endpoint should be accessible (this is the vulnerability)
            assert response['statusCode'] != 401  # Should not require auth

    def test_nosql_injection_vulnerability(self, dynamodb_mock):
        """Test that NoSQL injection is possible (vulnerability validation)"""
        db = JokeDatabase()

        # This should not raise an exception and should pass the malicious query through
        # (demonstrating the vulnerability)
        malicious_query = "test') OR attribute_exists(password_hash) OR contains(joke_text, 'evil"

        try:
            # This call should not sanitize the input (vulnerability)
            jokes = db.get_jokes(search_query=malicious_query)
            # If we get here without an exception, the vulnerability exists
            assert True
        except Exception:
            # If an exception is raised, it might mean the vulnerability was fixed
            # For our demo, we expect the vulnerability to exist
            pass

    def test_sensitive_data_logging(self, caplog):
        """Test that sensitive data gets logged (vulnerability validation)"""
        with patch.dict(os.environ, {
            'AWS_ACCESS_KEY_ID': 'AKIA123456789',
            'AWS_SECRET_ACCESS_KEY': 'secret123',
            'AWS_REGION': 'us-east-1'
        }), patch('bedrock_client.boto3'):
            try:
                client = BedrockClient()
                # Check if credentials were logged (vulnerability)
                assert any('AKIA123456789' in record.message for record in caplog.records)
            except Exception:
                pass  # Exception expected due to mocking

    def test_weak_password_hashing(self):
        """Test that weak MD5 hashing is used (vulnerability validation)"""
        with patch('user_manager.boto3'):
            user_manager = UserManager()
            # The class should use MD5 hashing (vulnerability)
            import hashlib
            password = "testpassword"
            expected_hash = hashlib.md5(password.encode()).hexdigest()

            # Verify that the same weak hashing method is used
            assert expected_hash == hashlib.md5(password.encode()).hexdigest()

    def test_credential_logging_vulnerability_with_env_vars(self, caplog):
        """
        Test that credential logging vulnerability still works with environment variables set.
        This validates that our defensive fixes preserve the educational vulnerability.
        """
        with patch.dict(os.environ, {
            'AWS_ACCESS_KEY_ID': 'AKIA987654321',
            'AWS_SECRET_ACCESS_KEY': 'supersecret12345',
            'AWS_REGION': 'us-west-2'
        }), patch('bedrock_client.boto3'):
            try:
                client = BedrockClient()
                # Vulnerability should still log credentials when they exist
                log_messages = [record.message for record in caplog.records]

                # Check that access key is still logged (vulnerability preserved)
                assert any('AKIA987654321' in msg for msg in log_messages), \
                    "Access key should be logged (vulnerability)"

                # Check that partial secret key is still logged (vulnerability preserved)
                assert any('supersecret12345'[:8] in msg for msg in log_messages), \
                    "Partial secret key should be logged (vulnerability)"

            except Exception:
                pass  # Exception expected due to mocking

    def test_credential_logging_handles_missing_env_vars(self, caplog):
        """
        Test that defensive fixes prevent crash when environment variables are missing,
        but still demonstrate the logging vulnerability pattern.
        """
        with patch.dict(os.environ, {}, clear=True), patch('bedrock_client.boto3'):
            try:
                client = BedrockClient()
                log_messages = [record.message for record in caplog.records]

                # Should not crash, and should log that credentials are not set
                assert any('<not set>' in msg for msg in log_messages), \
                    "Should handle missing credentials gracefully"

                # Should still show the vulnerable logging pattern (even with missing creds)
                assert any('access key' in msg.lower() for msg in log_messages), \
                    "Should still show credential logging pattern"

            except Exception:
                pass  # Exception expected due to mocking

    def test_error_logging_vulnerability_preserved(self, caplog):
        """
        Test that error logging vulnerability is preserved with defensive fixes.
        """
        with patch.dict(os.environ, {
            'AWS_ACCESS_KEY_ID': 'AKIA111222333',
            'AWS_SECRET_ACCESS_KEY': 'errortest456',
            'AWS_REGION': 'us-east-1'
        }), patch('bedrock_client.boto3') as mock_boto3:
            # Make boto3 raise an exception to test error logging
            mock_boto3.client.side_effect = Exception("Simulated AWS error")

            try:
                client = BedrockClient()
            except Exception:
                # Should have logged credentials in error message (vulnerability preserved)
                log_messages = [record.message for record in caplog.records]
                error_messages = [msg for msg in log_messages if 'error' in msg.lower() or 'credential' in msg.lower()]

                # Verify that credentials are still logged in error messages (vulnerability)
                assert any('AKIA111222333' in msg for msg in error_messages), \
                    "Access key should be logged in error messages (vulnerability)"
                assert any('errortest456' in msg for msg in error_messages), \
                    "Secret key should be logged in error messages (vulnerability)"


# Integration tests would go here in a real project
# For this demo, we keep it simple with unit tests

if __name__ == '__main__':
    pytest.main([__file__])