import json
import os
from typing import Dict, Any, List
from datetime import datetime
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

# Atomic Operations Lambda Handler
def lambda_handler(event, context):
    """Main Lambda handler for atomic operations"""
    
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
        elif resource == 'atomic' and http_method == 'POST':
            return execute_atomic_operations(event)
        elif resource == 'atomic' and len(path_parts) > 1:
            job_id = path_parts[1]
            if http_method == 'GET':
                return get_atomic_history(event, job_id)
        else:
            return create_response(404, {'error': 'Endpoint not found'})
            
    except Exception as e:
        logger.error(f"Error in atomic handler: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def health_check(event) -> Dict[str, Any]:
    """Health check endpoint"""
    return create_response(200, {
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'service': 'SnowGo Atomic Operations API'
    })

def execute_atomic_operations(event) -> Dict[str, Any]:
    """Execute a series of atomic operations"""
    body = json.loads(event.get('body', '{}'))
    
    # Validate required fields
    if 'operations' not in body:
        return create_response(400, {'error': 'operations array is required'})
    
    operations = body['operations']
    
    if not isinstance(operations, list):
        return create_response(400, {'error': 'operations must be an array'})
    
    rds = RDSService()
    
    try:
        # Start transaction
        transaction_id = rds.start_transaction()
        
        # Execute operations within transaction
        statements = []
        
        for operation in operations:
            operation_type = operation.get('type')
            
            if operation_type == 'create':
                statements.extend(_create_job_statements(operation))
            elif operation_type == 'update':
                statements.extend(_update_job_statements(operation))
            elif operation_type == 'delete':
                statements.extend(_delete_job_statements(operation))
            elif operation_type == 'status_change':
                statements.extend(_status_change_statements(operation))
            else:
                logger.warning(f"Unknown operation type: {operation_type}")
                continue
        
        if statements:
            # Commit transaction
            result = rds.commit_transaction(transaction_id, statements)
            
            if result.get('numberOfRecordsUpdated', 0) == len(statements):
                return create_response(200, {
                    'success': True,
                    'transactionId': transaction_id,
                    'operationsExecuted': len(statements)
                })
            else:
                # Rollback on failure
                rds.rollback_transaction(transaction_id)
                return create_response(500, {
                    'success': False,
                    'error': 'Failed to execute atomic operations',
                    'transactionId': transaction_id
                })
        else:
            return create_response(400, {'error': 'No valid operations to execute'})
            
    except Exception as e:
        logger.error(f"Error executing atomic operations: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def get_atomic_history(event, job_id: str) -> Dict[str, Any]:
    """Get atomic operation history for a job"""
    query_params = event.get('queryStringParameters', {})
    
    limit = int(query_params.get('limit', 50))
    offset = int(query_params.get('offset', 0))
    
    rds = RDSService()
    
    try:
        # Get atomic operations history
        result = rds.execute_query(
            "SELECT * FROM atomic_operations WHERE job_id = %s ORDER BY created_at DESC LIMIT %s OFFSET %s",
            [job_id, limit, offset]
        )
        
        history = rds.parse_records(result.get('records', []))
        
        return create_response(200, {'history': history})
    except Exception as e:
        logger.error(f"Error getting atomic history: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def _create_job_statements(operation: Dict[str, Any]) -> List[str]:
    """Generate SQL statements for creating a job"""
    job_data = operation.get('data', {})
    
    statements = [
        f"""INSERT INTO jobs 
               (id, customer_id, customer_name, address, latitude, longitude, service_type, price, 
                original_price, status, scheduled_at, addon_salting, notes, image_url, created_at, updated_at)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())""",
        [
            job_data['id'],
            job_data['customerId'],
            job_data['customerName'],
            job_data['address'],
            job_data['latitude'],
            job_data['longitude'],
            job_data['serviceType'],
            job_data['price'],
            job_data['price'],  # original_price same as price
            'newRequest',
            job_data.get('scheduledAt'),
            job_data.get('addonSalting', False),
            job_data.get('notes'),
            job_data.get('imageUrl')
        ]
    ]
    
    return statements

def _update_job_statements(operation: Dict[str, Any]) -> List[str]:
    """Generate SQL statements for updating a job"""
    job_data = operation.get('data', {})
    job_id = operation.get('jobId')
    
    statements = []
    
    # Build dynamic update statement
    update_fields = []
    update_values = []
    
    allowed_fields = [
        'customerName', 'address', 'latitude', 'longitude', 'serviceType', 
        'price', 'scheduledAt', 'addonSalting', 'notes', 'imageUrl'
    ]
    
    for field, value in job_data.items():
        if field in allowed_fields:
            update_fields.append(f"{field} = %s")
            update_values.append(value)
    
    if update_fields:
        statements.append(
            f"UPDATE jobs SET {', '.join(update_fields)}, updated_at = NOW() WHERE id = %s",
            update_values + [job_id]
        )
    
    return statements

def _delete_job_statements(operation: Dict[str, Any]) -> List[str]:
    """Generate SQL statements for deleting a job"""
    job_id = operation.get('jobId')
    
    statements = [
        f"DELETE FROM jobs WHERE id = %s",
        [job_id]
    ]
    
    return statements

def _status_change_statements(operation: Dict[str, Any]) -> List[str]:
    """Generate SQL statements for changing job status"""
    job_id = operation.get('jobId')
    new_status = operation.get('status')
    reason = operation.get('reason')
    user_id = operation.get('userId')
    
    statements = [
        f"""INSERT INTO job_status_history 
               (job_id, from_status, to_status, reason, user_id, created_at)
               VALUES (%s, 
                       (SELECT status FROM jobs WHERE id = %s), 
                       %s, %s, NOW())""",
            [job_id, new_status, reason, user_id]
        ]
    
    return statements
