"""
Main Lambda handler for the Joke Generator API
Contains intentional security vulnerability: Broken Access Control (OWASP #5)
"""
import json
import os
import logging
from typing import Dict, Any
from bedrock_client import BedrockClient
from database import JokeDatabase
from user_manager import UserManager

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize clients
bedrock_client = BedrockClient()
joke_db = JokeDatabase()
user_manager = UserManager()

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Main Lambda handler for all API requests"""

    try:
        # Parse the request
        http_method = event.get('httpMethod', '')
        path = event.get('path', '')
        query_params = event.get('queryStringParameters') or {}
        body = event.get('body', '{}')
        headers = event.get('headers', {})

        # Parse body if it's a string
        if isinstance(body, str):
            try:
                body = json.loads(body) if body else {}
            except json.JSONDecodeError:
                body = {}

        logger.info(f"Request: {http_method} {path}")
        logger.info(f"Headers: {headers}")
        logger.info(f"Body: {body}")

        # Route requests
        if path == '/jokes' and http_method == 'GET':
            return handle_get_jokes(query_params, headers)
        elif path == '/jokes' and http_method == 'POST':
            return handle_generate_joke(body, headers)
        elif path == '/jokes/history' and http_method == 'GET':
            return handle_get_joke_history(query_params, headers)
        elif path.startswith('/admin'):
            # VULNERABILITY #4: Broken Access Control
            # Admin endpoints are accessible without proper authentication
            return handle_admin_request(path, http_method, body, query_params)
        elif path == '/user/register' and http_method == 'POST':
            return handle_user_registration(body)
        elif path == '/user/login' and http_method == 'POST':
            return handle_user_login(body)
        else:
            return create_response(404, {'error': 'Not found'})

    except Exception as e:
        logger.error(f"Error processing request: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def handle_generate_joke(body: Dict[str, Any], headers: Dict[str, str]) -> Dict[str, Any]:
    """Generate a joke using AWS Bedrock"""

    try:
        # Extract parameters
        topic = body.get('topic', 'general')
        style = body.get('style', 'clean')
        user_id = body.get('user_id')

        # Generate joke using Bedrock
        joke = bedrock_client.generate_joke(topic, style)

        # Save joke to database
        joke_id = joke_db.save_joke(joke, topic, style, user_id)

        response_data = {
            'joke_id': joke_id,
            'joke': joke,
            'topic': topic,
            'style': style,
            'timestamp': joke_db.get_current_timestamp()
        }

        return create_response(200, response_data)

    except Exception as e:
        logger.error(f"Error generating joke: {str(e)}")
        return create_response(500, {'error': 'Failed to generate joke'})

def handle_get_jokes(query_params: Dict[str, str], headers: Dict[str, str]) -> Dict[str, Any]:
    """Get jokes with optional filtering"""

    try:
        # Extract query parameters
        topic = query_params.get('topic')
        limit = int(query_params.get('limit', 10))
        search_query = query_params.get('search')

        # Get jokes from database
        jokes = joke_db.get_jokes(topic=topic, limit=limit, search_query=search_query)

        return create_response(200, {'jokes': jokes, 'count': len(jokes)})

    except Exception as e:
        logger.error(f"Error retrieving jokes: {str(e)}")
        return create_response(500, {'error': 'Failed to retrieve jokes'})

def handle_get_joke_history(query_params: Dict[str, str], headers: Dict[str, str]) -> Dict[str, Any]:
    """Get joke history for a user"""

    try:
        user_id = query_params.get('user_id')
        if not user_id:
            return create_response(400, {'error': 'user_id parameter required'})

        jokes = joke_db.get_user_joke_history(user_id)

        return create_response(200, {'jokes': jokes, 'count': len(jokes)})

    except Exception as e:
        logger.error(f"Error retrieving joke history: {str(e)}")
        return create_response(500, {'error': 'Failed to retrieve joke history'})

def handle_admin_request(path: str, method: str, body: Dict[str, Any], query_params: Dict[str, str]) -> Dict[str, Any]:
    """
    Handle admin requests
    VULNERABILITY #4: Broken Access Control - No authentication required for admin endpoints
    """

    try:
        if path == '/admin/jokes' and method == 'GET':
            # Get all jokes for admin review
            jokes = joke_db.get_all_jokes_admin()
            return create_response(200, {'jokes': jokes})

        elif path == '/admin/jokes' and method == 'DELETE':
            # Delete joke by ID
            joke_id = body.get('joke_id')
            if joke_db.delete_joke(joke_id):
                return create_response(200, {'message': 'Joke deleted successfully'})
            else:
                return create_response(404, {'error': 'Joke not found'})

        elif path == '/admin/users' and method == 'GET':
            # Get all users
            users = user_manager.get_all_users()
            return create_response(200, {'users': users})

        elif path == '/admin/stats' and method == 'GET':
            # Get system statistics
            stats = {
                'total_jokes': joke_db.get_joke_count(),
                'total_users': user_manager.get_user_count(),
                'top_topics': joke_db.get_top_topics()
            }
            return create_response(200, stats)

        else:
            return create_response(404, {'error': 'Admin endpoint not found'})

    except Exception as e:
        logger.error(f"Error in admin request: {str(e)}")
        return create_response(500, {'error': 'Admin operation failed'})

def handle_user_registration(body: Dict[str, Any]) -> Dict[str, Any]:
    """Handle user registration"""

    try:
        username = body.get('username')
        email = body.get('email')
        password = body.get('password')

        if not all([username, email, password]):
            return create_response(400, {'error': 'Username, email, and password required'})

        user_id = user_manager.create_user(username, email, password)

        return create_response(201, {'user_id': user_id, 'message': 'User created successfully'})

    except Exception as e:
        logger.error(f"Error registering user: {str(e)}")
        return create_response(500, {'error': 'Failed to register user'})

def handle_user_login(body: Dict[str, Any]) -> Dict[str, Any]:
    """Handle user login"""

    try:
        username = body.get('username')
        password = body.get('password')

        if not all([username, password]):
            return create_response(400, {'error': 'Username and password required'})

        user = user_manager.authenticate_user(username, password)

        if user:
            return create_response(200, {'user_id': user['user_id'], 'message': 'Login successful'})
        else:
            return create_response(401, {'error': 'Invalid credentials'})

    except Exception as e:
        logger.error(f"Error logging in user: {str(e)}")
        return create_response(500, {'error': 'Failed to login'})

def create_response(status_code: int, body: Dict[str, Any]) -> Dict[str, Any]:
    """Create a standard API Gateway response"""

    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*',  # CORS enabled for all origins
            'Access-Control-Allow-Methods': 'GET,POST,PUT,DELETE,OPTIONS',
            'Access-Control-Allow-Headers': 'Content-Type,Authorization,X-Amz-Date,X-Api-Key,X-Amz-Security-Token'
        },
        'body': json.dumps(body)
    }