"""
Core file analyzer for FileRAGManager
"""

from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import json
import pickle

from .models import (
    FileInfo, FilePattern, UserProfile, UserWorkStyle, 
    OrganizationStrategy, AnalysisResult, OrganizationProposal
)
from .config import get_config
from ..ai_model.pattern_learner import PatternLearner
from ..fs_engine.scanner import FileScanner
from loguru import logger


class FileAnalyzer:
    """
    Core analyzer that coordinates AI model and filesystem scanning
    """
    
    def __init__(self):
        self.config = get_config()
        self.pattern_learner = PatternLearner()
        self.file_scanner = FileScanner()
        
    def analyze_directory(self, root_path: Path, progress_callback=None) -> AnalysisResult:
        """
        Analyze a directory and generate organization recommendations
        
        Args:
            root_path: Directory to analyze
            progress_callback: Optional progress callback
            
        Returns:
            AnalysisResult with recommendations
        """
        logger.info(f"Starting analysis of directory: {root_path}")
        
        # Step 1: Scan filesystem
        logger.info("Step 1: Scanning filesystem...")
        files = self.file_scanner.scan_directory(root_path, progress_callback)
        
        if not files:
            logger.warning("No files found for analysis")
            return self._create_empty_result()
        
        # Step 2: Learn patterns
        logger.info("Step 2: Learning file patterns...")
        patterns = self.pattern_learner.learn_patterns(files)
        
        # Step 3: Detect user work style
        logger.info("Step 3: Detecting user work style...")
        work_style = self.pattern_learner.detect_work_style(files, patterns)
        
        # Step 4: Create user profile
        logger.info("Step 4: Creating user profile...")
        user_profile = self._create_user_profile(files, patterns, work_style)
        
        # Step 5: Generate organization proposals
        logger.info("Step 5: Generating organization proposals...")
        proposals = self._generate_proposals(files, patterns, user_profile)
        
        # Step 6: Create analysis result
        logger.info("Step 6: Compiling analysis result...")
        result = AnalysisResult(
            total_files=len(files),
            total_size=sum(f.size for f in files),
            file_types=self._count_file_types(files),
            patterns=patterns,
            user_profile=user_profile,
            recommendations=proposals,
            analysis_time=datetime.now()
        )
        
        # Step 7: Save analysis result
        self._save_analysis_result(result, root_path)
        
        logger.info(f"Analysis completed. Found {len(patterns)} patterns and generated {len(proposals)} proposals")
        
        return result
    
    def _create_empty_result(self) -> AnalysisResult:
        """Create an empty analysis result"""
        empty_profile = UserProfile(
            work_style=UserWorkStyle.HYBRID,
            preferred_strategies=[],
            file_patterns={}
        )
        
        return AnalysisResult(
            total_files=0,
            total_size=0,
            file_types={},
            patterns=[],
            user_profile=empty_profile,
            recommendations=[],
            analysis_time=datetime.now()
        )
    
    def _create_user_profile(self, files: List[FileInfo], patterns: List[FilePattern], 
                           work_style: UserWorkStyle) -> UserProfile:
        """Create a user profile from analysis data"""
        
        # Convert patterns to dictionary
        pattern_dict = {pattern.pattern_type: pattern for pattern in patterns}
        
        # Determine preferred strategies based on work style
        preferred_strategies = self._get_preferred_strategies(work_style, patterns)
        
        return UserProfile(
            work_style=work_style,
            preferred_strategies=preferred_strategies,
            file_patterns=pattern_dict
        )
    
    def _get_preferred_strategies(self, work_style: UserWorkStyle, 
                                patterns: List[FilePattern]) -> List[OrganizationStrategy]:
        """Get preferred organization strategies based on work style and patterns"""
        
        strategies = []
        
        if work_style == UserWorkStyle.ENGINEER:
            strategies = [
                OrganizationStrategy.BY_PROJECT,
                OrganizationStrategy.BY_TYPE,
                OrganizationStrategy.HYBRID
            ]
        elif work_style == UserWorkStyle.WRITER:
            strategies = [
                OrganizationStrategy.BY_TOPIC,
                OrganizationStrategy.BY_DATE,
                OrganizationStrategy.BY_TYPE
            ]
        elif work_style == UserWorkStyle.DESIGNER:
            strategies = [
                OrganizationStrategy.BY_PROJECT,
                OrganizationStrategy.BY_TYPE,
                OrganizationStrategy.BY_ACTIVITY
            ]
        elif work_style == UserWorkStyle.RESEARCHER:
            strategies = [
                OrganizationStrategy.BY_TOPIC,
                OrganizationStrategy.BY_DATE,
                OrganizationStrategy.BY_PROJECT
            ]
        else:  # HYBRID
            strategies = [
                OrganizationStrategy.HYBRID,
                OrganizationStrategy.BY_PROJECT,
                OrganizationStrategy.BY_TOPIC,
                OrganizationStrategy.BY_TYPE
            ]
        
        return strategies
    
    def _generate_proposals(self, files: List[FileInfo], patterns: List[FilePattern],
                          user_profile: UserProfile) -> List[OrganizationProposal]:
        """Generate organization proposals"""
        
        proposals = []
        
        # Generate proposals for each preferred strategy
        for strategy in user_profile.preferred_strategies:
            proposal = self._create_proposal(files, patterns, strategy, user_profile)
            if proposal:
                proposals.append(proposal)
        
        # Sort proposals by confidence
        proposals.sort(key=lambda p: p.confidence, reverse=True)
        
        return proposals
    
    def _create_proposal(self, files: List[FileInfo], patterns: List[FilePattern],
                        strategy: OrganizationStrategy, user_profile: UserProfile) -> Optional[OrganizationProposal]:
        """Create a specific organization proposal"""
        
        if strategy == OrganizationStrategy.BY_PROJECT:
            return self._create_project_based_proposal(files, patterns, user_profile)
        elif strategy == OrganizationStrategy.BY_TYPE:
            return self._create_type_based_proposal(files, patterns, user_profile)
        elif strategy == OrganizationStrategy.BY_DATE:
            return self._create_date_based_proposal(files, patterns, user_profile)
        elif strategy == OrganizationStrategy.BY_TOPIC:
            return self._create_topic_based_proposal(files, patterns, user_profile)
        elif strategy == OrganizationStrategy.BY_ACTIVITY:
            return self._create_activity_based_proposal(files, patterns, user_profile)
        elif strategy == OrganizationStrategy.HYBRID:
            return self._create_hybrid_proposal(files, patterns, user_profile)
        
        return None
    
    def _create_project_based_proposal(self, files: List[FileInfo], patterns: List[FilePattern],
                                     user_profile: UserProfile) -> OrganizationProposal:
        """Create project-based organization proposal"""
        
        # Group files by project (based on directory structure and patterns)
        project_groups = self._group_files_by_project(files)
        
        # Create file moves
        file_moves = []
        for project_name, project_files in project_groups.items():
            project_dir = f"Projects/{project_name}"
            for file_info in project_files:
                new_path = f"{project_dir}/{file_info.name}"
                file_moves.append({
                    'from': str(file_info.path),
                    'to': new_path
                })
        
        # Calculate confidence based on project clarity
        confidence = min(1.0, len(project_groups) / 10.0)
        
        return OrganizationProposal(
            strategy=OrganizationStrategy.BY_PROJECT,
            description="Organize files by project, grouping related files together",
            confidence=confidence,
            file_moves=file_moves,
            estimated_impact={
                'projects_created': len(project_groups),
                'files_moved': len(file_moves),
                'estimated_time': len(file_moves) * 0.1  # 0.1 seconds per file
            }
        )
    
    def _create_type_based_proposal(self, files: List[FileInfo], patterns: List[FilePattern],
                                  user_profile: UserProfile) -> OrganizationProposal:
        """Create type-based organization proposal"""
        
        # Group files by type
        type_groups = {}
        for file_info in files:
            file_type = file_info.file_type.value
            if file_type not in type_groups:
                type_groups[file_type] = []
            type_groups[file_type].append(file_info)
        
        # Create file moves
        file_moves = []
        for file_type, type_files in type_groups.items():
            type_dir = f"Files/{file_type.title()}"
            for file_info in type_files:
                new_path = f"{type_dir}/{file_info.name}"
                file_moves.append({
                    'from': str(file_info.path),
                    'to': new_path
                })
        
        confidence = min(1.0, len(type_groups) / 5.0)
        
        return OrganizationProposal(
            strategy=OrganizationStrategy.BY_TYPE,
            description="Organize files by type (code, documents, images, etc.)",
            confidence=confidence,
            file_moves=file_moves,
            estimated_impact={
                'type_categories': len(type_groups),
                'files_moved': len(file_moves),
                'estimated_time': len(file_moves) * 0.1
            }
        )
    
    def _create_date_based_proposal(self, files: List[FileInfo], patterns: List[FilePattern],
                                  user_profile: UserProfile) -> OrganizationProposal:
        """Create date-based organization proposal"""
        
        # Group files by year and month
        date_groups = {}
        for file_info in files:
            year = file_info.modified_time.year
            month = file_info.modified_time.month
            date_key = f"{year}-{month:02d}"
            
            if date_key not in date_groups:
                date_groups[date_key] = []
            date_groups[date_key].append(file_info)
        
        # Create file moves
        file_moves = []
        for date_key, date_files in date_groups.items():
            date_dir = f"Files/{date_key}"
            for file_info in date_files:
                new_path = f"{date_dir}/{file_info.name}"
                file_moves.append({
                    'from': str(file_info.path),
                    'to': new_path
                })
        
        confidence = min(1.0, len(date_groups) / 12.0)  # Normalize by months
        
        return OrganizationProposal(
            strategy=OrganizationStrategy.BY_DATE,
            description="Organize files by creation/modification date",
            confidence=confidence,
            file_moves=file_moves,
            estimated_impact={
                'date_periods': len(date_groups),
                'files_moved': len(file_moves),
                'estimated_time': len(file_moves) * 0.1
            }
        )
    
    def _create_topic_based_proposal(self, files: List[FileInfo], patterns: List[FilePattern],
                                   user_profile: UserProfile) -> OrganizationProposal:
        """Create topic-based organization proposal"""
        
        # Use AI to group files by topic
        topic_groups = self._group_files_by_topic(files)
        
        # Create file moves
        file_moves = []
        for topic, topic_files in topic_groups.items():
            topic_dir = f"Topics/{topic}"
            for file_info in topic_files:
                new_path = f"{topic_dir}/{file_info.name}"
                file_moves.append({
                    'from': str(file_info.path),
                    'to': new_path
                })
        
        confidence = min(1.0, len(topic_groups) / 8.0)
        
        return OrganizationProposal(
            strategy=OrganizationStrategy.BY_TOPIC,
            description="Organize files by topic using AI analysis",
            confidence=confidence,
            file_moves=file_moves,
            estimated_impact={
                'topics': len(topic_groups),
                'files_moved': len(file_moves),
                'estimated_time': len(file_moves) * 0.1
            }
        )
    
    def _create_activity_based_proposal(self, files: List[FileInfo], patterns: List[FilePattern],
                                      user_profile: UserProfile) -> OrganizationProposal:
        """Create activity-based organization proposal"""
        
        # Group files by activity level (recent, active, archive)
        activity_groups = self._group_files_by_activity(files)
        
        # Create file moves
        file_moves = []
        for activity, activity_files in activity_groups.items():
            activity_dir = f"Activity/{activity.title()}"
            for file_info in activity_files:
                new_path = f"{activity_dir}/{file_info.name}"
                file_moves.append({
                    'from': str(file_info.path),
                    'to': new_path
                })
        
        confidence = 0.8  # Activity-based is usually reliable
        
        return OrganizationProposal(
            strategy=OrganizationStrategy.BY_ACTIVITY,
            description="Organize files by activity level (recent, active, archive)",
            confidence=confidence,
            file_moves=file_moves,
            estimated_impact={
                'activity_levels': len(activity_groups),
                'files_moved': len(file_moves),
                'estimated_time': len(file_moves) * 0.1
            }
        )
    
    def _create_hybrid_proposal(self, files: List[FileInfo], patterns: List[FilePattern],
                              user_profile: UserProfile) -> OrganizationProposal:
        """Create hybrid organization proposal"""
        
        # Combine multiple strategies
        project_proposal = self._create_project_based_proposal(files, patterns, user_profile)
        type_proposal = self._create_type_based_proposal(files, patterns, user_profile)
        
        # Create hybrid structure
        file_moves = []
        for move in project_proposal.file_moves:
            # Modify to include type information
            file_path = Path(move['from'])
            file_info = next((f for f in files if f.path == file_path), None)
            if file_info:
                new_path = f"Projects/{move['to'].split('/')[1]}/{file_info.file_type.value}/{file_info.name}"
                file_moves.append({
                    'from': move['from'],
                    'to': new_path
                })
        
        confidence = (project_proposal.confidence + type_proposal.confidence) / 2
        
        return OrganizationProposal(
            strategy=OrganizationStrategy.HYBRID,
            description="Organize files by project and type combination",
            confidence=confidence,
            file_moves=file_moves,
            estimated_impact={
                'projects': len(set(move['to'].split('/')[1] for move in file_moves)),
                'files_moved': len(file_moves),
                'estimated_time': len(file_moves) * 0.1
            }
        )
    
    def _group_files_by_project(self, files: List[FileInfo]) -> Dict[str, List[FileInfo]]:
        """Group files by project based on directory structure"""
        project_groups = {}
        
        for file_info in files:
            # Extract project name from path
            path_parts = file_info.path.parts
            if len(path_parts) >= 2:
                # Use the second level directory as project name
                project_name = path_parts[1]
            else:
                project_name = "Misc"
            
            if project_name not in project_groups:
                project_groups[project_name] = []
            project_groups[project_name].append(file_info)
        
        return project_groups
    
    def _group_files_by_topic(self, files: List[FileInfo]) -> Dict[str, List[FileInfo]]:
        """Group files by topic using AI analysis"""
        # This is a simplified version - in practice, you'd use more sophisticated NLP
        topic_groups = {}
        
        for file_info in files:
            # Simple topic detection based on file name and path
            text = f"{file_info.name} {' '.join(file_info.path.parts)}".lower()
            
            if any(word in text for word in ['work', 'job', 'career']):
                topic = "Work"
            elif any(word in text for word in ['personal', 'family', 'home']):
                topic = "Personal"
            elif any(word in text for word in ['study', 'learn', 'education']):
                topic = "Education"
            elif any(word in text for word in ['project', 'code', 'development']):
                topic = "Development"
            else:
                topic = "Other"
            
            if topic not in topic_groups:
                topic_groups[topic] = []
            topic_groups[topic].append(file_info)
        
        return topic_groups
    
    def _group_files_by_activity(self, files: List[FileInfo]) -> Dict[str, List[FileInfo]]:
        """Group files by activity level"""
        activity_groups = {
            'recent': [],
            'active': [],
            'archive': []
        }
        
        now = datetime.now()
        
        for file_info in files:
            days_since_access = (now - file_info.accessed_time).days
            
            if days_since_access <= 7:
                activity_groups['recent'].append(file_info)
            elif days_since_access <= 30:
                activity_groups['active'].append(file_info)
            else:
                activity_groups['archive'].append(file_info)
        
        return activity_groups
    
    def _count_file_types(self, files: List[FileInfo]) -> Dict[str, int]:
        """Count files by type"""
        type_counts = {}
        for file_info in files:
            file_type = file_info.file_type.value
            type_counts[file_type] = type_counts.get(file_type, 0) + 1
        return type_counts
    
    def _save_analysis_result(self, result: AnalysisResult, root_path: Path):
        """Save analysis result to disk"""
        try:
            # Create analysis directory
            analysis_dir = self.config.data_dir / 'analysis'
            analysis_dir.mkdir(parents=True, exist_ok=True)
            
            # Save as JSON
            result_file = analysis_dir / f"analysis_{root_path.name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            # Convert to serializable format
            result_dict = {
                'total_files': result.total_files,
                'total_size': result.total_size,
                'file_types': {k.value: v for k, v in result.file_types.items()},
                'patterns': [
                    {
                        'pattern_type': p.pattern_type,
                        'frequency': p.frequency,
                        'confidence': p.confidence,
                        'examples': p.examples,
                        'metadata': p.metadata
                    }
                    for p in result.patterns
                ],
                'user_profile': {
                    'work_style': result.user_profile.work_style.value,
                    'preferred_strategies': [s.value for s in result.user_profile.preferred_strategies],
                    'created_time': result.user_profile.created_time.isoformat(),
                    'last_updated': result.user_profile.last_updated.isoformat()
                },
                'recommendations': [
                    {
                        'strategy': r.strategy.value,
                        'description': r.description,
                        'confidence': r.confidence,
                        'file_moves': r.file_moves,
                        'estimated_impact': r.estimated_impact
                    }
                    for r in result.recommendations
                ],
                'analysis_time': result.analysis_time.isoformat()
            }
            
            with open(result_file, 'w', encoding='utf-8') as f:
                json.dump(result_dict, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Analysis result saved to {result_file}")
            
        except Exception as e:
            logger.error(f"Failed to save analysis result: {e}")
    
    def load_analysis_result(self, result_file: Path) -> Optional[AnalysisResult]:
        """Load analysis result from disk"""
        try:
            with open(result_file, 'r', encoding='utf-8') as f:
                result_dict = json.load(f)
            
            # Reconstruct AnalysisResult object
            # This is a simplified reconstruction - you'd need more complex logic
            # to fully reconstruct all objects
            
            logger.info(f"Analysis result loaded from {result_file}")
            return None  # Placeholder - implement full reconstruction
            
        except Exception as e:
            logger.error(f"Failed to load analysis result: {e}")
            return None
