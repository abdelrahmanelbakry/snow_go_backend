import os
import boto3
from typing import Dict, Any, List, Optional
from decimal import Decimal
import json
from datetime import datetime
import logging

# Configure logging
logger = logging.getLogger(__name__)

class RDSService:
    """RDS Data Service for AWS Aurora Serverless"""
    
    def __init__(self):
        # Initialize RDS Data client
        self.client = boto3.client('rds-data')
        
        # Get configuration from environment
        self.cluster_arn = os.getenv('RDS_CLUSTER_ARN')
        self.secret_arn = os.getenv('RDS_SECRET_ARN')
        self.database_name = os.getenv('DB_NAME', 'snowgo')
        
        if not self.cluster_arn or not self.secret_arn:
            raise ValueError("RDS_CLUSTER_ARN and RDS_SECRET_ARN environment variables must be set")
    
    def execute_query(self, query: str, parameters: List[Any] = None) -> Dict[str, Any]:
        """Execute a SQL query with parameters"""
        try:
            response = self.client.execute_statement(
                resourceArn=self.cluster_arn,
                secretArn=self.secret_arn,
                database=self.database_name,
                sql=query,
                parameters=parameters
            )
            
            return response
        except Exception as e:
            logger.error(f"RDS query error: {str(e)}")
            raise e
    
    def execute_batch(self, queries: List[str], parameters_list: List[List[Any]]) -> Dict[str, Any]:
        """Execute multiple SQL queries in a batch"""
        try:
            statements = []
            
            for query, params in zip(queries, parameters_list):
                statements.append({
                    'statement': query,
                    'parameters': params
                })
            
            response = self.client.batch_execute_statement(
                resourceArn=self.cluster_arn,
                secretArn=self.secret_arn,
                database=self.database_name,
                statements=statements
            )
            
            return response
        except Exception as e:
            logger.error(f"RDS batch execute error: {str(e)}")
            raise e
    
    def start_transaction(self) -> str:
        """Start a database transaction"""
        try:
            response = self.client.begin_transaction(
                resourceArn=self.cluster_arn,
                secretArn=self.secret_arn,
                database=self.database_name
            )
            
            return response.get('transactionId')
        except Exception as e:
            logger.error(f"RDS transaction start error: {str(e)}")
            raise e
    
    def commit_transaction(self, transaction_id: str, statements: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Commit a transaction with multiple statements"""
        try:
            response = self.client.commit_transaction(
                resourceArn=self.cluster_arn,
                secretArn=self.secret_arn,
                database=self.database_name,
                transactionId=transaction_id,
                statements=statements
            )
            
            return response
        except Exception as e:
            logger.error(f"RDS transaction commit error: {str(e)}")
            raise e
    
    def rollback_transaction(self, transaction_id: str) -> Dict[str, Any]:
        """Rollback a transaction"""
        try:
            response = self.client.rollback_transaction(
                resourceArn=self.cluster_arn,
                secretArn=self.secret_arn,
                database=self.database_name,
                transactionId=transaction_id
            )
            
            return response
        except Exception as e:
            logger.error(f"RDS transaction rollback error: {str(e)}")
            raise e
    
    def parse_records(self, records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Parse RDS records into a list of dictionaries"""
        if not records:
            return []
        
        parsed_records = []
        
        for record in records:
            if record and isinstance(record, dict):
                # Convert Decimal fields to float for JSON serialization
                parsed_record = {}
                for key, value in record.items():
                    if isinstance(value, Decimal):
                        parsed_record[key] = float(value)
                    else:
                        parsed_record[key] = value
                parsed_records.append(parsed_record)
        
        return parsed_records
