"""Evaluation metrics for recommendation systems"""

import numpy as np
from typing import Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Evaluator:
    """Calculate evaluation metrics for recommendations"""

    @staticmethod
    def calculate_rmse(predictions: np.ndarray, actuals: np.ndarray) -> float:
        """
        Calculate Root Mean Squared Error.
        
        Args:
            predictions: Model predictions
            actuals: Ground truth ratings
            
        Returns:
            RMSE value
        """
        mse = np.mean((predictions - actuals) ** 2)
        rmse = np.sqrt(mse)
        return rmse

    @staticmethod
    def calculate_mae(predictions: np.ndarray, actuals: np.ndarray) -> float:
        """Calculate Mean Absolute Error"""
        mae = np.mean(np.abs(predictions - actuals))
        return mae

    @staticmethod
    def calculate_topk_recall(
        predictions: np.ndarray,
        user_ids: np.ndarray,
        ratings: np.ndarray,
        k: int = 10,
        threshold: float = 0.7
    ) -> float:
        """
        Calculate Top-K Recall metric.
        
        Args:
            predictions: Model predictions
            user_ids: User IDs corresponding to predictions
            ratings: Ground truth ratings (binary or continuous)
            k: Number of top recommendations
            threshold: Rating threshold to consider as positive
            
        Returns:
            Top-K Recall score
        """
        recalls = []
        
        for user_id in np.unique(user_ids):
            user_mask = user_ids == user_id
            user_predictions = predictions[user_mask]
            user_ratings = ratings[user_mask]

            # Get indices of top-k predictions
            topk_indices = np.argsort(-user_predictions)[:k]
            
            # Get indices of positive ratings
            positive_indices = np.where(user_ratings >= threshold)[0]

            if len(positive_indices) == 0:
                continue

            # Calculate recall: how many true positives in top-k
            hits = len(np.intersect1d(topk_indices, positive_indices))
            recall = hits / len(positive_indices)
            recalls.append(recall)

        return np.mean(recalls) if recalls else 0.0

    @staticmethod
    def calculate_ndcg(
        predictions: np.ndarray,
        user_ids: np.ndarray,
        ratings: np.ndarray,
        k: int = 10
    ) -> float:
        """
        Calculate Normalized Discounted Cumulative Gain (NDCG).
        
        Args:
            predictions: Model predictions
            user_ids: User IDs
            ratings: Ground truth ratings
            k: Number of top recommendations
            
        Returns:
            Average NDCG@k score
        """
        ndcgs = []

        for user_id in np.unique(user_ids):
            user_mask = user_ids == user_id
            user_predictions = predictions[user_mask]
            user_ratings = ratings[user_mask]

            # Sort by prediction scores
            sorted_indices = np.argsort(-user_predictions)[:k]
            sorted_ratings = user_ratings[sorted_indices]

            # Calculate DCG
            dcg = np.sum(sorted_ratings / np.log2(np.arange(2, len(sorted_ratings) + 2)))

            # Calculate IDCG (ideal ranking)
            ideal_indices = np.argsort(-user_ratings)[:k]
            ideal_ratings = user_ratings[ideal_indices]
            idcg = np.sum(ideal_ratings / np.log2(np.arange(2, len(ideal_ratings) + 2)))

            if idcg > 0:
                ndcg = dcg / idcg
                ndcgs.append(ndcg)

        return np.mean(ndcgs) if ndcgs else 0.0

    @staticmethod
    def calculate_hit_rate(
        predictions: np.ndarray,
        user_ids: np.ndarray,
        ratings: np.ndarray,
        k: int = 10,
        threshold: float = 0.7
    ) -> float:
        """
        Calculate Hit Rate (percentage of users with at least one hit in top-k).
        
        Args:
            predictions: Model predictions
            user_ids: User IDs
            ratings: Ground truth ratings
            k: Number of top recommendations
            threshold: Rating threshold for positive
            
        Returns:
            Hit Rate
        """
        hits = 0
        total = 0

        for user_id in np.unique(user_ids):
            user_mask = user_ids == user_id
            user_predictions = predictions[user_mask]
            user_ratings = ratings[user_mask]

            if len(np.where(user_ratings >= threshold)[0]) == 0:
                continue

            topk_indices = np.argsort(-user_predictions)[:k]
            if np.any(user_ratings[topk_indices] >= threshold):
                hits += 1
            
            total += 1

        return hits / total if total > 0 else 0.0

    def full_evaluation(
        self,
        predictions: np.ndarray,
        user_ids: np.ndarray,
        ratings: np.ndarray,
        k: int = 10
    ) -> dict:
        """
        Compute all evaluation metrics.
        
        Returns:
            Dictionary with all metrics
        """
        return {
            'rmse': self.calculate_rmse(predictions, ratings),
            'mae': self.calculate_mae(predictions, ratings),
            'topk_recall': self.calculate_topk_recall(predictions, user_ids, ratings, k=k),
            'ndcg': self.calculate_ndcg(predictions, user_ids, ratings, k=k),
            'hit_rate': self.calculate_hit_rate(predictions, user_ids, ratings, k=k)
        }
