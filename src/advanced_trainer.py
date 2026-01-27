import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from torch.cuda.amp import autocast, GradScaler
from typing import Dict, Tuple, Optional
import numpy as np
from tqdm import tqdm
import json
from pathlib import Path


class MovieRatingDataset(Dataset):
    """Custom dataset for movie ratings with genre information"""
    
    def __init__(self,
                 user_ids: np.ndarray,
                 movie_ids: np.ndarray,
                 ratings: np.ndarray,
                 genre_ids: Optional[np.ndarray] = None,
                 time_ids: Optional[np.ndarray] = None):
        self.user_ids = torch.LongTensor(user_ids)
        self.movie_ids = torch.LongTensor(movie_ids)
        self.ratings = torch.FloatTensor(ratings)
        self.genre_ids = torch.LongTensor(genre_ids) if genre_ids is not None else None
        self.time_ids = torch.LongTensor(time_ids) if time_ids is not None else None

    def __len__(self):
        return len(self.user_ids)

    def __getitem__(self, idx):
        item = {
            'user_id': self.user_ids[idx],
            'movie_id': self.movie_ids[idx],
            'rating': self.ratings[idx]
        }
        
        if self.genre_ids is not None:
            item['genre_id'] = self.genre_ids[idx]
        if self.time_ids is not None:
            item['time_id'] = self.time_ids[idx]
            
        return item


class HybridTrainer:
    """Advanced trainer with multiple loss functions and regularization"""
    
    def __init__(self,
                 model: nn.Module,
                 device: str = 'cuda' if torch.cuda.is_available() else 'cpu',
                 learning_rate: float = 0.001,
                 weight_decay: float = 1e-5,
                 use_amp: bool = True):
        self.model = model.to(device)
        self.device = device
        self.use_amp = use_amp
        
        # Optimizer with weight decay for regularization
        self.optimizer = optim.AdamW(
            model.parameters(),
            lr=learning_rate,
            weight_decay=weight_decay
        )
        
        # Learning rate scheduler
        self.scheduler = optim.lr_scheduler.ReduceLROnPlateau(
            self.optimizer,
            mode='min',
            factor=0.5,
            patience=3
        )
        
        # Loss functions
        self.mse_loss = nn.MSELoss()
        self.bce_loss = nn.BCELoss()
        
        # Mixed precision training
        self.scaler = GradScaler() if use_amp else None
        
        # Training history
        self.history = {
            'train_loss': [],
            'val_loss': [],
            'train_rmse': [],
            'val_rmse': []
        }

    def train_epoch(self, train_loader: DataLoader) -> Tuple[float, float]:
        """Train for one epoch"""
        self.model.train()
        total_loss = 0
        total_mse = 0
        n_batches = 0
        
        pbar = tqdm(train_loader, desc='Training')
        for batch in pbar:
            user_ids = batch['user_id'].to(self.device)
            movie_ids = batch['movie_id'].to(self.device)
            ratings = batch['rating'].to(self.device)
            
            genre_ids = batch.get('genre_id', None)
            if genre_ids is not None:
                genre_ids = genre_ids.to(self.device)
                
            time_ids = batch.get('time_id', None)
            if time_ids is not None:
                time_ids = time_ids.to(self.device)

            self.optimizer.zero_grad()
            
            # Mixed precision training
            if self.use_amp:
                with autocast():
                    if time_ids is not None:
                        predictions = self.model(user_ids, movie_ids, genre_ids, time_ids)
                    else:
                        predictions = self.model(user_ids, movie_ids, genre_ids)
                    loss = self.mse_loss(predictions, ratings)
                
                self.scaler.scale(loss).backward()
                self.scaler.step(self.optimizer)
                self.scaler.update()
            else:
                if time_ids is not None:
                    predictions = self.model(user_ids, movie_ids, genre_ids, time_ids)
                else:
                    predictions = self.model(user_ids, movie_ids, genre_ids)
                loss = self.mse_loss(predictions, ratings)
                loss.backward()
                self.optimizer.step()

            total_loss += loss.item()
            total_mse += loss.item()
            n_batches += 1
            
            pbar.set_postfix({
                'loss': f'{loss.item():.4f}',
                'rmse': f'{np.sqrt(loss.item()):.4f}'
            })

        avg_loss = total_loss / n_batches
        avg_rmse = np.sqrt(total_mse / n_batches)
        return avg_loss, avg_rmse

    @torch.no_grad()
    def validate(self, val_loader: DataLoader) -> Tuple[float, float]:
        """Validate the model"""
        self.model.eval()
        total_loss = 0
        total_mse = 0
        n_batches = 0
        
        for batch in tqdm(val_loader, desc='Validation'):
            user_ids = batch['user_id'].to(self.device)
            movie_ids = batch['movie_id'].to(self.device)
            ratings = batch['rating'].to(self.device)
            
            genre_ids = batch.get('genre_id', None)
            if genre_ids is not None:
                genre_ids = genre_ids.to(self.device)
                
            time_ids = batch.get('time_id', None)
            if time_ids is not None:
                time_ids = time_ids.to(self.device)

            if time_ids is not None:
                predictions = self.model(user_ids, movie_ids, genre_ids, time_ids)
            else:
                predictions = self.model(user_ids, movie_ids, genre_ids)
            loss = self.mse_loss(predictions, ratings)
            
            total_loss += loss.item()
            total_mse += loss.item()
            n_batches += 1

        avg_loss = total_loss / n_batches
        avg_rmse = np.sqrt(total_mse / n_batches)
        return avg_loss, avg_rmse

    def fit(self,
            train_loader: DataLoader,
            val_loader: DataLoader,
            epochs: int = 50,
            early_stopping_patience: int = 5):
        """Train the model with early stopping"""
        best_val_loss = float('inf')
        patience_counter = 0
        
        for epoch in range(epochs):
            print(f'\nEpoch {epoch + 1}/{epochs}')
            
            # Train
            train_loss, train_rmse = self.train_epoch(train_loader)
            
            # Validate
            val_loss, val_rmse = self.validate(val_loader)
            
            # Update scheduler
            self.scheduler.step(val_loss)
            
            # Save history
            self.history['train_loss'].append(train_loss)
            self.history['val_loss'].append(val_loss)
            self.history['train_rmse'].append(train_rmse)
            self.history['val_rmse'].append(val_rmse)
            
            print(f'Train Loss: {train_loss:.4f}, Train RMSE: {train_rmse:.4f}')
            print(f'Val Loss: {val_loss:.4f}, Val RMSE: {val_rmse:.4f}')
            
            # Early stopping
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                patience_counter = 0
                self.save_checkpoint('models/best_model.pth')
                print('✓ Saved best model')
            else:
                patience_counter += 1
                if patience_counter >= early_stopping_patience:
                    print(f'\nEarly stopping triggered after {epoch + 1} epochs')
                    break

    def save_checkpoint(self, filename: str):
        """Save model checkpoint"""
        Path(filename).parent.mkdir(parents=True, exist_ok=True)
        checkpoint = {
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'history': self.history
        }
        torch.save(checkpoint, filename)

    def load_checkpoint(self, filename: str):
        """Load model checkpoint"""
        checkpoint = torch.load(filename, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
        self.history = checkpoint.get('history', self.history)


def prepare_data(ratings_file: str,
                 genres_file: str,
                 test_size: float = 0.2,
                 batch_size: int = 1024) -> Tuple[DataLoader, DataLoader, Dict]:
    """Prepare data loaders and metadata
    
    Expected format:
    - ratings_file: CSV with columns [user_id, movie_id, rating, timestamp]
    - genres_file: JSON with movie_id -> list of genre IDs
    """
    import pandas as pd
    from sklearn.model_selection import train_test_split
    
    # Load ratings
    df = pd.read_csv(ratings_file)
    
    # Load genres
    with open(genres_file, 'r') as f:
        movie_genres = json.load(f)
    
    # Create mappings
    user_ids = df['user_id'].unique()
    movie_ids = df['movie_id'].unique()
    user_to_idx = {uid: idx for idx, uid in enumerate(user_ids)}
    movie_to_idx = {mid: idx for idx, mid in enumerate(movie_ids)}
    
    # Map to indices
    df['user_idx'] = df['user_id'].map(user_to_idx)
    df['movie_idx'] = df['movie_id'].map(movie_to_idx)
    
    # Normalize ratings to [0, 1]
    min_rating = df['rating'].min()
    max_rating = df['rating'].max()
    df['normalized_rating'] = (df['rating'] - min_rating) / (max_rating - min_rating)
    
    # Split data
    train_df, val_df = train_test_split(df, test_size=test_size, random_state=42)
    
    # Create datasets
    train_dataset = MovieRatingDataset(
        train_df['user_idx'].values,
        train_df['movie_idx'].values,
        train_df['normalized_rating'].values
    )
    
    val_dataset = MovieRatingDataset(
        val_df['user_idx'].values,
        val_df['movie_idx'].values,
        val_df['normalized_rating'].values
    )
    
    # Create dataloaders
    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=4,
        pin_memory=True
    )
    
    val_loader = DataLoader(
        val_dataset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=4,
        pin_memory=True
    )
    
    metadata = {
        'n_users': len(user_ids),
        'n_movies': len(movie_ids),
        'n_genres': 20,  # Adjust based on your data
        'user_to_idx': user_to_idx,
        'movie_to_idx': movie_to_idx,
        'min_rating': float(min_rating),
        'max_rating': float(max_rating)
    }
    
    return train_loader, val_loader, metadata