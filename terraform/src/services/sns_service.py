import os
import boto3
import json
from typing import Dict, Any, List
from datetime import datetime
import logging

# Configure logging
logger = logging.getLogger(__name__)

class SNSService:
    """SNS Service for AWS push notifications"""
    
    def __init__(self):
        # Initialize SNS client
        self.client = boto3.client('sns')
        
        # Get configuration from environment
        self.topic_arn = os.getenv('SNS_TOPIC_ARN')
        self.ios_platform_arn = os.getenv('SNS_IOS_PLATFORM_ARN')
        self.android_platform_arn = os.getenv('SNS_ANDROID_PLATFORM_ARN')
        
        if not self.topic_arn:
            raise ValueError("SNS_TOPIC_ARN environment variable must be set")
    
    async def register_device_token(self, user_id: str, device_token: str, platform: str) -> Dict[str, Any]:
        """Register a device token for push notifications"""
        try:
            # Store device token in database (would use RDS in real implementation)
            # For now, just log the registration
            logger.info(f"Device token registered for user {user_id} on {platform}")
            
            return {
                'success': True,
                'message': 'Device token registered successfully',
                'platform': platform
            }
        except Exception as e:
            logger.error(f"Error registering device token: {str(e)}")
            return {
                'success': False,
                'error': 'Failed to register device token'
            }
    
    async def unregister_device_token(self, user_id: str, device_token: str) -> Dict[str, Any]:
        """Unregister a device token"""
        try:
            # Remove device token from database
            logger.info(f"Device token unregistered for user {user_id}")
            
            return {
                'success': True,
                'message': 'Device token unregistered successfully'
            }
        except Exception as e:
            logger.error(f"Error unregistering device token: {str(e)}")
            return {
                'success': False,
                'error': 'Failed to unregister device token'
            }
    
    async def send_job_status_notification(self, user_id: str, job_id: str, status: str, message: str) -> Dict[str, Any]:
        """Send job status change notification"""
        try:
            # Create notification message
            notification = {
                'userId': user_id,
                'jobId': job_id,
                'status': status,
                'message': message,
                'timestamp': datetime.utcnow().isoformat(),
                'type': 'job_status'
            }
            
            # Send push notification
            message_payload = {
                'default': f"SnowGo Job Update: {message}",
                'APNS': {
                    'aps': {
                        'alert': {
                            'title': 'SnowGo Job Update',
                            'body': message,
                            'sound': 'default'
                        }
                    }
                },
                'GCM': {
                    'notification': {
                        'title': 'SnowGo Job Update',
                        'body': message,
                        'sound': 'default'
                    }
                }
            }
            
            # Publish to SNS topic
            response = self.client.publish(
                TopicArn=self.topic_arn,
                Message=json.dumps(message_payload),
                Subject=f'snowgo-job-{job_id}',
                MessageStructure='json'
            )
            
            logger.info(f"Job status notification sent: {response.get('MessageId')}")
            
            return {
                'success': True,
                'messageId': response.get('MessageId'),
                'message': 'Notification sent successfully'
            }
        except Exception as e:
            logger.error(f"Error sending job status notification: {str(e)}")
            return {
                'success': False,
                'error': 'Failed to send notification'
            }
    
    async def send_counter_offer_notification(self, user_id: str, job_id: str, provider_name: str, original_price: float, offered_price: float) -> Dict[str, Any]:
        """Send counter offer notification to customer"""
        try:
            # Create notification message
            message = f"{provider_name} has made a counter-offer of ${offered_price:.2f} for your job (original price: ${original_price:.2f})"
            
            notification = {
                'userId': user_id,
                'jobId': job_id,
                'providerName': provider_name,
                'originalPrice': original_price,
                'offeredPrice': offered_price,
                'message': message,
                'timestamp': datetime.utcnow().isoformat(),
                'type': 'counter_offer'
            }
            
            # Send push notification
            message_payload = {
                'default': f"SnowGo Counter Offer: {message}",
                'APNS': {
                    'aps': {
                        'alert': {
                            'title': 'SnowGo Counter Offer',
                            'body': message,
                            'sound': 'default'
                        }
                    }
                },
                'GCM': {
                    'notification': {
                        'title': 'SnowGo Counter Offer',
                        'body': message,
                        'sound': 'default'
                    }
                }
            }
            
            # Publish to SNS topic
            response = self.client.publish(
                TopicArn=self.topic_arn,
                Message=json.dumps(message_payload),
                Subject=f'snowgo-counter-{job_id}',
                MessageStructure='json'
            )
            
            logger.info(f"Counter offer notification sent: {response.get('MessageId')}")
            
            return {
                'success': True,
                'messageId': response.get('MessageId'),
                'message': 'Notification sent successfully'
            }
        except Exception as e:
            logger.error(f"Error sending counter offer notification: {str(e)}")
            return {
                'success': False,
                'error': 'Failed to send notification'
            }
    
    async def send_notification(self, user_id: str, title: str, message: str, notification_type: str = 'general') -> Dict[str, Any]:
        """Send a general notification"""
        try:
            notification = {
                'userId': user_id,
                'title': title,
                'message': message,
                'timestamp': datetime.utcnow().isoformat(),
                'type': notification_type
            }
            
            # Send push notification
            message_payload = {
                'default': f"SnowGo: {title}",
                'APNS': {
                    'aps': {
                        'alert': {
                            'title': title,
                            'body': message,
                            'sound': 'default'
                        }
                    }
                },
                'GCM': {
                    'notification': {
                        'title': title,
                        'body': message,
                        'sound': 'default'
                    }
                }
            }
            
            # Publish to SNS topic
            response = self.client.publish(
                TopicArn=self.topic_arn,
                Message=json.dumps(message_payload),
                Subject=f'snowgo-{notification_type}',
                MessageStructure='json'
            )
            
            logger.info(f"General notification sent: {response.get('MessageId')}")
            
            return {
                'success': True,
                'messageId': response.get('MessageId'),
                'message': 'Notification sent successfully'
            }
        except Exception as e:
            logger.error(f"Error sending notification: {str(e)}")
            return {
                'success': False,
                'error': 'Failed to send notification'
            }
    
    async def get_notification_history(self, user_id: str, limit: int = 50, offset: int = 0) -> Dict[str, Any]:
        """Get notification history for a user"""
        try:
            # In a real implementation, this would query from database
            # For now, return mock data
            notifications = [
                {
                    'id': '1',
                    'userId': user_id,
                    'title': 'Job Status Update',
                    'message': 'Your job has been assigned to a provider',
                    'type': 'job_status',
                    'timestamp': '2024-01-15T10:30:00Z',
                    'read': True
                },
                {
                    'id': '2',
                    'userId': user_id,
                    'title': 'Counter Offer',
                    'message': 'Provider has made a counter-offer',
                    'type': 'counter_offer',
                    'timestamp': '2024-01-15T11:00:00Z',
                    'read': False
                }
            ]
            
            # Apply pagination
            start_idx = offset
            end_idx = start_idx + limit
            paginated_notifications = notifications[start_idx:end_idx]
            
            return {
                'success': True,
                'notifications': paginated_notifications,
                'total': len(notifications),
                'limit': limit,
                'offset': offset
            }
        except Exception as e:
            logger.error(f"Error getting notification history: {str(e)}")
            return {
                'success': False,
                'error': 'Failed to get notification history'
            }
    
    async def mark_notification_read(self, user_id: str, notification_id: str) -> Dict[str, Any]:
        """Mark a notification as read"""
        try:
            # In a real implementation, this would update the database
            logger.info(f"Notification {notification_id} marked as read for user {user_id}")
            
            return {
                'success': True,
                'message': 'Notification marked as read'
            }
        except Exception as e:
            logger.error(f"Error marking notification as read: {str(e)}")
            return {
                'success': False,
                'error': 'Failed to mark notification as read'
            }
