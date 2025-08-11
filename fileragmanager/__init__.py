"""
FileRAGManager - AI-Powered File Organization System

An intelligent file organization system that learns from your filesystem patterns
and proposes optimal organization strategies based on your work style.
"""

__version__ = "0.1.0"
__author__ = "FileRAGManager Team"
__email__ = "dev@fileragmanager.org"

from .core.analyzer import FileAnalyzer
from .core.organizer import FileOrganizer
from .ai_model.pattern_learner import PatternLearner
from .fs_engine.manager import FileSystemManager

__all__ = [
    'FileAnalyzer',
    'FileOrganizer', 
    'PatternLearner',
    'FileSystemManager',
    '__version__',
    '__author__',
    '__email__'
]
