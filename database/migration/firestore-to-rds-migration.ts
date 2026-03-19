import { initializeApp, cert, ServiceAccount } from 'firebase-admin/app';
import { getFirestore, collection, getDocs, query, orderBy, limit } from 'firebase-admin/firestore';
import { getRDSService } from '../src/services/rds-service';
import { v4 as uuidv4 } from 'uuid';

// Firebase configuration
const serviceAccount: ServiceAccount = {
  projectId: process.env.FIREBASE_PROJECT_ID || 'snow-go-app',
  clientEmail: process.env.FIREBASE_CLIENT_EMAIL || '',
  privateKey: process.env.FIREBASE_PRIVATE_KEY?.replace(/\\n/g, '\n') || '',
};

// Initialize Firebase Admin
const firebaseApp = initializeApp({
  credential: cert(serviceAccount),
});

const firestore = getFirestore(firebaseApp);

interface FirestoreUser {
  id: string;
  email: string;
  name: string;
  role: 'customer' | 'provider';
  phone?: string;
  address?: string;
  latitude?: number;
  longitude?: number;
  profileImageUrl?: string;
  isActive: boolean;
  createdAt: Date;
  updatedAt: Date;
}

interface FirestoreJob {
  id: string;
  customerId: string;
  customerName: string;
  providerId?: string;
  providerName?: string;
  address: string;
  latitude: number;
  longitude: number;
  serviceType: 'driveway' | 'salting';
  price: number;
  originalPrice: number;
  status: 'newRequest' | 'assigned' | 'inProgress' | 'completed' | 'cancelled';
  scheduledAt: Date;
  startedAt?: Date;
  completedAt?: Date;
  cancelledAt?: Date;
  addonSalting: boolean;
  notes?: string;
  imageUrl?: string;
  version: number;
  createdAt: Date;
  updatedAt: Date;
}

interface FirestoreNotification {
  id: string;
  userId: string;
  title: string;
  body: string;
  type: 'job_accepted' | 'job_started' | 'job_completed' | 'job_cancelled' | 'counter_offer' | 'general';
  data?: Record<string, any>;
  isRead: boolean;
  createdAt: Date;
}

interface FirestoreDeviceToken {
  id: string;
  userId: string;
  token: string;
  platform: 'ios' | 'android';
  isActive: boolean;
  createdAt: Date;
  updatedAt: Date;
}

class MigrationService {
  private rds = getRDSService();
  private batchSize = 100;
  private migrationLog: Array<{ timestamp: Date; message: string; type: 'info' | 'error' | 'warning' }> = [];

  private log(message: string, type: 'info' | 'error' | 'warning' = 'info') {
    const logEntry = { timestamp: new Date(), message, type };
    this.migrationLog.push(logEntry);
    console.log(`[${type.toUpperCase()}] ${message}`);
  }

  async migrateAllData(): Promise<void> {
    this.log('Starting migration from Firestore to RDS');
    
    try {
      await this.migrateUsers();
      await this.migrateJobs();
      await this.migrateNotifications();
      await this.migrateDeviceTokens();
      
      this.log('Migration completed successfully');
    } catch (error) {
      this.log(`Migration failed: ${error}`, 'error');
      throw error;
    }
  }

  async migrateUsers(): Promise<void> {
    this.log('Starting users migration');
    
    try {
      const usersRef = collection(firestore, 'users');
      const usersSnapshot = await getDocs(usersRef);
      
      const users: FirestoreUser[] = [];
      usersSnapshot.forEach((doc) => {
        const data = doc.data() as FirestoreUser;
        users.push({
          ...data,
          id: doc.id,
        });
      });

      this.log(`Found ${users.length} users to migrate`);

      // Process in batches
      for (let i = 0; i < users.length; i += this.batchSize) {
        const batch = users.slice(i, i + this.batchSize);
        await this.migrateUsersBatch(batch);
        this.log(`Migrated users batch ${Math.floor(i / this.batchSize) + 1}/${Math.ceil(users.length / this.batchSize)}`);
      }

      this.log('Users migration completed');
    } catch (error) {
      this.log(`Users migration failed: ${error}`, 'error');
      throw error;
    }
  }

  private async migrateUsersBatch(users: FirestoreUser[]): Promise<void> {
    const operations = users.map(user => ({
      query: `
        INSERT INTO users (
          id, email, name, role, phone, address, latitude, longitude,
          profile_image_url, is_active, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON DUPLICATE KEY UPDATE
        email = VALUES(email),
        name = VALUES(name),
        role = VALUES(role),
        phone = VALUES(phone),
        address = VALUES(address),
        latitude = VALUES(latitude),
        longitude = VALUES(longitude),
        profile_image_url = VALUES(profile_image_url),
        is_active = VALUES(is_active),
        updated_at = VALUES(updated_at)
      `,
      parameters: [
        user.id,
        user.email,
        user.name,
        user.role,
        user.phone || null,
        user.address || null,
        user.latitude || null,
        user.longitude || null,
        user.profileImageUrl || null,
        user.isActive,
        user.createdAt.toISOString(),
        user.updatedAt.toISOString(),
      ],
    }));

    await this.rds.executeBatch(
      operations.map(op => op.query),
      operations.map(op => op.parameters)
    );
  }

  async migrateJobs(): Promise<void> {
    this.log('Starting jobs migration');
    
    try {
      const jobsRef = collection(firestore, 'jobs');
      const jobsSnapshot = await getDocs(jobsRef);
      
      const jobs: FirestoreJob[] = [];
      jobsSnapshot.forEach((doc) => {
        const data = doc.data() as FirestoreJob;
        jobs.push({
          ...data,
          id: doc.id,
        });
      });

      this.log(`Found ${jobs.length} jobs to migrate`);

      // Process in batches
      for (let i = 0; i < jobs.length; i += this.batchSize) {
        const batch = jobs.slice(i, i + this.batchSize);
        await this.migrateJobsBatch(batch);
        this.log(`Migrated jobs batch ${Math.floor(i / this.batchSize) + 1}/${Math.ceil(jobs.length / this.batchSize)}`);
      }

      this.log('Jobs migration completed');
    } catch (error) {
      this.log(`Jobs migration failed: ${error}`, 'error');
      throw error;
    }
  }

  private async migrateJobsBatch(jobs: FirestoreJob[]): Promise<void> {
    const operations = jobs.map(job => ({
      query: `
        INSERT INTO jobs (
          id, customer_id, customer_name, provider_id, provider_name,
          address, latitude, longitude, service_type, price, original_price,
          status, scheduled_at, started_at, completed_at, cancelled_at,
          addon_salting, notes, image_url, version, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON DUPLICATE KEY UPDATE
        customer_id = VALUES(customer_id),
        customer_name = VALUES(customer_name),
        provider_id = VALUES(provider_id),
        provider_name = VALUES(provider_name),
        address = VALUES(address),
        latitude = VALUES(latitude),
        longitude = VALUES(longitude),
        service_type = VALUES(service_type),
        price = VALUES(price),
        original_price = VALUES(original_price),
        status = VALUES(status),
        scheduled_at = VALUES(scheduled_at),
        started_at = VALUES(started_at),
        completed_at = VALUES(completed_at),
        cancelled_at = VALUES(cancelled_at),
        addon_salting = VALUES(addon_salting),
        notes = VALUES(notes),
        image_url = VALUES(image_url),
        version = VALUES(version),
        updated_at = VALUES(updated_at)
      `,
      parameters: [
        job.id,
        job.customerId,
        job.customerName,
        job.providerId || null,
        job.providerName || null,
        job.address,
        job.latitude,
        job.longitude,
        job.serviceType,
        job.price,
        job.originalPrice,
        job.status,
        job.scheduledAt.toISOString(),
        job.startedAt?.toISOString() || null,
        job.completedAt?.toISOString() || null,
        job.cancelledAt?.toISOString() || null,
        job.addonSalting,
        job.notes || null,
        job.imageUrl || null,
        job.version,
        job.createdAt.toISOString(),
        job.updatedAt.toISOString(),
      ],
    }));

    await this.rds.executeBatch(
      operations.map(op => op.query),
      operations.map(op => op.parameters)
    );
  }

  async migrateNotifications(): Promise<void> {
    this.log('Starting notifications migration');
    
    try {
      const notificationsRef = collection(firestore, 'notifications');
      const notificationsSnapshot = await getDocs(notificationsRef);
      
      const notifications: FirestoreNotification[] = [];
      notificationsSnapshot.forEach((doc) => {
        const data = doc.data() as FirestoreNotification;
        notifications.push({
          ...data,
          id: doc.id,
        });
      });

      this.log(`Found ${notifications.length} notifications to migrate`);

      // Process in batches
      for (let i = 0; i < notifications.length; i += this.batchSize) {
        const batch = notifications.slice(i, i + this.batchSize);
        await this.migrateNotificationsBatch(batch);
        this.log(`Migrated notifications batch ${Math.floor(i / this.batchSize) + 1}/${Math.ceil(notifications.length / this.batchSize)}`);
      }

      this.log('Notifications migration completed');
    } catch (error) {
      this.log(`Notifications migration failed: ${error}`, 'error');
      throw error;
    }
  }

  private async migrateNotificationsBatch(notifications: FirestoreNotification[]): Promise<void> {
    const operations = notifications.map(notification => ({
      query: `
        INSERT INTO notifications (
          id, user_id, title, body, type, data, is_read, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON DUPLICATE KEY UPDATE
        title = VALUES(title),
        body = VALUES(body),
        type = VALUES(type),
        data = VALUES(data),
        is_read = VALUES(is_read)
      `,
      parameters: [
        notification.id,
        notification.userId,
        notification.title,
        notification.body,
        notification.type,
        notification.data ? JSON.stringify(notification.data) : null,
        notification.isRead,
        notification.createdAt.toISOString(),
      ],
    }));

    await this.rds.executeBatch(
      operations.map(op => op.query),
      operations.map(op => op.parameters)
    );
  }

  async migrateDeviceTokens(): Promise<void> {
    this.log('Starting device tokens migration');
    
    try {
      const deviceTokensRef = collection(firestore, 'deviceTokens');
      const deviceTokensSnapshot = await getDocs(deviceTokensRef);
      
      const deviceTokens: FirestoreDeviceToken[] = [];
      deviceTokensSnapshot.forEach((doc) => {
        const data = doc.data() as FirestoreDeviceToken;
        deviceTokens.push({
          ...data,
          id: doc.id,
        });
      });

      this.log(`Found ${deviceTokens.length} device tokens to migrate`);

      // Process in batches
      for (let i = 0; i < deviceTokens.length; i += this.batchSize) {
        const batch = deviceTokens.slice(i, i + this.batchSize);
        await this.migrateDeviceTokensBatch(batch);
        this.log(`Migrated device tokens batch ${Math.floor(i / this.batchSize) + 1}/${Math.ceil(deviceTokens.length / this.batchSize)}`);
      }

      this.log('Device tokens migration completed');
    } catch (error) {
      this.log(`Device tokens migration failed: ${error}`, 'error');
      throw error;
    }
  }

  private async migrateDeviceTokensBatch(deviceTokens: FirestoreDeviceToken[]): Promise<void> {
    const operations = deviceTokens.map(deviceToken => ({
      query: `
        INSERT INTO device_tokens (
          id, user_id, token, platform, is_active, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        ON DUPLICATE KEY UPDATE
        user_id = VALUES(user_id),
        token = VALUES(token),
        platform = VALUES(platform),
        is_active = VALUES(is_active),
        updated_at = VALUES(updated_at)
      `,
      parameters: [
        deviceToken.id,
        deviceToken.userId,
        deviceToken.token,
        deviceToken.platform,
        deviceToken.isActive,
        deviceToken.createdAt.toISOString(),
        deviceToken.updatedAt.toISOString(),
      ],
    }));

    await this.rds.executeBatch(
      operations.map(op => op.query),
      operations.map(op => op.parameters)
    );
  }

  async validateMigration(): Promise<void> {
    this.log('Starting migration validation');
    
    try {
      // Validate users count
      const firestoreUsersCount = await this.getFirestoreCollectionCount('users');
      const rdsUsersCount = await this.getRDSTableCount('users');
      
      if (firestoreUsersCount !== rdsUsersCount) {
        this.log(`Users count mismatch: Firestore=${firestoreUsersCount}, RDS=${rdsUsersCount}`, 'warning');
      }

      // Validate jobs count
      const firestoreJobsCount = await this.getFirestoreCollectionCount('jobs');
      const rdsJobsCount = await this.getRDSTableCount('jobs');
      
      if (firestoreJobsCount !== rdsJobsCount) {
        this.log(`Jobs count mismatch: Firestore=${firestoreJobsCount}, RDS=${rdsJobsCount}`, 'warning');
      }

      // Validate notifications count
      const firestoreNotificationsCount = await this.getFirestoreCollectionCount('notifications');
      const rdsNotificationsCount = await this.getRDSTableCount('notifications');
      
      if (firestoreNotificationsCount !== rdsNotificationsCount) {
        this.log(`Notifications count mismatch: Firestore=${firestoreNotificationsCount}, RDS=${rdsNotificationsCount}`, 'warning');
      }

      this.log('Migration validation completed');
    } catch (error) {
      this.log(`Migration validation failed: ${error}`, 'error');
      throw error;
    }
  }

  private async getFirestoreCollectionCount(collectionName: string): Promise<number> {
    const collectionRef = collection(firestore, collectionName);
    const snapshot = await getDocs(collectionRef);
    return snapshot.size;
  }

  private async getRDSTableCount(tableName: string): Promise<number> {
    const result = await this.rds.executeQuery(`SELECT COUNT(*) as count FROM ${tableName}`);
    if (result.records && result.records.length > 0) {
      const count = this.rds.parseRecords(result.records)[0].count;
      return parseInt(count);
    }
    return 0;
  }

  async generateMigrationReport(): Promise<void> {
    this.log('Generating migration report');
    
    const report = {
      timestamp: new Date().toISOString(),
      summary: {
        totalLogs: this.migrationLog.length,
        infoLogs: this.migrationLog.filter(log => log.type === 'info').length,
        warningLogs: this.migrationLog.filter(log => log.type === 'warning').length,
        errorLogs: this.migrationLog.filter(log => log.type === 'error').length,
      },
      logs: this.migrationLog,
    };

    console.log('Migration Report:', JSON.stringify(report, null, 2));
    
    // You could save this report to a file or send it via email
    return report;
  }
}

// Main migration function
export async function runMigration(): Promise<void> {
  const migrationService = new MigrationService();
  
  try {
    await migrationService.migrateAllData();
    await migrationService.validateMigration();
    await migrationService.generateMigrationReport();
    
    console.log('Migration completed successfully!');
  } catch (error) {
    console.error('Migration failed:', error);
    process.exit(1);
  }
}

// Run migration if this file is executed directly
if (require.main === module) {
  runMigration();
}
