export enum AtomicOperationType {
  CREATE = 'create',
  UPDATE = 'update',
  DELETE = 'delete',
  STATUS_CHANGE = 'statusChange',
  BATCH = 'batch'
}

export interface AtomicOperation {
  id: string;
  type: AtomicOperationType;
  timestamp: Date;
  data: Record<string, any>;
  entityId?: string;
}

export interface AtomicResult<T> {
  success: boolean;
  data?: T;
  error?: string;
}

export class AtomicTransaction {
  private rollbackActions: (() => void)[] = [];
  private committed = false;

  addRollback(rollback: () => void): void {
    if (this.committed) {
      throw new Error('Transaction already committed');
    }
    this.rollbackActions.push(rollback);
  }

  commit(): void {
    this.committed = true;
    this.rollbackActions.length = 0;
  }

  rollback(): void {
    if (this.committed) return;
    
    for (const action of this.rollbackActions.reverse()) {
      try {
        action();
      } catch (error) {
        console.error('Rollback action failed:', error);
      }
    }
    this.rollbackActions.length = 0;
  }
}

export function createSuccessResult<T>(data: T): AtomicResult<T> {
  return { success: true, data };
}

export function createFailureResult<T>(error: string): AtomicResult<T> {
  return { success: false, error };
}
