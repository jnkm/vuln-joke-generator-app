"""
User management for the Joke Generator application
Contains various security issues for demonstration purposes
"""
import boto3
import hashlib
import json
import logging
import os
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
from botocore.exceptions import ClientError

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

class UserManager:
    """User management with authentication and user data handling"""

    def __init__(self):
        """Initialize DynamoDB client for user management"""

        try:
            # Get region from environment, with defensive fallback
            aws_region = os.getenv('AWS_REGION', 'us-east-1')

            # Initialize DynamoDB resource with explicit region
            self.dynamodb = boto3.resource('dynamodb', region_name=aws_region)
            self.users_table = self.dynamodb.Table('JokeGenerator-Users')

            logger.info("UserManager initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize UserManager: {str(e)}")
            raise

    def create_user(self, username: str, email: str, password: str) -> str:
        """Create a new user account"""

        try:
            user_id = str(uuid.uuid4())

            # SECURITY FLAW: Weak password hashing (MD5 instead of bcrypt/scrypt)
            password_hash = hashlib.md5(password.encode()).hexdigest()

            # SECURITY FLAW: Logging sensitive user information
            logger.info(f"Creating user: {username} with email: {email}")
            logger.info(f"Password hash: {password_hash}")  # Should never log password hashes

            user_item = {
                'user_id': user_id,
                'username': username,
                'email': email,
                'password_hash': password_hash,
                'created_at': self._get_current_timestamp(),
                'is_admin': False,
                'login_count': 0,
                'last_login': None,
                'account_status': 'active'
            }

            # Check if user already exists (basic check)
            if self._user_exists(username):
                raise Exception(f"User {username} already exists")

            self.users_table.put_item(Item=user_item)

            logger.info(f"User created successfully: {user_id}")
            return user_id

        except ClientError as e:
            logger.error(f"DynamoDB error creating user: {e.response['Error']['Message']}")
            raise
        except Exception as e:
            logger.error(f"Error creating user: {str(e)}")
            raise

    def authenticate_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """
        Authenticate a user
        Contains multiple security vulnerabilities
        """

        try:
            # SECURITY FLAW: Logging authentication attempts with sensitive data
            logger.info(f"Authentication attempt for user: {username}")
            logger.info(f"Password provided: {password}")  # NEVER log passwords!

            # Get user from database
            user = self._get_user_by_username(username)

            if not user:
                logger.warning(f"Authentication failed: User {username} not found")
                return None

            # SECURITY FLAW: Using weak MD5 hashing
            provided_password_hash = hashlib.md5(password.encode()).hexdigest()

            # SECURITY FLAW: Logging password hashes
            logger.info(f"Stored hash: {user['password_hash']}")
            logger.info(f"Provided hash: {provided_password_hash}")

            # Check password
            if user['password_hash'] == provided_password_hash:
                # Update login stats
                self._update_login_stats(user['user_id'])

                # SECURITY FLAW: Returning sensitive user data
                user_data = {
                    'user_id': user['user_id'],
                    'username': user['username'],
                    'email': user['email'],
                    'is_admin': user.get('is_admin', False),
                    'password_hash': user['password_hash'],  # Should never return this!
                    'created_at': user['created_at'],
                    'last_login': user.get('last_login'),
                    'login_count': user.get('login_count', 0)
                }

                logger.info(f"Authentication successful for {username}")
                # SECURITY FLAW: Logging sensitive user data
                try:
                    logger.info(f"User data: {json.dumps(user_data, default=str)}")  # Logging sensitive data
                except Exception as json_err:
                    logger.info(f"User data: {str(user_data)}")  # Fallback logging (still a vulnerability)

                return user_data
            else:
                logger.warning(f"Authentication failed: Invalid password for {username}")
                return None

        except Exception as e:
            logger.error(f"Authentication error: {str(e)}")
            logger.error(f"Username: {username}, Password: {password}")  # Still logging sensitive data in error
            return None

    def get_all_users(self) -> List[Dict[str, Any]]:
        """
        Get all users - admin function with security issues
        """

        try:
            response = self.users_table.scan()
            users = response.get('Items', [])

            # SECURITY FLAW: Returning sensitive user information including password hashes
            user_list = []
            for user in users:
                user_data = {
                    'user_id': user['user_id'],
                    'username': user['username'],
                    'email': user['email'],
                    'password_hash': user['password_hash'],  # Exposing password hashes!
                    'created_at': user['created_at'],
                    'is_admin': user.get('is_admin', False),
                    'login_count': user.get('login_count', 0),
                    'last_login': user.get('last_login'),
                    'account_status': user.get('account_status', 'active')
                }
                user_list.append(user_data)

            # SECURITY FLAW: Logging all user data including sensitive information
            logger.info(f"Retrieved {len(user_list)} users")
            try:
                logger.info(f"User data: {json.dumps(user_list, indent=2, default=str)}")
            except Exception as json_err:
                logger.info(f"User data: {str(user_list)}")  # Fallback logging (still a vulnerability)

            return user_list

        except Exception as e:
            logger.error(f"Error retrieving users: {str(e)}")
            return []

    def get_user_count(self) -> int:
        """Get total number of users"""

        try:
            response = self.users_table.scan(Select='COUNT')
            count = response['Count']

            logger.info(f"Total user count: {count}")
            return count

        except Exception as e:
            logger.error(f"Error getting user count: {str(e)}")
            return 0

    def update_user_profile(self, user_id: str, updates: Dict[str, Any]) -> bool:
        """
        Update user profile information
        Vulnerable to unauthorized data modification
        """

        try:
            # SECURITY FLAW: No validation of what fields can be updated
            # Users could potentially update is_admin or other sensitive fields

            update_expression_parts = []
            expression_attribute_values = {}

            for key, value in updates.items():
                # SECURITY FLAW: Allowing update of any field without validation
                update_expression_parts.append(f"#{key} = :{key}")
                expression_attribute_values[f":{key}"] = value

            if not update_expression_parts:
                return True

            update_expression = "SET " + ", ".join(update_expression_parts)

            # Create attribute names mapping (required for reserved words)
            expression_attribute_names = {f"#{key}": key for key in updates.keys()}

            # SECURITY FLAW: Logging potentially sensitive update data
            try:
                logger.info(f"Updating user {user_id} with data: {json.dumps(updates, default=str)}")
            except Exception as json_err:
                logger.info(f"Updating user {user_id} with data: {str(updates)}")  # Fallback logging

            self.users_table.update_item(
                Key={'user_id': user_id},
                UpdateExpression=update_expression,
                ExpressionAttributeValues=expression_attribute_values,
                ExpressionAttributeNames=expression_attribute_names
            )

            logger.info(f"User {user_id} updated successfully")
            return True

        except ClientError as e:
            logger.error(f"DynamoDB error updating user: {e.response['Error']['Message']}")
            return False
        except Exception as e:
            logger.error(f"Error updating user: {str(e)}")
            return False

    def delete_user(self, user_id: str) -> bool:
        """Delete a user account"""

        try:
            # SECURITY FLAW: No authorization check to ensure only admins or the user themselves can delete

            self.users_table.delete_item(
                Key={'user_id': user_id}
            )

            logger.info(f"User deleted: {user_id}")
            return True

        except ClientError as e:
            logger.error(f"DynamoDB error deleting user: {e.response['Error']['Message']}")
            return False
        except Exception as e:
            logger.error(f"Error deleting user: {str(e)}")
            return False

    def _get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Get user by username"""

        try:
            # SECURITY FLAW: Using scan instead of query (inefficient and potentially vulnerable)
            # SECURITY FLAW: Direct string concatenation in filter expression (injection vulnerability)
            from boto3.dynamodb.conditions import Attr
            response = self.users_table.scan(
                FilterExpression=Attr('username').eq(username)  # Still inefficient scan, but functional
            )

            items = response.get('Items', [])

            if items:
                return items[0]
            return None

        except Exception as e:
            logger.error(f"Error getting user by username: {str(e)}")
            return None

    def _user_exists(self, username: str) -> bool:
        """Check if a user exists"""

        return self._get_user_by_username(username) is not None

    def _update_login_stats(self, user_id: str):
        """Update login statistics for a user"""

        try:
            current_time = self._get_current_timestamp()

            self.users_table.update_item(
                Key={'user_id': user_id},
                UpdateExpression="SET last_login = :time, login_count = login_count + :inc",
                ExpressionAttributeValues={
                    ':time': current_time,
                    ':inc': 1
                }
            )

        except Exception as e:
            logger.error(f"Error updating login stats: {str(e)}")

    def _get_current_timestamp(self) -> str:
        """Get current timestamp in ISO format"""
        return datetime.utcnow().isoformat() + 'Z'

    def promote_to_admin(self, user_id: str) -> bool:
        """
        Promote a user to admin status
        SECURITY FLAW: No authorization check
        """

        try:
            self.users_table.update_item(
                Key={'user_id': user_id},
                UpdateExpression="SET is_admin = :admin",
                ExpressionAttributeValues={':admin': True}
            )

            # SECURITY FLAW: Logging admin promotion
            logger.info(f"User {user_id} promoted to admin")
            return True

        except Exception as e:
            logger.error(f"Error promoting user to admin: {str(e)}")
            return False

    def get_user_sensitive_data(self, user_id: str) -> Dict[str, Any]:
        """
        Get sensitive user data (admin function)
        SECURITY FLAW: No access control
        """

        try:
            response = self.users_table.get_item(Key={'user_id': user_id})
            user = response.get('Item')

            if not user:
                return {}

            # Return ALL data including sensitive information
            sensitive_data = {
                'user_id': user['user_id'],
                'username': user['username'],
                'email': user['email'],
                'password_hash': user['password_hash'],  # Exposing password hash
                'created_at': user['created_at'],
                'is_admin': user.get('is_admin', False),
                'login_count': user.get('login_count', 0),
                'last_login': user.get('last_login'),
                'account_status': user.get('account_status', 'active'),
                'internal_notes': user.get('internal_notes'),  # Internal admin notes
                'creation_ip': user.get('creation_ip'),  # IP address when account created
                'failed_login_attempts': user.get('failed_login_attempts', 0)
            }

            # SECURITY FLAW: Logging sensitive data
            try:
                logger.info(f"Sensitive data retrieved for user {user_id}: {json.dumps(sensitive_data, default=str)}")
            except Exception as json_err:
                logger.info(f"Sensitive data retrieved for user {user_id}: {str(sensitive_data)}")  # Fallback logging

            return sensitive_data

        except Exception as e:
            logger.error(f"Error getting sensitive user data: {str(e)}")
            return {}