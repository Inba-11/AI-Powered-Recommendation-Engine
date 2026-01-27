"""Data preprocessing module for MovieLens dataset"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from typing import Tuple, Dict
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataPreprocessor:
    """Handles data loading and preprocessing for MovieLens dataset"""

    def __init__(self, min_ratings: int = 5, test_size: float = 0.2):
        """
        Initialize data preprocessor.
        
        Args:
            min_ratings: Minimum number of ratings per user to include
            test_size: Proportion of data for testing
        """
        self.min_ratings = min_ratings
        self.test_size = test_size
        self.user_id_map = None
        self.movie_id_map = None
        self.n_users = None
        self.n_movies = None

    def load_data(self, file_path: str) -> pd.DataFrame:
        """Load ratings data from CSV file."""
        try:
            df = pd.read_csv(file_path)
            logger.info(f"Loaded data with shape: {df.shape}")
            return df
        except FileNotFoundError:
            logger.error(f"File not found: {file_path}")
            raise

    def filter_users(self, df: pd.DataFrame) -> pd.DataFrame:
        """Filter users with minimum number of ratings."""
        user_counts = df['userId'].value_counts()
        valid_users = user_counts[user_counts >= self.min_ratings].index
        df_filtered = df[df['userId'].isin(valid_users)]
        logger.info(f"Filtered users: {len(df)} -> {len(df_filtered)} ratings")
        return df_filtered

    def encode_ids(self, df: pd.DataFrame) -> pd.DataFrame:
        """Encode user and movie IDs to consecutive integers starting from 0."""
        # Create mappings for users and movies
        self.user_id_map = {uid: idx for idx, uid in enumerate(df['userId'].unique())}
        self.movie_id_map = {mid: idx for idx, mid in enumerate(df['movieId'].unique())}
        
        self.n_users = len(self.user_id_map)
        self.n_movies = len(self.movie_id_map)

        # Apply mappings
        df = df.copy()
        df['user_idx'] = df['userId'].map(self.user_id_map)
        df['movie_idx'] = df['movieId'].map(self.movie_id_map)
        
        logger.info(f"Encoded IDs: {self.n_users} users, {self.n_movies} movies")
        return df

    def normalize_ratings(self, df: pd.DataFrame, column: str = 'rating') -> Tuple[pd.DataFrame, float, float]:
        """Normalize ratings to [0, 1] range."""
        min_rating = df[column].min()
        max_rating = df[column].max()
        df_norm = df.copy()
        df_norm[column] = (df[column] - min_rating) / (max_rating - min_rating)
        logger.info(f"Normalized ratings from [{min_rating}, {max_rating}] to [0, 1]")
        return df_norm, min_rating, max_rating

    def create_interaction_matrix(self, df: pd.DataFrame, column: str = 'rating') -> np.ndarray:
        """Create sparse interaction matrix."""
        matrix = np.zeros((self.n_users, self.n_movies))
        for _, row in df.iterrows():
            matrix[int(row['user_idx']), int(row['movie_idx'])] = row[column]
        logger.info(f"Created interaction matrix: {matrix.shape}")
        return matrix

    def preprocess(self, file_path: str) -> Dict:
        """
        Complete preprocessing pipeline.
        
        Returns:
            Dictionary with train/test data and metadata
        """
        # Load and filter
        df = self.load_data(file_path)
        df = self.filter_users(df)
        
        # Encode IDs
        df = self.encode_ids(df)
        
        # Normalize ratings
        df, min_rating, max_rating = self.normalize_ratings(df)
        
        # Train-test split
        train_df, test_df = train_test_split(
            df, test_size=self.test_size, random_state=42
        )
        
        # Create matrices
        train_matrix = self.create_interaction_matrix(train_df)
        test_matrix = self.create_interaction_matrix(test_df)
        
        logger.info(f"Train set: {len(train_df)} ratings, Test set: {len(test_df)} ratings")
        
        return {
            'train_matrix': train_matrix,
            'test_matrix': test_matrix,
            'train_df': train_df,
            'test_df': test_df,
            'n_users': self.n_users,
            'n_movies': self.n_movies,
            'user_id_map': self.user_id_map,
            'movie_id_map': self.movie_id_map,
            'min_rating': min_rating,
            'max_rating': max_rating
        }
