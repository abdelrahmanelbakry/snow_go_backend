import { Request, Response, NextFunction } from 'express';
import * as functions from 'firebase-functions';
import { getProductionConfig } from '../config/production';

const config = getProductionConfig();

// Request logging middleware
export const requestLogger = (req: Request, res: Response, next: NextFunction) => {
  if (!config.monitoring.enableAnalytics) {
    return next();
  }

  const start = Date.now();
  const { method, url, ip, headers } = req;
  
  console.log(`[${new Date().toISOString()}] ${method} ${url} - IP: ${ip} - User-Agent: ${headers['user-agent']}`);
  
  res.on('finish', () => {
    const duration = Date.now() - start;
    const { statusCode } = res;
    
    console.log(`[${new Date().toISOString()}] ${method} ${url} - ${statusCode} - ${duration}ms`);
    
    // Log performance metrics
    if (duration > 1000) {
      console.warn(`Slow request detected: ${method} ${url} took ${duration}ms`);
    }
  });
  
  next();
};

// Error tracking middleware
export const errorTracker = (error: Error, req: Request, res: Response, next: NextFunction) => {
  const { method, url, ip } = req;
  
  console.error(`[ERROR] ${method} ${url} - IP: ${ip}`, {
    error: error.message,
    stack: error.stack,
    timestamp: new Date().toISOString(),
  });
  
  // Send error to Firebase Analytics (in production)
  if (config.monitoring.enableCrashlytics) {
    // This would integrate with Firebase Crashlytics
    functions.logger.error('API Error', {
      method,
      url,
      ip,
      error: error.message,
      stack: error.stack,
    });
  }
  
  next(error);
};

// Performance monitoring middleware
export const performanceMonitor = (req: Request, res: Response, next: NextFunction) => {
  if (!config.monitoring.enablePerformanceMonitoring) {
    return next();
  }

  const start = process.hrtime.bigint();
  
  res.on('finish', () => {
    const end = process.hrtime.bigint();
    const duration = Number(end - start) / 1000000; // Convert to milliseconds
    
    // Log performance metrics
    functions.logger.info('Performance Metric', {
      method: req.method,
      url: req.url,
      statusCode: res.statusCode,
      duration: `${duration.toFixed(2)}ms`,
      timestamp: new Date().toISOString(),
    });
    
    // Alert on slow requests
    if (duration > 2000) {
      functions.logger.warn('Slow Request Alert', {
        method: req.method,
        url: req.url,
        duration: `${duration.toFixed(2)}ms`,
      });
    }
  });
  
  next();
};

// Health check endpoint
export const healthCheck = (req: Request, res: Response) => {
  const healthStatus = {
    status: 'healthy',
    timestamp: new Date().toISOString(),
    uptime: process.uptime(),
    memory: process.memoryUsage(),
    version: process.env.npm_package_version || '1.0.0',
    environment: process.env.NODE_ENV || 'development',
  };
  
  res.status(200).json(healthStatus);
};

// Analytics event tracking
export const trackEvent = (eventName: string, properties: Record<string, any> = {}) => {
  if (!config.monitoring.enableAnalytics) {
    return;
  }
  
  functions.logger.info('Analytics Event', {
    event: eventName,
    properties,
    timestamp: new Date().toISOString(),
  });
};

// Business metrics tracking
export const trackBusinessMetric = (metric: string, value: number, tags: Record<string, string> = {}) => {
  functions.logger.info('Business Metric', {
    metric,
    value,
    tags,
    timestamp: new Date().toISOString(),
  });
};
