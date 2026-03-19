# SnowGo Backend - Python AWS Lambda Functions

## Overview

SnowGo backend migrated from TypeScript/Node.js to Python AWS Lambda functions with enhanced AI capabilities through AWS Bedrock.

## Architecture

### Backend Services
- **API Gateway**: RESTful API endpoints
- **Lambda Functions**: Python handlers for business logic
- **RDS Aurora Serverless**: Relational database with atomic transactions
- **SNS**: Push notifications for mobile app
- **Bedrock**: AI-powered scheduling and pricing analysis
- **Systems Manager**: Configuration management

### Key Features

#### AI-Powered Scheduling
- **New Request Agent**: Analyzes job requests with image analysis
- **Provider Scheduler**: Generates intelligent counter-offers
- **Negotiation Agent**: Facilitates fair agreements
- **Confidence Scoring**: AI provides confidence levels

#### Atomic Operations
- **Transaction Support**: All database operations are atomic
- **Optimistic Locking**: Prevents concurrent update conflicts
- **Rollback Capability**: Failed operations can be rolled back

#### Real-time Notifications
- **Device Token Management**: iOS/Android push notification support
- **Job Status Updates**: Automatic notifications for status changes
- **Multi-platform Support**: Platform-specific notification handling

## Quick Start

### Prerequisites
- Python 3.9+
- AWS CLI configured
- Serverless Framework installed
- AWS credentials with appropriate permissions

### Installation

```bash
# Install dependencies
./deploy-aws.sh --install

# Deploy to development
./deploy-aws.sh

# Deploy to production
./deploy-aws.sh prod
```

## Environment Setup

Set up AWS Systems Manager parameters:

```
/snow-go/dev/rds-cluster-arn
/snow-go/dev/rds-secret-arn
/snow-go/dev/sns-topic-arn
/snow-go/dev/sns-ios-platform-arn
/snow-go/dev/sns-android-platform-arn
/snow-go/dev/jwt-secret
/snow-go/dev/s3-bucket-name
/snow-go/dev/aws-access-key-id
/snow-go/dev/aws-secret-access-key
```

## API Endpoints

### Jobs API
- `GET /jobs` - List all jobs
- `POST /jobs` - Create new job
- `GET /jobs/{id}` - Get specific job
- `PUT /jobs/{id}` - Update job
- `DELETE /jobs/{id}` - Delete job
- `POST /jobs/{id}/status` - Change job status
- `POST /jobs/{id}/assign` - Assign provider

### Users API
- `POST /users` - Create user
- `GET /users/{id}` - Get user profile
- `PUT /users/{id}` - Update user profile
- `POST /users/login` - Authenticate user

### Notifications API
- `GET /notifications` - Get notification history
- `POST /notifications` - Send notification
- `POST /notifications/register-token` - Register device token
- `POST /notifications/unregister-token` - Unregister device token

### AI Scheduling API
- `POST /ai/new-request` - New request analysis
- `POST /ai/provider-schedule` - Provider counter-offer
- `GET /ai/history` - Get AI scheduling history

### Atomic Operations API
- `POST /atomic` - Execute atomic operations
- `GET /atomic/{jobId}` - Get operation history

## Development

```bash
# Local development
npm run local

# Run tests
npm test
```

## Deployment

```bash
# Deploy to development
./deploy-aws.sh

# Deploy to production
./deploy-aws.sh prod
```

## Python Dependencies

- `boto3` - AWS SDK
- `botocore` - AWS botocore
- `PyJWT` - JWT token handling
- `cryptography` - Security utilities

## Benefits of Python Migration

1. **Better Performance**: Python 3.9 offers better performance than Node.js
2. **Enhanced AI**: Native Bedrock integration for superior AI capabilities
3. **Cost Efficiency**: Pay-per-use model vs always-on Lambda instances
4. **Easier Maintenance**: Python ecosystem is simpler to manage
5. **Better Tooling**: Rich ecosystem of Python libraries and tools
6. **Scalability**: Serverless auto-scaling based on demand

## Monitoring

All Lambda functions include comprehensive logging and error handling for easy debugging through AWS CloudWatch logs.
