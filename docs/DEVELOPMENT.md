# FileRAGManager Development Guide

## Architecture Overview

FileRAGManager is built with a modular architecture that separates concerns and enables easy testing and extension:

```
fileragmanager/
├── core/                 # Business logic and data models
│   ├── analyzer.py      # Main analysis coordinator
│   ├── organizer.py     # File operation executor
│   ├── config.py        # Configuration management
│   └── models.py        # Data structures
├── ai_model/            # AI/ML components
│   ├── pattern_learner.py    # Pattern learning engine
│   ├── file_classifier.py    # File classification
│   ├── strategy_generator.py # Organization strategies
│   └── embedding_model.py    # Text embeddings
├── fs_engine/           # Filesystem operations
│   ├── scanner.py       # File system scanner
│   ├── operations.py    # File operations
│   ├── metadata.py      # Metadata extraction
│   └── fs_ops.c         # C extension for performance
├── ui/                  # User interfaces
│   ├── gui/             # Qt-based GUI
│   └── cli.py           # Command-line interface
└── tests/               # Test suite
```

## Development Setup

### Prerequisites

1. **Python 3.8+**
2. **System Dependencies:**
   ```bash
   sudo apt-get install python3-dev python3-pip qt6-base-dev libfuse-dev
   ```

3. **Python Dependencies:**
   ```bash
   pip install -r requirements.txt
   pip install -e .  # Install in development mode
   ```

### Building C Extensions

```bash
# Build C extensions
make build

# Clean build artifacts
make clean
```

## Core Components

### 1. File Analyzer (`core/analyzer.py`)

The main coordinator that orchestrates the analysis process:

- **Responsibilities:**
  - Coordinate filesystem scanning
  - Trigger AI pattern learning
  - Generate organization proposals
  - Manage analysis results

- **Key Methods:**
  - `analyze_directory()`: Main analysis entry point
  - `_generate_proposals()`: Create organization strategies
  - `_create_user_profile()`: Build user work style profile

### 2. Pattern Learner (`ai_model/pattern_learner.py`)

AI engine that learns file usage patterns:

- **Features:**
  - Sentence embeddings for file content analysis
  - Clustering for pattern detection
  - Work style classification
  - Usage prediction

- **Models Used:**
  - SentenceTransformer for text embeddings
  - KMeans for clustering
  - TF-IDF for text features

### 3. File Scanner (`fs_engine/scanner.py`)

High-performance filesystem scanner:

- **Features:**
  - Parallel file processing
  - File type detection
  - Metadata extraction
  - Progress callbacks

- **Performance Optimizations:**
  - ThreadPoolExecutor for parallel processing
  - Efficient file type detection
  - Memory-conscious processing

### 4. File Organizer (`core/organizer.py`)

Safe file operation executor:

- **Safety Features:**
  - Automatic backup creation
  - Rollback capabilities
  - Operation logging
  - Error recovery

- **Operations Supported:**
  - Move files
  - Copy files
  - Delete files
  - Create directories

## AI Model Architecture

### Pattern Learning Pipeline

1. **Feature Extraction:**
   - File metadata (size, timestamps, type)
   - Text content from filenames and paths
   - Usage patterns (access frequency)

2. **Embedding Generation:**
   - Convert text to vector representations
   - Combine with numerical features
   - Normalize for clustering

3. **Pattern Detection:**
   - Cluster files by similarity
   - Identify dominant patterns
   - Calculate confidence scores

4. **Strategy Generation:**
   - Map patterns to organization strategies
   - Generate file move proposals
   - Estimate impact and confidence

### Work Style Classification

The system classifies users into work styles:

- **Engineer:** Code-heavy, project-based organization
- **Writer:** Document-focused, topic-based organization
- **Designer:** Media-rich, project-based organization
- **Researcher:** Data-heavy, topic-based organization
- **Hybrid:** Mixed patterns, flexible organization

## Configuration System

### Configuration Structure

```python
@dataclass
class AppConfig:
    # Paths
    config_dir: Path
    data_dir: Path
    cache_dir: Path
    
    # AI Model settings
    model_path: Optional[Path]
    model_type: str
    embedding_dim: int
    batch_size: int
    
    # Analysis settings
    max_files_per_analysis: int
    min_file_size: int
    max_file_size: int
    excluded_dirs: set
    excluded_extensions: set
    
    # Safety settings
    create_backups: bool
    backup_dir: Optional[Path]
    max_backup_age_days: int
    confirm_operations: bool
```

### Configuration Management

- **Automatic Loading:** Configuration loads from `~/.config/fileragmanager/config.yaml`
- **Runtime Updates:** Configuration can be updated during runtime
- **Validation:** Type checking and validation of configuration values

## Testing Strategy

### Test Structure

```
tests/
├── unit/               # Unit tests
│   ├── test_analyzer.py
│   ├── test_pattern_learner.py
│   ├── test_scanner.py
│   └── test_organizer.py
├── integration/        # Integration tests
│   ├── test_analysis_pipeline.py
│   └── test_file_operations.py
├── fixtures/           # Test data
│   ├── sample_files/
│   └── mock_data/
└── conftest.py         # Pytest configuration
```

### Running Tests

```bash
# Run all tests
make test

# Run specific test categories
pytest tests/unit/
pytest tests/integration/

# Run with coverage
pytest --cov=fileragmanager tests/
```

### Test Guidelines

1. **Unit Tests:** Test individual components in isolation
2. **Integration Tests:** Test component interactions
3. **Mock External Dependencies:** Use mocks for filesystem and AI models
4. **Test Data:** Use controlled test data for reproducible results

## Performance Considerations

### Optimization Strategies

1. **C Extensions:** Critical filesystem operations in C
2. **Parallel Processing:** Multi-threaded file scanning
3. **Lazy Loading:** Load AI models on demand
4. **Caching:** Cache analysis results and embeddings
5. **Batch Processing:** Process files in batches

### Memory Management

- **Streaming:** Process large directories without loading everything into memory
- **Garbage Collection:** Proper cleanup of large objects
- **Memory Limits:** Configurable limits for analysis size

## Security Considerations

### File Operations Safety

1. **Path Validation:** Validate all file paths
2. **Permission Checks:** Verify file access permissions
3. **Backup Creation:** Always create backups before modifications
4. **Rollback Capability:** Ability to undo operations
5. **Operation Logging:** Log all file operations

### Data Privacy

1. **Local Processing:** All analysis done locally
2. **No Data Transmission:** No file content sent to external services
3. **Configurable Exclusions:** Exclude sensitive directories
4. **Secure Storage:** Encrypt sensitive configuration data

## Extension Points

### Adding New Organization Strategies

1. **Create Strategy Class:**
   ```python
   class CustomStrategy(OrganizationStrategy):
       CUSTOM = "custom"
   ```

2. **Implement Proposal Generation:**
   ```python
   def _create_custom_proposal(self, files, patterns, user_profile):
       # Implementation here
       pass
   ```

3. **Register in Analyzer:**
   ```python
   def _create_proposal(self, files, patterns, strategy, user_profile):
       if strategy == OrganizationStrategy.CUSTOM:
           return self._create_custom_proposal(files, patterns, user_profile)
   ```

### Adding New File Types

1. **Update File Type Enum:**
   ```python
   class FileType(Enum):
       NEW_TYPE = "new_type"
   ```

2. **Add Extension Mapping:**
   ```python
   def _determine_file_type(self, file_path, extension):
       if extension in ['.new1', '.new2']:
           return FileType.NEW_TYPE
   ```

3. **Update C Extension:**
   ```c
   if (strcmp(ext, "new1") == 0 || strcmp(ext, "new2") == 0) {
       return "new_type";
   }
   ```

## Deployment

### Package Distribution

1. **Build Package:**
   ```bash
   python setup.py sdist bdist_wheel
   ```

2. **Install:**
   ```bash
   pip install dist/fileragmanager-*.whl
   ```

### System Integration

1. **Desktop Integration:**
   - Create desktop entry
   - Add to application menu
   - Register file associations

2. **Command Line Tools:**
   - Install CLI tools globally
   - Add to PATH
   - Create shell completions

## Contributing

### Development Workflow

1. **Fork Repository**
2. **Create Feature Branch**
3. **Implement Changes**
4. **Add Tests**
5. **Update Documentation**
6. **Submit Pull Request**

### Code Style

- **Python:** Follow PEP 8
- **C:** Follow Linux kernel style
- **Documentation:** Use Google-style docstrings
- **Type Hints:** Use type hints for all functions

### Commit Messages

Use conventional commit format:
```
feat: add new organization strategy
fix: resolve memory leak in file scanner
docs: update installation instructions
test: add unit tests for pattern learner
```

## Troubleshooting

### Common Issues

1. **C Extension Build Failures:**
   - Ensure Python development headers installed
   - Check compiler compatibility
   - Verify numpy installation

2. **AI Model Loading Issues:**
   - Check internet connection for model download
   - Verify sufficient disk space
   - Check model path permissions

3. **File Operation Failures:**
   - Verify file permissions
   - Check disk space
   - Review operation logs

### Debug Mode

Enable debug logging:
```bash
python -m fileragmanager.cli --verbose analyze /path/to/directory
```

### Log Files

Logs are stored in:
- `~/.local/share/fileragmanager/logs/`
- `~/.cache/fileragmanager/`

## Future Enhancements

### Planned Features

1. **Cloud Integration:** Support for cloud storage providers
2. **Advanced AI:** More sophisticated pattern recognition
3. **Real-time Monitoring:** Watch directories for changes
4. **Plugin System:** Extensible architecture for custom strategies
5. **Web Interface:** Browser-based management interface

### Performance Improvements

1. **GPU Acceleration:** Use GPU for AI model inference
2. **Incremental Analysis:** Only analyze changed files
3. **Distributed Processing:** Support for cluster processing
4. **Memory Mapping:** Use memory mapping for large files
