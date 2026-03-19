// Global type declarations for Node.js environment
declare var process: {
  env: {
    [key: string]: string | undefined;
  };
};

declare var Buffer: {
  from(str: string, encoding?: string): any;
};

// Firebase Functions types
declare module 'firebase-functions' {
  export const firestore: any;
  export const https: any;
  export const config: () => any;
}

declare module 'firebase-admin' {
  export const firestore: () => any;
  export const initializeApp: () => any;
  export const apps: any[];
  export namespace firestore {
    export class Timestamp {
      static now(): Timestamp;
      static fromDate(date: Date): Timestamp;
      toDate(): Date;
    }
    export class FieldValue {
      static serverTimestamp(): any;
      static increment(n: number): any;
    }
  }
}

declare module '@google-cloud/tasks' {
  export class CloudTasksClient {
    constructor();
    createTask(request: any): Promise<any>;
  }
}

declare module 'express' {
  export interface Request {
    body: any;
    params: any;
    query: any;
  }
  
  export interface Response {
    status(code: number): Response;
    json(obj: any): Response;
    send(data: any): Response;
  }
  
  export interface NextFunction {
    (err?: any): void;
  }
  
  export interface Router {
    get(path: string, ...handlers: any[]): Router;
    post(path: string, ...handlers: any[]): Router;
    put(path: string, ...handlers: any[]): Router;
    delete(path: string, ...handlers: any[]): Router;
  }
  
  export default function express(): any;
  export function Router(): Router;
}

declare module 'uuid' {
  export function v4(): string;
}

declare module 'joi' {
  export const object: any;
  export const string: any;
  export const number: any;
  export const boolean: any;
  export const date: any;
  export const array: any;
}
