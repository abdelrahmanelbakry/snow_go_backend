import os
import boto3
import json
from typing import Dict, Any, Optional
import logging
from datetime import datetime

# Configure logging
logger = logging.getLogger(__name__)

class BedrockService:
    """Bedrock Service for AI-powered scheduling and analysis"""
    
    def __init__(self):
        # Initialize Bedrock Runtime client
        self.client = boto3.client('bedrock-runtime')
        
        # Get configuration from environment
        self.region = os.getenv('AWS_REGION', 'us-east-1')
        
    def invoke_model(self, model_id: str, prompt: str, max_tokens: int = 1000, temperature: float = 0.7, top_p: float = 0.9) -> Dict[str, Any]:
        """Invoke a Bedrock model with a prompt"""
        try:
            response = self.client.invoke_model(
                modelId=model_id,
                contentType='application/json',
                accept='application/json',
                body=json.dumps({
                    'anthropic_version': 'bedrock-2023-05-31',
                    'max_tokens': max_tokens,
                    'temperature': temperature,
                    'top_p': top_p,
                    'prompt': prompt,
                })
            )
            
            response_body = json.loads(response['body'].read())
            
            return {
                'text': response_body.get('content', [{}])[0].get('text', ''),
                'confidence': response_body.get('content', [{}])[0].get('confidence', 0.5),
                'reasoning': response_body.get('content', [{}])[0].get('reasoning', ''),
            }
        except Exception as e:
            logger.error(f"Bedrock invocation error: {str(e)}")
            raise e
    
    def analyze_new_request(self, job_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze a new job request and suggest pricing"""
        try:
            prompt = f"""You are an AI scheduling agent for SnowGo, a snow clearing marketplace app.

TASK: Analyze this job request and provide intelligent pricing suggestions.

JOB DETAILS:
- Service Type: {job_data.get('serviceType', 'Unknown')}
- Address: {job_data.get('address', 'Unknown')}
- Customer Requirements: {job_data.get('customerRequirements', 'None specified')}
- Image: {'Available' if job_data.get('imageUrl') else 'None'}

ANALYSIS REQUIREMENTS:
1. Assess job difficulty based on service type and location
2. Consider weather factors (assume typical winter conditions)
3. Analyze image if provided for snow/ice thickness
4. Calculate base pricing for service type
5. Suggest final price with confidence score
6. Provide reasoning for your pricing decision

BASE PRICING:
- Driveway clearing: $25-50
- Salting: $15-30
- Heavy snow conditions: +20-40%
- Ice conditions: +25-50%
- Urgent requests: +15-25%

Please respond with a JSON object containing:
{{
  "suggestedPrice": number,
  "confidence": number (0-1),
  "difficulty": "low|medium|high",
  "estimatedTime": number (in minutes),
  "analysis": "detailed reasoning"
}}"""

            if job_data.get('imageUrl'):
                prompt += """

IMAGE ANALYSIS:
Analyze the provided image for:
- Snow/ice coverage percentage
- Driveway size and accessibility
- Obstacles (cars, equipment, etc.)
- Overall difficulty level

Consider that clear driveways with light snow might be "low" difficulty ($25-35), while heavy ice with obstacles might be "high" difficulty ($45-75)."""

            response = self.invoke_model(
                'anthropic.claude-3-sonnet-20240229-v1:0',  # Claude 3 Sonnet
                prompt,
                max_tokens=500,
                temperature=0.3
            )

            result = json.loads(response['text'])
            
            return {
                'suggestedPrice': result.get('suggestedPrice', 35),
                'confidence': result.get('confidence', 0.7),
                'difficulty': result.get('difficulty', 'medium'),
                'estimatedTime': result.get('estimatedTime', 30),
                'analysis': result.get('analysis', 'Analysis completed using available data'),
            }
        except Exception as e:
            logger.error(f"New request agent error: {str(e)}")
            return {
                'suggestedPrice': 35,
                'confidence': 0.5,
                'difficulty': 'medium',
                'estimatedTime': 30,
                'analysis': 'Error occurred during analysis',
            }
    
    def generate_provider_offer(self, job_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate an intelligent counter-offer for a provider"""
        try:
            prompt = f"""You are an AI scheduling agent for SnowGo, a snow clearing marketplace app.

TASK: Generate an intelligent counter-offer for a provider.

JOB DETAILS:
- Job ID: {job_data.get('jobId', 'Unknown')}
- Base Price: ${job_data.get('basePrice', 'Unknown')}
- Provider Rating: {job_data.get('providerRating', 'Unknown')}/5
- Current Workload: {job_data.get('currentWorkload', 'Unknown')} active jobs
- Provider Location: {job_data.get('location', 'Not specified')}
- Special Requirements: {job_data.get('specialRequirements', 'None')}

PROVIDER ANALYSIS:
- Higher rated providers (4.5+ stars) can charge premium rates (+20%)
- Busy providers (5+ jobs) may charge more (+15%)
- Location distance affects travel time and pricing
- Consider provider's current schedule and availability

COUNTER-OFFER STRATEGY:
1. Start with base price from customer
2. Adjust based on provider rating:
   - 4.5+ stars: +20%
   - 4.0-4.4 stars: +10%
   - 3.5-3.9 stars: +5%
   - <3.5 stars: -5%
3. Adjust for workload:
   - 5+ jobs: +15%
   - 3-4 jobs: +5%
   - 1-2 jobs: 0%
4. Consider location factors (if distant, add +10%)
5. Final offer should be reasonable but profitable

Generate a JSON response with counter-offer amount and reasoning."""

            response = self.invoke_model(
                'anthropic.claude-3-sonnet-20240229-v1:0',  # Claude 3 Sonnet
                prompt,
                max_tokens=500,
                temperature=0.2
            )

            result = json.loads(response['text'])
            base_price = float(job_data.get('basePrice', 0))
            
            return {
                'counterOffer': result.get('counterOffer', round(base_price * 1.1)),
                'confidence': result.get('confidence', 0.8),
                'reasoning': result.get('reasoning', 'Standard counter-offer based on provider metrics'),
                'difficulty': result.get('difficulty', 'normal'),
            }
        except Exception as e:
            logger.error(f"Provider scheduler error: {str(e)}")
            base_price = float(job_data.get('basePrice', 0))
            return {
                'counterOffer': round(base_price * 1.1),
                'confidence': 0.6,
                'reasoning': 'Error occurred during offer generation',
                'difficulty': 'normal',
            }
    
    def handle_negotiation(self, negotiation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle back-and-forth negotiations between customer and provider"""
        try:
            prompt = f"""You are an AI negotiation agent for SnowGo.

NEGOTIATION CONTEXT:
- Job ID: {negotiation_data.get('jobId', 'Unknown')}
- Customer Offer: ${negotiation_data.get('customerOffer', 'Unknown')}
- Provider Offer: ${negotiation_data.get('providerOffer', 'Unknown')}
- History: {json.dumps(negotiation_data.get('negotiationHistory', []))}

TASK: Facilitate a fair agreement between customer and provider.

NEGOTIATION STRATEGY:
1. Analyze the gap between offers
2. Consider market rates for the service type
3. Factor in provider rating and reliability
4. Aim for win-win solution within 2-3 rounds
5. Maximum acceptable rounds: {negotiation_data.get('maxRounds', 3)}

Generate a JSON response with:
{{
  "finalPrice": number,
  "agreement": boolean,
  "reasoning": "detailed explanation"
}}"""

            response = self.invoke_model(
                'anthropic.claude-3-sonnet-20240229-v1:0',  # Claude 3 Sonnet
                prompt,
                max_tokens=800,
                temperature=0.1
            )

            result = json.loads(response['text'])
            customer_offer = float(negotiation_data.get('customerOffer', 0))
            provider_offer = float(negotiation_data.get('providerOffer', 0))
            
            return {
                'finalPrice': result.get('finalPrice', round((customer_offer + provider_offer) / 2)),
                'agreement': result.get('agreement', False),
                'reasoning': result.get('reasoning', 'Standard negotiation analysis'),
            }
        except Exception as e:
            logger.error(f"Negotiation agent error: {str(e)}")
            customer_offer = float(negotiation_data.get('customerOffer', 0))
            provider_offer = float(negotiation_data.get('providerOffer', 0))
            return {
                'finalPrice': round((customer_offer + provider_offer) / 2),
                'agreement': False,
                'reasoning': 'Error occurred during negotiation',
            }
