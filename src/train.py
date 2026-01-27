"""Training script for Matrix Factorization model"""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
import numpy as np
from pathlib import Path
import json
import logging
from typing import Dict, Tuple

from src.model import MatrixFactorization
from src.data_preprocessing import DataPreprocessor
from src.evaluation import Evaluator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Trainer:
    """Training manager for MF model"""

    def __init__(
        self,
        model: MatrixFactorization,
        device: torch.device = None,
        learning_rate: float = 0.001,
        weight_decay: float = 1e-5
    ):
        """
        Initialize trainer.
        
        Args:
            model: MatrixFactorization model instance
            device: torch device (cuda or cpu)
            learning_rate: Optimizer learning rate
            weight_decay: L2 regularization weight
        """
        self.model = model
        self.device = device or torch.device('cpu')
        self.model.to(self.device)
        
        self.optimizer = optim.Adam(
            model.parameters(),
            lr=learning_rate,
            weight_decay=weight_decay
        )
        self.criterion = nn.MSELoss()
        self.evaluator = Evaluator()
        self.history = {
            'train_loss': [],
            'train_rmse': [],
            'test_rmse': [],
            'test_topk': []
        }

    def create_dataloader(
        self,
        user_ids: np.ndarray,
        movie_ids: np.ndarray,
        ratings: np.ndarray,
        batch_size: int = 32,
        shuffle: bool = True
    ) -> DataLoader:
        """Create PyTorch DataLoader"""
        user_tensor = torch.from_numpy(user_ids).long()
        movie_tensor = torch.from_numpy(movie_ids).long()
        rating_tensor = torch.from_numpy(ratings).float()

        dataset = TensorDataset(user_tensor, movie_tensor, rating_tensor)
        return DataLoader(dataset, batch_size=batch_size, shuffle=shuffle)

    def train_epoch(self, train_loader: DataLoader) -> float:
        """Train for one epoch"""
        self.model.train()
        total_loss = 0
        
        for user_ids, movie_ids, ratings in train_loader:
            user_ids = user_ids.to(self.device)
            movie_ids = movie_ids.to(self.device)
            ratings = ratings.to(self.device)

            # Forward pass
            predictions = self.model(user_ids, movie_ids)
            loss = self.criterion(predictions, ratings)

            # Backward pass
            self.optimizer.zero_grad()
            loss.backward()
            self.optimizer.step()

            total_loss += loss.item()

        return total_loss / len(train_loader)

    @torch.no_grad()
    def evaluate(
        self,
        user_ids: np.ndarray,
        movie_ids: np.ndarray,
        ratings: np.ndarray,
        k: int = 10
    ) -> Dict[str, float]:
        """Evaluate model"""
        self.model.eval()
        
        user_tensor = torch.from_numpy(user_ids).long().to(self.device)
        movie_tensor = torch.from_numpy(movie_ids).long().to(self.device)
        rating_tensor = torch.from_numpy(ratings).float().to(self.device)

        predictions = self.model(user_tensor, movie_tensor)
        predictions = predictions.cpu().numpy()

        rmse = self.evaluator.calculate_rmse(predictions, ratings)
        
        # Calculate Top-K for subset (computationally expensive)
        topk = 0.0
        if len(set(user_ids)) <= 100:  # Only for small evaluation sets
            topk = self.evaluator.calculate_topk_recall(
                predictions, user_ids, ratings, k=k
            )

        return {'rmse': rmse, 'topk': topk}

    def train(
        self,
        train_df,
        test_df,
        epochs: int = 50,
        batch_size: int = 32,
        eval_every: int = 5,
        early_stopping_patience: int = 10
    ):
        """
        Complete training loop.
        
        Args:
            train_df: Training dataframe
            test_df: Test dataframe
            epochs: Number of training epochs
            batch_size: Batch size for training
            eval_every: Evaluate every N epochs
            early_stopping_patience: Patience for early stopping
        """
        # Create dataloaders
        train_loader = self.create_dataloader(
            train_df['user_idx'].values,
            train_df['movie_idx'].values,
            train_df['rating'].values,
            batch_size=batch_size
        )

        best_rmse = float('inf')
        patience_counter = 0

        logger.info(f"Starting training for {epochs} epochs on {self.device}")

        for epoch in range(1, epochs + 1):
            # Train
            train_loss = self.train_epoch(train_loader)
            self.history['train_loss'].append(train_loss)

            # Evaluate
            if epoch % eval_every == 0:
                train_metrics = self.evaluate(
                    train_df['user_idx'].values,
                    train_df['movie_idx'].values,
                    train_df['rating'].values
                )
                test_metrics = self.evaluate(
                    test_df['user_idx'].values,
                    test_df['movie_idx'].values,
                    test_df['rating'].values
                )

                self.history['train_rmse'].append(train_metrics['rmse'])
                self.history['test_rmse'].append(test_metrics['rmse'])
                self.history['test_topk'].append(test_metrics['topk'])

                logger.info(
                    f"Epoch {epoch:3d} | Loss: {train_loss:.4f} | "
                    f"Train RMSE: {train_metrics['rmse']:.4f} | "
                    f"Test RMSE: {test_metrics['rmse']:.4f} | "
                    f"Top-10 Recall: {test_metrics['topk']:.4f}"
                )

                # Early stopping
                if test_metrics['rmse'] < best_rmse:
                    best_rmse = test_metrics['rmse']
                    patience_counter = 0
                    self.model.save_model('models/model.pth')
                else:
                    patience_counter += 1
                    if patience_counter >= early_stopping_patience:
                        logger.info(f"Early stopping at epoch {epoch}")
                        break

        logger.info(f"Training completed. Best Test RMSE: {best_rmse:.4f}")


def main():
    """Main training script"""
    # Configuration
    config = {
        'embedding_dim': 50,
        'learning_rate': 0.001,
        'weight_decay': 1e-5,
        'epochs': 100,
        'batch_size': 32,
        'eval_every': 5,
        'early_stopping_patience': 15,
        'test_size': 0.2,
        'min_ratings': 5
    }

    # Set device
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    logger.info(f"Using device: {device}")

    # Preprocess data
    logger.info("Loading and preprocessing data...")
    preprocessor = DataPreprocessor(
        min_ratings=config['min_ratings'],
        test_size=config['test_size']
    )
    
    data = preprocessor.preprocess('data/ratings.csv')

    # Initialize model
    model = MatrixFactorization(
        n_users=data['n_users'],
        n_movies=data['n_movies'],
        embedding_dim=config['embedding_dim']
    )

    # Train
    trainer = Trainer(
        model,
        device=device,
        learning_rate=config['learning_rate'],
        weight_decay=config['weight_decay']
    )

    trainer.train(
        train_df=data['train_df'],
        test_df=data['test_df'],
        epochs=config['epochs'],
        batch_size=config['batch_size'],
        eval_every=config['eval_every'],
        early_stopping_patience=config['early_stopping_patience']
    )

    # Save training history
    history_path = Path('models/training_history.json')
    history_path.parent.mkdir(parents=True, exist_ok=True)
    with open(history_path, 'w') as f:
        json.dump(trainer.history, f, indent=2)

    # Save metadata
    metadata = {
        'n_users': int(data['n_users']),
        'n_movies': int(data['n_movies']),
        'embedding_dim': config['embedding_dim'],
        'user_id_map': {str(k): int(v) for k, v in data['user_id_map'].items()},
        'movie_id_map': {str(k): int(v) for k, v in data['movie_id_map'].items()},
        'min_rating': float(data['min_rating']),
        'max_rating': float(data['max_rating'])
    }
    
    metadata_path = Path('models/metadata.json')
    with open(metadata_path, 'w') as f:
        json.dump(metadata, f, indent=2)

    logger.info("Training completed and model saved!")


if __name__ == '__main__':
    main()
