import { Router, Request, Response } from 'express';
import { FirebaseService } from '../services/firebase-service';
import { User, CreateUserRequest, UpdateUserRequest, UserRole, UserValidationError, UserNotFoundError, isValidUserRole } from '../models/user';

const router = Router();
const firebaseService = new FirebaseService();

// Create or update user
router.post('/', async (req: Request, res: Response) => {
  try {
    const createUserRequest: CreateUserRequest = req.body;
    
    // Validate required fields
    if (!createUserRequest.id || !createUserRequest.email || !createUserRequest.name || !createUserRequest.role) {
      return res.status(400).json({ 
        error: 'Missing required fields: id, email, name, role' 
      });
    }

    // Validate role
    if (!isValidUserRole(createUserRequest.role)) {
      return res.status(400).json({ 
        error: 'Invalid role. Must be customer or provider' 
      });
    }

    const now = new Date();
    const user: User = {
      id: createUserRequest.id,
      email: createUserRequest.email,
      name: createUserRequest.name,
      role: createUserRequest.role,
      createdAt: now,
      updatedAt: now,
      fcmToken: createUserRequest.fcmToken
    };

    await firebaseService.createUser(user);
    
    res.status(201).json({ 
      message: 'User created successfully',
      user: user
    });
  } catch (error) {
    console.error('Error creating user:', error);
    if (error instanceof UserValidationError) {
      res.status(400).json({ error: error.message });
    } else {
      res.status(500).json({ error: 'Internal server error' });
    }
  }
});

// Get user by ID
router.get('/:userId', async (req: Request, res: Response) => {
  try {
    const { userId } = req.params;
    
    const user = await firebaseService.getUser(userId);
    
    res.json({ user });
  } catch (error) {
    console.error('Error getting user:', error);
    if (error instanceof UserNotFoundError) {
      res.status(404).json({ error: error.message });
    } else {
      res.status(500).json({ error: 'Internal server error' });
    }
  }
});

// Update user
router.put('/:userId', async (req: Request, res: Response) => {
  try {
    const { userId } = req.params;
    const updateUserRequest: UpdateUserRequest = req.body;
    
    // Validate role if provided
    if (updateUserRequest.role && !isValidUserRole(updateUserRequest.role)) {
      return res.status(400).json({ 
        error: 'Invalid role. Must be customer or provider' 
      });
    }

    const updatedUser = await firebaseService.updateUser(userId, updateUserRequest);
    
    res.json({ 
      message: 'User updated successfully',
      user: updatedUser
    });
  } catch (error) {
    console.error('Error updating user:', error);
    if (error instanceof UserNotFoundError) {
      res.status(404).json({ error: error.message });
    } else if (error instanceof UserValidationError) {
      res.status(400).json({ error: error.message });
    } else {
      res.status(500).json({ error: 'Internal server error' });
    }
  }
});

// Update user role
router.put('/:userId/role', async (req: Request, res: Response) => {
  try {
    const { userId } = req.params;
    const { role } = req.body;
    
    if (!role || !isValidUserRole(role)) {
      return res.status(400).json({ 
        error: 'Invalid role. Must be customer or provider' 
      });
    }

    const updatedUser = await firebaseService.updateUser(userId, { role });
    
    res.json({ 
      message: 'User role updated successfully',
      user: updatedUser
    });
  } catch (error) {
    console.error('Error updating user role:', error);
    if (error instanceof UserNotFoundError) {
      res.status(404).json({ error: error.message });
    } else {
      res.status(500).json({ error: 'Internal server error' });
    }
  }
});

// Get users by role
router.get('/role/:role', async (req: Request, res: Response) => {
  try {
    const { role } = req.params;
    
    if (!isValidUserRole(role)) {
      return res.status(400).json({ 
        error: 'Invalid role. Must be customer or provider' 
      });
    }

    const users = await firebaseService.getUsersByRole(role as UserRole);
    
    res.json({ users });
  } catch (error) {
    console.error('Error getting users by role:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

export default router;
