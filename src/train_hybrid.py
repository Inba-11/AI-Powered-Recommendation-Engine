"""Training script for Hybrid Recommender model"""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
import numpy as np
import pandas as pd
from pathlib import Path
import json
import logging
from typing import Dict, Tuple, Optional

from src.models.hybrid_recommender import HybridRecommender, TrendAwareRecommender
from src.data_preprocessing import DataPreprocessor
from src.evaluation import Evaluator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HybridDataset:
    """Dataset class for hybrid model with genre features"""
    
    def __init__(self, ratings_df: pd.DataFrame, movies_path: str = 'ml-100k/u.item'):
        self.ratings_df = ratings_df
        self.genre_map = self._load_genres(movies_path)
        self.n_genres = len(self.genre_map)
        
    def _load_genres(self, movies_path: str) -> Dict[str, int]:
        """Load genre information from MovieLens u.item file"""
        try:
            # MovieLens genre columns (last 19 columns are genre indicators)
            genre_names = [
                'unknown', 'Action', 'Adventure', 'Animation', 'Children', 'Comedy',
                'Crime', 'Documentary', 'Drama', 'Fantasy', 'Film-Noir', 'Horror',
                'Musical', 'Mystery', 'Romance', 'Sci-Fi', 'Thriller', 'War', 'Western'
            ]
            
            movies_df = pd.read_csv(
                movies_path,
                sep='|',
                header=None,
                encoding='latin-1'
            )
            
            # Extract genre columns (columns 5-23)
            genre_cols = movies_df.iloc[:, 5:24].values
            
            # Create movie-genre mapping
            self.movie_genres = {}
            for idx, row in enumerate(genre_cols):
                movie_id = movies_df.iloc[idx, 0]  # First column is movie_id
                genres = [i for i, val in enumerate(row) if val == 1]
                self.movie_genres[movie_id] = genres
            
            return {genre: idx for idx, genre in enumerate(genre_names)}
            
        except Exception as e:
            logger.warning(f"Could not load genres: {e}")
            self.movie_genres = {}
            return {}
    
    def get_genre_features(self, movie_ids: np.ndarray) -> torch.Tensor:
        """Get genre features for movies"""
        batch_size = len(movie_ids)
        max_genres = 5  # Max genres per movie
        
        genre_features = torch.zeros(batch_size, max_genres, dtype=torch.long)
        
        for i, movie_id in enumerate(movie_ids):
            genres = self.movie_genres.get(movie_id, [0])  # Default to 'unknown'
            # Pad or truncate to max_genres
            genres = genres[:max_genres] + [0] * (max_genres - len(genres))
            genre_features[i] = torch.tensor(genres[:max_genres])
        
        return genre_features


class HybridTrainer:
    """Training manager for Hybrid Recommender model"""

    def __init__(
        self,
        model: nn.Module,
        device: torch.device = None,
        learning_rate: float = 0.001,
        weight_decay: float = 1e-5
    ):
        self.model = model
        self.device = device or torch.device('cuda' if torch.cuda.is_available() else 'cpu')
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
        genre_features: torch.Tensor = None,
        time_features: torch.Tensor = None,
        batch_size: int = 32,
        shuffle: bool = True
    ) -> DataLoader:
        """Create PyTorch DataLoader with genre and time features"""
        user_tensor = torch.from_numpy(user_ids).long()
        movie_tensor = torch.from_numpy(movie_ids).long()
        rating_tensor = torch.from_numpy(ratings).float()
        
        tensors = [user_tensor, movie_tensor, rating_tensor]
        
        if genre_features is not None:
            tensors.append(genre_features)
        if time_features is not None:
            tensors.append(time_features)

        dataset = TensorDataset(*tensors)
        return DataLoader(dataset, batch_size=batch_size, shuffle=shuffle)

    def train_epoch(self, train_loader: DataLoader, use_genres: bool = True, use_time: bool = False) -> float:
        """Train for one epoch"""
        self.model.train()
        total_loss = 0
        
        for batch in train_loader:
            user_ids, movie_ids, ratings = batch[0], batch[1], batch[2]
            user_ids = user_ids.to(self.device)
            movie_ids = movie_ids.to(self.device)
            ratings = ratings.to(self.device)
            
            # Extract additional features if available
            genre_ids = batch[3].to(self.device) if len(batch) > 3 and use_genres else None
            time_ids = batch[4].to(self.device) if len(batch) > 4 and use_time else None

            # Forward pass
            if isinstance(self.model, TrendAwareRecommender) and time_ids is not None:
                predictions = self.model(user_ids, movie_ids, genre_ids, time_ids)
            else:
                predictions = self.model(user_ids, movie_ids, genre_ids)
            
            loss = self.criterion(predictions, ratings)

            # Backward pass
            self.optimizer.zero_grad()
            loss.backward()
            
            # Gradient clipping
            torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
            
            self.optimizer.step()
            total_loss += loss.item()

        return total_loss / len(train_loader)

    @torch.no_grad()
    def evaluate(
        self,
        user_ids: np.ndarray,
        movie_ids: np.ndarray,
        ratings: np.ndarray,
        genre_features: torch.Tensor = None,
        time_features: torch.Tensor = None,
        k: int = 10,
        use_genres: bool = True,
        use_time: bool = False
    ) -> Dict[str, float]:
        """Evaluate model"""
        self.model.eval()
        
        user_tensor = torch.from_numpy(user_ids).long().to(self.device)
        movie_tensor = torch.from_numpy(movie_ids).long().to(self.device)
        
        genre_tensor = genre_features.to(self.device) if genre_features is not None and use_genres else None
        time_tensor = time_features.to(self.device) if time_features is not None and use_time else None

        # Forward pass
        if isinstance(self.model, TrendAwareRecommender) and time_tensor is not None:
            predictions = self.model(user_tensor, movie_tensor, genre_tensor, time_tensor)
        else:
            predictions = self.model(user_tensor, movie_tensor, genre_tensor)
        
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
        train_df: pd.DataFrame,
        test_df: pd.DataFrame,
        dataset: HybridDataset,
        epochs: int = 50,
        batch_size: int = 32,
        eval_every: int = 5,
        early_stopping_patience: int = 10,
        use_genres: bool = True,
        use_time: bool = False
    ):
        """Complete training loop for hybrid model"""
        
        # Prepare genre features
        train_genres = None
        test_genres = None
        if use_genres and dataset.movie_genres:
            train_genres = dataset.get_genre_features(train_df['movieId'].values)
            test_genres = dataset.get_genre_features(test_df['movieId'].values)

        # Create dataloaders
        train_loader = self.create_dataloader(
            train_df['user_idx'].values,
            train_df['movie_idx'].values,
            train_df['rating'].values,
            genre_features=train_genres,
            batch_size=batch_size
        )

        best_rmse = float('inf')
        patience_counter = 0

        logger.info(f"Starting hybrid training for {epochs} epochs on {self.device}")
        logger.info(f"Using genres: {use_genres}, Using time: {use_time}")

        for epoch in range(1, epochs + 1):
            # Train
            train_loss = self.train_epoch(train_loader, use_genres, use_time)
            self.history['train_loss'].append(train_loss)

            # Evaluate
            if epoch % eval_every == 0:
                train_metrics = self.evaluate(
                    train_df['user_idx'].values,
                    train_df['movie_idx'].values,
                    train_df['rating'].values,
                    genre_features=train_genres,
                    use_genres=use_genres,
                    use_time=use_time
                )
                test_metrics = self.evaluate(
                    test_df['user_idx'].values,
                    test_df['movie_idx'].values,
                    test_df['rating'].values,
                    genre_features=test_genres,
                    use_genres=use_genres,
                    use_time=use_time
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
                    self.save_model('models/hybrid_model.pth')
                else:
                    patience_counter += 1
                    if patience_counter >= early_stopping_patience:
                        logger.info(f"Early stopping at epoch {epoch}")
                        break

        logger.info(f"Training completed. Best Test RMSE: {best_rmse:.4f}")

    def save_model(self, path: str):
        """Save model state"""
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'model_type': type(self.model).__name__,
            'config': {
                'n_users': self.model.n_users if hasattr(self.model, 'n_users') else None,
                'n_movies': self.model.n_movies if hasattr(self.model, 'n_movies') else None,
                'embedding_dim': self.model.embedding_dim if hasattr(self.model, 'embedding_dim') else None,
            }
        }, path)


def main():
    """Main training script for hybrid model"""
    # Configuration
    config = {
        'embedding_dim': 128,
        'hidden_dims': [256, 128, 64],
        'dropout': 0.2,
        'use_attention': True,
        'learning_rate': 0.001,
        'weight_decay': 1e-5,
        'epochs': 100,
        'batch_size': 64,
        'eval_every': 5,
        'early_stopping_patience': 15,
        'test_size': 0.2,
        'min_ratings': 5,
        'use_genres': True,
        'use_time': False,  # Set to True for TrendAwareRecommender
        'model_type': 'hybrid'  # 'hybrid' or 'trend_aware'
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
    
    # Create hybrid dataset for genre features
    dataset = HybridDataset(
        pd.read_csv('data/ratings.csv'),
        movies_path='ml-100k/u.item'
    )

    # Initialize model
    if config['model_type'] == 'trend_aware':
        model = TrendAwareRecommender(
            n_users=data['n_users'],
            n_movies=data['n_movies'],
            n_genres=dataset.n_genres,
            embedding_dim=config['embedding_dim']
        )
    else:
        model = HybridRecommender(
            n_users=data['n_users'],
            n_movies=data['n_movies'],
            n_genres=dataset.n_genres,
            embedding_dim=config['embedding_dim'],
            hidden_dims=config['hidden_dims'],
            dropout=config['dropout'],
            use_attention=config['use_attention']
        )

    logger.info(f"Initialized {type(model).__name__} with {sum(p.numel() for p in model.parameters())} parameters")

    # Train
    trainer = HybridTrainer(
        model,
        device=device,
        learning_rate=config['learning_rate'],
        weight_decay=config['weight_decay']
    )

    trainer.train(
        train_df=data['train_df'],
        test_df=data['test_df'],
        dataset=dataset,
        epochs=config['epochs'],
        batch_size=config['batch_size'],
        eval_every=config['eval_every'],
        early_stopping_patience=config['early_stopping_patience'],
        use_genres=config['use_genres'],
        use_time=config['use_time']
    )

    # Save training history
    history_path = Path('models/hybrid_training_history.json')
    history_path.parent.mkdir(parents=True, exist_ok=True)
    with open(history_path, 'w') as f:
        json.dump(trainer.history, f, indent=2)

    # Save metadata
    metadata = {
        'model_type': config['model_type'],
        'n_users': int(data['n_users']),
        'n_movies': int(data['n_movies']),
        'n_genres': dataset.n_genres,
        'embedding_dim': config['embedding_dim'],
        'hidden_dims': config['hidden_dims'],
        'use_attention': config['use_attention'],
        'use_genres': config['use_genres'],
        'use_time': config['use_time'],
        'user_id_map': {str(k): int(v) for k, v in data['user_id_map'].items()},
        'movie_id_map': {str(k): int(v) for k, v in data['movie_id_map'].items()},
        'min_rating': float(data['min_rating']),
        'max_rating': float(data['max_rating'])
    }
    
    metadata_path = Path('models/hybrid_metadata.json')
    with open(metadata_path, 'w') as f:
        json.dump(metadata, f, indent=2)

    logger.info("Hybrid model training completed and saved!")


if __name__ == '__main__':
    main()