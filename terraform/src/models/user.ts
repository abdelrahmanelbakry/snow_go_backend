export enum UserRole {
  CUSTOMER = 'customer',
  PROVIDER = 'provider'
}

export interface User {
  id: string;
  email: string;
  name: string;
  role: UserRole;
  createdAt: Date;
  updatedAt: Date;
  fcmToken?: string;
}

export interface CreateUserRequest {
  id: string;
  email: string;
  name: string;
  role: UserRole;
  fcmToken?: string;
}

export interface UpdateUserRequest {
  name?: string;
  role?: UserRole;
  fcmToken?: string;
}

// User Validation Error
export class UserValidationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'UserValidationError';
  }
}

// User Not Found Error
export class UserNotFoundError extends Error {
  constructor(userId: string) {
    super(`User not found: ${userId}`);
    this.name = 'UserNotFoundError';
  }
}

// Utility function to validate user role
export function isValidUserRole(role: string): role is UserRole {
  return Object.values(UserRole).includes(role as UserRole);
}
