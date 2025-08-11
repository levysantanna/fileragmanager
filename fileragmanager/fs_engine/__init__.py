"""
Filesystem engine for FileRAGManager
"""

from .manager import FileSystemManager
from .scanner import FileScanner
from .operations import FileOperations
from .metadata import MetadataExtractor

__all__ = [
    'FileSystemManager',
    'FileScanner',
    'FileOperations', 
    'MetadataExtractor'
]
