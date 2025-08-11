# FileRAGManager - AI-Powered File Organization System

An intelligent file organization system that learns from your filesystem patterns and proposes optimal organization strategies based on your work style (engineer, writer, or hybrid).

## Features

- **AI Learning Engine**: Analyzes your filesystem to understand your file usage patterns
- **Smart Organization Proposals**: Generates multiple organization strategies based on detected patterns
- **Preview Mode**: See how files will be organized before making changes
- **Dual Interface**: Qt GUI and command-line interface
- **Safe Operations**: All file operations are previewed and require confirmation
- **Cross-Platform**: Built for Linux with extensible architecture

## Architecture

### Core Components

1. **AI Model** (`ai_model/`)
   - File pattern analysis
   - Usage frequency learning
   - Organization strategy generation

2. **Filesystem Engine** (`fs_engine/`)
   - Native Linux filesystem operations
   - File metadata extraction
   - Safe file movement operations

3. **User Interface** (`ui/`)
   - Qt-based graphical interface
   - Command-line interface
   - Preview and confirmation dialogs

4. **Business Logic** (`core/`)
   - Organization strategies
   - File categorization
   - Configuration management

## Installation

### Prerequisites

```bash
# System dependencies
sudo apt-get install python3-dev python3-pip qt6-base-dev libfuse-dev

# Python dependencies
pip install -r requirements.txt
```

### Build

```bash
# Build C extensions
make

# Install
sudo make install
```

## Usage

### GUI Mode
```bash
python3 -m fileragmanager.gui
```

### Command Line Mode
```bash
python3 -m fileragmanager.cli --analyze /path/to/files
python3 -m fileragmanager.cli --propose --preview
python3 -m fileragmanager.cli --execute
```

## Configuration

The system learns from your filesystem patterns and stores configuration in:
- `~/.config/fileragmanager/`
- `~/.local/share/fileragmanager/`

## Safety Features

- All operations are previewed before execution
- Backup creation before file movements
- Rollback capability for failed operations
- File integrity verification

## Development

See [DEVELOPMENT.md](docs/DEVELOPMENT.md) for development guidelines and architecture details.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
