"""
Data models for FileRAGManager
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Set, Any
import hashlib


class FileType(Enum):
    """File type categories"""
    CODE = "code"
    DOCUMENT = "document"
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    ARCHIVE = "archive"
    DATA = "data"
    CONFIG = "config"
    TEMPORARY = "temporary"
    UNKNOWN = "unknown"


class UserWorkStyle(Enum):
    """User work style categories"""
    ENGINEER = "engineer"
    WRITER = "writer"
    DESIGNER = "designer"
    RESEARCHER = "researcher"
    HYBRID = "hybrid"


class OrganizationStrategy(Enum):
    """Organization strategy types"""
    BY_PROJECT = "by_project"
    BY_TYPE = "by_type"
    BY_DATE = "by_date"
    BY_TOPIC = "by_topic"
    BY_ACTIVITY = "by_activity"
    HYBRID = "hybrid"


@dataclass
class FileInfo:
    """Information about a file"""
    path: Path
    name: str
    size: int
    file_type: FileType
    extension: str
    created_time: datetime
    modified_time: datetime
    accessed_time: datetime
    mime_type: str
    hash: str = field(default="")
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if not self.hash:
            self.hash = self._calculate_hash()
    
    def _calculate_hash(self) -> str:
        """Calculate SHA256 hash of file"""
        try:
            with open(self.path, 'rb') as f:
                return hashlib.sha256(f.read()).hexdigest()
        except (IOError, OSError):
            return ""
    
    @property
    def is_code_file(self) -> bool:
        """Check if file is a code file"""
        code_extensions = {
            '.py', '.js', '.ts', '.java', '.cpp', '.c', '.h', '.hpp',
            '.cs', '.php', '.rb', '.go', '.rs', '.swift', '.kt',
            '.html', '.css', '.scss', '.sass', '.xml', '.json',
            '.yaml', '.yml', '.toml', '.ini', '.cfg', '.conf',
            '.sh', '.bash', '.zsh', '.fish', '.ps1', '.bat',
            '.sql', '.r', '.m', '.scala', '.clj', '.hs', '.ml'
        }
        return self.extension.lower() in code_extensions
    
    @property
    def is_document(self) -> bool:
        """Check if file is a document"""
        doc_extensions = {
            '.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt',
            '.md', '.tex', '.epub', '.mobi', '.pages'
        }
        return self.extension.lower() in doc_extensions


@dataclass
class FilePattern:
    """Pattern information about files"""
    pattern_type: str
    frequency: int
    confidence: float
    examples: List[str]
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class UserProfile:
    """User profile and preferences"""
    work_style: UserWorkStyle
    preferred_strategies: List[OrganizationStrategy]
    file_patterns: Dict[str, FilePattern]
    preferences: Dict[str, Any] = field(default_factory=dict)
    created_time: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)


@dataclass
class OrganizationProposal:
    """Proposal for file organization"""
    strategy: OrganizationStrategy
    description: str
    confidence: float
    file_moves: List[Dict[str, str]]  # from_path -> to_path
    estimated_impact: Dict[str, Any]
    preview_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AnalysisResult:
    """Result of filesystem analysis"""
    total_files: int
    total_size: int
    file_types: Dict[FileType, int]
    patterns: List[FilePattern]
    user_profile: UserProfile
    recommendations: List[OrganizationProposal]
    analysis_time: datetime = field(default_factory=datetime.now)


@dataclass
class FileOperation:
    """File operation to be performed"""
    operation_type: str  # 'move', 'copy', 'delete', 'create'
    source_path: Path
    target_path: Optional[Path] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    backup_path: Optional[Path] = None
    
    def __post_init__(self):
        if self.operation_type in ['move', 'copy'] and self.target_path is None:
            raise ValueError(f"Target path required for {self.operation_type} operation")


@dataclass
class OperationResult:
    """Result of file operation"""
    operation: FileOperation
    success: bool
    error_message: Optional[str] = None
    execution_time: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)
