import json
import os
import boto3
import jwt
import hashlib
from typing import Dict, Any, Optional
from datetime import datetime, timezone
import logging

from ..services.rds_service import RDSService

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

# Users Lambda Handler
def lambda_handler(event, context):
    """Main Lambda handler for user-related operations"""
    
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
        elif resource == 'users' and http_method == 'POST':
            return create_user(event)
        elif resource == 'users' and len(path_parts) > 1:
            user_id = path_parts[1]
            if http_method == 'GET':
                return get_user(event, user_id)
            elif http_method == 'PUT':
                return update_user(event, user_id)
            elif http_method == 'POST' and path_parts[2] == 'login':
                return login_user(event)
        else:
            return create_response(404, {'error': 'Endpoint not found'})
            
    except Exception as e:
        logger.error(f"Error in users handler: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def health_check(event) -> Dict[str, Any]:
    """Health check endpoint"""
    return create_response(200, {
        'status': 'healthy',
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'service': 'SnowGo Users API'
    })

def create_user(event) -> Dict[str, Any]:
    """Create a new user"""
    body = json.loads(event.get('body', '{}'))
    
    # Validate required fields
    required_fields = ['email', 'password', 'name', 'role']
    for field in required_fields:
        if field not in body:
            return create_response(400, {'error': f'Missing required field: {field}'})
    
    email = body['email']
    password = body['password']
    name = body['name']
    role = body.get('role', 'customer')
    
    # Validate role
    valid_roles = ['customer', 'provider']
    if role not in valid_roles:
        return create_response(400, {'error': 'Invalid role. Must be customer or provider'})
    
    # Hash password
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    
    rds = RDSService()
    
    try:
        # Create user
        result = rds.execute_query(
            """INSERT INTO users 
                   (id, email, password_hash, name, role, created_at, updated_at)
                   VALUES (%s, %s, %s, %s, %s, NOW(), NOW())""",
            [str(uuid.uuid4()), email, password_hash, name, role]
        )
        
        if result.get('numberOfRecordsUpdated', 0) == 1:
            # Get created user
            user_result = rds.execute_query("SELECT * FROM users WHERE id = %s", [str(uuid.uuid4())])
            user = rds.parse_records(user_result.get('records', []))[0]
            
            # Generate JWT token
            token = generate_jwt_token(user)
            
            return create_response(201, {
                'user': {
                    'id': user['id'],
                    'email': user['email'],
                    'name': user['name'],
                    'role': user['role'],
                    'createdAt': user['created_at']
                },
                'token': token
            })
        else:
            return create_response(500, {'error': 'Failed to create user'})
            
    except Exception as e:
        logger.error(f"Error creating user: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def get_user(event, user_id: str) -> Dict[str, Any]:
    """Get a specific user by ID"""
    rds = RDSService()
    
    try:
        result = rds.execute_query("SELECT * FROM users WHERE id = %s", [user_id])
        
        if result.get('records'):
            user = rds.parse_records(result['records'])[0]
            # Remove password hash from response
            if 'password_hash' in user:
                del user['password_hash']
            
            return create_response(200, {'user': user})
        else:
            return create_response(404, {'error': 'User not found'})
            
    except Exception as e:
        logger.error(f"Error getting user: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def update_user(event, user_id: str) -> Dict[str, Any]:
    """Update an existing user"""
    body = json.loads(event.get('body', '{}'))
    
    rds = RDSService()
    
    try:
        # Check if user exists
        existing_result = rds.execute_query("SELECT id FROM users WHERE id = %s", [user_id])
        
        if not existing_result.get('records'):
            return create_response(404, {'error': 'User not found'})
        
        # Build update query dynamically
        update_fields = []
        update_values = []
        
        allowed_fields = ['email', 'name', 'role']
        
        for field, value in body.items():
            if field in allowed_fields:
                update_fields.append(f"{field} = %s")
                update_values.append(value)
        
        if update_fields:
            query = f"UPDATE users SET {', '.join(update_fields)}, updated_at = NOW() WHERE id = %s"
            result = rds.execute_query(query, update_values + [user_id])
            
            if result.get('numberOfRecordsUpdated', 0) == 1:
                # Return updated user
                user_result = rds.execute_query("SELECT * FROM users WHERE id = %s", [user_id])
                user = rds.parse_records(user_result.get('records', []))[0]
                
                # Remove password hash from response
                if 'password_hash' in user:
                    del user['password_hash']
                
                return create_response(200, {'user': user})
            else:
                return create_response(500, {'error': 'Failed to update user'})
        else:
            return create_response(400, {'error': 'No valid fields to update'})
            
    except Exception as e:
        logger.error(f"Error updating user: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def login_user(event) -> Dict[str, Any]:
    """Authenticate user and return JWT token"""
    body = json.loads(event.get('body', '{}'))
    
    # Validate required fields
    if 'email' not in body or 'password' not in body:
        return create_response(400, {'error': 'Email and password are required'})
    
    email = body['email']
    password = body['password']
    
    rds = RDSService()
    
    try:
        # Hash provided password
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        # Find user by email
        result = rds.execute_query("SELECT * FROM users WHERE email = %s", [email])
        
        if not result.get('records'):
            return create_response(404, {'error': 'Invalid credentials'})
        
        user = rds.parse_records(result['records'])[0]
        
        # Verify password
        if user['password_hash'] != password_hash:
            return create_response(401, {'error': 'Invalid password'})
        
        # Generate JWT token
        token = generate_jwt_token(user)
        
        return create_response(200, {
            'user': {
                'id': user['id'],
                'email': user['email'],
                'name': user['name'],
                'role': user['role'],
                'createdAt': user['created_at']
            },
            'token': token
        })
            
    except Exception as e:
        logger.error(f"Error during login: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def generate_jwt_token(user: Dict[str, Any]) -> str:
    """Generate JWT token for user"""
    try:
        # Get JWT secret from environment
        jwt_secret = os.getenv('JWT_SECRET')
        if not jwt_secret:
            raise ValueError("JWT_SECRET environment variable must be set")
        
        # Create token payload
        payload = {
            'userId': user['id'],
            'email': user['email'],
            'role': user['role'],
            'name': user['name'],
            'iat': datetime.utcnow(),
            'exp': datetime.utcnow() + datetime.timedelta(hours=24)  # 24 hour expiry
        }
        
        # Generate token
        token = jwt.encode(payload, jwt_secret, algorithm='HS256')
        
        return token
    except Exception as e:
        logger.error(f"Error generating JWT token: {str(e)}")
        raise e
