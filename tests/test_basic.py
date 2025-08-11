"""
Basic tests for FileRAGManager
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch

from fileragmanager.core.models import FileInfo, FileType, UserWorkStyle, OrganizationStrategy
from fileragmanager.core.config import get_config
from fileragmanager.fs_engine.scanner import FileScanner


class TestFileScanner:
    """Test the file scanner functionality"""
    
    def setup_method(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.scanner = FileScanner()
        
        # Create test files
        self.create_test_files()
    
    def teardown_method(self):
        """Clean up test environment"""
        shutil.rmtree(self.temp_dir)
    
    def create_test_files(self):
        """Create test files for testing"""
        # Create some test files
        test_files = [
            "document.pdf",
            "script.py",
            "data.csv",
            "image.jpg",
            "config.yaml",
            "readme.md"
        ]
        
        for filename in test_files:
            file_path = Path(self.temp_dir) / filename
            file_path.write_text(f"Test content for {filename}")
    
    def test_scan_directory(self):
        """Test directory scanning"""
        files = self.scanner.scan_directory(Path(self.temp_dir))
        
        assert len(files) == 6  # Should find 6 test files
        assert all(isinstance(f, FileInfo) for f in files)
        
        # Check file types
        file_types = [f.file_type for f in files]
        assert FileType.DOCUMENT in file_types
        assert FileType.CODE in file_types
        assert FileType.DATA in file_types
        assert FileType.IMAGE in file_types
        assert FileType.CONFIG in file_types
    
    def test_file_type_detection(self):
        """Test file type detection"""
        # Test code files
        assert self.scanner._determine_file_type(Path("test.py"), ".py") == FileType.CODE
        assert self.scanner._determine_file_type(Path("script.js"), ".js") == FileType.CODE
        
        # Test document files
        assert self.scanner._determine_file_type(Path("doc.pdf"), ".pdf") == FileType.DOCUMENT
        assert self.scanner._determine_file_type(Path("readme.md"), ".md") == FileType.DOCUMENT
        
        # Test image files
        assert self.scanner._determine_file_type(Path("photo.jpg"), ".jpg") == FileType.IMAGE
        assert self.scanner._determine_file_type(Path("icon.png"), ".png") == FileType.IMAGE
    
    def test_get_directory_stats(self):
        """Test directory statistics"""
        stats = self.scanner.get_directory_stats(Path(self.temp_dir))
        
        assert stats['total_files'] == 6
        assert stats['total_dirs'] >= 1
        assert stats['total_size'] > 0
        assert len(stats['file_types']) > 0


class TestConfiguration:
    """Test configuration management"""
    
    def test_config_loading(self):
        """Test configuration loading"""
        config = get_config()
        
        assert config.max_files_per_analysis > 0
        assert config.min_file_size > 0
        assert config.max_file_size > config.min_file_size
        assert isinstance(config.excluded_dirs, set)
        assert isinstance(config.excluded_extensions, set)
    
    def test_file_exclusion(self):
        """Test file exclusion logic"""
        config = get_config()
        
        # Test excluded directories
        assert config.is_file_excluded(Path("/tmp/.git/file.txt"))
        assert config.is_file_excluded(Path("/home/user/node_modules/package.json"))
        
        # Test excluded extensions
        assert config.is_file_excluded(Path("/tmp/file.tmp"))
        assert config.is_file_excluded(Path("/tmp/backup.bak"))
        
        # Test normal files
        assert not config.is_file_excluded(Path("/tmp/document.pdf"))
        assert not config.is_file_excluded(Path("/tmp/script.py"))


class TestDataModels:
    """Test data models"""
    
    def test_file_info_creation(self):
        """Test FileInfo creation"""
        file_path = Path("/tmp/test.txt")
        file_info = FileInfo(
            path=file_path,
            name="test.txt",
            size=1024,
            file_type=FileType.DOCUMENT,
            extension=".txt",
            created_time=Mock(),
            modified_time=Mock(),
            accessed_time=Mock(),
            mime_type="text/plain"
        )
        
        assert file_info.path == file_path
        assert file_info.name == "test.txt"
        assert file_info.size == 1024
        assert file_info.file_type == FileType.DOCUMENT
        assert file_info.extension == ".txt"
        assert file_info.is_document is True
        assert file_info.is_code_file is False
    
    def test_file_info_code_detection(self):
        """Test code file detection"""
        file_info = FileInfo(
            path=Path("/tmp/script.py"),
            name="script.py",
            size=1024,
            file_type=FileType.CODE,
            extension=".py",
            created_time=Mock(),
            modified_time=Mock(),
            accessed_time=Mock(),
            mime_type="text/x-python"
        )
        
        assert file_info.is_code_file is True
        assert file_info.is_document is False


class TestCLI:
    """Test command-line interface"""
    
    @patch('fileragmanager.cli.FileAnalyzer')
    def test_analyze_command(self, mock_analyzer):
        """Test analyze command"""
        from fileragmanager.cli import analyze
        
        # Mock the analyzer
        mock_analyzer_instance = Mock()
        mock_analyzer.return_value = mock_analyzer_instance
        
        # Mock analysis result
        mock_result = Mock()
        mock_result.total_files = 100
        mock_result.total_size = 1024000
        mock_result.file_types = {FileType.CODE: 50, FileType.DOCUMENT: 30, FileType.IMAGE: 20}
        mock_result.user_profile.work_style = UserWorkStyle.ENGINEER
        mock_result.patterns = []
        mock_result.recommendations = []
        
        mock_analyzer_instance.analyze_directory.return_value = mock_result
        
        # This would test the CLI command if we had a way to mock click context
        # For now, just test that the analyzer is called correctly
        assert mock_analyzer_instance.analyze_directory.called


def test_integration_example():
    """Integration test example"""
    # This is a simplified integration test
    # In a real scenario, you'd test the full pipeline
    
    # Create temporary directory with test files
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        
        # Create test files
        (temp_path / "document.pdf").write_text("PDF content")
        (temp_path / "script.py").write_text("print('Hello, World!')")
        (temp_path / "data.csv").write_text("name,value\nJohn,100")
        
        # Test scanner
        scanner = FileScanner()
        files = scanner.scan_directory(temp_path)
        
        # Verify results
        assert len(files) == 3
        
        # Check file types
        file_types = [f.file_type for f in files]
        assert FileType.DOCUMENT in file_types
        assert FileType.CODE in file_types
        assert FileType.DATA in file_types


if __name__ == "__main__":
    # Run basic tests
    pytest.main([__file__, "-v"])
