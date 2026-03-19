import json
import os
from typing import Dict, Any
from datetime import datetime
import uuid
import logging

from ..services.rds_service import RDSService
from ..services.sns_service import SNSService
from ..services.bedrock_service import BedrockService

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

# New Request Agent - AI-powered job analysis and pricing
def new_request_agent(event, context) -> Dict[str, Any]:
    """Analyze new job requests and suggest pricing"""
    try:
        if not event.get('body'):
            return create_response(400, {'error': 'Request body is required'})

        body = json.loads(event['body'])
        required_fields = ['serviceType', 'address', 'latitude', 'longitude', 'customerId', 'customerName']
        
        for field in required_fields:
            if field not in body:
                return create_response(400, {'error': f'Missing required field: {field}'})

        service_type = body['serviceType']
        address = body['address']
        latitude = float(body['latitude'])
        longitude = float(body['longitude'])
        customer_id = body['customerId']
        customer_name = body['customerName']

        rds = RDSService()
        bedrock = BedrockService()
        
        start_time = datetime.utcnow()

        # Analyze job request with Bedrock
        analysis_result = bedrock.analyze_new_request({
            'imageUrl': body.get('imageUrl'),
            'serviceType': service_type,
            'address': address,
            'customerRequirements': body.get('customerRequirements'),
        })

        # Create job with AI-suggested pricing
        job_id = str(uuid.uuid4())
        processing_time = int((datetime.utcnow() - start_time).total_seconds() * 1000)

        # Store AI analysis result
        rds.execute_query(
            """INSERT INTO ai_scheduling_results 
               (job_id, agent_type, input_data, analysis_result, pricing_suggestion, confidence_score, processing_time_ms, created_at)
               VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())""",
            [
                job_id,
                'new_request',
                json.dumps({
                    'imageUrl': body.get('imageUrl'),
                    'serviceType': service_type,
                    'address': address
                }),
                json.dumps(analysis_result),
                analysis_result['suggestedPrice'],
                analysis_result['confidence'],
                processing_time,
            ]
        )

        # Create job
        create_job_result = rds.execute_query(
            """INSERT INTO jobs 
               (id, customer_id, customer_name, address, latitude, longitude, service_type, price, original_price, status, created_at, updated_at)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'newRequest', NOW(), NOW())""",
            [
                job_id,
                customer_id,
                customer_name,
                address,
                latitude,
                longitude,
                service_type,
                analysis_result['suggestedPrice'],
                analysis_result['suggestedPrice'],
                'newRequest',
            ]
        )

        if create_job_result.get('numberOfRecordsUpdated', 0) == 1:
            # Get created job
            job_result = rds.execute_query('SELECT * FROM jobs WHERE id = %s', [job_id])
            job = rds.parse_records(job_result.get('records', []))[0]

            return create_response(201, {
                'job': job,
                'aiAnalysis': {
                    'suggestedPrice': analysis_result['suggestedPrice'],
                    'confidence': analysis_result['confidence'],
                    'processingTime': processing_time,
                    'analysis': analysis_result['analysis'],
                },
            })
        else:
            return create_response(500, {'error': 'Failed to create job'})

    except Exception as e:
        logger.error(f"New request agent error: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

# Provider Scheduler - AI-powered counter-offer generation
def provider_scheduler(event, context) -> Dict[str, Any]:
    """Generate intelligent counter-offers for providers"""
    try:
        if not event.get('body'):
            return create_response(400, {'error': 'Request body is required'})

        body = json.loads(event['body'])
        
        if 'jobId' not in body or 'providerId' not in body:
            return create_response(400, {'error': 'jobId and providerId are required'})

        job_id = body['jobId']
        provider_id = body['providerId']
        image_url = body.get('imageUrl')
        notes = body.get('notes')

        rds = RDSService()
        bedrock = BedrockService()
        sns = SNSService()
        
        start_time = datetime.utcnow()

        # Get job details
        job_result = rds.execute_query('SELECT * FROM jobs WHERE id = %s', [job_id])
        if not job_result.get('records'):
            return create_response(404, {'error': 'Job not found'})

        job = rds.parse_records(job_result['records'])[0]

        # Get provider details
        provider_result = rds.execute_query(
            'SELECT name, rating FROM users WHERE id = %s AND role = %s',
            [provider_id, 'provider']
        )
        if not provider_result.get('records'):
            return create_response(404, {'error': 'Provider not found'})

        provider = rds.parse_records(provider_result['records'])[0]

        # Get provider's current workload
        workload_result = rds.execute_query(
            'SELECT COUNT(*) as active_jobs FROM jobs WHERE provider_id = %s AND status IN (%s, %s)',
            [provider_id, 'assigned', 'inProgress']
        )
        current_workload = rds.parse_records(workload_result.get('records', []))[0]['active_jobs']

        # Generate counter offer with Bedrock
        offer_result = bedrock.generate_provider_offer({
            'jobId': job_id,
            'basePrice': float(job['price']),
            'providerId': provider_id,
            'providerRating': float(provider.get('rating', 4.0)),
            'currentWorkload': current_workload,
            'location': job['address'],
            'specialRequirements': notes,
        })

        processing_time = int((datetime.utcnow() - start_time).total_seconds() * 1000)

        # Store AI analysis result
        rds.execute_query(
            """INSERT INTO ai_scheduling_results 
               (job_id, agent_type, input_data, analysis_result, pricing_suggestion, confidence_score, processing_time_ms, created_at)
               VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())""",
            [
                job_id,
                'provider_scheduler',
                json.dumps({
                    'providerId': provider_id,
                    'imageUrl': image_url,
                    'notes': notes,
                    'currentWorkload': current_workload
                }),
                json.dumps(offer_result),
                offer_result['counterOffer'],
                offer_result['confidence'],
                processing_time,
            ]
        )

        # Create job offer
        offer_insert_result = rds.execute_query(
            """INSERT INTO job_offers 
               (job_id, provider_id, provider_name, original_price, offered_price, status, expires_at, created_at, updated_at)
               VALUES (%s, %s, %s, %s, %s, %s, 'pending', DATE_ADD(NOW(), INTERVAL 24 HOUR), NOW(), NOW())""",
            [
                job_id,
                provider_id,
                provider['name'],
                job['price'],
                offer_result['counterOffer'],
            ]
        )

        if offer_insert_result.get('numberOfRecordsUpdated', 0) == 1:
            # Send notification to customer about counter offer
            import asyncio
            asyncio.run(sns.send_counter_offer_notification(
                job['customer_id'],
                job_id,
                provider['name'],
                float(job['price']),
                offer_result['counterOffer']
            ))

            return create_response(201, {
                'jobId': job_id,
                'providerId': provider_id,
                'providerName': provider['name'],
                'originalPrice': job['price'],
                'offeredPrice': offer_result['counterOffer'],
                'aiAnalysis': {
                    'confidence': offer_result['confidence'],
                    'processingTime': processing_time,
                    'reasoning': offer_result['reasoning'],
                    'factors': {
                        'providerRating': provider.get('rating'),
                        'currentWorkload': current_workload,
                        'difficulty': offer_result.get('difficulty', 'normal'),
                    },
                },
            })
        else:
            return create_response(500, {'error': 'Failed to create job offer'})

    except Exception as e:
        logger.error(f"Provider scheduler error: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

# Get AI scheduling history
def get_ai_scheduling_history(event, context) -> Dict[str, Any]:
    """Get AI scheduling history"""
    try:
        query_params = event.get('queryStringParameters', {})
        
        job_id = query_params.get('jobId')
        agent_type = query_params.get('agentType')
        limit = int(query_params.get('limit', 50))
        offset = int(query_params.get('offset', 0))
        
        rds = RDSService()
        
        # Build query
        query = 'SELECT * FROM ai_scheduling_results WHERE 1=1'
        parameters = []

        if job_id:
            query += ' AND job_id = %s'
            parameters.append(job_id)

        if agent_type:
            query += ' AND agent_type = %s'
            parameters.append(agent_type)

        query += ' ORDER BY created_at DESC LIMIT %s OFFSET %s'
        parameters.extend([limit, offset])

        result = rds.execute_query(query, parameters)
        history = rds.parse_records(result.get('records', []))

        return create_response(200, {'history': history})

    except Exception as e:
        logger.error(f"Get AI scheduling history error: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

# Analyze job difficulty (helper function for AI analysis)
def analyze_job_difficulty(image_url: str) -> Dict[str, Any]:
    """Analyze job difficulty using AI"""
    try:
        bedrock = BedrockService()
        
        analysis_result = bedrock.analyze_new_request({
            'imageUrl': image_url,
            'serviceType': 'driveway',  # Default service type for difficulty analysis
            'address': 'Unknown location',
        })

        return {
            'difficulty': analysis_result.get('difficulty', 'medium'),
            'estimatedTime': analysis_result.get('estimatedTime', 30),
            'confidence': analysis_result.get('confidence', 0.7),
        }
    except Exception as e:
        logger.error(f"Job difficulty analysis error: {str(e)}")
        return {
            'difficulty': 'medium',
            'estimatedTime': 30,
            'confidence': 0.5,
        }
