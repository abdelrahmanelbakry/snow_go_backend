import { Router, Request, Response } from 'express';
import { FirebaseService } from '../services/firebase-service';
import { AtomicOperation, AtomicOperationType } from '../models/atomic-operation';

const router = Router();
const firebaseService = new FirebaseService();

// POST /api/atomic/execute - Execute batch of atomic operations
router.post('/execute', async (req: Request, res: Response) => {
  try {
    const { operations } = req.body;
    
    if (!Array.isArray(operations) || operations.length === 0) {
      return res.status(400).json({ error: 'Operations array is required' });
    }

    const results = [];
    
    // Execute operations sequentially to maintain atomicity
    for (const operation of operations) {
      let result;
      
      switch (operation.type) {
        case AtomicOperationType.CREATE:
          result = await firebaseService.createJobAtomic(operation.data);
          break;
          
        case AtomicOperationType.UPDATE:
          result = await firebaseService.updateJobAtomic(operation.entityId, operation.data);
          break;
          
        case AtomicOperationType.STATUS_CHANGE:
          result = await firebaseService.changeJobStatusAtomic(
            operation.entityId,
            operation.data.status,
            operation.data.reason,
            operation.data.userId
          );
          break;
          
        case AtomicOperationType.DELETE:
          result = await firebaseService.deleteJobAtomic(operation.entityId);
          break;
          
        default:
          result = { success: false, error: `Unknown operation type: ${operation.type}` };
      }
      
      results.push({
        operationId: operation.id,
        success: result.success,
        data: result.data,
        error: result.error,
      });
      
      // If any operation fails, stop execution
      if (!result.success) {
        break;
      }
    }

    const allSuccessful = results.every(r => r.success);
    const statusCode = allSuccessful ? 200 : 400;
    
    res.status(statusCode).json({
      success: allSuccessful,
      results,
      executedCount: results.length,
      totalCount: operations.length,
    });
  } catch (error) {
    console.error('Error executing atomic operations:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

// GET /api/atomic/history/:jobId - Get operation history for a job
router.get('/history/:jobId', async (req: Request, res: Response) => {
  try {
    const { jobId } = req.params;
    const result = await firebaseService.getOperationHistory(jobId);

    if (!result.success) {
      return res.status(500).json({ error: result.error });
    }

    res.json({ operations: result.data });
  } catch (error) {
    console.error('Error getting operation history:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

export default router;
