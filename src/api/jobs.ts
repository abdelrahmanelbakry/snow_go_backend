import { Router, Request, Response } from 'express';
import { FirebaseService } from '../services/firebase-service';
import { JobStatus, CreateJobRequest, UpdateJobRequest, JobStatusUpdateRequest, AssignProviderRequest } from '../models/job';
import { validateCreateJob, validateUpdateJob, validateJobStatusUpdate, validateAssignProvider } from '../middleware/validation';

const router = Router();
const firebaseService = new FirebaseService();

// GET /api/jobs - Get all jobs with optional filtering
router.get('/', async (req: Request, res: Response) => {
  try {
    const { status, customerId, providerId } = req.query;

    if (status) {
      const result = await firebaseService.getJobsByStatus(status as JobStatus);
      if (!result.success) {
        return res.status(500).json({ error: result.error });
      }
      return res.json({ jobs: result.data });
    }

    if (customerId) {
      const result = await firebaseService.getJobsByCustomer(customerId as string);
      if (!result.success) {
        return res.status(500).json({ error: result.error });
      }
      return res.json({ jobs: result.data });
    }

    if (providerId) {
      const result = await firebaseService.getJobsByProvider(providerId as string);
      if (!result.success) {
        return res.status(500).json({ error: result.error });
      }
      return res.json({ jobs: result.data });
    }

    // If no filters, return error (to prevent loading all jobs)
    return res.status(400).json({ error: 'Please specify status, customerId, or providerId filter' });
  } catch (error) {
    console.error('Error getting jobs:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

// POST /api/jobs - Create new job
router.post('/', validateCreateJob, async (req: Request, res: Response) => {
  try {
    const jobData: CreateJobRequest = req.body;
    const result = await firebaseService.createJobAtomic(jobData);

    if (!result.success) {
      return res.status(400).json({ error: result.error });
    }

    res.status(201).json({ job: result.data });
  } catch (error) {
    console.error('Error creating job:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

// GET /api/jobs/:id - Get job by ID
router.get('/:id', async (req: Request, res: Response) => {
  try {
    const { id } = req.params;
    const result = await firebaseService.getJob(id);

    if (!result.success) {
      return res.status(500).json({ error: result.error });
    }

    if (!result.data) {
      return res.status(404).json({ error: 'Job not found' });
    }

    res.json({ job: result.data });
  } catch (error) {
    console.error('Error getting job:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

// PUT /api/jobs/:id - Update job
router.put('/:id', validateUpdateJob, async (req: Request, res: Response) => {
  try {
    const { id } = req.params;
    const updates: UpdateJobRequest = req.body;
    const result = await firebaseService.updateJobAtomic(id, updates);

    if (!result.success) {
      return res.status(400).json({ error: result.error });
    }

    res.json({ job: result.data });
  } catch (error) {
    console.error('Error updating job:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

// DELETE /api/jobs/:id - Delete job
router.delete('/:id', async (req: Request, res: Response) => {
  try {
    const { id } = req.params;
    const result = await firebaseService.deleteJobAtomic(id);

    if (!result.success) {
      return res.status(400).json({ error: result.error });
    }

    res.status(204).send();
  } catch (error) {
    console.error('Error deleting job:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

// POST /api/jobs/:id/assign - Assign provider to job
router.post('/:id/assign', validateAssignProvider, async (req: Request, res: Response) => {
  try {
    const { id } = req.params;
    const { providerId, reason }: AssignProviderRequest = req.body;
    const result = await firebaseService.assignProviderAtomic(id, providerId, reason);

    if (!result.success) {
      return res.status(400).json({ error: result.error });
    }

    res.json({ job: result.data });
  } catch (error) {
    console.error('Error assigning provider:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

// POST /api/jobs/:id/status - Update job status
router.post('/:id/status', validateJobStatusUpdate, async (req: Request, res: Response) => {
  try {
    const { id } = req.params;
    const { status, reason, userId }: JobStatusUpdateRequest = req.body;
    const result = await firebaseService.changeJobStatusAtomic(id, status, reason, userId);

    if (!result.success) {
      return res.status(400).json({ error: result.error });
    }

    res.json({ job: result.data });
  } catch (error) {
    console.error('Error updating job status:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

export default router;
