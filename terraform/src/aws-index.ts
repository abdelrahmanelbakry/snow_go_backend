import { APIGatewayProxyEvent, APIGatewayProxyResult, Context } from 'aws-lambda';

// Export all handlers for the Serverless framework
export * from './handlers/jobs';
export * from './handlers/users';
export * from './handlers/notifications';
export * from './handlers/ai';
export * from './handlers/atomic';

// Default handler for health check
export const health = async (
  event: APIGatewayProxyEvent,
  context: Context
): Promise<APIGatewayProxyResult> => {
  return {
    statusCode: 200,
    headers: {
      'Content-Type': 'application/json',
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Credentials': true,
    },
    body: JSON.stringify({
      message: 'SnowGo AWS Backend is healthy',
      timestamp: new Date().toISOString(),
      stage: process.env.STAGE || 'dev',
    }),
  };
};
