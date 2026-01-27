"""Optimized unified recommendation engine for NextWatch"""

import torch
import numpy as np
import pandas as pd
import json
import logging
from pathlib import Path
from typing import List, Tuple, Dict, Optional, Union
from dataclasses import dataclass

from src.model import MatrixFactorization
from src.models.hybrid_recommender import HybridRecommender
from src.inference.cache import SimpleCache, PrecomputedEmbeddings, cached
from src.performance import timed, get_monitor
from src.config import Config, load_config

logger = logging.getLogger(__name__)


@dataclass
class Recommendation:
    """Recommendation result"""
    movie_id: int
    title: str
    predicted_rating: float
    confidence: float
    genres: List[str]
    explanation: str
    poster_url: Optional[str] = None
    similarity: Optional[float] = None


class RecommenderEngine:
    """
    Unified recommendation engine with caching and optimization.
    
    Supports multiple strategies:
    - Collaborative filtering (Matrix Factorization)
    - Hybrid (Collaborative + Content-based)
    - Trending (Popularity-based fallback)
    """
    
    def __init__(
        self,
        model_path: str,
        config: Optional[Config] = None,
        use_cache: bool = True,
        precompute_embeddings: bool = True
    ):
        """
        Initialize recommender engine.
        
        Args:
            model_path: Path to trained model
            config: Configuration object
            use_cache: Whether to use caching
            precompute_embeddings: Whether to precompute embeddings
        """
        self.config = config or load_config()
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        # Load model
        logger.info(f"Loading model from {model_path}")
        self.model, self.metadata = self._load_model(model_path)
        
        # Setup caching
        self.use_cache = use_cache and self.config.inference.use_cache
        if self.use_cache:
            self.cache = SimpleCache(
                cache_dir=str(self.config.paths.cache_dir),
                ttl=self.config.inference.cache_ttl
            )
            logger.info("Caching enabled")
        
        # Precompute embeddings
        self.embeddings = None
        if precompute_embeddings:
            self._precompute_embeddings()
        
        # Load movie data
        self.movies_df = self._load_movies()
        self.genre_map = self._load_genres()
        
        # Compute trending movies
        self.trending_movies = self._compute_trending()
        
        logger.info("RecommenderEngine initialized successfully")
    
    @timed("load_model")
    def _load_model(self, model_path: str) -> Tuple[torch.nn.Module, Dict]:
        """Load model and metadata"""
        checkpoint = torch.load(model_path, map_location=self.device, weights_only=False)
        
        # Load metadata from separate JSON file
        model_dir = Path(model_path).parent
        metadata_path = model_dir / "metadata.json"
        
        if metadata_path.exists():
            with open(metadata_path, 'r') as f:
                metadata_json = json.load(f)
            
            # Convert user_to_idx and movie_to_idx to proper format
            # The JSON has string keys, convert to int keys
            user_id_map = {int(k): v for k, v in metadata_json.get('user_to_idx', {}).items()}
            movie_id_map = {int(k): v for k, v in metadata_json.get('movie_to_idx', {}).items()}
            
            metadata = {
                'n_users': metadata_json.get('n_users'),
                'n_movies': metadata_json.get('n_movies'),
                'n_genres': metadata_json.get('n_genres', 19),
                'user_id_map': user_id_map,
                'movie_id_map': movie_id_map,
                'min_rating': metadata_json.get('min_rating', 1.0),
                'max_rating': metadata_json.get('max_rating', 5.0)
            }
        else:
            # Fallback to checkpoint metadata (legacy support)
            metadata = {
                'n_users': checkpoint.get('n_users'),
                'n_movies': checkpoint.get('n_movies'),
                'n_genres': checkpoint.get('n_genres', 19),
                'user_id_map': checkpoint.get('user_id_map', {}),
                'movie_id_map': checkpoint.get('movie_id_map', {}),
                'min_rating': checkpoint.get('min_rating', 1.0),
                'max_rating': checkpoint.get('max_rating', 5.0)
            }
        
        # Determine model type
        model_type = self.config.model.type if self.config else 'basic'
        
        # Create model
        if model_type == 'hybrid':
            model = HybridRecommender(
                n_users=metadata['n_users'],
                n_movies=metadata['n_movies'],
                n_genres=metadata['n_genres'],
                embedding_dim=self.config.model.embedding_dim,
                hidden_dims=self.config.model.hidden_dims,
                dropout=self.config.model.dropout
            )
        else:
            model = MatrixFactorization(
                n_users=metadata['n_users'],
                n_movies=metadata['n_movies'],
                embedding_dim=self.config.model.embedding_dim
            )
        
        model.load_state_dict(checkpoint['model_state_dict'])
        model.to(self.device)
        model.eval()
        
        logger.info(f"Loaded {model_type} model with {metadata['n_users']} users, {metadata['n_movies']} movies")
        return model, metadata
    
    @timed("precompute_embeddings")
    def _precompute_embeddings(self):
        """Precompute embeddings for fast similarity search"""
        self.embeddings = PrecomputedEmbeddings(
            embeddings_dir=str(Path(self.config.paths.model_dir) / "embeddings")
        )
        
        # Try to load existing embeddings
        if self.embeddings.load_embeddings():
            self.embeddings.compute_similarity_matrix()
            logger.info("Using precomputed embeddings")
            return
        
        # Compute embeddings
        logger.info("Computing embeddings...")
        with torch.no_grad():
            # Check if it's a hybrid model or basic model
            if hasattr(self.model, 'user_embedding_gmf'):
                # Hybrid model - combine GMF and MLP embeddings
                user_emb_gmf = self.model.user_embedding_gmf.weight.cpu().numpy()
                user_emb_mlp = self.model.user_embedding_mlp.weight.cpu().numpy()
                user_embeddings = np.concatenate([user_emb_gmf, user_emb_mlp], axis=1)
                
                movie_emb_gmf = self.model.movie_embedding_gmf.weight.cpu().numpy()
                movie_emb_mlp = self.model.movie_embedding_mlp.weight.cpu().numpy()
                movie_embeddings = np.concatenate([movie_emb_gmf, movie_emb_mlp], axis=1)
            else:
                # Basic MatrixFactorization model
                user_embeddings = self.model.user_embedding.weight.cpu().numpy()
                movie_embeddings = self.model.movie_embedding.weight.cpu().numpy()
        
        self.embeddings.save_embeddings(user_embeddings, movie_embeddings)
        self.embeddings.load_embeddings()
        self.embeddings.compute_similarity_matrix()
        logger.info("Embeddings precomputed and saved")
    
    def _load_movies(self) -> pd.DataFrame:
        """Load movie data"""
        movies_path = self.config.get_data_path('movies.json')
        if movies_path.exists():
            with open(movies_path, 'r') as f:
                movies_data = json.load(f)
            
            # movies_data is a dict with string keys, convert to list of dicts
            if isinstance(movies_data, dict):
                movies_list = []
                for movie_id_str, movie_info in movies_data.items():
                    movie_dict = movie_info.copy()
                    # Ensure movie_id field exists
                    if 'movie_id' not in movie_dict:
                        movie_dict['movie_id'] = movie_info.get('id', int(movie_id_str))
                    movies_list.append(movie_dict)
                return pd.DataFrame(movies_list)
            else:
                return pd.DataFrame(movies_data)
        
        logger.warning("Movies data not found")
        return pd.DataFrame()
    
    def _load_genres(self) -> Dict:
        """Load genre mapping"""
        genres_path = self.config.get_data_path('movie_genres.json')
        if genres_path.exists():
            with open(genres_path, 'r') as f:
                return json.load(f)
        return {}
    
    def _compute_trending(self, n: int = 100) -> List[int]:
        """Compute trending movies (most popular)"""
        # This is a placeholder - in production, compute from recent ratings
        if not self.movies_df.empty and 'popularity' in self.movies_df.columns:
            trending = self.movies_df.nlargest(n, 'popularity')['movie_id'].tolist()
        else:
            trending = list(range(min(n, self.metadata['n_movies'])))
        
        logger.info(f"Computed {len(trending)} trending movies")
        return trending
    
    def denormalize_rating(self, normalized_rating: float) -> float:
        """Convert normalized rating back to original scale"""
        return (
            normalized_rating * (self.metadata['max_rating'] - self.metadata['min_rating'])
            + self.metadata['min_rating']
        )
    
    @timed("get_recommendations")
    def recommend(
        self,
        user_id: int,
        n: int = 10,
        exclude_rated: bool = True,
        strategy: str = 'auto'
    ) -> List[Recommendation]:
        """
        Get recommendations for a user.
        
        Args:
            user_id: User ID
            n: Number of recommendations
            exclude_rated: Whether to exclude already rated items
            strategy: Recommendation strategy ('auto', 'collaborative', 'trending')
            
        Returns:
            List of Recommendation objects
        """
        # Check cache
        if self.use_cache:
            cache_key = f"rec_{user_id}_{n}_{exclude_rated}_{strategy}"
            cached_result = self.cache.get(cache_key)
            if cached_result is not None:
                return cached_result
        
        # Determine strategy
        if strategy == 'auto':
            # Use collaborative if user exists, otherwise trending
            if user_id in self.metadata['user_id_map'].values():
                strategy = 'collaborative'
            else:
                strategy = 'trending'
                logger.info(f"User {user_id} not found, using trending strategy")
        
        # Get recommendations
        if strategy == 'trending':
            recommendations = self._recommend_trending(n)
        else:
            recommendations = self._recommend_collaborative(user_id, n, exclude_rated)
        
        # Cache result
        if self.use_cache:
            self.cache.set(cache_key, recommendations)
        
        return recommendations
    
    def _recommend_collaborative(
        self,
        user_id: int,
        n: int,
        exclude_rated: bool
    ) -> List[Recommendation]:
        """Collaborative filtering recommendations"""
        # Get user index
        user_idx = None
        for orig_id, idx in self.metadata['user_id_map'].items():
            if orig_id == user_id:
                user_idx = idx
                break
        
        if user_idx is None:
            logger.warning(f"User {user_id} not in training data")
            return self._recommend_trending(n)
        
        # Predict ratings for all movies
        with torch.no_grad():
            user_tensor = torch.tensor([user_idx] * self.metadata['n_movies'], device=self.device)
            movie_tensor = torch.arange(self.metadata['n_movies'], device=self.device)
            
            # Call model with genre_ids=None for hybrid model compatibility
            predictions = self.model(user_tensor, movie_tensor, genre_ids=None).cpu().numpy()
        
        # Get top N
        top_indices = np.argsort(predictions)[::-1][:n * 2]  # Get extra for filtering
        
        recommendations = []
        for idx in top_indices:
            if len(recommendations) >= n:
                break
            
            # Get original movie ID
            movie_id = None
            for orig_id, m_idx in self.metadata['movie_id_map'].items():
                if m_idx == idx:
                    movie_id = orig_id
                    break
            
            if movie_id is None:
                continue
            
            # Get movie info
            movie_info = self._get_movie_info(movie_id)
            
            recommendations.append(Recommendation(
                movie_id=movie_id,
                title=movie_info.get('title', f'Movie {movie_id}'),
                predicted_rating=self.denormalize_rating(predictions[idx]),
                confidence=float(predictions[idx]),
                genres=movie_info.get('genres', []),
                explanation=self._generate_explanation(user_id, movie_id, predictions[idx]),
                poster_url=movie_info.get('poster_url')
            ))
        
        return recommendations
    
    def _recommend_trending(self, n: int) -> List[Recommendation]:
        """Trending/popular recommendations"""
        recommendations = []
        
        for movie_id in self.trending_movies[:n]:
            movie_info = self._get_movie_info(movie_id)
            
            recommendations.append(Recommendation(
                movie_id=movie_id,
                title=movie_info.get('title', f'Movie {movie_id}'),
                predicted_rating=4.0,  # Default high rating
                confidence=0.8,
                genres=movie_info.get('genres', []),
                explanation="Popular movie - trending now!"
            ))
        
        return recommendations
    
    def _get_movie_info(self, movie_id: int) -> Dict:
        """Get movie information"""
        if not self.movies_df.empty:
            movie_row = self.movies_df[self.movies_df['movie_id'] == movie_id]
            if not movie_row.empty:
                return movie_row.iloc[0].to_dict()
        
        return {
            'title': f'Movie {movie_id}',
            'genres': self.genre_map.get(str(movie_id), [])
        }
    
    def _generate_explanation(self, user_id: int, movie_id: int, score: float) -> str:
        """Generate human-readable explanation"""
        movie_info = self._get_movie_info(movie_id)
        genres = movie_info.get('genres', [])
        
        if genres:
            return f"Based on your preferences, you might enjoy this {', '.join(genres[:2])} movie"
        else:
            return f"Recommended based on your viewing history"
    
    @timed("get_similar_movies")
    def get_similar_movies(self, movie_id: int, n: int = 10) -> List[Recommendation]:
        """
        Get similar movies.
        
        Args:
            movie_id: Movie ID
            n: Number of similar movies
            
        Returns:
            List of similar movies
        """
        if self.embeddings and self.embeddings.similarity_matrix is not None:
            # Use precomputed similarity
            movie_idx = self.metadata['movie_id_map'].get(movie_id)
            if movie_idx is not None:
                similar = self.embeddings.get_similar_items(movie_idx, n)
                
                recommendations = []
                for idx, similarity in similar:
                    # Get original movie ID
                    orig_id = None
                    for m_id, m_idx in self.metadata['movie_id_map'].items():
                        if m_idx == idx:
                            orig_id = m_id
                            break
                    
                    if orig_id:
                        movie_info = self._get_movie_info(orig_id)
                        recommendations.append(Recommendation(
                            movie_id=orig_id,
                            title=movie_info.get('title', f'Movie {orig_id}'),
                            predicted_rating=4.0,
                            confidence=similarity,
                            genres=movie_info.get('genres', []),
                            explanation=f"Similar to the movie you selected",
                            similarity=similarity
                        ))
                
                return recommendations
        
        return []
    
    def get_cache_stats(self) -> Dict:
        """Get cache statistics"""
        if self.use_cache:
            return self.cache.get_stats()
        return {}
    
    def clear_cache(self):
        """Clear recommendation cache"""
        if self.use_cache:
            self.cache.clear()
            logger.info("Cache cleared")
