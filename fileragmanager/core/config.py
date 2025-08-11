"""
Configuration management for FileRAGManager
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, field
from loguru import logger


@dataclass
class AppConfig:
    """Application configuration"""
    
    # Paths
    config_dir: Path = field(default_factory=lambda: Path.home() / '.config' / 'fileragmanager')
    data_dir: Path = field(default_factory=lambda: Path.home() / '.local' / 'share' / 'fileragmanager')
    cache_dir: Path = field(default_factory=lambda: Path.home() / '.cache' / 'fileragmanager')
    
    # AI Model settings
    model_path: Optional[Path] = None
    model_type: str = "sentence-transformers"
    embedding_dim: int = 768
    batch_size: int = 32
    
    # Analysis settings
    max_files_per_analysis: int = 10000
    min_file_size: int = 1024  # 1KB
    max_file_size: int = 100 * 1024 * 1024  # 100MB
    excluded_dirs: set = field(default_factory=lambda: {
        '.git', '.svn', '.hg', '__pycache__', 'node_modules',
        '.cache', '.local', '.config', 'Downloads', 'Trash'
    })
    excluded_extensions: set = field(default_factory=lambda: {
        '.tmp', '.temp', '.swp', '.swo', '.bak', '.backup'
    })
    
    # UI settings
    gui_theme: str = "auto"
    gui_language: str = "en"
    show_hidden_files: bool = False
    preview_mode: bool = True
    
    # Safety settings
    create_backups: bool = True
    backup_dir: Optional[Path] = None
    max_backup_age_days: int = 30
    confirm_operations: bool = True
    
    # Performance settings
    max_threads: int = 4
    chunk_size: int = 1024 * 1024  # 1MB
    timeout_seconds: int = 300
    
    def __post_init__(self):
        """Initialize directories and load configuration"""
        self._ensure_directories()
        self._load_config()
    
    def _ensure_directories(self):
        """Create necessary directories"""
        for directory in [self.config_dir, self.data_dir, self.cache_dir]:
            directory.mkdir(parents=True, exist_ok=True)
        
        if self.backup_dir is None:
            self.backup_dir = self.data_dir / 'backups'
            self.backup_dir.mkdir(parents=True, exist_ok=True)
    
    def _load_config(self):
        """Load configuration from file"""
        config_file = self.config_dir / 'config.yaml'
        if config_file.exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    config_data = yaml.safe_load(f)
                    self._update_from_dict(config_data)
                logger.info(f"Configuration loaded from {config_file}")
            except Exception as e:
                logger.warning(f"Failed to load configuration: {e}")
        else:
            self._save_config()
    
    def _save_config(self):
        """Save configuration to file"""
        config_file = self.config_dir / 'config.yaml'
        try:
            config_data = self._to_dict()
            with open(config_file, 'w', encoding='utf-8') as f:
                yaml.dump(config_data, f, default_flow_style=False, indent=2)
            logger.info(f"Configuration saved to {config_file}")
        except Exception as e:
            logger.error(f"Failed to save configuration: {e}")
    
    def _update_from_dict(self, config_data: Dict[str, Any]):
        """Update configuration from dictionary"""
        for key, value in config_data.items():
            if hasattr(self, key):
                if key in ['excluded_dirs', 'excluded_extensions']:
                    setattr(self, key, set(value))
                elif key in ['config_dir', 'data_dir', 'cache_dir', 'backup_dir', 'model_path']:
                    setattr(self, key, Path(value))
                else:
                    setattr(self, key, value)
    
    def _to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary"""
        config_data = {}
        for key, value in self.__dict__.items():
            if key.startswith('_'):
                continue
            if isinstance(value, Path):
                config_data[key] = str(value)
            elif isinstance(value, set):
                config_data[key] = list(value)
            else:
                config_data[key] = value
        return config_data
    
    def save(self):
        """Save current configuration"""
        self._save_config()
    
    def reload(self):
        """Reload configuration from file"""
        self._load_config()
    
    def get_model_path(self) -> Path:
        """Get the model path, creating default if not set"""
        if self.model_path is None:
            self.model_path = self.data_dir / 'models' / 'default'
            self.model_path.mkdir(parents=True, exist_ok=True)
        return self.model_path
    
    def get_backup_path(self, operation_id: str) -> Path:
        """Get backup path for an operation"""
        return self.backup_dir / f"backup_{operation_id}"
    
    def is_file_excluded(self, file_path: Path) -> bool:
        """Check if file should be excluded from analysis"""
        # Check excluded directories
        for part in file_path.parts:
            if part in self.excluded_dirs:
                return True
        
        # Check excluded extensions
        if file_path.suffix.lower() in self.excluded_extensions:
            return True
        
        # Check file size
        try:
            file_size = file_path.stat().st_size
            if file_size < self.min_file_size or file_size > self.max_file_size:
                return True
        except (OSError, IOError):
            return True
        
        return False


# Global configuration instance
config = AppConfig()


def get_config() -> AppConfig:
    """Get the global configuration instance"""
    return config


def update_config(**kwargs):
    """Update configuration with new values"""
    for key, value in kwargs.items():
        if hasattr(config, key):
            setattr(config, key, value)
    config.save()


def reset_config():
    """Reset configuration to defaults"""
    global config
    config = AppConfig()
    config.save()
