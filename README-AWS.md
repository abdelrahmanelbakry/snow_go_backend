# SnowGo AWS Backend Migration

This document provides comprehensive guidance for migrating the SnowGo backend from Firebase to AWS, following the architecture diagrams provided.

## 🏗️ Architecture Overview

### AWS Components
- **API Gateway**: Entry point for all HTTP requests from the Flutter app
- **Lambda Functions**: Serverless compute for business logic
- **RDS Aurora Serverless**: Relational database replacing Firestore
- **SNS**: Push notifications replacing Firebase Cloud Messaging
- **S3**: Image storage
- **Rekognition**: AI image analysis for job scheduling
- **Systems Manager**: Parameter store for configuration

### Migration Components
1. **Job Management API**: Create, read, update, delete jobs
2. **User Management API**: Authentication, user profiles, role management
3. **Notification Service**: Push notifications via SNS
4. **AI Scheduling**: Image analysis and intelligent pricing
5. **Atomic Operations**: Transactional database operations

## 🚀 Quick Start

### Prerequisites
- AWS CLI configured with appropriate permissions
- Node.js 18+
- npm
- Serverless Framework

### Installation
```bash
# Install AWS dependencies
npm install --save-dev serverless serverless-webpack serverless-offline
npm install @aws-sdk/client-rds-data @aws-sdk/client-sns @aws-sdk/client-rekognition

# Install production dependencies
npm install aws-lambda bcryptjs jsonwebtoken uuid moment
```

### Deployment
```bash
# Make deploy script executable
chmod +x deploy-aws.sh

# Deploy to development
./deploy-aws.sh dev

# Deploy to production
./deploy-aws.sh prod
```

## 📊 Database Migration

### RDS Schema
The database schema is defined in `database/schema.sql` and includes:

- **users**: Customer and provider profiles
- **jobs**: Snow clearing job records
- **device_tokens**: Push notification tokens
- **notifications**: Notification history
- **job_status_history**: Audit trail for job changes
- **job_offers**: Counter-offer system
- **ai_scheduling_results**: AI analysis results
- **atomic_operations**: Transaction logs

### Migration from Firestore
```bash
# Run migration script
npm run migrate:firestore-to-rds

# This will:
# 1. Connect to your Firebase project
# 2. Export all collections
# 3. Transform data to RDS format
# 4. Import to Aurora Serverless
# 5. Validate migration results
```

## 🔧 Configuration

### Environment Variables
Set these in AWS Systems Manager Parameter Store:

```
/snow-go/dev/rds-cluster-arn
/snow-go/dev/rds-secret-arn
/snow-go/dev/sns-topic-arn
/snow-go/dev/sns-ios-platform-arn
/snow-go/dev/sns-android-platform-arn
/snow-go/dev/s3-bucket-name
/snow-go/dev/jwt-secret
```

### SNS Platform Setup
1. Create platform applications in SNS
2. Upload APNS certificate (iOS)
3. Upload FCM key (Android)
4. Store ARNs in Parameter Store

### RDS Setup
1. Create Aurora Serverless cluster
2. Create database with schema
3. Store cluster ARN in Parameter Store
4. Create secret for database credentials

## 📱 Flutter App Integration

### Update HTTP Client
Replace `HttpClientService` with `AWSHttpClientService`:

```dart
// Before
final httpService = HttpClientService();

// After
final httpService = AWSHttpClientService();
```

### Update Notification Service
Replace Firebase Cloud Messaging with AWS SNS:

```dart
// Before
final notificationService = NotificationService();

// After
final notificationService = AWSNotificationService();
```

### API Gateway URL
Update the base URL in `aws_http_client_service.dart`:
```dart
static const String _baseUrl = 'https://your-api-gateway-url.execute-api.us-east-1.amazonaws.com/prod';
```

## 🔌 API Endpoints

### Job Management
- `POST /jobs` - Create new job
- `GET /jobs/{jobId}` - Get job details
- `GET /jobs` - List jobs (with filters)
- `PUT /jobs/{jobId}` - Update job
- `DELETE /jobs/{jobId}` - Delete job
- `POST /jobs/{jobId}/status` - Change job status
- `POST /jobs/{jobId}/assign` - Assign provider

### User Management
- `POST /users` - Create user
- `GET /users/{userId}` - Get user profile
- `PUT /users/{userId}` - Update user profile
- `POST /users/login` - Authenticate user
- `GET /users/location` - Find providers by location

### Notifications
- `POST /notifications/register-token` - Register device token
- `GET /notifications` - Get notification history
- `POST /notifications/{notificationId}/read` - Mark as read
- `POST /notifications/send` - Send push notification

### AI Scheduling
- `POST /ai/new-request` - Analyze new job request
- `POST /ai/provider-schedule` - Generate counter-offer
- `GET /ai/history` - Get AI scheduling history

### Atomic Operations
- `POST /atomic/execute` - Execute atomic operations
- `GET /atomic/history/{jobId}` - Get operation history
- `POST /atomic/rollback/{transactionId}` - Rollback transaction

## 🤖 AI Scheduling Features

### New Request Agent
Analyzes job images and suggests optimal pricing:
- Image recognition for snow/ice detection
- Difficulty assessment
- Base price calculation
- Confidence scoring

### Provider Scheduler
Generates intelligent counter-offers:
- Provider rating consideration
- Current workload analysis
- Market demand factors
- Dynamic pricing

## 🔔 Push Notifications

### Supported Platforms
- **iOS**: APNs via SNS
- **Android**: FCM via SNS (or custom service)

### Notification Types
- Job accepted
- Job started
- Job completed
- Job cancelled
- Counter offers
- General updates

## 🧪 Testing

### Local Development
```bash
# Start local server
npm run local

# Run tests
npm test

# Run integration tests
npm run test:integration
```

### AWS Testing
```bash
# Deploy to test stage
./deploy-aws.sh test

# Run API tests
npm run test:api

# Load testing
npm run test:load
```

## 📊 Monitoring

### CloudWatch Metrics
- Lambda invocation count
- API Gateway latency
- RDS connections
- SNS delivery rates

### Logging
- Structured JSON logging
- CloudWatch integration
- Error tracking
- Performance metrics

## 🔒 Security

### Authentication
- JWT tokens for API access
- Role-based access control
- Secure password hashing
- Token expiration handling

### Data Protection
- Encrypted RDS connections
- Parameter Store for secrets
- VPC isolation
- API Gateway throttling

## 🚨 Troubleshooting

### Common Issues

#### Lambda Timeouts
- Increase timeout in serverless.yml
- Optimize database queries
- Use provisioned concurrency

#### RDS Connection Issues
- Check VPC configuration
- Verify security groups
- Validate secret permissions

#### SNS Notification Failures
- Validate platform certificates
- Check device token format
- Verify topic permissions

### Debug Commands
```bash
# View logs
serverless logs -f createJob

# Test specific function
serverless invoke -f createJob --data '{"test": "data"}'

# Check deployment status
serverless info
```

## 📈 Performance Optimization

### Database
- Use connection pooling
- Implement query caching
- Optimize indexes
- Monitor query performance

### Lambda
- Enable provisioned concurrency
- Use memory-optimized functions
- Implement dead-letter queues
- Monitor cold starts

### API Gateway
- Enable caching
- Use compression
- Implement rate limiting
- Monitor latency

## 🔄 CI/CD Pipeline

### GitHub Actions Example
```yaml
name: Deploy to AWS
on:
  push:
    branches: [main]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Setup Node.js
        uses: actions/setup-node@v2
        with:
          node-version: '18'
      - name: Deploy to AWS
        run: ./deploy-aws.sh prod
        env:
          AWS_ACCESS_KEY_ID: ${{ secrets.AWS_ACCESS_KEY_ID }}
          AWS_SECRET_ACCESS_KEY: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
```

## 📚 Additional Resources

### AWS Documentation
- [Lambda Developer Guide](https://docs.aws.amazon.com/lambda/)
- [API Gateway Developer Guide](https://docs.aws.amazon.com/apigateway/)
- [RDS Aurora Serverless](https://docs.aws.amazon.com/aurora/)
- [SNS Developer Guide](https://docs.aws.amazon.com/sns/)

### Serverless Framework
- [Serverless Framework Docs](https://www.serverless.com/framework/docs/)
- [AWS Provider Guide](https://www.serverless.com/framework/docs/providers/aws/)

### Migration Best Practices
- Start with development environment
- Test thoroughly before production
- Monitor performance closely
- Have rollback plan ready

## 🆘 Support

For issues with the AWS migration:
1. Check CloudWatch logs
2. Verify IAM permissions
3. Test with small data subsets
4. Contact AWS support if needed

---

**Note**: This migration maintains all existing functionality while moving to a more scalable, cost-effective AWS infrastructure. The atomic operations and AI features provide enhanced reliability and intelligence over the original Firebase implementation.
