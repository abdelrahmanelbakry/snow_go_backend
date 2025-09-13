import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import jobsRouter from './api/jobs';
import atomicRouter from './api/atomic';
import { errorHandler } from './middleware/validation';

const app = express();
const port = process.env.PORT || 3000;

// Middleware
app.use(helmet());
app.use(cors({
  origin: process.env.ALLOWED_ORIGINS?.split(',') || ['http://localhost:3000', 'http://localhost:8080'],
  credentials: true,
}));
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true }));

// Health check endpoint
app.get('/health', (req, res) => {
  res.json({ 
    status: 'healthy', 
    timestamp: new Date().toISOString(),
    version: process.env.npm_package_version || '1.0.0'
  });
});

// API routes
app.use('/api/jobs', jobsRouter);
app.use('/api/atomic', atomicRouter);

// 404 handler
app.use('*', (req, res) => {
  res.status(404).json({ error: 'Endpoint not found' });
});

// Error handler
app.use(errorHandler);

// Start server
if (require.main === module) {
  app.listen(port, () => {
    console.log(`SnowGo Backend API server running on port ${port}`);
    console.log(`Health check: http://localhost:${port}/health`);
  });
}

export default app;
