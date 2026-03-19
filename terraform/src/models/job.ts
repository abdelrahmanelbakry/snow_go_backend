export enum JobStatus {
  NEW_REQUEST = 'newRequest',
  ASSIGNED = 'assigned',
  IN_PROGRESS = 'inProgress',
  COMPLETED = 'completed',
  CANCELLED = 'cancelled'
}

export enum ServiceType {
  DRIVEWAY = 'driveway',
  SALTING = 'salting'
}

export interface JobStatusTransition {
  from: JobStatus;
  to: JobStatus;
  timestamp: Date;
  reason?: string;
  userId?: string;
}

export interface AtomicJob {
  id: string;
  customerName: string;
  customerId: string;
  address: string;
  service: ServiceType;
  price: number;
  scheduledAt: Date;
  createdAt: Date;
  updatedAt: Date;
  notes?: string;
  status: JobStatus;
  addonSalting: boolean;
  providerId?: string;
  statusHistory: JobStatusTransition[];
  version: number;
}

export interface CreateJobRequest {
  customerName: string;
}

// Job Validation Error
export class JobValidationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'JobValidationError';
  }
}

// Invalid Status Transition Error
export class InvalidStatusTransitionError extends Error {
  constructor(from: JobStatus, to: JobStatus) {
    super(`Invalid status transition from ${from} to ${to}`);
    this.name = 'InvalidStatusTransitionError';
  }
}

// Job Not Found Error
export class JobNotFoundError extends Error {
  constructor(jobId: string) {
    super(`Job not found: ${jobId}`);
    this.name = 'JobNotFoundError';
  }
}

// Valid Status Transitions
const VALID_TRANSITIONS: Record<JobStatus, JobStatus[]> = {
  [JobStatus.NEW_REQUEST]: [JobStatus.ASSIGNED, JobStatus.CANCELLED],
  [JobStatus.ASSIGNED]: [JobStatus.IN_PROGRESS, JobStatus.CANCELLED],
  [JobStatus.IN_PROGRESS]: [JobStatus.COMPLETED, JobStatus.CANCELLED],
  [JobStatus.COMPLETED]: [],
  [JobStatus.CANCELLED]: []
};

// Utility function to validate status transitions
export function isValidStatusTransition(from: JobStatus, to: JobStatus): boolean {
  return VALID_TRANSITIONS[from].includes(to);
}

// Create Job Request Interface
export interface CreateJobRequest {
  customerId: string;
  customerName: string;
  address: string;
  service: string;
  price: number;
  scheduledAt: Date;
  notes?: string;
  addonSalting?: boolean;
}

// Update Job Request Interface
export interface UpdateJobRequest {
  customerName?: string;
  address?: string;
  service?: string;
  price?: number;
  scheduledAt?: Date;
  notes?: string;
  addonSalting?: boolean;
}
