"""
Pattern learning AI model for FileRAGManager
"""

import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Tuple, Any, Optional
from datetime import datetime, timedelta
from collections import defaultdict, Counter
import pickle
import json

from sklearn.cluster import KMeans, DBSCAN
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
import torch
from sentence_transformers import SentenceTransformer

from ..core.models import FileInfo, FilePattern, UserProfile, UserWorkStyle
from ..core.config import get_config
from loguru import logger


class PatternLearner:
    """
    AI model that learns file usage patterns from user behavior
    """
    
    def __init__(self, model_path: Optional[Path] = None):
        self.config = get_config()
        self.model_path = model_path or self.config.get_model_path()
        self.model_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize models
        self.embedding_model = None
        self.clustering_model = None
        self.vectorizer = None
        self.scaler = None
        
        # Load or initialize models
        self._load_models()
    
    def _load_models(self):
        """Load pre-trained models or initialize new ones"""
        try:
            # Load embedding model
            embedding_path = self.model_path / 'embedding_model'
            if embedding_path.exists():
                self.embedding_model = SentenceTransformer(str(embedding_path))
                logger.info("Loaded pre-trained embedding model")
            else:
                self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
                self.embedding_model.save(str(embedding_path))
                logger.info("Initialized new embedding model")
            
            # Load clustering model
            clustering_path = self.model_path / 'clustering_model.pkl'
            if clustering_path.exists():
                with open(clustering_path, 'rb') as f:
                    self.clustering_model = pickle.load(f)
                logger.info("Loaded pre-trained clustering model")
            else:
                self.clustering_model = KMeans(n_clusters=5, random_state=42)
            
            # Load vectorizer
            vectorizer_path = self.model_path / 'vectorizer.pkl'
            if vectorizer_path.exists():
                with open(vectorizer_path, 'rb') as f:
                    self.vectorizer = pickle.load(f)
                logger.info("Loaded pre-trained vectorizer")
            else:
                self.vectorizer = TfidfVectorizer(
                    max_features=1000,
                    stop_words='english',
                    ngram_range=(1, 2)
                )
            
            # Load scaler
            scaler_path = self.model_path / 'scaler.pkl'
            if scaler_path.exists():
                with open(scaler_path, 'rb') as f:
                    self.scaler = pickle.load(f)
                logger.info("Loaded pre-trained scaler")
            else:
                self.scaler = StandardScaler()
                
        except Exception as e:
            logger.error(f"Failed to load models: {e}")
            self._initialize_models()
    
    def _initialize_models(self):
        """Initialize new models"""
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.clustering_model = KMeans(n_clusters=5, random_state=42)
        self.vectorizer = TfidfVectorizer(
            max_features=1000,
            stop_words='english',
            ngram_range=(1, 2)
        )
        self.scaler = StandardScaler()
    
    def _save_models(self):
        """Save trained models"""
        try:
            # Save embedding model
            embedding_path = self.model_path / 'embedding_model'
            self.embedding_model.save(str(embedding_path))
            
            # Save clustering model
            clustering_path = self.model_path / 'clustering_model.pkl'
            with open(clustering_path, 'wb') as f:
                pickle.dump(self.clustering_model, f)
            
            # Save vectorizer
            vectorizer_path = self.model_path / 'vectorizer.pkl'
            with open(vectorizer_path, 'wb') as f:
                pickle.dump(self.vectorizer, f)
            
            # Save scaler
            scaler_path = self.model_path / 'scaler.pkl'
            with open(scaler_path, 'wb') as f:
                pickle.dump(self.scaler, f)
                
            logger.info("Models saved successfully")
            
        except Exception as e:
            logger.error(f"Failed to save models: {e}")
    
    def extract_features(self, files: List[FileInfo]) -> np.ndarray:
        """Extract features from file information"""
        features = []
        
        for file_info in files:
            # Basic features
            file_feature = {
                'size_log': np.log10(max(file_info.size, 1)),
                'extension': file_info.extension.lower(),
                'file_type': file_info.file_type.value,
                'depth': len(file_info.path.parts),
                'is_code': int(file_info.is_code_file),
                'is_document': int(file_info.is_document),
                'days_since_modified': (datetime.now() - file_info.modified_time).days,
                'days_since_accessed': (datetime.now() - file_info.accessed_time).days,
            }
            
            # Text features for file names and paths
            text_content = f"{file_info.name} {' '.join(file_info.path.parts)}"
            file_feature['text_content'] = text_content
            
            features.append(file_feature)
        
        return features
    
    def create_embeddings(self, text_data: List[str]) -> np.ndarray:
        """Create embeddings for text data"""
        try:
            embeddings = self.embedding_model.encode(
                text_data,
                batch_size=self.config.batch_size,
                show_progress_bar=True
            )
            return embeddings
        except Exception as e:
            logger.error(f"Failed to create embeddings: {e}")
            # Fallback to simple TF-IDF
            return self.vectorizer.fit_transform(text_data).toarray()
    
    def learn_patterns(self, files: List[FileInfo]) -> List[FilePattern]:
        """Learn patterns from file information"""
        if not files:
            return []
        
        logger.info(f"Learning patterns from {len(files)} files")
        
        # Extract features
        features = self.extract_features(files)
        
        # Create text embeddings
        text_data = [f['text_content'] for f in features]
        embeddings = self.create_embeddings(text_data)
        
        # Prepare numerical features
        numerical_features = []
        for feature in features:
            numerical_feature = [
                feature['size_log'],
                feature['depth'],
                feature['is_code'],
                feature['is_document'],
                feature['days_since_modified'],
                feature['days_since_accessed']
            ]
            numerical_features.append(numerical_feature)
        
        numerical_features = np.array(numerical_features)
        
        # Scale numerical features
        numerical_features_scaled = self.scaler.fit_transform(numerical_features)
        
        # Combine features
        combined_features = np.hstack([embeddings, numerical_features_scaled])
        
        # Perform clustering
        clusters = self.clustering_model.fit_predict(combined_features)
        
        # Analyze patterns
        patterns = self._analyze_clusters(files, clusters, features)
        
        # Save models
        self._save_models()
        
        return patterns
    
    def _analyze_clusters(self, files: List[FileInfo], clusters: np.ndarray, features: List[Dict]) -> List[FilePattern]:
        """Analyze clusters to extract patterns"""
        patterns = []
        
        for cluster_id in np.unique(clusters):
            cluster_indices = np.where(clusters == cluster_id)[0]
            cluster_files = [files[i] for i in cluster_indices]
            cluster_features = [features[i] for i in cluster_indices]
            
            # Analyze cluster characteristics
            pattern = self._extract_cluster_pattern(cluster_files, cluster_features, cluster_id)
            patterns.append(pattern)
        
        return patterns
    
    def _extract_cluster_pattern(self, files: List[FileInfo], features: List[Dict], cluster_id: int) -> FilePattern:
        """Extract pattern information from a cluster"""
        
        # Count file types
        file_types = Counter(f.file_type for f in files)
        dominant_type = file_types.most_common(1)[0][0]
        
        # Count extensions
        extensions = Counter(f.extension.lower() for f in files)
        common_extensions = [ext for ext, count in extensions.most_common(5)]
        
        # Analyze sizes
        sizes = [f.size for f in files]
        avg_size = np.mean(sizes)
        size_std = np.std(sizes)
        
        # Analyze access patterns
        access_days = [f['days_since_accessed'] for f in features]
        recent_access = sum(1 for days in access_days if days <= 7)
        
        # Determine pattern type
        if dominant_type.value == 'code':
            pattern_type = "code_project"
        elif dominant_type.value == 'document':
            pattern_type = "document_collection"
        elif avg_size > 10 * 1024 * 1024:  # 10MB
            pattern_type = "media_collection"
        elif recent_access > len(files) * 0.5:
            pattern_type = "active_workspace"
        else:
            pattern_type = "archive"
        
        # Calculate confidence based on cluster homogeneity
        confidence = min(1.0, len(files) / 10.0)  # More files = higher confidence
        
        # Get example files
        examples = [f.name for f in files[:5]]
        
        # Create metadata
        metadata = {
            'cluster_id': cluster_id,
            'file_count': len(files),
            'dominant_type': dominant_type.value,
            'common_extensions': common_extensions,
            'avg_size': avg_size,
            'size_std': size_std,
            'recent_access_count': recent_access,
            'total_size': sum(sizes)
        }
        
        return FilePattern(
            pattern_type=pattern_type,
            frequency=len(files),
            confidence=confidence,
            examples=examples,
            metadata=metadata
        )
    
    def detect_work_style(self, files: List[FileInfo], patterns: List[FilePattern]) -> UserWorkStyle:
        """Detect user work style based on file patterns"""
        
        # Count file types
        file_types = Counter(f.file_type for f in files)
        
        # Count code files
        code_files = sum(1 for f in files if f.is_code_file)
        total_files = len(files)
        
        # Analyze patterns
        code_patterns = sum(1 for p in patterns if 'code' in p.pattern_type)
        doc_patterns = sum(1 for p in patterns if 'document' in p.pattern_type)
        
        # Calculate scores
        code_score = (code_files / total_files) * 0.6 + (code_patterns / len(patterns)) * 0.4
        doc_score = (file_types.get('document', 0) / total_files) * 0.6 + (doc_patterns / len(patterns)) * 0.4
        
        # Determine work style
        if code_score > 0.5 and doc_score > 0.3:
            return UserWorkStyle.HYBRID
        elif code_score > 0.5:
            return UserWorkStyle.ENGINEER
        elif doc_score > 0.5:
            return UserWorkStyle.WRITER
        else:
            # Analyze other patterns
            media_count = file_types.get('image', 0) + file_types.get('video', 0)
            if media_count > total_files * 0.3:
                return UserWorkStyle.DESIGNER
            else:
                return UserWorkStyle.RESEARCHER
    
    def predict_usage_patterns(self, files: List[FileInfo]) -> Dict[str, float]:
        """Predict future usage patterns"""
        if not files:
            return {}
        
        # Simple prediction based on recent access patterns
        recent_files = [f for f in files if (datetime.now() - f.accessed_time).days <= 30]
        
        predictions = {}
        for file_info in recent_files:
            # Predict based on file type and recent access
            access_days = (datetime.now() - file_info.accessed_time).days
            if access_days <= 7:
                probability = 0.9
            elif access_days <= 30:
                probability = 0.6
            else:
                probability = 0.2
            
            predictions[str(file_info.path)] = probability
        
        return predictions
    
    def get_similar_files(self, target_file: FileInfo, files: List[FileInfo], top_k: int = 5) -> List[Tuple[FileInfo, float]]:
        """Find files similar to the target file"""
        if not files:
            return []
        
        # Create embeddings for all files
        all_files = [target_file] + files
        text_data = [f"{f.name} {' '.join(f.path.parts)}" for f in all_files]
        embeddings = self.create_embeddings(text_data)
        
        # Calculate similarities
        target_embedding = embeddings[0]
        similarities = []
        
        for i, file_info in enumerate(files, 1):
            similarity = np.dot(target_embedding, embeddings[i]) / (
                np.linalg.norm(target_embedding) * np.linalg.norm(embeddings[i])
            )
            similarities.append((file_info, similarity))
        
        # Sort by similarity and return top_k
        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities[:top_k]
