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
  customerId: string;
  address: string;
  service: ServiceType;
  price: number;
  scheduledAt: Date;
  addonSalting?: boolean;
  notes?: string;
}

export interface UpdateJobRequest {
  address?: string;
  service?: ServiceType;
  price?: number;
  scheduledAt?: Date;
  notes?: string;
  addonSalting?: boolean;
}

export interface JobStatusUpdateRequest {
  status: JobStatus;
  reason?: string;
  userId?: string;
}

export interface AssignProviderRequest {
  providerId: string;
  reason?: string;
}

export class JobValidationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'JobValidationError';
  }
}

export class JobNotFoundError extends Error {
  constructor(jobId: string) {
    super(`Job not found: ${jobId}`);
    this.name = 'JobNotFoundError';
  }
}

export class InvalidStatusTransitionError extends Error {
  constructor(from: JobStatus, to: JobStatus) {
    super(`Invalid status transition from ${from} to ${to}`);
    this.name = 'InvalidStatusTransitionError';
  }
}

export const VALID_STATUS_TRANSITIONS: Record<JobStatus, JobStatus[]> = {
  [JobStatus.NEW_REQUEST]: [JobStatus.ASSIGNED, JobStatus.CANCELLED],
  [JobStatus.ASSIGNED]: [JobStatus.IN_PROGRESS, JobStatus.CANCELLED],
  [JobStatus.IN_PROGRESS]: [JobStatus.COMPLETED, JobStatus.CANCELLED],
  [JobStatus.COMPLETED]: [], // Terminal state
  [JobStatus.CANCELLED]: [], // Terminal state
};

export function isValidStatusTransition(from: JobStatus, to: JobStatus): boolean {
  return VALID_STATUS_TRANSITIONS[from]?.includes(to) ?? false;
}
