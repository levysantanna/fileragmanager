"""
File organizer for FileRAGManager
"""

import os
import shutil
import uuid
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import json

from .models import FileOperation, OperationResult
from .config import get_config
from loguru import logger


class FileOrganizer:
    """
    Safe file organizer with backup and rollback capabilities
    """
    
    def __init__(self):
        self.config = get_config()
        self.operation_id = str(uuid.uuid4())
        self.backup_dir = self.config.get_backup_path(self.operation_id)
        self.operation_log = []
        
    def execute_operations(self, operations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Execute a list of file operations safely
        
        Args:
            operations: List of operation dictionaries
            
        Returns:
            List of operation results
        """
        logger.info(f"Starting file operations with ID: {self.operation_id}")
        
        # Create backup directory
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        results = []
        successful_operations = []
        
        try:
            # Execute operations
            for i, operation_dict in enumerate(operations):
                operation = FileOperation(**operation_dict)
                result = self._execute_single_operation(operation, i)
                results.append(result)
                
                if result['success']:
                    successful_operations.append(operation)
                else:
                    logger.warning(f"Operation {i} failed: {result['error_message']}")
            
            # Log successful operations
            self._log_operations(successful_operations)
            
            logger.info(f"Completed {len(successful_operations)}/{len(operations)} operations successfully")
            
        except Exception as e:
            logger.error(f"Error during file operations: {e}")
            # Attempt rollback
            self._rollback_operations(successful_operations)
            raise
        
        return results
    
    def _execute_single_operation(self, operation: FileOperation, index: int) -> Dict[str, Any]:
        """Execute a single file operation"""
        start_time = datetime.now()
        
        try:
            if operation.operation_type == 'move':
                result = self._move_file(operation)
            elif operation.operation_type == 'copy':
                result = self._copy_file(operation)
            elif operation.operation_type == 'delete':
                result = self._delete_file(operation)
            elif operation.operation_type == 'create':
                result = self._create_directory(operation)
            else:
                result = {
                    'success': False,
                    'error_message': f"Unknown operation type: {operation.operation_type}"
                }
            
            result['operation'] = {
                'operation_type': operation.operation_type,
                'source_path': str(operation.source_path),
                'target_path': str(operation.target_path) if operation.target_path else None
            }
            result['execution_time'] = datetime.now()
            
            return result
            
        except Exception as e:
            logger.error(f"Operation {index} failed: {e}")
            return {
                'success': False,
                'error_message': str(e),
                'operation': {
                    'operation_type': operation.operation_type,
                    'source_path': str(operation.source_path),
                    'target_path': str(operation.target_path) if operation.target_path else None
                },
                'execution_time': datetime.now()
            }
    
    def _move_file(self, operation: FileOperation) -> Dict[str, Any]:
        """Move a file safely"""
        source_path = operation.source_path
        target_path = operation.target_path
        
        if not source_path.exists():
            return {
                'success': False,
                'error_message': f"Source file does not exist: {source_path}"
            }
        
        # Create backup
        backup_path = self._create_backup(source_path)
        
        try:
            # Ensure target directory exists
            target_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Check if target already exists
            if target_path.exists():
                # Create backup of target
                target_backup_path = self._create_backup(target_path)
                operation.metadata['target_backup'] = str(target_backup_path)
            
            # Move the file
            shutil.move(str(source_path), str(target_path))
            
            # Verify move was successful
            if not target_path.exists():
                raise Exception("File move verification failed")
            
            # Update backup metadata
            operation.backup_path = backup_path
            
            return {
                'success': True,
                'metadata': {
                    'backup_path': str(backup_path),
                    'original_size': source_path.stat().st_size,
                    'moved_size': target_path.stat().st_size
                }
            }
            
        except Exception as e:
            # Restore from backup
            if backup_path.exists():
                shutil.move(str(backup_path), str(source_path))
            
            return {
                'success': False,
                'error_message': f"Move failed: {e}"
            }
    
    def _copy_file(self, operation: FileOperation) -> Dict[str, Any]:
        """Copy a file safely"""
        source_path = operation.source_path
        target_path = operation.target_path
        
        if not source_path.exists():
            return {
                'success': False,
                'error_message': f"Source file does not exist: {source_path}"
            }
        
        try:
            # Ensure target directory exists
            target_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Check if target already exists
            if target_path.exists():
                # Create backup of target
                target_backup_path = self._create_backup(target_path)
                operation.metadata['target_backup'] = str(target_backup_path)
            
            # Copy the file
            shutil.copy2(str(source_path), str(target_path))
            
            # Verify copy was successful
            if not target_path.exists():
                raise Exception("File copy verification failed")
            
            return {
                'success': True,
                'metadata': {
                    'original_size': source_path.stat().st_size,
                    'copied_size': target_path.stat().st_size
                }
            }
            
        except Exception as e:
            return {
                'success': False,
                'error_message': f"Copy failed: {e}"
            }
    
    def _delete_file(self, operation: FileOperation) -> Dict[str, Any]:
        """Delete a file safely"""
        source_path = operation.source_path
        
        if not source_path.exists():
            return {
                'success': False,
                'error_message': f"File does not exist: {source_path}"
            }
        
        # Create backup
        backup_path = self._create_backup(source_path)
        
        try:
            # Delete the file
            source_path.unlink()
            
            # Verify deletion
            if source_path.exists():
                raise Exception("File deletion verification failed")
            
            # Update backup metadata
            operation.backup_path = backup_path
            
            return {
                'success': True,
                'metadata': {
                    'backup_path': str(backup_path),
                    'deleted_size': backup_path.stat().st_size
                }
            }
            
        except Exception as e:
            # Restore from backup
            if backup_path.exists():
                shutil.move(str(backup_path), str(source_path))
            
            return {
                'success': False,
                'error_message': f"Delete failed: {e}"
            }
    
    def _create_directory(self, operation: FileOperation) -> Dict[str, Any]:
        """Create a directory safely"""
        target_path = operation.target_path or operation.source_path
        
        try:
            # Create directory
            target_path.mkdir(parents=True, exist_ok=True)
            
            return {
                'success': True,
                'metadata': {
                    'created_path': str(target_path)
                }
            }
            
        except Exception as e:
            return {
                'success': False,
                'error_message': f"Directory creation failed: {e}"
            }
    
    def _create_backup(self, file_path: Path) -> Path:
        """Create a backup of a file"""
        backup_name = f"{file_path.name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        backup_path = self.backup_dir / backup_name
        
        try:
            shutil.copy2(str(file_path), str(backup_path))
            logger.debug(f"Created backup: {backup_path}")
            return backup_path
        except Exception as e:
            logger.error(f"Failed to create backup for {file_path}: {e}")
            raise
    
    def _log_operations(self, operations: List[FileOperation]):
        """Log successful operations"""
        log_file = self.backup_dir / 'operations.json'
        
        log_data = {
            'operation_id': self.operation_id,
            'timestamp': datetime.now().isoformat(),
            'operations': [
                {
                    'operation_type': op.operation_type,
                    'source_path': str(op.source_path),
                    'target_path': str(op.target_path) if op.target_path else None,
                    'backup_path': str(op.backup_path) if op.backup_path else None,
                    'metadata': op.metadata
                }
                for op in operations
            ]
        }
        
        try:
            with open(log_file, 'w') as f:
                json.dump(log_data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to log operations: {e}")
    
    def _rollback_operations(self, operations: List[FileOperation]):
        """Rollback operations in reverse order"""
        logger.info(f"Rolling back {len(operations)} operations")
        
        for operation in reversed(operations):
            try:
                if operation.operation_type == 'move':
                    self._rollback_move(operation)
                elif operation.operation_type == 'copy':
                    self._rollback_copy(operation)
                elif operation.operation_type == 'delete':
                    self._rollback_delete(operation)
                elif operation.operation_type == 'create':
                    self._rollback_create(operation)
                    
            except Exception as e:
                logger.error(f"Rollback failed for operation {operation}: {e}")
    
    def _rollback_move(self, operation: FileOperation):
        """Rollback a move operation"""
        if operation.backup_path and operation.backup_path.exists():
            # Move file back to original location
            shutil.move(str(operation.target_path), str(operation.source_path))
            logger.info(f"Rolled back move: {operation.target_path} → {operation.source_path}")
    
    def _rollback_copy(self, operation: FileOperation):
        """Rollback a copy operation"""
        if operation.target_path and operation.target_path.exists():
            # Delete the copied file
            operation.target_path.unlink()
            logger.info(f"Rolled back copy: deleted {operation.target_path}")
    
    def _rollback_delete(self, operation: FileOperation):
        """Rollback a delete operation"""
        if operation.backup_path and operation.backup_path.exists():
            # Restore file from backup
            shutil.move(str(operation.backup_path), str(operation.source_path))
            logger.info(f"Rolled back delete: restored {operation.source_path}")
    
    def _rollback_create(self, operation: FileOperation):
        """Rollback a create operation"""
        target_path = operation.target_path or operation.source_path
        if target_path.exists():
            # Remove the created directory
            shutil.rmtree(str(target_path))
            logger.info(f"Rolled back create: removed {target_path}")
    
    def cleanup_backups(self, max_age_days: Optional[int] = None):
        """Clean up old backup files"""
        if max_age_days is None:
            max_age_days = self.config.max_backup_age_days
        
        backup_root = self.config.backup_dir
        if not backup_root.exists():
            return
        
        cutoff_time = datetime.now().timestamp() - (max_age_days * 24 * 3600)
        
        for backup_dir in backup_root.iterdir():
            if backup_dir.is_dir():
                try:
                    # Check if backup is old enough to delete
                    dir_time = backup_dir.stat().st_mtime
                    if dir_time < cutoff_time:
                        shutil.rmtree(str(backup_dir))
                        logger.info(f"Cleaned up old backup: {backup_dir}")
                except Exception as e:
                    logger.error(f"Failed to clean up backup {backup_dir}: {e}")
    
    def get_operation_status(self, operation_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a specific operation"""
        backup_dir = self.config.get_backup_path(operation_id)
        log_file = backup_dir / 'operations.json'
        
        if not log_file.exists():
            return None
        
        try:
            with open(log_file, 'r') as f:
                log_data = json.load(f)
            
            return {
                'operation_id': log_data['operation_id'],
                'timestamp': log_data['timestamp'],
                'operation_count': len(log_data['operations']),
                'backup_dir': str(backup_dir)
            }
        except Exception as e:
            logger.error(f"Failed to read operation status: {e}")
            return None
