"""
S3 storage client for recording uploads and downloads
"""
import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
from typing import Optional
import logging

from ..config import settings


logger = logging.getLogger(__name__)


class S3Client:
    """
    S3-compatible storage client for managing recording files.
    Supports AWS S3, MinIO, and other S3-compatible services.
    """
    
    def __init__(self):
        """Initialize S3 client"""
        self.client = boto3.client(
            's3',
            endpoint_url=settings.s3_endpoint if settings.s3_endpoint != "https://s3.amazonaws.com" else None,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
            region_name=settings.s3_region,
            config=Config(signature_version='s3v4')
        )
        self.bucket = settings.s3_bucket
    
    def generate_upload_url(
        self,
        s3_key: str,
        expires_in: Optional[int] = None
    ) -> str:
        """
        Generate a presigned URL for uploading a file.
        
        Args:
            s3_key: S3 object key (path)
            expires_in: URL expiration time in seconds
            
        Returns:
            Presigned upload URL
        """
        expires_in = expires_in or settings.s3_presigned_url_expire_seconds
        
        try:
            url = self.client.generate_presigned_url(
                'put_object',
                Params={
                    'Bucket': self.bucket,
                    'Key': s3_key,
                    'ContentType': 'application/octet-stream'
                },
                ExpiresIn=expires_in
            )
            return url
        except ClientError as e:
            logger.error(f"Error generating upload URL: {e}")
            raise
    
    def generate_download_url(
        self,
        s3_key: str,
        expires_in: Optional[int] = None,
        filename: Optional[str] = None
    ) -> str:
        """
        Generate a presigned URL for downloading a file.
        
        Args:
            s3_key: S3 object key (path)
            expires_in: URL expiration time in seconds
            filename: Optional filename for Content-Disposition header
            
        Returns:
            Presigned download URL
        """
        expires_in = expires_in or settings.s3_presigned_url_expire_seconds
        
        try:
            params = {
                'Bucket': self.bucket,
                'Key': s3_key
            }
            
            if filename:
                params['ResponseContentDisposition'] = f'attachment; filename="{filename}"'
            
            url = self.client.generate_presigned_url(
                'get_object',
                Params=params,
                ExpiresIn=expires_in
            )
            return url
        except ClientError as e:
            logger.error(f"Error generating download URL: {e}")
            raise
    
    def generate_streaming_url(
        self,
        s3_key: str,
        expires_in: Optional[int] = None
    ) -> str:
        """
        Generate a presigned URL for streaming a file (inline, not download).
        
        Args:
            s3_key: S3 object key (path)
            expires_in: URL expiration time in seconds
            
        Returns:
            Presigned streaming URL
        """
        expires_in = expires_in or settings.s3_presigned_url_expire_seconds
        
        try:
            url = self.client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': self.bucket,
                    'Key': s3_key,
                    'ResponseContentDisposition': 'inline'
                },
                ExpiresIn=expires_in
            )
            return url
        except ClientError as e:
            logger.error(f"Error generating streaming URL: {e}")
            raise
    
    def check_file_exists(self, s3_key: str) -> bool:
        """
        Check if a file exists in S3.
        
        Args:
            s3_key: S3 object key (path)
            
        Returns:
            True if file exists, False otherwise
        """
        try:
            self.client.head_object(Bucket=self.bucket, Key=s3_key)
            return True
        except ClientError as e:
            if e.response['Error']['Code'] == '404':
                return False
            logger.error(f"Error checking file existence: {e}")
            raise
    
    def delete_file(self, s3_key: str) -> bool:
        """
        Delete a file from S3.
        
        Args:
            s3_key: S3 object key (path)
            
        Returns:
            True if successful
        """
        try:
            self.client.delete_object(Bucket=self.bucket, Key=s3_key)
            logger.info(f"Deleted file: {s3_key}")
            return True
        except ClientError as e:
            logger.error(f"Error deleting file: {e}")
            raise
    
    def get_file_metadata(self, s3_key: str) -> dict:
        """
        Get file metadata from S3.
        
        Args:
            s3_key: S3 object key (path)
            
        Returns:
            File metadata dictionary
        """
        try:
            response = self.client.head_object(Bucket=self.bucket, Key=s3_key)
            return {
                'size': response['ContentLength'],
                'etag': response['ETag'].strip('"'),
                'last_modified': response['LastModified'],
                'content_type': response.get('ContentType')
            }
        except ClientError as e:
            logger.error(f"Error getting file metadata: {e}")
            raise


# Singleton instance
s3_client = S3Client()
