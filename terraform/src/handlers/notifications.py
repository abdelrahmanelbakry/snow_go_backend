import json
import os
from typing import Dict, Any, List
from datetime import datetime
import logging

from ..services.rds_service import RDSService
from ..services.sns_service import SNSService

# Configure logging
logger = logging.getLogger(__name__)

# Response helper
def create_response(status_code: int, body: Any = None) -> Dict[str, Any]:
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Credentials': 'true',
        },
        'body': json.dumps(body) if body else '',
    }

# Notifications Lambda Handler
def lambda_handler(event, context):
    """Main Lambda handler for notification-related operations"""
    
    http_method = event.get('httpMethod')
    path = event.get('path', '').lstrip('/')
    path_parts = path.split('/')
    
    if not path_parts:
        return create_response(400, {'error': 'Invalid path'})
    
    resource = path_parts[0] if path_parts else ''
    
    try:
        # Route to appropriate handler based on resource
        if resource == 'health':
            return health_check(event)
        elif resource == 'notifications' and http_method == 'GET':
            return get_notifications(event)
        elif resource == 'notifications' and http_method == 'POST':
            return send_notification(event)
        elif resource == 'notifications' and len(path_parts) > 1:
            notification_id = path_parts[1]
            if http_method == 'POST' and path_parts[2] == 'register-token':
                return register_device_token(event)
            elif http_method == 'POST' and path_parts[2] == 'unregister-token':
                return unregister_device_token(event)
            elif http_method == 'POST' and path_parts[2] == 'mark-read':
                return mark_notification_read(event, notification_id)
        else:
            return create_response(404, {'error': 'Endpoint not found'})
            
    except Exception as e:
        logger.error(f"Error in notifications handler: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def health_check(event) -> Dict[str, Any]:
    """Health check endpoint"""
    return create_response(200, {
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'service': 'SnowGo Notifications API'
    })

def get_notifications(event) -> Dict[str, Any]:
    """Get notification history for a user"""
    query_params = event.get('queryStringParameters', {})
    
    user_id = query_params.get('userId')
    limit = int(query_params.get('limit', 50))
    offset = int(query_params.get('offset', 0))
    
    if not user_id:
        return create_response(400, {'error': 'userId is required'})
    
    sns = SNSService()
    
    try:
        result = sns.get_notification_history(user_id, limit, offset)
        return create_response(200, result)
    except Exception as e:
        logger.error(f"Error getting notifications: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def send_notification(event) -> Dict[str, Any]:
    """Send a general notification"""
    body = json.loads(event.get('body', '{}'))
    
    # Validate required fields
    if 'userId' not in body or 'title' not in body or 'message' not in body:
        return create_response(400, {'error': 'userId, title, and message are required'})
    
    user_id = body['userId']
    title = body['title']
    message = body['message']
    notification_type = body.get('type', 'general')
    
    sns = SNSService()
    
    try:
        result = sns.send_notification(user_id, title, message, notification_type)
        return create_response(200, result)
    except Exception as e:
        logger.error(f"Error sending notification: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def register_device_token(event) -> Dict[str, Any]:
    """Register a device token for push notifications"""
    body = json.loads(event.get('body', '{}'))
    
    # Validate required fields
    if 'userId' not in body or 'deviceToken' not in body or 'platform' not in body:
        return create_response(400, {'error': 'userId, deviceToken, and platform are required'})
    
    user_id = body['userId']
    device_token = body['deviceToken']
    platform = body['platform']
    
    sns = SNSService()
    
    try:
        result = sns.register_device_token(user_id, device_token, platform)
        return create_response(200, result)
    except Exception as e:
        logger.error(f"Error registering device token: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def unregister_device_token(event) -> Dict[str, Any]:
    """Unregister a device token"""
    body = json.loads(event.get('body', '{}'))
    
    # Validate required fields
    if 'userId' not in body or 'deviceToken' not in body:
        return create_response(400, {'error': 'userId and deviceToken are required'})
    
    user_id = body['userId']
    device_token = body['deviceToken']
    
    sns = SNSService()
    
    try:
        result = sns.unregister_device_token(user_id, device_token)
        return create_response(200, result)
    except Exception as e:
        logger.error(f"Error unregistering device token: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def mark_notification_read(event, notification_id: str) -> Dict[str, Any]:
    """Mark a notification as read"""
    body = json.loads(event.get('body', '{}'))
    
    # Validate required fields
    if 'userId' not in body:
        return create_response(400, {'error': 'userId is required'})
    
    user_id = body['userId']
    
    sns = SNSService()
    
    try:
        result = sns.mark_notification_read(user_id, notification_id)
        return create_response(200, result)
    except Exception as e:
        logger.error(f"Error marking notification as read: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})
