import json
import logging

# Configure logging
logger = logging.getLogger(__name__)

# Main Lambda handler router
def lambda_handler(event, context):
    """Main Lambda handler that routes to appropriate modules"""
    
    try:
        http_method = event.get('httpMethod')
        path = event.get('path', '').lstrip('/')
        path_parts = path.split('/')
        
        logger.info(f"Request: {http_method} {path}")
        
        # Route to appropriate handler based on path
        if not path_parts:
            from handlers.jobs import lambda_handler as jobs_handler
            return jobs_handler(event, context)
        elif path_parts[0] == 'users':
            from handlers.users import lambda_handler as users_handler
            return users_handler(event, context)
        elif path_parts[0] == 'notifications':
            from handlers.notifications import lambda_handler as notifications_handler
            return notifications_handler(event, context)
        elif path_parts[0] == 'ai':
            from handlers.ai import lambda_handler as ai_handler
            return ai_handler(event, context)
        elif path_parts[0] == 'atomic':
            from handlers.atomic import lambda_handler as atomic_handler
            return atomic_handler(event, context)
        else:
            return {
                'statusCode': 404,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*',
                    'Access-Control-Allow-Credentials': 'true',
                },
                'body': json.dumps({'error': 'Endpoint not found'})
            }
    
    except Exception as e:
        logger.error(f"Error in main handler: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Credentials': 'true',
            },
            'body': json.dumps({'error': 'Internal server error'})
        }
