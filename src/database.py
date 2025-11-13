"""
Database operations for the Joke Generator
Contains intentional security vulnerability: NoSQL Injection (OWASP Injection)
"""
import boto3
import json
import logging
import os
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from botocore.exceptions import ClientError

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

class JokeDatabase:
    """Database client for joke storage and retrieval using DynamoDB"""

    def __init__(self):
        """Initialize DynamoDB client"""

        try:
            # Get region from environment, with defensive fallback
            aws_region = os.getenv('AWS_REGION', 'us-east-1')

            # Initialize DynamoDB resource with explicit region
            self.dynamodb = boto3.resource('dynamodb', region_name=aws_region)
            self.jokes_table = self.dynamodb.Table('JokeGenerator-Jokes')
            self.users_table = self.dynamodb.Table('JokeGenerator-Users')

            logger.info("DynamoDB client initialized successfully")

        except Exception as e:
            # Defensive handling for test/development environments
            logger.error(f"Failed to initialize DynamoDB client: {str(e)}")
            # For testing, create mock objects to prevent complete failure
            if 'NoRegionError' in str(e) or 'NoCredentialsError' in str(e):
                logger.warning("Creating mock DynamoDB objects for testing environment")
                self.dynamodb = None
                self.jokes_table = None
                self.users_table = None
            else:
                raise

    def save_joke(self, joke_text: str, topic: str, style: str, user_id: Optional[str] = None) -> str:
        """Save a joke to the database"""

        # Defensive check for test environment
        if self.jokes_table is None:
            joke_id = str(uuid.uuid4())
            logger.info(f"Mock: Joke would be saved with ID: {joke_id} (test mode)")
            return joke_id

        try:
            joke_id = str(uuid.uuid4())
            timestamp = self.get_current_timestamp()

            item = {
                'joke_id': joke_id,
                'joke_text': joke_text,
                'topic': topic,
                'style': style,
                'user_id': user_id or 'anonymous',
                'created_at': timestamp,
                'likes': 0,
                'views': 0
            }

            self.jokes_table.put_item(Item=item)

            logger.info(f"Joke saved with ID: {joke_id}")
            return joke_id

        except ClientError as e:
            logger.error(f"Error saving joke: {e.response['Error']['Message']}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error saving joke: {str(e)}")
            raise

    def get_jokes(self, topic: Optional[str] = None, limit: int = 10, search_query: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get jokes with optional filtering
        VULNERABILITY #1: NoSQL Injection through search_query parameter
        """

        # Defensive check for test environment
        if self.jokes_table is None:
            logger.info("Mock: Returning empty joke list (test mode)")
            return []

        try:
            if search_query:
                # SECURITY FLAW: Direct string interpolation in filter expression
                # This allows NoSQL injection attacks
                filter_expression = f"contains(joke_text, '{search_query}') OR contains(topic, '{search_query}')"

                # Log the constructed filter for debugging (bad practice)
                logger.info(f"Using filter expression: {filter_expression}")

                # Scan with potentially malicious filter
                response = self.jokes_table.scan(
                    FilterExpression=filter_expression,
                    Limit=limit
                )
            elif topic:
                # This is the "safer" path, but still has issues
                response = self.jokes_table.scan(
                    FilterExpression=f"topic = '{topic}'",  # Still vulnerable to injection
                    Limit=limit
                )
            else:
                # Get recent jokes
                response = self.jokes_table.scan(Limit=limit)

            items = response.get('Items', [])

            # Convert DynamoDB format to regular dict
            jokes = []
            for item in items:
                joke = {
                    'joke_id': item['joke_id'],
                    'joke_text': item['joke_text'],
                    'topic': item['topic'],
                    'style': item['style'],
                    'user_id': item['user_id'],
                    'created_at': item['created_at'],
                    'likes': int(item.get('likes', 0)),
                    'views': int(item.get('views', 0))
                }
                jokes.append(joke)

            logger.info(f"Retrieved {len(jokes)} jokes")
            return jokes

        except Exception as e:
            # Log the error with potential sensitive information
            logger.error(f"Error retrieving jokes: {str(e)}")
            logger.error(f"Search query was: {search_query}")
            logger.error(f"Topic filter was: {topic}")
            return []

    def get_user_joke_history(self, user_id: str) -> List[Dict[str, Any]]:
        """
        Get joke history for a specific user
        Also vulnerable to injection through user_id parameter
        """

        try:
            # SECURITY FLAW: Direct string interpolation without sanitization
            filter_expression = f"user_id = '{user_id}'"

            logger.info(f"Getting joke history for user with filter: {filter_expression}")

            response = self.jokes_table.scan(
                FilterExpression=filter_expression
            )

            items = response.get('Items', [])

            jokes = []
            for item in items:
                joke = {
                    'joke_id': item['joke_id'],
                    'joke_text': item['joke_text'],
                    'topic': item['topic'],
                    'style': item['style'],
                    'created_at': item['created_at'],
                    'likes': int(item.get('likes', 0)),
                    'views': int(item.get('views', 0))
                }
                jokes.append(joke)

            # Sort by creation date
            jokes.sort(key=lambda x: x['created_at'], reverse=True)

            logger.info(f"Retrieved {len(jokes)} jokes for user {user_id}")
            return jokes

        except Exception as e:
            logger.error(f"Error retrieving user joke history: {str(e)}")
            logger.error(f"User ID was: {user_id}")
            return []

    def get_all_jokes_admin(self) -> List[Dict[str, Any]]:
        """Get all jokes for admin purposes (no filtering)"""

        try:
            response = self.jokes_table.scan()

            items = response.get('Items', [])

            # Include sensitive admin information
            jokes = []
            for item in items:
                joke = {
                    'joke_id': item['joke_id'],
                    'joke_text': item['joke_text'],
                    'topic': item['topic'],
                    'style': item['style'],
                    'user_id': item['user_id'],
                    'created_at': item['created_at'],
                    'likes': int(item.get('likes', 0)),
                    'views': int(item.get('views', 0)),
                    # Admin-only fields that might be sensitive
                    'internal_id': item.get('internal_id'),
                    'creation_ip': item.get('creation_ip'),
                    'user_agent': item.get('user_agent')
                }
                jokes.append(joke)

            logger.info(f"Admin retrieved {len(jokes)} jokes")
            return jokes

        except Exception as e:
            logger.error(f"Error retrieving admin jokes: {str(e)}")
            return []

    def delete_joke(self, joke_id: str) -> bool:
        """Delete a joke by ID"""

        try:
            # SECURITY FLAW: No validation of joke_id format
            # Could potentially be exploited for injection
            self.jokes_table.delete_item(
                Key={'joke_id': joke_id}
            )

            logger.info(f"Joke deleted: {joke_id}")
            return True

        except ClientError as e:
            if e.response['Error']['Code'] == 'ResourceNotFoundException':
                logger.warning(f"Joke not found for deletion: {joke_id}")
                return False
            else:
                logger.error(f"Error deleting joke: {e.response['Error']['Message']}")
                return False
        except Exception as e:
            logger.error(f"Unexpected error deleting joke: {str(e)}")
            return False

    def get_joke_count(self) -> int:
        """Get total number of jokes"""

        try:
            response = self.jokes_table.scan(Select='COUNT')
            return response['Count']
        except Exception as e:
            logger.error(f"Error getting joke count: {str(e)}")
            return 0

    def get_top_topics(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get top joke topics with counts
        Another method vulnerable to injection if parameters are user-controlled
        """

        try:
            # This is a simplified implementation
            # In a real app, you might use DynamoDB GSI or aggregation

            response = self.jokes_table.scan()
            items = response.get('Items', [])

            # Count topics
            topic_counts = {}
            for item in items:
                topic = item.get('topic', 'unknown')
                topic_counts[topic] = topic_counts.get(topic, 0) + 1

            # Sort by count
            sorted_topics = sorted(topic_counts.items(), key=lambda x: x[1], reverse=True)

            # Format response
            top_topics = []
            for topic, count in sorted_topics[:limit]:
                top_topics.append({
                    'topic': topic,
                    'joke_count': count
                })

            logger.info(f"Retrieved top {len(top_topics)} topics")
            return top_topics

        except Exception as e:
            logger.error(f"Error getting top topics: {str(e)}")
            return []

    def search_jokes_advanced(self, search_params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Advanced search functionality
        EXTREMELY vulnerable to NoSQL injection
        """

        try:
            # MAJOR SECURITY FLAW: Building filter expressions from user input
            filter_parts = []

            if 'topic' in search_params:
                filter_parts.append(f"topic = '{search_params['topic']}'")

            if 'style' in search_params:
                filter_parts.append(f"style = '{search_params['style']}'")

            if 'user_id' in search_params:
                filter_parts.append(f"user_id = '{search_params['user_id']}'")

            if 'text_contains' in search_params:
                filter_parts.append(f"contains(joke_text, '{search_params['text_contains']}')")

            if 'min_likes' in search_params:
                filter_parts.append(f"likes >= {search_params['min_likes']}")

            # Build the complete filter expression
            if filter_parts:
                filter_expression = ' AND '.join(filter_parts)
            else:
                filter_expression = None

            # Log the dangerous filter expression
            logger.info(f"Advanced search filter: {filter_expression}")

            # Execute the potentially malicious query
            if filter_expression:
                response = self.jokes_table.scan(
                    FilterExpression=filter_expression
                )
            else:
                response = self.jokes_table.scan()

            items = response.get('Items', [])

            jokes = []
            for item in items:
                joke = {
                    'joke_id': item['joke_id'],
                    'joke_text': item['joke_text'],
                    'topic': item['topic'],
                    'style': item['style'],
                    'user_id': item['user_id'],
                    'created_at': item['created_at'],
                    'likes': int(item.get('likes', 0)),
                    'views': int(item.get('views', 0))
                }
                jokes.append(joke)

            logger.info(f"Advanced search returned {len(jokes)} results")
            return jokes

        except Exception as e:
            # Expose detailed error information
            logger.error(f"Advanced search failed: {str(e)}")
            logger.error(f"Search parameters: {json.dumps(search_params)}")
            return []

    def get_current_timestamp(self) -> str:
        """Get current timestamp in ISO format"""
        return datetime.utcnow().isoformat() + 'Z'