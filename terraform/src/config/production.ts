import * as functions from 'firebase-functions';

export interface ProductionConfig {
  firebase: {
    projectId: string;
    region: string;
  };
  googleMaps: {
    apiKey: string;
    restrictedDomains: string[];
  };
  monitoring: {
    enableAnalytics: boolean;
    enablePerformanceMonitoring: boolean;
    enableCrashlytics: boolean;
    logLevel: string;
  };
  security: {
    corsEnabled: boolean;
    rateLimitEnabled: boolean;
    rateLimitWindowMs: number;
    rateLimitMaxRequests: number;
    allowedOrigins: string[];
  };
  cloudTasks: {
    location: string;
    queue: string;
  };
}

export const getProductionConfig = (): ProductionConfig => {
  const config = functions.config();
  
  return {
    firebase: {
      projectId: process.env.FIREBASE_PROJECT_ID || config.firebase?.project_id || 'snowgo-prod',
      region: process.env.FIREBASE_REGION || 'us-central1',
    },
    googleMaps: {
      apiKey: process.env.GOOGLE_MAPS_API_KEY || config.googlemaps?.api_key || '',
      restrictedDomains: [
        'snowgo-prod.web.app',
        'snowgo-prod.firebaseapp.com',
        'localhost' // for development
      ],
    },
    monitoring: {
      enableAnalytics: process.env.ENABLE_ANALYTICS === 'true' || true,
      enablePerformanceMonitoring: process.env.ENABLE_PERFORMANCE_MONITORING === 'true' || true,
      enableCrashlytics: process.env.ENABLE_CRASHLYTICS === 'true' || true,
      logLevel: process.env.LOG_LEVEL || 'info',
    },
    security: {
      corsEnabled: process.env.CORS_ENABLED === 'true' || true,
      rateLimitEnabled: process.env.RATE_LIMIT_ENABLED === 'true' || true,
      rateLimitWindowMs: parseInt(process.env.RATE_LIMIT_WINDOW_MS || '900000'), // 15 minutes
      rateLimitMaxRequests: parseInt(process.env.RATE_LIMIT_MAX_REQUESTS || '100'),
      allowedOrigins: process.env.ALLOWED_ORIGINS?.split(',') || [
        'https://snowgo-prod.web.app',
        'https://snowgo-prod.firebaseapp.com'
      ],
    },
    cloudTasks: {
      location: process.env.TASKS_LOCATION || 'us-central1',
      queue: process.env.TASKS_QUEUE || 'snowgo-tracking-queue',
    },
  };
};

export const isDevelopment = () => process.env.NODE_ENV === 'development';
export const isProduction = () => process.env.NODE_ENV === 'production';
