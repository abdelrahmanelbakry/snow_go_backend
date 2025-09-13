import { Request, Response, NextFunction } from 'express';
import * as Joi from 'joi';
import { JobStatus, ServiceType } from '../models/job';

const createJobSchema = Joi.object({
  customerName: Joi.string().required().min(1).max(100),
  customerId: Joi.string().required().min(1),
  address: Joi.string().required().min(1).max(200),
  service: Joi.string().valid(...Object.values(ServiceType)).required(),
  price: Joi.number().positive().required(),
  scheduledAt: Joi.date().iso().required(),
  addonSalting: Joi.boolean().optional(),
  notes: Joi.string().optional().max(500),
});

const updateJobSchema = Joi.object({
  address: Joi.string().optional().min(1).max(200),
  service: Joi.string().valid(...Object.values(ServiceType)).optional(),
  price: Joi.number().positive().optional(),
  scheduledAt: Joi.date().iso().optional(),
  addonSalting: Joi.boolean().optional(),
  notes: Joi.string().optional().max(500),
}).min(1);

const jobStatusUpdateSchema = Joi.object({
  status: Joi.string().valid(...Object.values(JobStatus)).required(),
  reason: Joi.string().optional().max(200),
  userId: Joi.string().optional(),
});

const assignProviderSchema = Joi.object({
  providerId: Joi.string().required().min(1),
  reason: Joi.string().optional().max(200),
});

export function validateCreateJob(req: Request, res: Response, next: NextFunction) {
  const { error } = createJobSchema.validate(req.body);
  if (error) {
    return res.status(400).json({
      error: 'Validation error',
      details: error.details.map(detail => detail.message),
    });
  }
  
  // Convert scheduledAt string to Date object
  if (req.body.scheduledAt) {
    req.body.scheduledAt = new Date(req.body.scheduledAt);
  }
  
  next();
}

export function validateUpdateJob(req: Request, res: Response, next: NextFunction) {
  const { error } = updateJobSchema.validate(req.body);
  if (error) {
    return res.status(400).json({
      error: 'Validation error',
      details: error.details.map(detail => detail.message),
    });
  }
  
  // Convert scheduledAt string to Date object if provided
  if (req.body.scheduledAt) {
    req.body.scheduledAt = new Date(req.body.scheduledAt);
  }
  
  next();
}

export function validateJobStatusUpdate(req: Request, res: Response, next: NextFunction) {
  const { error } = jobStatusUpdateSchema.validate(req.body);
  if (error) {
    return res.status(400).json({
      error: 'Validation error',
      details: error.details.map(detail => detail.message),
    });
  }
  next();
}

export function validateAssignProvider(req: Request, res: Response, next: NextFunction) {
  const { error } = assignProviderSchema.validate(req.body);
  if (error) {
    return res.status(400).json({
      error: 'Validation error',
      details: error.details.map(detail => detail.message),
    });
  }
  next();
}

export function errorHandler(error: Error, req: Request, res: Response, next: NextFunction) {
  console.error('Unhandled error:', error);
  
  if (res.headersSent) {
    return next(error);
  }
  
  res.status(500).json({
    error: 'Internal server error',
    message: process.env.NODE_ENV === 'development' ? error.message : 'Something went wrong',
  });
}
