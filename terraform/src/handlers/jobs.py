import json
import os
import boto3
from botocore.exceptions import ClientError
from typing import Dict, Any, Optional
from datetime import datetime, timezone
from decimal import Decimal
import uuid
from ..services.rds_service import RDSService
from ..services.sns_service import SNSService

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

# Jobs Lambda Handler
def lambda_handler(event, context):
    """Main Lambda handler for job-related operations"""
    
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
        elif resource == 'jobs' and http_method == 'GET':
            return get_jobs(event)
        elif resource == 'jobs' and http_method == 'POST':
            return create_job(event)
        elif resource == 'jobs' and len(path_parts) > 1:
            job_id = path_parts[1]
            if http_method == 'GET':
                return get_job(event, job_id)
            elif http_method == 'PUT':
                return update_job(event, job_id)
            elif http_method == 'DELETE':
                return delete_job(event, job_id)
            elif http_method == 'POST' and path_parts[2] == 'status':
                return change_job_status(event, job_id)
            elif http_method == 'POST' and path_parts[2] == 'assign':
                return assign_provider(event, job_id)
        else:
            return create_response(404, {'error': 'Endpoint not found'})
            
    except Exception as e:
        print(f"Error in jobs handler: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def health_check(event) -> Dict[str, Any]:
    """Health check endpoint"""
    return create_response(200, {
        'status': 'healthy',
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'service': 'SnowGo Jobs API'
    })

def get_jobs(event) -> Dict[str, Any]:
    """Get all jobs with optional filtering"""
    query_params = event.get('queryStringParameters', {})
    
    # Extract filter parameters
    status = query_params.get('status')
    customer_id = query_params.get('customerId')
    provider_id = query_params.get('providerId')
    service_type = query_params.get('serviceType')
    limit = int(query_params.get('limit', 50))
    offset = int(query_params.get('offset', 0))
    
    rds = RDSService()
    
    # Build query
    query = "SELECT * FROM jobs WHERE 1=1"
    parameters = []
    
    if status:
        query += " AND status = %s"
        parameters.append(status)
    
    if customer_id:
        query += " AND customer_id = %s"
        parameters.append(customer_id)
    
    if provider_id:
        query += " AND provider_id = %s"
        parameters.append(provider_id)
    
    if service_type:
        query += " AND service_type = %s"
        parameters.append(service_type)
    
    query += " ORDER BY created_at DESC LIMIT %s OFFSET %s"
    parameters.extend([limit, offset])
    
    try:
        result = rds.execute_query(query, parameters)
        jobs = rds.parse_records(result.get('records', []))
        
        return create_response(200, {'jobs': jobs})
    except Exception as e:
        print(f"Error getting jobs: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def create_job(event) -> Dict[str, Any]:
    """Create a new job"""
    body = json.loads(event.get('body', '{}'))
    
    # Validate required fields
    required_fields = ['customerName', 'customerId', 'address', 'latitude', 'longitude', 'serviceType', 'price']
    for field in required_fields:
        if field not in body:
            return create_response(400, {'error': f'Missing required field: {field}'})
    
    # Extract job data
    customer_name = body['customerName']
    customer_id = body['customerId']
    address = body['address']
    latitude = float(body['latitude'])
    longitude = float(body['longitude'])
    service_type = body['serviceType']
    price = Decimal(str(body['price']))
    scheduled_at = body.get('scheduledAt')
    addon_salting = body.get('addonSalting', False)
    notes = body.get('notes')
    image_url = body.get('imageUrl')
    
    # Generate job ID
    job_id = str(uuid.uuid4())
    
    rds = RDSService()
    
    try:
        # Create job
        result = rds.execute_query(
            """INSERT INTO jobs 
               (id, customer_id, customer_name, address, latitude, longitude, service_type, price, 
                original_price, status, scheduled_at, addon_salting, notes, image_url, created_at, updated_at)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())""",
            [job_id, customer_id, customer_name, address, latitude, longitude, service_type, 
             price, price, 'newRequest', scheduled_at, addon_salting, notes, image_url]
        )
        
        if result.get('numberOfRecordsUpdated', 0) == 1:
            # Get created job
            job_result = rds.execute_query("SELECT * FROM jobs WHERE id = %s", [job_id])
            job = rds.parse_records(job_result.get('records', []))[0]
            
            return create_response(201, {'job': job})
        else:
            return create_response(500, {'error': 'Failed to create job'})
            
    except Exception as e:
        print(f"Error creating job: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def get_job(event, job_id: str) -> Dict[str, Any]:
    """Get a specific job by ID"""
    rds = RDSService()
    
    try:
        result = rds.execute_query("SELECT * FROM jobs WHERE id = %s", [job_id])
        
        if result.get('records'):
            job = rds.parse_records(result['records'])[0]
            return create_response(200, {'job': job})
        else:
            return create_response(404, {'error': 'Job not found'})
            
    except Exception as e:
        print(f"Error getting job: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def update_job(event, job_id: str) -> Dict[str, Any]:
    """Update an existing job"""
    body = json.loads(event.get('body', '{}'))
    
    rds = RDSService()
    
    try:
        # Check if job exists
        existing_result = rds.execute_query("SELECT id FROM jobs WHERE id = %s", [job_id])
        
        if not existing_result.get('records'):
            return create_response(404, {'error': 'Job not found'})
        
        # Build update query dynamically
        update_fields = []
        update_values = []
        
        allowed_fields = [
            'customerName', 'address', 'latitude', 'longitude', 'serviceType', 
            'price', 'scheduledAt', 'addonSalting', 'notes', 'imageUrl'
        ]
        
        for field, value in body.items():
            if field in allowed_fields:
                update_fields.append(f"{field} = %s")
                update_values.append(value)
        
        if update_fields:
            query = f"UPDATE jobs SET {', '.join(update_fields)}, updated_at = NOW() WHERE id = %s"
            result = rds.execute_query(query, update_values + [job_id])
            
            if result.get('numberOfRecordsUpdated', 0) == 1:
                # Return updated job
                job_result = rds.execute_query("SELECT * FROM jobs WHERE id = %s", [job_id])
                job = rds.parse_records(job_result.get('records', []))[0]
                return create_response(200, {'job': job})
            else:
                return create_response(500, {'error': 'Failed to update job'})
        else:
            return create_response(400, {'error': 'No valid fields to update'})
            
    except Exception as e:
        print(f"Error updating job: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def delete_job(event, job_id: str) -> Dict[str, Any]:
    """Delete a job"""
    rds = RDSService()
    
    try:
        # Check if job exists
        existing_result = rds.execute_query("SELECT id FROM jobs WHERE id = %s", [job_id])
        
        if not existing_result.get('records'):
            return create_response(404, {'error': 'Job not found'})
        
        # Delete job
        result = rds.execute_query("DELETE FROM jobs WHERE id = %s", [job_id])
        
        if result.get('numberOfRecordsUpdated', 0) == 1:
            return create_response(200, {'message': 'Job deleted successfully'})
        else:
            return create_response(500, {'error': 'Failed to delete job'})
            
    except Exception as e:
        print(f"Error deleting job: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def change_job_status(event, job_id: str) -> Dict[str, Any]:
    """Change job status"""
    body = json.loads(event.get('body', '{}'))
    
    # Validate required fields
    if 'status' not in body:
        return create_response(400, {'error': 'Status is required'})
    
    new_status = body['status']
    reason = body.get('reason')
    user_id = body.get('userId')
    
    rds = RDSService()
    
    try:
        # Check if job exists
        existing_result = rds.execute_query("SELECT id, status FROM jobs WHERE id = %s", [job_id])
        
        if not existing_result.get('records'):
            return create_response(404, {'error': 'Job not found'})
        
        current_status = rds.parse_records(existing_result['records'])[0]['status']
        
        # Validate status transition
        valid_transitions = {
            'newRequest': ['assigned'],
            'assigned': ['inProgress'],
            'inProgress': ['completed', 'cancelled'],
        }
        
        if current_status not in valid_transitions or new_status not in valid_transitions[current_status]:
            return create_response(400, {'error': 'Invalid status transition'})
        
        # Update job status
        result = rds.execute_query(
            "UPDATE jobs SET status = %s, updated_at = NOW() WHERE id = %s",
            [new_status, job_id]
        )
        
        if result.get('numberOfRecordsUpdated', 0) == 1:
            # Record status history
            rds.execute_query(
                """INSERT INTO job_status_history 
                   (job_id, from_status, to_status, reason, user_id, created_at)
                   VALUES (%s, %s, %s, %s, NOW())""",
                [job_id, current_status, new_status, reason, user_id]
            )
            
            # Send notification if status changed to assigned/inProgress/completed
            if new_status in ['assigned', 'inProgress', 'completed']:
                # Get job details for notification
                job_result = rds.execute_query(
                    "SELECT customer_id, provider_id FROM jobs WHERE id = %s", 
                    [job_id]
                )
                job = rds.parse_records(job_result.get('records', []))[0]
                
                # Send notification via SNS
                sns = SNSService()
                if new_status == 'assigned' and job['provider_id']:
                    await sns.send_job_status_notification(
                        job['customer_id'],
                        job_id,
                        'assigned',
                        f"Your snow clearing job has been assigned to a provider"
                    )
                elif new_status == 'inProgress':
                    await sns.send_job_status_notification(
                        job['customer_id'],
                        job_id,
                        'inProgress',
                        f"Your provider has started working on your snow clearing job"
                    )
                elif new_status == 'completed':
                    await sns.send_job_status_notification(
                        job['customer_id'],
                        job_id,
                        'completed',
                        f"Your snow clearing job has been completed successfully"
                    )
            
            return create_response(200, {'message': 'Job status updated successfully'})
        else:
            return create_response(500, {'error': 'Failed to update job status'})
            
    except Exception as e:
        print(f"Error changing job status: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def assign_provider(event, job_id: str) -> Dict[str, Any]:
    """Assign a provider to a job"""
    body = json.loads(event.get('body', '{}'))
    
    # Validate required fields
    if 'providerId' not in body:
        return create_response(400, {'error': 'Provider ID is required'})
    
    provider_id = body['providerId']
    reason = body.get('reason')
    user_id = body.get('userId')
    
    rds = RDSService()
    
    try:
        # Check if job exists
        existing_result = rds.execute_query("SELECT id, customer_id, status FROM jobs WHERE id = %s", [job_id])
        
        if not existing_result.get('records'):
            return create_response(404, {'error': 'Job not found'})
        
        job = rds.parse_records(existing_result['records'])[0]
        
        # Validate job can be assigned (must be in newRequest status)
        if job['status'] != 'newRequest':
            return create_response(400, {'error': 'Job cannot be assigned in current status'})
        
        # Update job with provider assignment
        result = rds.execute_query(
            "UPDATE jobs SET provider_id = %s, status = 'assigned', updated_at = NOW() WHERE id = %s",
            [provider_id, job_id]
        )
        
        if result.get('numberOfRecordsUpdated', 0) == 1:
            # Record status history
            rds.execute_query(
                """INSERT INTO job_status_history 
                   (job_id, from_status, to_status, reason, user_id, created_at)
                   VALUES (%s, %s, %s, %s, NOW())""",
                [job_id, 'newRequest', 'assigned', reason, user_id]
            )
            
            # Send notification to customer
            await sns.send_job_status_notification(
                job['customer_id'],
                job_id,
                'assigned',
                f"Your snow clearing job has been assigned to a provider"
            )
            
            # Return updated job
            job_result = rds.execute_query("SELECT * FROM jobs WHERE id = %s", [job_id])
            updated_job = rds.parse_records(job_result.get('records', []))[0]
            return create_response(200, {'job': updated_job})
        else:
            return create_response(500, {'error': 'Failed to assign provider'})
            
    except Exception as e:
        print(f"Error assigning provider: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})
