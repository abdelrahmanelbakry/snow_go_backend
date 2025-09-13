import * as admin from 'firebase-admin';
import { AtomicJob, JobStatus, JobStatusTransition, CreateJobRequest, UpdateJobRequest, JobNotFoundError, InvalidStatusTransitionError, isValidStatusTransition } from '../models/job';
import { AtomicOperation, AtomicOperationType, AtomicResult, createSuccessResult, createFailureResult } from '../models/atomic-operation';
import { v4 as uuidv4 } from 'uuid';

export class FirebaseService {
  private db: admin.firestore.Firestore;
  private static readonly JOBS_COLLECTION = 'jobs';
  private static readonly OPERATIONS_COLLECTION = 'atomic_operations';

  constructor() {
    if (!admin.apps.length) {
      admin.initializeApp();
    }
    this.db = admin.firestore();
  }

  async createJobAtomic(jobData: CreateJobRequest): Promise<AtomicResult<AtomicJob>> {
    const batch = this.db.batch();
    
    try {
      const jobId = uuidv4();
      const now = new Date();
      
      const job: AtomicJob = {
        id: jobId,
        customerName: jobData.customerName,
        customerId: jobData.customerId,
        address: jobData.address,
        service: jobData.service,
        price: jobData.price,
        scheduledAt: jobData.scheduledAt,
        createdAt: now,
        updatedAt: now,
        notes: jobData.notes,
        status: JobStatus.NEW_REQUEST,
        addonSalting: jobData.addonSalting || false,
        statusHistory: [{
          from: JobStatus.NEW_REQUEST,
          to: JobStatus.NEW_REQUEST,
          timestamp: now,
          reason: 'Job created',
          userId: jobData.customerId,
        }],
        version: 1,
      };

      // Create job document
      const jobRef = this.db.collection(FirebaseService.JOBS_COLLECTION).doc(jobId);
      batch.set(jobRef, this.jobToFirestore(job));
      
      // Create operation log
      const operationRef = this.db.collection(FirebaseService.OPERATIONS_COLLECTION).doc();
      const operation: AtomicOperation = {
        id: `create_job_${jobId}`,
        type: AtomicOperationType.CREATE,
        timestamp: now,
        entityId: jobId,
        data: this.jobToFirestore(job),
      };
      batch.set(operationRef, this.operationToFirestore(operation));
      
      // Execute atomic batch
      await batch.commit();
      
      return createSuccessResult(job);
    } catch (error) {
      return createFailureResult(`Failed to create job atomically: ${error}`);
    }
  }

  async updateJobAtomic(jobId: string, updates: UpdateJobRequest): Promise<AtomicResult<AtomicJob>> {
    return await this.db.runTransaction(async (transaction) => {
      try {
        const jobRef = this.db.collection(FirebaseService.JOBS_COLLECTION).doc(jobId);
        const jobDoc = await transaction.get(jobRef);
        
        if (!jobDoc.exists) {
          throw new JobNotFoundError(jobId);
        }
        
        const existingJob = this.firestoreToJob(jobDoc.data()!);
        const updatedJob: AtomicJob = {
          ...existingJob,
          ...updates,
          updatedAt: new Date(),
          version: existingJob.version + 1,
        };
        
        // Update job
        transaction.update(jobRef, this.jobToFirestore(updatedJob));
        
        // Log operation
        const operationRef = this.db.collection(FirebaseService.OPERATIONS_COLLECTION).doc();
        const operation: AtomicOperation = {
          id: `update_job_${jobId}`,
          type: AtomicOperationType.UPDATE,
          timestamp: new Date(),
          entityId: jobId,
          data: updates,
        };
        transaction.set(operationRef, this.operationToFirestore(operation));
        
        return createSuccessResult(updatedJob);
      } catch (error) {
        if (error instanceof JobNotFoundError) {
          return createFailureResult(error.message);
        }
        return createFailureResult(`Failed to update job atomically: ${error}`);
      }
    });
  }

  async changeJobStatusAtomic(
    jobId: string,
    newStatus: JobStatus,
    reason?: string,
    userId?: string
  ): Promise<AtomicResult<AtomicJob>> {
    return await this.db.runTransaction(async (transaction) => {
      try {
        const jobRef = this.db.collection(FirebaseService.JOBS_COLLECTION).doc(jobId);
        const jobDoc = await transaction.get(jobRef);
        
        if (!jobDoc.exists) {
          throw new JobNotFoundError(jobId);
        }
        
        const existingJob = this.firestoreToJob(jobDoc.data()!);
        
        if (!isValidStatusTransition(existingJob.status, newStatus)) {
          throw new InvalidStatusTransitionError(existingJob.status, newStatus);
        }

        const transition: JobStatusTransition = {
          from: existingJob.status,
          to: newStatus,
          timestamp: new Date(),
          reason,
          userId,
        };

        const updatedJob: AtomicJob = {
          ...existingJob,
          status: newStatus,
          statusHistory: [...existingJob.statusHistory, transition],
          updatedAt: new Date(),
          version: existingJob.version + 1,
        };
        
        // Update job with new status
        transaction.update(jobRef, this.jobToFirestore(updatedJob));
        
        // Log status change operation
        const operationRef = this.db.collection(FirebaseService.OPERATIONS_COLLECTION).doc();
        const operation: AtomicOperation = {
          id: `status_change_${jobId}_${Date.now()}`,
          type: AtomicOperationType.STATUS_CHANGE,
          timestamp: new Date(),
          entityId: jobId,
          data: {
            from: existingJob.status,
            to: newStatus,
            reason,
            userId,
          },
        };
        transaction.set(operationRef, this.operationToFirestore(operation));
        
        return createSuccessResult(updatedJob);
      } catch (error) {
        if (error instanceof JobNotFoundError || error instanceof InvalidStatusTransitionError) {
          return createFailureResult(error.message);
        }
        return createFailureResult(`Failed to change job status atomically: ${error}`);
      }
    });
  }

  async assignProviderAtomic(jobId: string, providerId: string, reason?: string): Promise<AtomicResult<AtomicJob>> {
    return await this.db.runTransaction(async (transaction) => {
      try {
        const jobRef = this.db.collection(FirebaseService.JOBS_COLLECTION).doc(jobId);
        const jobDoc = await transaction.get(jobRef);
        
        if (!jobDoc.exists) {
          throw new JobNotFoundError(jobId);
        }
        
        const existingJob = this.firestoreToJob(jobDoc.data()!);
        
        if (existingJob.status !== JobStatus.NEW_REQUEST) {
          throw new Error('Can only assign provider to new requests');
        }

        const transition: JobStatusTransition = {
          from: existingJob.status,
          to: JobStatus.ASSIGNED,
          timestamp: new Date(),
          reason: reason || 'Provider assigned',
          userId: providerId,
        };

        const updatedJob: AtomicJob = {
          ...existingJob,
          status: JobStatus.ASSIGNED,
          providerId,
          statusHistory: [...existingJob.statusHistory, transition],
          updatedAt: new Date(),
          version: existingJob.version + 1,
        };
        
        // Update job
        transaction.update(jobRef, this.jobToFirestore(updatedJob));
        
        // Log operation
        const operationRef = this.db.collection(FirebaseService.OPERATIONS_COLLECTION).doc();
        const operation: AtomicOperation = {
          id: `assign_provider_${jobId}`,
          type: AtomicOperationType.UPDATE,
          timestamp: new Date(),
          entityId: jobId,
          data: { providerId, reason },
        };
        transaction.set(operationRef, this.operationToFirestore(operation));
        
        return createSuccessResult(updatedJob);
      } catch (error) {
        if (error instanceof JobNotFoundError) {
          return createFailureResult(error.message);
        }
        return createFailureResult(`Failed to assign provider: ${error}`);
      }
    });
  }

  async getJob(jobId: string): Promise<AtomicResult<AtomicJob | null>> {
    try {
      const doc = await this.db.collection(FirebaseService.JOBS_COLLECTION).doc(jobId).get();
      
      if (!doc.exists) {
        return createSuccessResult(null);
      }
      
      const job = this.firestoreToJob(doc.data()!);
      return createSuccessResult(job);
    } catch (error) {
      return createFailureResult(`Failed to get job: ${error}`);
    }
  }

  async getJobsByStatus(status: JobStatus): Promise<AtomicResult<AtomicJob[]>> {
    try {
      const query = await this.db
        .collection(FirebaseService.JOBS_COLLECTION)
        .where('status', '==', status)
        .orderBy('scheduledAt')
        .get();
      
      const jobs = query.docs.map(doc => this.firestoreToJob(doc.data()));
      return createSuccessResult(jobs);
    } catch (error) {
      return createFailureResult(`Failed to get jobs by status: ${error}`);
    }
  }

  async getJobsByCustomer(customerId: string): Promise<AtomicResult<AtomicJob[]>> {
    try {
      const query = await this.db
        .collection(FirebaseService.JOBS_COLLECTION)
        .where('customerId', '==', customerId)
        .orderBy('scheduledAt', 'desc')
        .get();
      
      const jobs = query.docs.map(doc => this.firestoreToJob(doc.data()));
      return createSuccessResult(jobs);
    } catch (error) {
      return createFailureResult(`Failed to get jobs by customer: ${error}`);
    }
  }

  async getJobsByProvider(providerId: string): Promise<AtomicResult<AtomicJob[]>> {
    try {
      const query = await this.db
        .collection(FirebaseService.JOBS_COLLECTION)
        .where('providerId', '==', providerId)
        .orderBy('scheduledAt', 'desc')
        .get();
      
      const jobs = query.docs.map(doc => this.firestoreToJob(doc.data()));
      return createSuccessResult(jobs);
    } catch (error) {
      return createFailureResult(`Failed to get jobs by provider: ${error}`);
    }
  }

  async deleteJobAtomic(jobId: string): Promise<AtomicResult<void>> {
    return await this.db.runTransaction(async (transaction) => {
      try {
        const jobRef = this.db.collection(FirebaseService.JOBS_COLLECTION).doc(jobId);
        const jobDoc = await transaction.get(jobRef);
        
        if (!jobDoc.exists) {
          throw new JobNotFoundError(jobId);
        }
        
        // Delete job
        transaction.delete(jobRef);
        
        // Log operation
        const operationRef = this.db.collection(FirebaseService.OPERATIONS_COLLECTION).doc();
        const operation: AtomicOperation = {
          id: `delete_job_${jobId}`,
          type: AtomicOperationType.DELETE,
          timestamp: new Date(),
          entityId: jobId,
          data: { deletedAt: new Date().toISOString() },
        };
        transaction.set(operationRef, this.operationToFirestore(operation));
        
        return createSuccessResult(undefined);
      } catch (error) {
        if (error instanceof JobNotFoundError) {
          return createFailureResult(error.message);
        }
        return createFailureResult(`Failed to delete job atomically: ${error}`);
      }
    });
  }

  async getOperationHistory(jobId: string): Promise<AtomicResult<AtomicOperation[]>> {
    try {
      const query = await this.db
        .collection(FirebaseService.OPERATIONS_COLLECTION)
        .where('entityId', '==', jobId)
        .orderBy('timestamp', 'desc')
        .get();
      
      const operations = query.docs.map(doc => this.firestoreToOperation(doc.data()));
      return createSuccessResult(operations);
    } catch (error) {
      return createFailureResult(`Failed to get operation history: ${error}`);
    }
  }

  private jobToFirestore(job: AtomicJob): any {
    return {
      ...job,
      scheduledAt: admin.firestore.Timestamp.fromDate(job.scheduledAt),
      createdAt: admin.firestore.Timestamp.fromDate(job.createdAt),
      updatedAt: admin.firestore.Timestamp.fromDate(job.updatedAt),
      statusHistory: job.statusHistory.map(transition => ({
        ...transition,
        timestamp: admin.firestore.Timestamp.fromDate(transition.timestamp),
      })),
    };
  }

  private firestoreToJob(data: any): AtomicJob {
    return {
      ...data,
      scheduledAt: data.scheduledAt.toDate(),
      createdAt: data.createdAt.toDate(),
      updatedAt: data.updatedAt.toDate(),
      statusHistory: data.statusHistory.map((transition: any) => ({
        ...transition,
        timestamp: transition.timestamp.toDate(),
      })),
    };
  }

  private operationToFirestore(operation: AtomicOperation): any {
    return {
      ...operation,
      timestamp: admin.firestore.Timestamp.fromDate(operation.timestamp),
    };
  }

  private firestoreToOperation(data: any): AtomicOperation {
    return {
      ...data,
      timestamp: data.timestamp.toDate(),
    };
  }
}
