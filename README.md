# SnowGo Backend

Backend API and Firebase Cloud Functions for the SnowGo snow clearing marketplace application.

## Architecture

This backend provides:
- RESTful API endpoints for job management
- Firebase Cloud Functions for real-time operations
- Atomic transaction support for data consistency
- Real-time tracking and scheduling services

## Project Structure

```
snow_go_backend/
├── src/
│   ├── api/           # REST API endpoints
│   ├── functions/     # Firebase Cloud Functions
│   ├── services/      # Business logic services
│   ├── models/        # Data models and types
│   ├── middleware/    # Express middleware
│   └── utils/         # Utility functions
├── tests/             # Test files
├── firebase.json      # Firebase configuration
├── package.json       # Node.js dependencies
└── tsconfig.json      # TypeScript configuration
```

## Setup

1. Install dependencies:
   ```bash
   npm install
   ```

2. Install Firebase CLI:
   ```bash
   npm install -g firebase-tools
   ```

3. Login to Firebase:
   ```bash
   firebase login
   ```

4. Initialize Firebase project:
   ```bash
   firebase init
   ```

## Development

1. Start local emulators:
   ```bash
   npm run serve
   ```

2. Deploy to Firebase:
   ```bash
   npm run deploy
   ```

## API Endpoints

### Jobs
- `GET /api/jobs` - Get all jobs
- `POST /api/jobs` - Create new job
- `GET /api/jobs/:id` - Get job by ID
- `PUT /api/jobs/:id` - Update job
- `DELETE /api/jobs/:id` - Delete job
- `POST /api/jobs/:id/assign` - Assign provider to job
- `POST /api/jobs/:id/status` - Update job status

### Atomic Operations
- `POST /api/atomic/execute` - Execute atomic operations batch
- `GET /api/atomic/history/:jobId` - Get operation history

## Environment Variables

Create a `.env` file with:
```
FIREBASE_PROJECT_ID=your-project-id
GOOGLE_CLOUD_PROJECT=your-project-id
TASKS_LOCATION=us-central1
TASKS_QUEUE=tracking-queue
```
