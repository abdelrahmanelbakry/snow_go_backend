import { Router } from 'express';
import { NotificationService } from '../services/notification-service';
import { validateRequest } from '../middleware/validation';

const router = Router();
const notificationService = new NotificationService();

/**
 * Register FCM token for push notifications
 * POST /api/notifications/register-token
 */
router.post('/register-token', validateRequest, async (req, res) => {
  try {
    const { userId, token, platform } = req.body;

    if (!userId || !token || !platform) {
      return res.status(400).json({
        success: false,
        error: 'Missing required fields: userId, token, platform'
      });
    }

    if (!['ios', 'android', 'web'].includes(platform)) {
      return res.status(400).json({
        success: false,
        error: 'Platform must be one of: ios, android, web'
      });
    }

    await notificationService.registerToken(userId, token, platform);

    res.json({
      success: true,
      message: 'Notification token registered successfully'
    });
  } catch (error) {
    console.error('Error registering notification token:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to register notification token'
    });
  }
});

/**
 * Remove FCM token
 * DELETE /api/notifications/remove-token
 */
router.delete('/remove-token', validateRequest, async (req, res) => {
  try {
    const { userId, token } = req.body;

    if (!userId || !token) {
      return res.status(400).json({
        success: false,
        error: 'Missing required fields: userId, token'
      });
    }

    await notificationService.removeToken(userId, token);

    res.json({
      success: true,
      message: 'Notification token removed successfully'
    });
  } catch (error) {
    console.error('Error removing notification token:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to remove notification token'
    });
  }
});

/**
 * Get user's notification history
 * GET /api/notifications/history/:userId
 */
router.get('/history/:userId', async (req, res) => {
  try {
    const { userId } = req.params;
    const limit = parseInt(req.query.limit as string) || 50;

    const notifications = await notificationService.getUserNotifications(userId, limit);

    res.json({
      success: true,
      data: notifications
    });
  } catch (error) {
    console.error('Error fetching notification history:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to fetch notification history'
    });
  }
});

/**
 * Mark notification as read
 * PUT /api/notifications/:notificationId/read
 */
router.put('/:notificationId/read', async (req, res) => {
  try {
    const { notificationId } = req.params;

    await notificationService.markAsRead(notificationId);

    res.json({
      success: true,
      message: 'Notification marked as read'
    });
  } catch (error) {
    console.error('Error marking notification as read:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to mark notification as read'
    });
  }
});

/**
 * Send test notification (for development)
 * POST /api/notifications/test
 */
router.post('/test', validateRequest, async (req, res) => {
  try {
    const { userId, title, body } = req.body;

    if (!userId || !title || !body) {
      return res.status(400).json({
        success: false,
        error: 'Missing required fields: userId, title, body'
      });
    }

    await notificationService.sendToUser(userId, {
      title,
      body,
      data: { type: 'test' }
    });

    res.json({
      success: true,
      message: 'Test notification sent successfully'
    });
  } catch (error) {
    console.error('Error sending test notification:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to send test notification'
    });
  }
});

export default router;
