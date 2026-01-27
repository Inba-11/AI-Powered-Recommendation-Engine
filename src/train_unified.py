"""Unified training script for NextWatch recommendation models"""

import torch
import argparse
import logging
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import load_config, Config
from src.data_preprocessing import DataPreprocessor
from src.model import MatrixFactorization
from src.models.hybrid_recommender import HybridRecommender, TrendAwareRecommender
from src.advanced_trainer import AdvancedTrainer

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_model(config: Config, n_users: int, n_movies: int, n_genres: int = 19):
    """
    Create model based on configuration.
    
    Args:
        config: Configuration object
        n_users: Number of users
        n_movies: Number of movies
        n_genres: Number of genres
    
    Returns:
        Model instance
    """
    model_type = config.model.type.lower()
    
    if model_type == 'basic':
        logger.info("Creating basic Matrix Factorization model")
        model = MatrixFactorization(
            n_users=n_users,
            n_movies=n_movies,
            embedding_dim=config.model.embedding_dim,
            dropout_rate=config.model.dropout
        )
    
    elif model_type == 'hybrid':
        logger.info("Creating Hybrid Recommender model")
        model = HybridRecommender(
            n_users=n_users,
            n_movies=n_movies,
            n_genres=n_genres,
            embedding_dim=config.model.embedding_dim,
            hidden_dims=config.model.hidden_dims,
            dropout=config.model.dropout,
            use_attention=config.model.use_attention
        )
    
    elif model_type == 'trend_aware':
        logger.info("Creating Trend-Aware Recommender model")
        model = TrendAwareRecommender(
            n_users=n_users,
            n_movies=n_movies,
            n_genres=n_genres,
            embedding_dim=config.model.embedding_dim,
            hidden_dims=config.model.hidden_dims,
            dropout=config.model.dropout
        )
    
    else:
        raise ValueError(f"Unknown model type: {model_type}")
    
    return model


def train(config: Config, resume_from: str = None):
    """
    Main training function.
    
    Args:
        config: Configuration object
        resume_from: Path to checkpoint to resume from (optional)
    """
    # Set device
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    logger.info(f"Using device: {device}")
    
    # Load and preprocess data
    logger.info("Loading and preprocessing data...")
    preprocessor = DataPreprocessor(
        min_ratings=config.training.min_ratings,
        test_size=config.training.test_size
    )
    
    ratings_path = config.get_data_path('ratings.csv')
    data = preprocessor.preprocess(str(ratings_path))
    
    logger.info(f"Dataset: {data['n_users']} users, {data['n_movies']} movies")
    logger.info(f"Train: {len(data['train_df'])} ratings, Test: {len(data['test_df'])} ratings")
    
    # Load genre data if using hybrid model
    n_genres = 19  # Default for MovieLens
    if config.model.type in ['hybrid', 'trend_aware']:
        try:
            import json
            genres_path = config.get_data_path('movie_genres.json')
            with open(genres_path, 'r') as f:
                genre_data = json.load(f)
            n_genres = len(set([g for genres in genre_data.values() for g in genres]))
            logger.info(f"Loaded {n_genres} genres")
        except Exception as e:
            logger.warning(f"Could not load genre data: {e}. Using default.")
    
    # Create model
    model = create_model(
        config=config,
        n_users=data['n_users'],
        n_movies=data['n_movies'],
        n_genres=n_genres
    )
    
    # Resume from checkpoint if specified
    if resume_from:
        logger.info(f"Resuming from checkpoint: {resume_from}")
        checkpoint = torch.load(resume_from, map_location=device)
        model.load_state_dict(checkpoint['model_state_dict'])
    
    # Create trainer
    trainer = AdvancedTrainer(
        model=model,
        device=device,
        learning_rate=config.training.learning_rate,
        weight_decay=config.training.weight_decay,
        use_amp=config.training.use_amp
    )
    
    # Train
    logger.info("Starting training...")
    trainer.train(
        train_df=data['train_df'],
        test_df=data['test_df'],
        epochs=config.training.epochs,
        batch_size=config.training.batch_size,
        eval_every=config.training.eval_every,
        early_stopping_patience=config.training.early_stopping_patience
    )
    
    # Save final model
    model_path = config.get_model_path('final_model.pth')
    model_path.parent.mkdir(parents=True, exist_ok=True)
    
    logger.info(f"Saving final model to {model_path}")
    torch.save({
        'model_state_dict': model.state_dict(),
        'config': config,
        'n_users': data['n_users'],
        'n_movies': data['n_movies'],
        'n_genres': n_genres,
        'user_id_map': data['user_id_map'],
        'movie_id_map': data['movie_id_map'],
        'min_rating': data['min_rating'],
        'max_rating': data['max_rating']
    }, model_path)
    
    logger.info("Training completed successfully!")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Train NextWatch recommendation model')
    
    parser.add_argument(
        '--config',
        type=str,
        default=None,
        help='Path to configuration YAML file'
    )
    parser.add_argument(
        '--model-type',
        type=str,
        choices=['basic', 'hybrid', 'trend_aware'],
        help='Model type (overrides config)'
    )
    parser.add_argument(
        '--epochs',
        type=int,
        help='Number of epochs (overrides config)'
    )
    parser.add_argument(
        '--batch-size',
        type=int,
        help='Batch size (overrides config)'
    )
    parser.add_argument(
        '--learning-rate',
        type=float,
        help='Learning rate (overrides config)'
    )
    parser.add_argument(
        '--resume-from',
        type=str,
        help='Path to checkpoint to resume training from'
    )
    parser.add_argument(
        '--device',
        type=str,
        choices=['cpu', 'cuda'],
        help='Device to use for training'
    )
    
    args = parser.parse_args()
    
    # Load configuration
    config = load_config(args.config)
    
    # Override with command-line arguments
    if args.model_type:
        config.model.type = args.model_type
    if args.epochs:
        config.training.epochs = args.epochs
    if args.batch_size:
        config.training.batch_size = args.batch_size
    if args.learning_rate:
        config.training.learning_rate = args.learning_rate
    
    # Log configuration
    logger.info("Configuration:")
    logger.info(f"  Model type: {config.model.type}")
    logger.info(f"  Embedding dim: {config.model.embedding_dim}")
    logger.info(f"  Learning rate: {config.training.learning_rate}")
    logger.info(f"  Epochs: {config.training.epochs}")
    logger.info(f"  Batch size: {config.training.batch_size}")
    
    # Train
    train(config, resume_from=args.resume_from)


if __name__ == '__main__':
    main()
