#!/usr/bin/env python3
"""
Qt-based GUI for FileRAGManager
"""

import sys
import os
from pathlib import Path
from typing import Optional, List
import json
from datetime import datetime

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QTextEdit, QProgressBar,
    QFileDialog, QMessageBox, QTabWidget, QTableWidget,
    QTableWidgetItem, QGroupBox, QCheckBox, QComboBox,
    QSplitter, QTreeWidget, QTreeWidgetItem, QHeaderView
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QIcon, QPixmap

from .core.analyzer import FileAnalyzer
from .core.organizer import FileOrganizer
from .core.config import get_config
from .core.models import OrganizationStrategy
from loguru import logger


class AnalysisWorker(QThread):
    """Worker thread for file analysis"""
    
    progress = pyqtSignal(int, int)  # files_processed, dirs_processed
    finished = pyqtSignal(object)  # AnalysisResult
    error = pyqtSignal(str)
    
    def __init__(self, directory: Path):
        super().__init__()
        self.directory = directory
        self.analyzer = FileAnalyzer()
    
    def run(self):
        try:
            def progress_callback(files_processed: int, dirs_processed: int):
                self.progress.emit(files_processed, dirs_processed)
            
            result = self.analyzer.analyze_directory(self.directory, progress_callback)
            self.finished.emit(result)
        except Exception as e:
            logger.error(f"Analysis failed: {e}")
            self.error.emit(str(e))


class OrganizationWorker(QThread):
    """Worker thread for file organization"""
    
    progress = pyqtSignal(int, int)  # current, total
    finished = pyqtSignal(list)  # results
    error = pyqtSignal(str)
    
    def __init__(self, operations: List[dict]):
        super().__init__()
        self.operations = operations
        self.organizer = FileOrganizer()
    
    def run(self):
        try:
            results = self.organizer.execute_operations(self.operations)
            self.finished.emit(results)
        except Exception as e:
            logger.error(f"Organization failed: {e}")
            self.error.emit(str(e))


class FileRAGManagerGUI(QMainWindow):
    """Main GUI window for FileRAGManager"""
    
    def __init__(self):
        super().__init__()
        self.config = get_config()
        self.analysis_result = None
        self.init_ui()
    
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("FileRAGManager - AI-Powered File Organization")
        self.setGeometry(100, 100, 1200, 800)
        
        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Create main layout
        main_layout = QVBoxLayout(central_widget)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)
        
        # Create tabs
        self.create_analysis_tab()
        self.create_organization_tab()
        self.create_settings_tab()
        
        # Status bar
        self.statusBar().showMessage("Ready")
    
    def create_analysis_tab(self):
        """Create the analysis tab"""
        analysis_widget = QWidget()
        layout = QVBoxLayout(analysis_widget)
        
        # Directory selection
        dir_group = QGroupBox("Directory Selection")
        dir_layout = QHBoxLayout(dir_group)
        
        self.dir_edit = QLineEdit()
        self.dir_edit.setPlaceholderText("Select directory to analyze...")
        dir_layout.addWidget(self.dir_edit)
        
        self.browse_btn = QPushButton("Browse...")
        self.browse_btn.clicked.connect(self.browse_directory)
        dir_layout.addWidget(self.browse_btn)
        
        self.analyze_btn = QPushButton("Analyze Directory")
        self.analyze_btn.clicked.connect(self.start_analysis)
        dir_layout.addWidget(self.analyze_btn)
        
        layout.addWidget(dir_group)
        
        # Progress section
        progress_group = QGroupBox("Analysis Progress")
        progress_layout = QVBoxLayout(progress_group)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        progress_layout.addWidget(self.progress_bar)
        
        self.progress_label = QLabel("Ready to analyze")
        progress_layout.addWidget(self.progress_label)
        
        layout.addWidget(progress_group)
        
        # Results section
        results_group = QGroupBox("Analysis Results")
        results_layout = QVBoxLayout(results_group)
        
        # Create splitter for results
        results_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # File statistics
        stats_widget = QWidget()
        stats_layout = QVBoxLayout(stats_widget)
        
        self.stats_text = QTextEdit()
        self.stats_text.setMaximumHeight(200)
        stats_layout.addWidget(QLabel("File Statistics:"))
        stats_layout.addWidget(self.stats_text)
        
        results_splitter.addWidget(stats_widget)
        
        # File tree
        tree_widget = QWidget()
        tree_layout = QVBoxLayout(tree_widget)
        
        self.file_tree = QTreeWidget()
        self.file_tree.setHeaderLabels(["File", "Type", "Size", "Modified"])
        tree_layout.addWidget(QLabel("File Structure:"))
        tree_layout.addWidget(self.file_tree)
        
        results_splitter.addWidget(tree_widget)
        
        results_layout.addWidget(results_splitter)
        layout.addWidget(results_group)
        
        # Add tab
        self.tab_widget.addTab(analysis_widget, "Analysis")
    
    def create_organization_tab(self):
        """Create the organization tab"""
        org_widget = QWidget()
        layout = QVBoxLayout(org_widget)
        
        # Strategy selection
        strategy_group = QGroupBox("Organization Strategy")
        strategy_layout = QVBoxLayout(strategy_group)
        
        self.strategy_combo = QComboBox()
        for strategy in OrganizationStrategy:
            self.strategy_combo.addItem(strategy.value.replace('_', ' ').title(), strategy)
        strategy_layout.addWidget(QLabel("Select Strategy:"))
        strategy_layout.addWidget(self.strategy_combo)
        
        layout.addWidget(strategy_group)
        
        # Preview section
        preview_group = QGroupBox("Organization Preview")
        preview_layout = QVBoxLayout(preview_group)
        
        self.preview_table = QTableWidget()
        self.preview_table.setColumnCount(3)
        self.preview_table.setHorizontalHeaderLabels(["Source", "Destination", "Type"])
        preview_layout.addWidget(self.preview_table)
        
        layout.addWidget(preview_group)
        
        # Action buttons
        action_layout = QHBoxLayout()
        
        self.preview_btn = QPushButton("Generate Preview")
        self.preview_btn.clicked.connect(self.generate_preview)
        action_layout.addWidget(self.preview_btn)
        
        self.execute_btn = QPushButton("Execute Organization")
        self.execute_btn.clicked.connect(self.execute_organization)
        self.execute_btn.setEnabled(False)
        action_layout.addWidget(self.execute_btn)
        
        layout.addLayout(action_layout)
        
        # Add tab
        self.tab_widget.addTab(org_widget, "Organization")
    
    def create_settings_tab(self):
        """Create the settings tab"""
        settings_widget = QWidget()
        layout = QVBoxLayout(settings_widget)
        
        # General settings
        general_group = QGroupBox("General Settings")
        general_layout = QVBoxLayout(general_group)
        
        self.backup_checkbox = QCheckBox("Create backups before operations")
        self.backup_checkbox.setChecked(self.config.create_backups)
        self.backup_checkbox.toggled.connect(self.update_backup_setting)
        general_layout.addWidget(self.backup_checkbox)
        
        self.confirm_checkbox = QCheckBox("Confirm operations")
        self.confirm_checkbox.setChecked(self.config.confirm_operations)
        self.confirm_checkbox.toggled.connect(self.update_confirm_setting)
        general_layout.addWidget(self.confirm_checkbox)
        
        layout.addWidget(general_group)
        
        # Analysis settings
        analysis_group = QGroupBox("Analysis Settings")
        analysis_layout = QVBoxLayout(analysis_group)
        
        # Max files setting
        max_files_layout = QHBoxLayout()
        max_files_layout.addWidget(QLabel("Max files per analysis:"))
        self.max_files_edit = QLineEdit(str(self.config.max_files_per_analysis))
        max_files_layout.addWidget(self.max_files_edit)
        analysis_layout.addLayout(max_files_layout)
        
        layout.addWidget(analysis_group)
        
        # Add tab
        self.tab_widget.addTab(settings_widget, "Settings")
    
    def browse_directory(self):
        """Browse for directory to analyze"""
        directory = QFileDialog.getExistingDirectory(
            self, "Select Directory to Analyze", str(Path.home())
        )
        if directory:
            self.dir_edit.setText(directory)
    
    def start_analysis(self):
        """Start the analysis process"""
        directory = self.dir_edit.text().strip()
        if not directory:
            QMessageBox.warning(self, "Warning", "Please select a directory to analyze.")
            return
        
        if not Path(directory).exists():
            QMessageBox.warning(self, "Warning", "Selected directory does not exist.")
            return
        
        # Disable UI during analysis
        self.analyze_btn.setEnabled(False)
        self.browse_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate progress
        self.progress_label.setText("Starting analysis...")
        
        # Start analysis worker
        self.analysis_worker = AnalysisWorker(Path(directory))
        self.analysis_worker.progress.connect(self.update_analysis_progress)
        self.analysis_worker.finished.connect(self.analysis_completed)
        self.analysis_worker.error.connect(self.analysis_error)
        self.analysis_worker.start()
    
    def update_analysis_progress(self, files_processed: int, dirs_processed: int):
        """Update analysis progress"""
        self.progress_label.setText(f"Processed {files_processed} files from {dirs_processed} directories...")
    
    def analysis_completed(self, result):
        """Handle analysis completion"""
        self.analysis_result = result
        
        # Update UI
        self.analyze_btn.setEnabled(True)
        self.browse_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.progress_label.setText("Analysis completed!")
        
        # Display results
        self.display_analysis_results(result)
        
        # Enable organization tab
        self.preview_btn.setEnabled(True)
        
        self.statusBar().showMessage(f"Analysis completed: {result.total_files} files analyzed")
    
    def analysis_error(self, error_message: str):
        """Handle analysis error"""
        self.analyze_btn.setEnabled(True)
        self.browse_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.progress_label.setText("Analysis failed!")
        
        QMessageBox.critical(self, "Analysis Error", f"Analysis failed: {error_message}")
        self.statusBar().showMessage("Analysis failed")
    
    def display_analysis_results(self, result):
        """Display analysis results"""
        # Update statistics
        stats_text = f"""
Total Files: {result.total_files:,}
Total Size: {self.format_size(result.total_size)}
Work Style: {result.user_profile.work_style.value.title()}
Patterns Found: {len(result.patterns)}
Recommendations: {len(result.recommendations)}

File Types:
"""
        for file_type, count in result.file_types.items():
            stats_text += f"  {file_type}: {count:,} files\n"
        
        if result.patterns:
            stats_text += "\nPatterns:\n"
            for pattern in result.patterns:
                stats_text += f"  {pattern.pattern_type}: {pattern.frequency} files (confidence: {pattern.confidence:.2f})\n"
        
        self.stats_text.setPlainText(stats_text)
        
        # Update file tree (simplified)
        self.file_tree.clear()
        # In a real implementation, you'd populate this with actual file structure
    
    def generate_preview(self):
        """Generate organization preview"""
        if not self.analysis_result:
            QMessageBox.warning(self, "Warning", "Please run analysis first.")
            return
        
        selected_strategy = self.strategy_combo.currentData()
        
        # Find the recommendation for the selected strategy
        recommendation = None
        for rec in self.analysis_result.recommendations:
            if rec.strategy == selected_strategy:
                recommendation = rec
                break
        
        if not recommendation:
            QMessageBox.warning(self, "Warning", f"No recommendation found for strategy: {selected_strategy.value}")
            return
        
        # Display preview in table
        self.preview_table.setRowCount(len(recommendation.file_moves))
        
        for i, move in enumerate(recommendation.file_moves):
            source_path = Path(move['from'])
            target_path = Path(move['to'])
            
            self.preview_table.setItem(i, 0, QTableWidgetItem(source_path.name))
            self.preview_table.setItem(i, 1, QTableWidgetItem(str(target_path)))
            self.preview_table.setItem(i, 2, QTableWidgetItem(source_path.suffix))
        
        self.preview_table.resizeColumnsToContents()
        
        # Enable execute button
        self.execute_btn.setEnabled(True)
        
        self.statusBar().showMessage(f"Preview generated: {len(recommendation.file_moves)} files to move")
    
    def execute_organization(self):
        """Execute the file organization"""
        if not self.analysis_result:
            return
        
        # Confirm execution
        if self.config.confirm_operations:
            reply = QMessageBox.question(
                self, "Confirm Organization",
                "Are you sure you want to proceed with file organization? This will move files on your filesystem.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
        
        selected_strategy = self.strategy_combo.currentData()
        
        # Find the recommendation
        recommendation = None
        for rec in self.analysis_result.recommendations:
            if rec.strategy == selected_strategy:
                recommendation = rec
                break
        
        if not recommendation:
            return
        
        # Convert moves to operations
        operations = []
        for move in recommendation.file_moves:
            operations.append({
                'operation_type': 'move',
                'source_path': Path(move['from']),
                'target_path': Path(move['to'])
            })
        
        # Start organization worker
        self.org_worker = OrganizationWorker(operations)
        self.org_worker.progress.connect(self.update_org_progress)
        self.org_worker.finished.connect(self.organization_completed)
        self.org_worker.error.connect(self.organization_error)
        self.org_worker.start()
        
        # Update UI
        self.execute_btn.setEnabled(False)
        self.preview_btn.setEnabled(False)
        self.statusBar().showMessage("Executing file organization...")
    
    def update_org_progress(self, current: int, total: int):
        """Update organization progress"""
        self.statusBar().showMessage(f"Organizing files: {current}/{total}")
    
    def organization_completed(self, results):
        """Handle organization completion"""
        successful = sum(1 for r in results if r['success'])
        failed = len(results) - successful
        
        self.execute_btn.setEnabled(True)
        self.preview_btn.setEnabled(True)
        
        message = f"Organization completed! {successful} successful, {failed} failed."
        self.statusBar().showMessage(message)
        
        if failed > 0:
            QMessageBox.warning(self, "Organization Complete", 
                              f"Organization completed with {failed} failures.\nCheck logs for details.")
        else:
            QMessageBox.information(self, "Organization Complete", 
                                  f"Successfully organized {successful} files!")
    
    def organization_error(self, error_message: str):
        """Handle organization error"""
        self.execute_btn.setEnabled(True)
        self.preview_btn.setEnabled(True)
        
        QMessageBox.critical(self, "Organization Error", f"Organization failed: {error_message}")
        self.statusBar().showMessage("Organization failed")
    
    def update_backup_setting(self, enabled: bool):
        """Update backup setting"""
        self.config.create_backups = enabled
        self.config.save()
    
    def update_confirm_setting(self, enabled: bool):
        """Update confirm setting"""
        self.config.confirm_operations = enabled
        self.config.save()
    
    def format_size(self, size_bytes: int) -> str:
        """Format size in bytes to human readable format"""
        if size_bytes == 0:
            return "0 B"
        
        size_names = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        
        return f"{size_bytes:.1f} {size_names[i]}"


def main():
    """Main entry point for GUI"""
    app = QApplication(sys.argv)
    app.setApplicationName("FileRAGManager")
    app.setApplicationVersion("0.1.0")
    
    # Set application style
    app.setStyle('Fusion')
    
    # Create and show main window
    window = FileRAGManagerGUI()
    window.show()
    
    # Start event loop
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
