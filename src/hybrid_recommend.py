"""Hybrid Recommendation System with advanced features"""

import torch
import numpy as np
import pandas as pd
import json
import logging
from pathlib import Path
from typing import List, Tuple, Dict, Optional

from src.models.hybrid_recommender import HybridRecommender, TrendAwareRecommender

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HybridRecommenderSystem:
    """Advanced hybrid recommendation engine"""

    def __init__(
        self, 
        model_path: str = 'models/hybrid_model.pth',
        metadata_path: str = 'models/hybrid_metadata.json',
        device: str = None,
        movies_path: str = 'ml-100k/u.item',
        users_path: str = 'ml-100k/u.user'
    ):
        """
        Initialize hybrid recommender system.
        
        Args:
            model_path: Path to saved hybrid model
            metadata_path: Path to model metadata
            device: Device to use (cuda or cpu)
            movies_path: Path to MovieLens movies file
            users_path: Path to MovieLens users file
        """
        self.device = device or torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = None
        self.metadata = None
        self.user_id_map = None
        self.movie_id_map = None
        self.reverse_movie_id_map = None
        self.min_rating = 0.0
        self.max_rating = 1.0
        self.movie_titles = {}
        self.movie_genres = {}
        self.users_df = None
        self.genre_map = {}

        self.load_model(model_path, metadata_path)
        self.load_movie_data(movies_path)
        self.load_user_data(users_path)

    def load_model(self, model_path: str, metadata_path: str):
        """Load hybrid model and metadata"""
        if not Path(model_path).exists():
            raise FileNotFoundError(f"Model file not found: {model_path}")
        
        if not Path(metadata_path).exists():
            raise FileNotFoundError(f"Metadata file not found: {metadata_path}")

        # Load metadata
        with open(metadata_path, 'r') as f:
            self.metadata = json.load(f)
            self.user_id_map = {int(k): v for k, v in self.metadata['user_id_map'].items()}
            self.movie_id_map = {int(k): v for k, v in self.metadata['movie_id_map'].items()}
            self.reverse_movie_id_map = {v: k for k, v in self.movie_id_map.items()}
            self.min_rating = self.metadata['min_rating']
            self.max_rating = self.metadata['max_rating']

        # Load model checkpoint
        checkpoint = torch.load(model_path, map_location=self.device, weights_only=True)
        
        # Initialize model based on type
        model_type = self.metadata.get('model_type', 'hybrid')
        n_users = self.metadata['n_users']
        n_movies = self.metadata['n_movies']
        n_genres = self.metadata['n_genres']
        embedding_dim = self.metadata['embedding_dim']
        
        if model_type == 'trend_aware':
            self.model = TrendAwareRecommender(
                n_users=n_users,
                n_movies=n_movies,
                n_genres=n_genres,
                embedding_dim=embedding_dim
            )
        else:
            self.model = HybridRecommender(
                n_users=n_users,
                n_movies=n_movies,
                n_genres=n_genres,
                embedding_dim=embedding_dim,
                hidden_dims=self.metadata.get('hidden_dims', [256, 128, 64]),
                use_attention=self.metadata.get('use_attention', True)
            )

        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.model.to(self.device)
        self.model.eval()

        logger.info(f"Loaded {model_type} model with {sum(p.numel() for p in self.model.parameters())} parameters")

    def load_movie_data(self, movies_path: str):
        """Load movie titles and genre information"""
        try:
            # Genre names from MovieLens
            genre_names = [
                'unknown', 'Action', 'Adventure', 'Animation', 'Children', 'Comedy',
                'Crime', 'Documentary', 'Drama', 'Fantasy', 'Film-Noir', 'Horror',
                'Musical', 'Mystery', 'Romance', 'Sci-Fi', 'Thriller', 'War', 'Western'
            ]
            self.genre_map = {genre: idx for idx, genre in enumerate(genre_names)}
            
            movies_df = pd.read_csv(
                movies_path,
                sep='|',
                header=None,
                encoding='latin-1'
            )
            
            # Extract titles (column 1)
            self.movie_titles = dict(zip(movies_df.iloc[:, 0], movies_df.iloc[:, 1]))
            
            # Extract genres (columns 5-23)
            genre_cols = movies_df.iloc[:, 5:24].values
            self.movie_genres = {}
            
            for idx, row in enumerate(genre_cols):
                movie_id = movies_df.iloc[idx, 0]
                genres = [i for i, val in enumerate(row) if val == 1]
                self.movie_genres[movie_id] = genres if genres else [0]  # Default to 'unknown'
            
            logger.info(f"Loaded {len(self.movie_titles)} movies with genre information")
            
        except Exception as e:
            logger.warning(f"Could not load movie data from {movies_path}: {e}")
            self.movie_titles = {}
            self.movie_genres = {}

    def load_user_data(self, users_path: str):
        """Load user demographics"""
        try:
            users_df = pd.read_csv(
                users_path,
                sep='|',
                header=None,
                names=['user_id', 'age', 'gender', 'occupation', 'zip'],
                encoding='latin-1'
            )
            
            users_df['user_name'] = ('User ' + users_df['user_id'].astype(str) + 
                                     ' (' + users_df['age'].astype(str) + 'yrs, ' + 
                                     users_df['gender'] + ')')
            
            self.users_df = users_df
            logger.info(f"Loaded {len(users_df)} users with demographic data")
        except Exception as e:
            logger.warning(f"Could not load user data from {users_path}: {e}")
            self.users_df = None

    def _prepare_genre_features(self, movie_ids: np.ndarray) -> torch.Tensor:
        """Prepare genre features for movies"""
        batch_size = len(movie_ids)
        max_genres = 5  # Max genres per movie
        
        genre_features = torch.zeros(batch_size, max_genres, dtype=torch.long)
        
        for i, movie_id in enumerate(movie_ids):
            genres = self.movie_genres.get(movie_id, [0])  # Default to 'unknown'
            # Pad or truncate to max_genres
            genres = genres[:max_genres] + [0] * (max_genres - len(genres))
            genre_features[i] = torch.tensor(genres[:max_genres])
        
        return genre_features.to(self.device)

    def denormalize_rating(self, normalized_rating: float) -> float:
        """Convert normalized rating back to original scale"""
        return normalized_rating * (self.max_rating - self.min_rating) + self.min_rating

    def get_recommendations(
        self,
        user_id: int,
        n_recommendations: int = 10,
        exclude_rated: bool = True,
        rated_items: List[int] = None,
        use_genres: bool = True
    ) -> List[Tuple[int, float]]:
        """
        Get top-N recommendations for a user using hybrid model.
        
        Args:
            user_id: Original user ID (not encoded)
            n_recommendations: Number of recommendations
            exclude_rated: Whether to exclude already rated items
            rated_items: List of item IDs already rated by user
            use_genres: Whether to use genre features
            
        Returns:
            List of (movie_id, predicted_rating) tuples
        """
        if user_id not in self.user_id_map:
            logger.warning(f"User {user_id} not in training data")
            return []

        user_idx = self.user_id_map[user_id]
        n_movies = len(self.movie_id_map)

        # Generate predictions for all movies
        user_tensor = torch.tensor([user_idx] * n_movies, device=self.device)
        movie_tensor = torch.tensor(list(range(n_movies)), device=self.device)
        
        # Prepare genre features if requested
        genre_tensor = None
        if use_genres and self.movie_genres:
            # Get original movie IDs for genre lookup
            orig_movie_ids = [self.reverse_movie_id_map[idx] for idx in range(n_movies)]
            genre_tensor = self._prepare_genre_features(np.array(orig_movie_ids))

        with torch.no_grad():
            if isinstance(self.model, TrendAwareRecommender):
                # For trend-aware model, you might want to add time features here
                predictions = self.model(user_tensor, movie_tensor, genre_tensor)
            else:
                predictions = self.model(user_tensor, movie_tensor, genre_tensor)

        predictions = predictions.cpu().numpy()

        # Denormalize predictions
        original_scale_predictions = self.denormalize_rating(predictions)

        # Create (movie_id, predicted_rating) pairs
        recommendations = []
        for movie_idx, pred_rating in enumerate(original_scale_predictions):
            movie_id = self.reverse_movie_id_map[movie_idx]
            
            # Skip already rated items if requested
            if exclude_rated and rated_items and movie_id in rated_items:
                continue
            
            recommendations.append((movie_id, float(pred_rating)))

        # Sort by predicted rating and return top-N
        recommendations.sort(key=lambda x: x[1], reverse=True)
        return recommendations[:n_recommendations]

    def get_recommendations_with_titles(
        self,
        user_id: int,
        n_recommendations: int = 10,
        exclude_rated: bool = True,
        rated_items: List[int] = None,
        use_genres: bool = True
    ) -> List[Dict]:
        """Get recommendations with movie titles and genre information"""
        recommendations = self.get_recommendations(
            user_id, n_recommendations, exclude_rated, rated_items, use_genres
        )

        result = []
        for movie_id, pred_rating in recommendations:
            title = self.movie_titles.get(movie_id, f"Movie {movie_id}")
            
            # Get genre information
            genre_ids = self.movie_genres.get(movie_id, [0])
            genre_names = [list(self.genre_map.keys())[gid] for gid in genre_ids[:3]]  # Top 3 genres
            
            result.append({
                'movie_id': movie_id,
                'title': title,
                'predicted_rating': round(pred_rating, 2),
                'genres': genre_names
            })

        return result

    def similar_users(self, user_id: int, n_similar: int = 5) -> List[Dict]:
        """Find similar users using hybrid embeddings"""
        if user_id not in self.user_id_map:
            return []

        user_idx = self.user_id_map[user_id]
        
        # Get user embeddings from hybrid model
        with torch.no_grad():
            user_tensor = torch.tensor([user_idx], device=self.device)
            user_embedding = self.model.get_user_embedding(user_tensor).cpu().numpy()[0]
            
            # Get all user embeddings
            all_user_indices = torch.tensor(list(range(len(self.user_id_map))), device=self.device)
            all_user_embeddings = self.model.get_user_embedding(all_user_indices).cpu().numpy()

        # Calculate cosine similarity
        similarities = np.dot(all_user_embeddings, user_embedding) / (
            np.linalg.norm(all_user_embeddings, axis=1) * np.linalg.norm(user_embedding) + 1e-8
        )

        # Get top similar users (exclude self)
        similar_indices = np.argsort(-similarities)[1:n_similar+1]
        similar_users_list = []

        for idx in similar_indices:
            # Find original user ID
            orig_user_id = next((k for k, v in self.user_id_map.items() if v == idx), None)
            if orig_user_id:
                similarity_score = float(similarities[idx])
                user_info = {'user_id': orig_user_id, 'similarity': similarity_score}
                
                # Add user demographic data if available
                if self.users_df is not None:
                    user_row = self.users_df[self.users_df['user_id'] == orig_user_id]
                    if not user_row.empty:
                        user_info.update({
                            'user_name': user_row['user_name'].values[0],
                            'age': int(user_row['age'].values[0]),
                            'gender': user_row['gender'].values[0],
                            'occupation': user_row['occupation'].values[0]
                        })
                
                similar_users_list.append(user_info)

        return similar_users_list

    def similar_movies(self, movie_id: int, n_similar: int = 5) -> List[Tuple[int, float]]:
        """Find similar movies using hybrid embeddings"""
        if movie_id not in self.movie_id_map:
            return []

        movie_idx = self.movie_id_map[movie_id]
        
        # Get movie embeddings from hybrid model
        with torch.no_grad():
            movie_tensor = torch.tensor([movie_idx], device=self.device)
            movie_embedding = self.model.get_movie_embedding(movie_tensor).cpu().numpy()[0]
            
            # Get all movie embeddings
            all_movie_indices = torch.tensor(list(range(len(self.movie_id_map))), device=self.device)
            all_movie_embeddings = self.model.get_movie_embedding(all_movie_indices).cpu().numpy()

        # Calculate cosine similarity
        similarities = np.dot(all_movie_embeddings, movie_embedding) / (
            np.linalg.norm(all_movie_embeddings, axis=1) * np.linalg.norm(movie_embedding) + 1e-8
        )

        # Get top similar movies (exclude self)
        similar_indices = np.argsort(-similarities)[1:n_similar+1]
        similar_movies = []

        for idx in similar_indices:
            # Find original movie ID
            orig_movie_id = next((k for k, v in self.movie_id_map.items() if v == idx), None)
            if orig_movie_id:
                similar_movies.append((orig_movie_id, float(similarities[idx])))

        return similar_movies

    def explain_recommendation(self, user_id: int, movie_id: int) -> Dict:
        """Explain why a movie was recommended to a user"""
        if user_id not in self.user_id_map or movie_id not in self.movie_id_map:
            return {}
        
        user_idx = self.user_id_map[user_id]
        movie_idx = self.movie_id_map[movie_id]
        
        with torch.no_grad():
            user_tensor = torch.tensor([user_idx], device=self.device)
            movie_tensor = torch.tensor([movie_idx], device=self.device)
            
            # Get embeddings
            user_emb = self.model.get_user_embedding(user_tensor).cpu().numpy()[0]
            movie_emb = self.model.get_movie_embedding(movie_tensor).cpu().numpy()[0]
            
            # Calculate similarity
            similarity = np.dot(user_emb, movie_emb) / (
                np.linalg.norm(user_emb) * np.linalg.norm(movie_emb) + 1e-8
            )
            
            # Get prediction
            genre_tensor = None
            if self.movie_genres:
                genre_tensor = self._prepare_genre_features(np.array([movie_id]))
            
            prediction = self.model(user_tensor, movie_tensor, genre_tensor).cpu().item()
            
        # Get movie genres
        genre_ids = self.movie_genres.get(movie_id, [0])
        genre_names = [list(self.genre_map.keys())[gid] for gid in genre_ids]
        
        return {
            'user_id': user_id,
            'movie_id': movie_id,
            'movie_title': self.movie_titles.get(movie_id, f"Movie {movie_id}"),
            'predicted_rating': round(self.denormalize_rating(prediction), 2),
            'user_movie_similarity': round(float(similarity), 4),
            'genres': genre_names,
            'explanation': f"Recommended based on user preferences and movie genres: {', '.join(genre_names[:3])}"
        }