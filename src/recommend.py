"""Inference and recommendation logic"""

import torch
import numpy as np
import json
import logging
from pathlib import Path
from typing import List, Tuple, Dict

from src.model import MatrixFactorization

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RecommenderSystem:
    """End-to-end recommendation engine"""

    def __init__(self, model_path: str = 'models/model.pth', device: str = None, movies_path: str = 'ml-100k/u.item', users_path: str = 'ml-100k/u.user'):
        """
        Initialize recommender system.
        
        Args:
            model_path: Path to saved model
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
        self.users_df = None

        self.load_model(model_path)
        self.load_movie_titles(movies_path)
        self.load_user_data(users_path)

    def load_model(self, model_path: str):
        """Load model and metadata"""
        if not Path(model_path).exists():
            raise FileNotFoundError(f"Model file not found: {model_path}")

        # Load metadata
        metadata_path = Path(model_path).parent / 'metadata.json'
        if metadata_path.exists():
            with open(metadata_path, 'r') as f:
                self.metadata = json.load(f)
                self.user_id_map = {int(k): v for k, v in self.metadata['user_id_map'].items()}
                self.movie_id_map = {int(k): v for k, v in self.metadata['movie_id_map'].items()}
                self.reverse_movie_id_map = {v: k for k, v in self.movie_id_map.items()}
                self.min_rating = self.metadata['min_rating']
                self.max_rating = self.metadata['max_rating']

        # Load model state
        n_users = self.metadata['n_users']
        n_movies = self.metadata['n_movies']
        embedding_dim = self.metadata['embedding_dim']

        self.model = MatrixFactorization(n_users, n_movies, embedding_dim)
        self.model.load_state_dict(torch.load(model_path, map_location=self.device, weights_only=True))
        self.model.to(self.device)
        self.model.eval()

        logger.info(f"Model loaded successfully. Users: {n_users}, Movies: {n_movies}")

    def load_movie_titles(self, movies_path: str):
        """Load movie titles from MovieLens u.item file"""
        try:
            import pandas as pd
            movies_df = pd.read_csv(
                movies_path,
                sep='|',
                usecols=[0, 1],
                names=['movie_id', 'movie_name'],
                encoding='latin-1'
            )
            self.movie_titles = dict(zip(movies_df['movie_id'], movies_df['movie_name']))
            logger.info(f"Loaded {len(self.movie_titles)} movie titles")
        except Exception as e:
            logger.warning(f"Could not load movie titles from {movies_path}: {e}")
            self.movie_titles = {}

    def load_user_data(self, users_path: str):
        """Load user demographics and create display names"""
        try:
            import pandas as pd
            users_df = pd.read_csv(
                users_path,
                sep='|',
                header=None,
                names=['user_id', 'age', 'gender', 'occupation', 'zip'],
                encoding='latin-1'
            )
            
            # Create display names
            users_df['user_name'] = ('User ' + users_df['user_id'].astype(str) + 
                                     ' (' + users_df['age'].astype(str) + 'yrs, ' + 
                                     users_df['gender'] + ')')
            
            self.users_df = users_df
            logger.info(f"Loaded {len(users_df)} users with demographic data")
        except Exception as e:
            logger.warning(f"Could not load user data from {users_path}: {e}")
            self.users_df = None

    def denormalize_rating(self, normalized_rating: float) -> float:
        """Convert normalized rating back to original scale"""
        return normalized_rating * (self.max_rating - self.min_rating) + self.min_rating

    def get_recommendations(
        self,
        user_id: int,
        n_recommendations: int = 10,
        exclude_rated: bool = True,
        rated_items: List[int] = None
    ) -> List[Tuple[int, float]]:
        """
        Get top-N recommendations for a user.
        
        Args:
            user_id: Original user ID (not encoded)
            n_recommendations: Number of recommendations
            exclude_rated: Whether to exclude already rated items
            rated_items: List of item IDs already rated by user
            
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

        with torch.no_grad():
            predictions = self.model(user_tensor, movie_tensor)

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
        movie_titles: Dict[int, str] = None,
        n_recommendations: int = 10,
        exclude_rated: bool = True,
        rated_items: List[int] = None
    ) -> List[Dict]:
        """
        Get recommendations with movie titles.
        
        Args:
            user_id: Original user ID
            movie_titles: Dictionary mapping movie_id to title (optional, uses self.movie_titles if not provided)
            n_recommendations: Number of recommendations
            exclude_rated: Whether to exclude rated items
            rated_items: List of rated movie IDs
            
        Returns:
            List of dictionaries with movie info and predicted rating
        """
        recommendations = self.get_recommendations(
            user_id, n_recommendations, exclude_rated, rated_items
        )

        # Use provided titles or fall back to loaded titles
        titles_dict = movie_titles if movie_titles else self.movie_titles

        result = []
        for movie_id, pred_rating in recommendations:
            title = titles_dict.get(movie_id, f"Movie {movie_id}")
            result.append({
                'movie_id': movie_id,
                'title': title,
                'predicted_rating': round(pred_rating, 2)
            })

        return result

    def similar_users(
        self,
        user_id: int,
        n_similar: int = 5
    ) -> List[Dict]:
        """
        Find users similar to given user based on embedding distance.
        Returns user information with names and demographic data.
        
        Args:
            user_id: Original user ID
            n_similar: Number of similar users
            
        Returns:
            List of dictionaries with user info and similarity score
        """
        if user_id not in self.user_id_map:
            return []

        user_idx = self.user_id_map[user_id]
        user_embeddings = self.model.get_user_factors().cpu().numpy()

        user_embedding = user_embeddings[user_idx]

        # Calculate cosine similarity
        similarities = np.dot(user_embeddings, user_embedding) / (
            np.linalg.norm(user_embeddings, axis=1) * np.linalg.norm(user_embedding) + 1e-8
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

    def similar_movies(
        self,
        movie_id: int,
        n_similar: int = 5
    ) -> List[Tuple[int, float]]:
        """
        Find movies similar to given movie based on embedding distance.
        
        Args:
            movie_id: Original movie ID
            n_similar: Number of similar movies
            
        Returns:
            List of (movie_id, similarity) tuples
        """
        if movie_id not in self.movie_id_map:
            return []

        movie_idx = self.movie_id_map[movie_id]
        movie_embeddings = self.model.get_movie_factors().cpu().numpy()

        movie_embedding = movie_embeddings[movie_idx]

        # Calculate cosine similarity
        similarities = np.dot(movie_embeddings, movie_embedding) / (
            np.linalg.norm(movie_embeddings, axis=1) * np.linalg.norm(movie_embedding) + 1e-8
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

    def batch_recommend(
        self,
        user_ids: List[int],
        n_recommendations: int = 10
    ) -> Dict[int, List[Tuple[int, float]]]:
        """
        Get recommendations for multiple users efficiently.
        
        Args:
            user_ids: List of user IDs
            n_recommendations: Number of recommendations per user
            
        Returns:
            Dictionary mapping user_id to recommendations
        """
        results = {}
        for user_id in user_ids:
            results[user_id] = self.get_recommendations(user_id, n_recommendations)
        return results
