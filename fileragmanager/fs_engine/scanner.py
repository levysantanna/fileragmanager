"""
File scanner for FileRAGManager
"""

import os
import stat
import magic
from pathlib import Path
from typing import List, Iterator, Optional, Set
from datetime import datetime
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

from ..core.models import FileInfo, FileType
from ..core.config import get_config
from loguru import logger


class FileScanner:
    """
    Efficient filesystem scanner for collecting file information
    """
    
    def __init__(self, max_workers: Optional[int] = None):
        self.config = get_config()
        self.max_workers = max_workers or self.config.max_threads
        self.mime_detector = magic.Magic(mime=True)
        self._scanned_files = 0
        self._scanned_dirs = 0
        self._start_time = None
        
    def scan_directory(self, root_path: Path, progress_callback=None) -> List[FileInfo]:
        """
        Scan a directory and return file information
        
        Args:
            root_path: Root directory to scan
            progress_callback: Optional callback for progress updates
            
        Returns:
            List of FileInfo objects
        """
        if not root_path.exists():
            logger.error(f"Directory does not exist: {root_path}")
            return []
        
        if not root_path.is_dir():
            logger.error(f"Path is not a directory: {root_path}")
            return []
        
        logger.info(f"Starting scan of directory: {root_path}")
        self._start_time = time.time()
        self._scanned_files = 0
        self._scanned_dirs = 0
        
        # Collect all file paths first
        file_paths = list(self._collect_file_paths(root_path, progress_callback))
        
        if not file_paths:
            logger.warning("No files found to scan")
            return []
        
        logger.info(f"Found {len(file_paths)} files to process")
        
        # Process files in parallel
        file_infos = self._process_files_parallel(file_paths, progress_callback)
        
        scan_time = time.time() - self._start_time
        logger.info(f"Scan completed in {scan_time:.2f}s. "
                   f"Processed {self._scanned_files} files from {self._scanned_dirs} directories")
        
        return file_infos
    
    def _collect_file_paths(self, root_path: Path, progress_callback=None) -> Iterator[Path]:
        """Collect all file paths to be processed"""
        try:
            for root, dirs, files in os.walk(root_path):
                self._scanned_dirs += 1
                
                # Filter out excluded directories
                dirs[:] = [d for d in dirs if not self.config.is_file_excluded(Path(root) / d)]
                
                for file_name in files:
                    file_path = Path(root) / file_name
                    
                    # Check if file should be excluded
                    if self.config.is_file_excluded(file_path):
                        continue
                    
                    yield file_path
                    
                    if progress_callback and self._scanned_files % 100 == 0:
                        progress_callback(self._scanned_files, self._scanned_dirs)
                
                self._scanned_files += len(files)
                
        except PermissionError as e:
            logger.warning(f"Permission denied accessing {root_path}: {e}")
        except Exception as e:
            logger.error(f"Error scanning directory {root_path}: {e}")
    
    def _process_files_parallel(self, file_paths: List[Path], progress_callback=None) -> List[FileInfo]:
        """Process files in parallel to extract information"""
        file_infos = []
        processed_count = 0
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all file processing tasks
            future_to_path = {
                executor.submit(self._extract_file_info, path): path 
                for path in file_paths
            }
            
            # Collect results as they complete
            for future in as_completed(future_to_path):
                try:
                    file_info = future.result()
                    if file_info:
                        file_infos.append(file_info)
                    
                    processed_count += 1
                    if progress_callback and processed_count % 50 == 0:
                        progress_callback(processed_count, len(file_paths))
                        
                except Exception as e:
                    path = future_to_path[future]
                    logger.error(f"Error processing file {path}: {e}")
        
        return file_infos
    
    def _extract_file_info(self, file_path: Path) -> Optional[FileInfo]:
        """Extract information from a single file"""
        try:
            # Get file stats
            stat_info = file_path.stat()
            
            # Check if it's a regular file
            if not stat.S_ISREG(stat_info.st_mode):
                return None
            
            # Get basic information
            name = file_path.name
            size = stat_info.st_size
            extension = file_path.suffix.lower()
            
            # Get timestamps
            created_time = datetime.fromtimestamp(stat_info.st_ctime)
            modified_time = datetime.fromtimestamp(stat_info.st_mtime)
            accessed_time = datetime.fromtimestamp(stat_info.st_atime)
            
            # Determine file type
            file_type = self._determine_file_type(file_path, extension)
            
            # Get MIME type
            try:
                mime_type = self.mime_detector.from_file(str(file_path))
            except Exception:
                mime_type = "application/octet-stream"
            
            return FileInfo(
                path=file_path,
                name=name,
                size=size,
                file_type=file_type,
                extension=extension,
                created_time=created_time,
                modified_time=modified_time,
                accessed_time=accessed_time,
                mime_type=mime_type
            )
            
        except (OSError, IOError) as e:
            logger.debug(f"Could not access file {file_path}: {e}")
            return None
        except Exception as e:
            logger.error(f"Error extracting file info for {file_path}: {e}")
            return None
    
    def _determine_file_type(self, file_path: Path, extension: str) -> FileType:
        """Determine the type of a file based on extension and content"""
        
        # Code files
        code_extensions = {
            '.py', '.js', '.ts', '.java', '.cpp', '.c', '.h', '.hpp',
            '.cs', '.php', '.rb', '.go', '.rs', '.swift', '.kt',
            '.html', '.css', '.scss', '.sass', '.xml', '.json',
            '.yaml', '.yml', '.toml', '.ini', '.cfg', '.conf',
            '.sh', '.bash', '.zsh', '.fish', '.ps1', '.bat',
            '.sql', '.r', '.m', '.scala', '.clj', '.hs', '.ml'
        }
        
        # Document files
        doc_extensions = {
            '.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt',
            '.md', '.tex', '.epub', '.mobi', '.pages'
        }
        
        # Image files
        image_extensions = {
            '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff',
            '.svg', '.webp', '.ico', '.raw', '.heic'
        }
        
        # Video files
        video_extensions = {
            '.mp4', '.avi', '.mov', '.wmv', '.flv', '.webm',
            '.mkv', '.m4v', '.3gp', '.ogv'
        }
        
        # Audio files
        audio_extensions = {
            '.mp3', '.wav', '.flac', '.aac', '.ogg', '.wma',
            '.m4a', '.opus', '.aiff'
        }
        
        # Archive files
        archive_extensions = {
            '.zip', '.rar', '.7z', '.tar', '.gz', '.bz2',
            '.xz', '.lzma', '.dmg', '.iso'
        }
        
        # Data files
        data_extensions = {
            '.csv', '.xlsx', '.xls', '.db', '.sqlite', '.json',
            '.xml', '.yaml', '.yml', '.parquet', '.h5', '.hdf5'
        }
        
        # Config files
        config_extensions = {
            '.config', '.ini', '.cfg', '.conf', '.properties',
            '.env', '.rc', '.rc.local', '.bashrc', '.zshrc'
        }
        
        # Temporary files
        temp_extensions = {
            '.tmp', '.temp', '.swp', '.swo', '.bak', '.backup',
            '.log', '.cache', '.lock'
        }
        
        # Determine type based on extension
        if extension in code_extensions:
            return FileType.CODE
        elif extension in doc_extensions:
            return FileType.DOCUMENT
        elif extension in image_extensions:
            return FileType.IMAGE
        elif extension in video_extensions:
            return FileType.VIDEO
        elif extension in audio_extensions:
            return FileType.AUDIO
        elif extension in archive_extensions:
            return FileType.ARCHIVE
        elif extension in data_extensions:
            return FileType.DATA
        elif extension in config_extensions:
            return FileType.CONFIG
        elif extension in temp_extensions:
            return FileType.TEMPORARY
        else:
            return FileType.UNKNOWN
    
    def scan_specific_files(self, file_paths: List[Path]) -> List[FileInfo]:
        """Scan specific files and return their information"""
        logger.info(f"Scanning {len(file_paths)} specific files")
        
        file_infos = []
        for i, file_path in enumerate(file_paths):
            if not file_path.exists():
                logger.warning(f"File does not exist: {file_path}")
                continue
            
            file_info = self._extract_file_info(file_path)
            if file_info:
                file_infos.append(file_info)
            
            if i % 100 == 0:
                logger.info(f"Processed {i}/{len(file_paths)} files")
        
        logger.info(f"Completed scanning {len(file_infos)} files")
        return file_infos
    
    def get_directory_stats(self, root_path: Path) -> dict:
        """Get statistics about a directory"""
        if not root_path.exists() or not root_path.is_dir():
            return {}
        
        stats = {
            'total_files': 0,
            'total_dirs': 0,
            'total_size': 0,
            'file_types': {},
            'largest_files': [],
            'recent_files': [],
            'oldest_files': []
        }
        
        try:
            for root, dirs, files in os.walk(root_path):
                stats['total_dirs'] += 1
                
                for file_name in files:
                    file_path = Path(root) / file_name
                    
                    if self.config.is_file_excluded(file_path):
                        continue
                    
                    try:
                        stat_info = file_path.stat()
                        size = stat_info.st_size
                        
                        stats['total_files'] += 1
                        stats['total_size'] += size
                        
                        # Track file types
                        extension = file_path.suffix.lower()
                        stats['file_types'][extension] = stats['file_types'].get(extension, 0) + 1
                        
                        # Track largest files
                        file_info = (str(file_path), size)
                        stats['largest_files'].append(file_info)
                        
                        # Track recent files
                        modified_time = datetime.fromtimestamp(stat_info.st_mtime)
                        if (datetime.now() - modified_time).days <= 7:
                            stats['recent_files'].append(str(file_path))
                        
                    except (OSError, IOError):
                        continue
            
            # Sort and limit lists
            stats['largest_files'].sort(key=lambda x: x[1], reverse=True)
            stats['largest_files'] = stats['largest_files'][:10]
            
        except Exception as e:
            logger.error(f"Error getting directory stats for {root_path}: {e}")
        
        return stats
