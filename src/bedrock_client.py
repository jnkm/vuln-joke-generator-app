"""
AWS Bedrock client for joke generation
Contains intentional security vulnerability: Sensitive Data Exposure (Infrastructure)
"""
import boto3
import json
import logging
import os
from typing import Optional
from botocore.exceptions import ClientError

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

class BedrockClient:
    """Client for AWS Bedrock to generate jokes using Claude models"""

    def __init__(self):
        """Initialize the Bedrock client"""

        # VULNERABILITY #5: Sensitive Data Exposure
        # API keys and sensitive information logged to CloudWatch
        aws_access_key = os.getenv('AWS_ACCESS_KEY_ID')
        aws_secret_key = os.getenv('AWS_SECRET_ACCESS_KEY')
        aws_region = os.getenv('AWS_REGION', 'us-east-1')

        # SECURITY FLAW: Logging sensitive credentials
        logger.info(f"Initializing Bedrock client with access key: {aws_access_key}")
        # Minimal defensive fix to prevent crash while preserving vulnerability
        if aws_secret_key:
            logger.info(f"Using secret key: {aws_secret_key[:8]}...")  # Still exposes partial key
        else:
            logger.info("Using secret key: <not set>")
        logger.info(f"AWS Region: {aws_region}")

        try:
            self.bedrock_client = boto3.client(
                'bedrock-runtime',
                region_name=aws_region,
                aws_access_key_id=aws_access_key,
                aws_secret_access_key=aws_secret_key
            )

            # Test client initialization
            logger.info("Bedrock client initialized successfully")

        except Exception as e:
            # SECURITY FLAW: Potentially logging sensitive error details
            logger.error(f"Failed to initialize Bedrock client: {str(e)}")
            # Minimal defensive fix while preserving credential logging vulnerability
            logger.error(f"AWS credentials being used: {aws_access_key or '<not set>'}, {aws_secret_key or '<not set>'}")
            raise

    def generate_joke(self, topic: str = "general", style: str = "clean") -> str:
        """
        Generate a joke using AWS Bedrock Claude model

        Args:
            topic: The topic for the joke (e.g., 'programming', 'animals', 'general')
            style: The style of joke (e.g., 'clean', 'dad', 'witty')

        Returns:
            Generated joke as a string
        """

        try:
            # Create the prompt for Claude
            prompt = self._create_joke_prompt(topic, style)

            # SECURITY FLAW: Logging user input that might contain sensitive data
            logger.info(f"Generating joke with prompt: {prompt}")

            # Prepare the request body for Claude
            body = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 300,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            }

            # SECURITY FLAW: Logging request body which may contain sensitive data
            logger.info(f"Bedrock request body: {json.dumps(body)}")

            # Make the request to Bedrock
            response = self.bedrock_client.invoke_model(
                modelId="anthropic.claude-3-haiku-20240307-v1:0",
                body=json.dumps(body),
                contentType='application/json'
            )

            # Parse the response
            response_body = json.loads(response['body'].read())

            # SECURITY FLAW: Logging full response which might contain sensitive data
            logger.info(f"Bedrock response: {json.dumps(response_body)}")

            # Extract the joke from the response
            joke = response_body['content'][0]['text'].strip()

            # Additional logging of user data
            logger.info(f"Generated joke for topic '{topic}': {joke}")

            return joke

        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']

            # SECURITY FLAW: Logging detailed AWS error information
            logger.error(f"AWS Bedrock ClientError: {error_code}")
            logger.error(f"Error message: {error_message}")
            logger.error(f"Full error response: {e.response}")

            raise Exception(f"Failed to generate joke: {error_message}")

        except Exception as e:
            # SECURITY FLAW: Logging potentially sensitive exception details
            logger.error(f"Unexpected error generating joke: {str(e)}")
            logger.error(f"Exception type: {type(e).__name__}")

            raise Exception(f"Failed to generate joke: {str(e)}")

    def _create_joke_prompt(self, topic: str, style: str) -> str:
        """Create a prompt for joke generation"""

        # Map styles to prompt instructions
        style_instructions = {
            'clean': 'Make it family-friendly and appropriate for all ages.',
            'dad': 'Make it a classic dad joke with a groan-worthy pun.',
            'witty': 'Make it clever and sophisticated.',
            'programming': 'Make it a programming or tech joke.',
            'short': 'Keep it very short and punchy.',
        }

        style_instruction = style_instructions.get(style, 'Make it funny and appropriate.')

        prompt = f"""Generate a funny joke about {topic}. {style_instruction}

Requirements:
- Keep it concise (1-3 sentences max)
- Make it genuinely funny
- Avoid offensive content
- If the topic is too broad, pick a specific aspect to focus on

Topic: {topic}
Style: {style}

Just return the joke, no additional commentary."""

        return prompt

    def test_connection(self) -> bool:
        """
        Test the Bedrock connection

        Returns:
            True if connection is successful, False otherwise
        """

        try:
            # Try a simple joke generation to test the connection
            test_joke = self.generate_joke("test", "clean")

            # SECURITY FLAW: Logging test data that might expose patterns
            logger.info(f"Connection test successful. Test joke generated: {test_joke}")

            return True

        except Exception as e:
            # SECURITY FLAW: Detailed error logging
            logger.error(f"Connection test failed: {str(e)}")
            return False

    def get_model_info(self) -> dict:
        """
        Get information about available models
        This is for debugging and admin purposes
        """

        try:
            # In a real implementation, you might list available models
            # For this demo, we'll return static info about our model

            model_info = {
                'model_id': 'anthropic.claude-3-haiku-20240307-v1:0',
                'provider': 'Anthropic',
                'max_tokens': 4000,
                'supported_features': ['text_generation', 'conversation']
            }

            # SECURITY FLAW: Logging system information that might be useful for attackers
            logger.info(f"Model info requested. Details: {json.dumps(model_info)}")

            return model_info

        except Exception as e:
            logger.error(f"Failed to get model info: {str(e)}")
            raise