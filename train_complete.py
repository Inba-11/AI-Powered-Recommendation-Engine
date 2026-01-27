"""Complete training script for Hybrid Recommender with advanced features"""

import torch
import pandas as pd
import numpy as np
import json
from pathlib import Path
import logging
from sklearn.model_selection import train_test_split
import sys

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

try:
    from src.models.hybrid_recommender import HybridRecommender, TrendAwareRecommender
    from src.advanced_trainer import HybridTrainer, MovieRatingDataset
except ImportError as e:
    print(f"Import error: {e}")
    print("Make sure you're running from the project root directory")
    sys.exit(1)

from torch.utils.data import DataLoader

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_genre_mapping(movies_path: str = 'ml-100k/u.item') -> dict:
    """Create genre mapping from MovieLens data"""
    try:
        # MovieLens genre names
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
        movie_genres = {}
        for idx, row in enumerate(genre_cols):
            movie_id = movies_df.iloc[idx, 0]  # First column is movie_id
            genres = [i for i, val in enumerate(row) if val == 1]
            movie_genres[str(movie_id)] = genres if genres else [0]  # Default to 'unknown'
        
        # Save genre mapping
        Path('data').mkdir(exist_ok=True)
        with open('data/movie_genres.json', 'w') as f:
            json.dump(movie_genres, f, indent=2)
        
        logger.info(f"Created genre mapping for {len(movie_genres)} movies")
        return movie_genres
        
    except Exception as e:
        logger.error(f"Error creating genre mapping: {e}")
        return {}


def create_movies_data(movies_path: str = 'ml-100k/u.item') -> dict:
    """Create comprehensive movie data file"""
    try:
        movies_df = pd.read_csv(
            movies_path,
            sep='|',
            header=None,
            encoding='latin-1'
        )
        
        # Genre names
        genre_names = [
            'unknown', 'Action', 'Adventure', 'Animation', 'Children', 'Comedy',
            'Crime', 'Documentary', 'Drama', 'Fantasy', 'Film-Noir', 'Horror',
            'Musical', 'Mystery', 'Romance', 'Sci-Fi', 'Thriller', 'War', 'Western'
        ]
        
        movies_data = {}
        for idx, row in movies_df.iterrows():
            movie_id = row.iloc[0]
            title = row.iloc[1]
            
            # Extract genres
            genre_cols = row.iloc[5:24].values
            genres = [genre_names[i] for i, val in enumerate(genre_cols) if val == 1]
            if not genres:
                genres = ['unknown']
            
            # Extract year from title if available
            year = None
            if '(' in title and ')' in title:
                try:
                    year_str = title.split('(')[-1].split(')')[0]
                    if year_str.isdigit() and len(year_str) == 4:
                        year = int(year_str)
                except:
                    pass
            
            movies_data[str(movie_id)] = {
                'id': int(movie_id),
                'title': title,
                'genres': genres,
                'year': year,
                'poster_url': None  # Could be populated from external API
            }
        
        # Save movies data
        with open('data/movies.json', 'w') as f:
            json.dump(movies_data, f, indent=2)
        
        logger.info(f"Created movie data for {len(movies_data)} movies")
        return movies_data
        
    except Exception as e:
        logger.error(f"Error creating movies data: {e}")
        return {}


def prepare_training_data():
    """Prepare all training data files"""
    logger.info("Preparing training data...")
    
    # Create genre mapping
    movie_genres = create_genre_mapping()
    
    # Create movies data
    movies_data = create_movies_data()
    
    # Load and prepare ratings data
    ratings_df = pd.read_csv('data/ratings.csv')
    
    # Create user and movie mappings
    user_ids = sorted(ratings_df['userId'].unique())
    movie_ids = sorted(ratings_df['movieId'].unique())
    
    user_to_idx = {uid: idx for idx, uid in enumerate(user_ids)}
    movie_to_idx = {mid: idx for idx, mid in enumerate(movie_ids)}
    
    # Map to indices
    ratings_df['user_idx'] = ratings_df['userId'].map(user_to_idx)
    ratings_df['movie_idx'] = ratings_df['movieId'].map(movie_to_idx)
    
    # Normalize ratings to [0, 1]
    min_rating = ratings_df['rating'].min()
    max_rating = ratings_df['rating'].max()
    ratings_df['normalized_rating'] = (ratings_df['rating'] - min_rating) / (max_rating - min_rating)
    
    # Split data
    train_df, val_df = train_test_split(ratings_df, test_size=0.2, random_state=42)
    
    # Create genre features for training data
    def get_genre_features(movie_ids, max_genres=5):
        genre_features = np.zeros((len(movie_ids), max_genres), dtype=np.int64)
        for i, movie_id in enumerate(movie_ids):
            genres = movie_genres.get(str(movie_id), [0])
            genres = genres[:max_genres] + [0] * (max_genres - len(genres))
            genre_features[i] = genres[:max_genres]
        return genre_features
    
    train_genres = get_genre_features(train_df['movieId'].values)
    val_genres = get_genre_features(val_df['movieId'].values)
    
    # Create datasets
    train_dataset = MovieRatingDataset(
        train_df['user_idx'].values,
        train_df['movie_idx'].values,
        train_df['normalized_rating'].values,
        genre_ids=train_genres
    )
    
    val_dataset = MovieRatingDataset(
        val_df['user_idx'].values,
        val_df['movie_idx'].values,
        val_df['normalized_rating'].values,
        genre_ids=val_genres
    )
    
    # Create dataloaders
    train_loader = DataLoader(
        train_dataset,
        batch_size=32,  # Reduced batch size
        shuffle=True,
        num_workers=0,  # Disabled for Windows compatibility
        pin_memory=False  # Disabled for CPU
    )
    
    val_loader = DataLoader(
        val_dataset,
        batch_size=32,  # Reduced batch size
        shuffle=False,
        num_workers=0,  # Disabled for Windows compatibility
        pin_memory=False  # Disabled for CPU
    )
    
    # Create metadata
    metadata = {
        'n_users': len(user_ids),
        'n_movies': len(movie_ids),
        'n_genres': 19,  # MovieLens has 19 genres
        'user_to_idx': {str(k): int(v) for k, v in user_to_idx.items()},
        'movie_to_idx': {str(k): int(v) for k, v in movie_to_idx.items()},
        'min_rating': float(min_rating),
        'max_rating': float(max_rating)
    }
    
    return train_loader, val_loader, metadata


def main():
    """Main training function"""
    logger.info("🚀 Starting Hybrid Recommender Training")
    
    # Configuration
    config = {
        'embedding_dim': 128,
        'hidden_dims': [256, 128, 64],
        'dropout': 0.2,
        'use_attention': True,
        'learning_rate': 0.001,
        'weight_decay': 1e-5,
        'epochs': 10,  # Reduced for faster training
        'early_stopping_patience': 5,
        'use_amp': False,  # Disabled for CPU
        'model_type': 'hybrid'  # 'hybrid' or 'trend_aware'
    }
    
    # Set device
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    logger.info(f"Using device: {device}")
    
    # Prepare data
    train_loader, val_loader, metadata = prepare_training_data()
    
    logger.info(f"Training data: {len(train_loader.dataset)} samples")
    logger.info(f"Validation data: {len(val_loader.dataset)} samples")
    logger.info(f"Users: {metadata['n_users']}, Movies: {metadata['n_movies']}")
    
    # Initialize model
    if config['model_type'] == 'trend_aware':
        model = TrendAwareRecommender(
            n_users=metadata['n_users'],
            n_movies=metadata['n_movies'],
            n_genres=metadata['n_genres'],
            embedding_dim=config['embedding_dim']
        )
    else:
        model = HybridRecommender(
            n_users=metadata['n_users'],
            n_movies=metadata['n_movies'],
            n_genres=metadata['n_genres'],
            embedding_dim=config['embedding_dim'],
            hidden_dims=config['hidden_dims'],
            dropout=config['dropout'],
            use_attention=config['use_attention']
        )
    
    # Count parameters
    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    
    logger.info(f"Model: {type(model).__name__}")
    logger.info(f"Total parameters: {total_params:,}")
    logger.info(f"Trainable parameters: {trainable_params:,}")
    
    # Initialize trainer
    trainer = HybridTrainer(
        model=model,
        device=device,
        learning_rate=config['learning_rate'],
        weight_decay=config['weight_decay'],
        use_amp=config['use_amp']
    )
    
    # Train model
    logger.info("Starting training...")
    trainer.fit(
        train_loader=train_loader,
        val_loader=val_loader,
        epochs=config['epochs'],
        early_stopping_patience=config['early_stopping_patience']
    )
    
    # Save final model and metadata
    Path('models').mkdir(exist_ok=True)
    
    # Save metadata
    with open('models/metadata.json', 'w') as f:
        json.dump(metadata, f, indent=2)
    
    # Save training history
    with open('models/training_history.json', 'w') as f:
        json.dump(trainer.history, f, indent=2)
    
    # Save final model
    final_checkpoint = {
        'model_state_dict': model.state_dict(),
        'config': config,
        'metadata': metadata,
        'history': trainer.history
    }
    torch.save(final_checkpoint, 'models/final_model.pth')
    
    logger.info("✅ Training completed successfully!")
    logger.info(f"Best validation RMSE: {min(trainer.history['val_rmse']):.4f}")
    logger.info("Models saved to 'models/' directory")
    
    # Print summary
    print("\n" + "="*60)
    print("🎯 TRAINING SUMMARY")
    print("="*60)
    print(f"Model Type: {config['model_type']}")
    print(f"Parameters: {total_params:,}")
    print(f"Training Samples: {len(train_loader.dataset):,}")
    print(f"Validation Samples: {len(val_loader.dataset):,}")
    print(f"Best Val RMSE: {min(trainer.history['val_rmse']):.4f}")
    print(f"Final Train RMSE: {trainer.history['train_rmse'][-1]:.4f}")
    print(f"Epochs Trained: {len(trainer.history['train_loss'])}")
    print("\n📁 Files Created:")
    print("  • models/best_model.pth (best model)")
    print("  • models/final_model.pth (final model)")
    print("  • models/metadata.json (model metadata)")
    print("  • models/training_history.json (training metrics)")
    print("  • data/movies.json (movie data)")
    print("  • data/movie_genres.json (genre mapping)")
    print("\n🚀 Next Steps:")
    print("  • Run: python api_hybrid.py (start API server)")
    print("  • Run: python compare_models.py (compare with traditional MF)")
    print("  • Test API at: http://localhost:8000/docs")


if __name__ == '__main__':
    main()