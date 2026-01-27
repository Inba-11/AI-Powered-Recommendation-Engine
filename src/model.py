"""PyTorch Matrix Factorization Model with Optimizations"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch import Tensor
from typing import Optional, Tuple, Dict, Any, Union
import logging
import math
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MatrixFactorization(nn.Module):
    """Matrix Factorization model using PyTorch"""

    def __init__(
        self,
        n_users: int,
        n_movies: int,
        embedding_dim: int = 50,
        dropout_rate: float = 0.2,
        device: Optional[Union[str, torch.device]] = None
    ) -> None:
        """
        Initialize MF model with optimizations.
        
        Args:
            n_users: Number of unique users
            n_movies: Number of unique movies
            embedding_dim: Dimension of latent factors
            dropout_rate: Dropout probability
            device: Device to run the model on (cuda/cpu)
        """
        super().__init__()
        
        self.n_users = n_users
        self.n_movies = n_movies
        self.embedding_dim = embedding_dim
        self.device = torch.device(device) if device else torch.device('cuda' if torch.cuda.is_available() else 'cpu')

        # Initialize embeddings with Xavier/Glorot initialization
        self.user_embedding = nn.Embedding(n_users, embedding_dim)
        self.movie_embedding = nn.Embedding(n_movies, embedding_dim)
        
        # Initialize bias terms
        self.user_bias = nn.Embedding(n_users, 1)
        self.movie_bias = nn.Embedding(n_movies, 1)
        self.global_bias = nn.Parameter(torch.zeros(1))
        
        # Store dropout rate but use F.dropout in forward for better performance
        self.dropout_rate = dropout_rate
        
        # Initialize weights
        self._init_weights()
        
        # Move model to device
        self.to(self.device)
        
        # Use automatic mixed precision
        self.scaler = torch.amp.GradScaler('cuda', enabled=self.device.type == 'cuda')
        
        logger.info(
            f"Initialized MF model: {n_users} users, {n_movies} movies, "
            f"embedding_dim={embedding_dim}, device={self.device}"
        )

    def _init_weights(self) -> None:
        """Initialize weights using Xavier/Glorot initialization."""
        # Scale factor for Xavier initialization
        scale = 1.0 / math.sqrt(self.embedding_dim)
        
        # Initialize embeddings
        nn.init.xavier_uniform_(self.user_embedding.weight, gain=scale)
        nn.init.xavier_uniform_(self.movie_embedding.weight, gain=scale)
        
        # Initialize biases
        nn.init.constant_(self.user_bias.weight, 0.0)
        nn.init.constant_(self.movie_bias.weight, 0.0)
        nn.init.constant_(self.global_bias, 0.0)
    
    @torch.amp.autocast('cuda')
    def forward(
        self,
        user_ids: torch.Tensor,
        movie_ids: torch.Tensor,
        inference: bool = False
    ) -> torch.Tensor:
        """
        Forward pass to predict ratings with optimizations.
        
        Args:
            user_ids: Tensor of user IDs (batch_size,)
            movie_ids: Tensor of movie IDs (batch_size,)
            inference: If True, runs in inference mode (no dropout)
            
        Returns:
            Predicted ratings (batch_size,)
        """
        # Move tensors to the same device as model if needed
        if user_ids.device != self.device:
            user_ids = user_ids.to(self.device)
            movie_ids = movie_ids.to(self.device)
        
        # Get embeddings with optional dropout
        user_emb = self.user_embedding(user_ids)
        movie_emb = self.movie_embedding(movie_ids)
        
        # Apply dropout if not in inference mode and dropout_rate > 0
        if self.training and not inference and self.dropout_rate > 0:
            user_emb = F.dropout(user_emb, p=self.dropout_rate, training=True, inplace=False)
            movie_emb = F.dropout(movie_emb, p=self.dropout_rate, training=True, inplace=False)
        
        # Calculate interaction term
        interaction = (user_emb * movie_emb).sum(dim=1)
        
        # Get biases
        user_bias = self.user_bias(user_ids).squeeze()
        movie_bias = self.movie_bias(movie_ids).squeeze()
        
        # Combine with biases
        predictions = interaction + user_bias + movie_bias + self.global_bias
        
        # Clip predictions to [0, 1] range
        return torch.clamp(predictions, min=0.0, max=1.0)

    def get_user_factors(self, detach: bool = True) -> torch.Tensor:
        """
        Get user embedding matrix.
        
        Args:
            detach: If True, returns a detached tensor
            
        Returns:
            User embedding matrix (n_users, embedding_dim)
        """
        if detach:
            return self.user_embedding.weight.detach().cpu()
        return self.user_embedding.weight

    def get_movie_factors(self, detach: bool = True) -> torch.Tensor:
        """
        Get movie embedding matrix.
        
        Args:
            detach: If True, returns a detached tensor
            
        Returns:
            Movie embedding matrix (n_movies, embedding_dim)
        """
        if detach:
            return self.movie_embedding.weight.detach().cpu()
        return self.movie_embedding.weight

    def save_model(self, path: str, **metadata) -> None:
        """
        Save the model state and metadata.
        
        Args:
            path: Path to save the model
            **metadata: Additional metadata to save
        """
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        state = {
            'model_state_dict': self.state_dict(),
            'config': {
                'n_users': self.n_users,
                'n_movies': self.n_movies,
                'embedding_dim': self.embedding_dim,
                'dropout_rate': self.dropout_rate,
                'device': str(self.device)
            },
            'metadata': metadata or {}
        }
        
        torch.save(state, path)
        logger.info(f"Model saved to {path}")

    @classmethod
    def from_pretrained(
        cls,
        path: str,
        device: Optional[Union[str, torch.device]] = None,
        **override_config
    ) -> 'MatrixFactorization':
        """
        Load a pretrained model from a file.
        
        Args:
            path: Path to the saved model
            device: Device to load the model on
            **override_config: Configuration overrides
            
        Returns:
            Loaded MatrixFactorization instance
        """
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Model file not found: {path}")
        
        # Load checkpoint
        checkpoint = torch.load(path, map_location='cpu', weights_only=True)
        config = checkpoint.get('config', {})
        config.update(override_config)
        
        # Create model instance
        model = cls(
            n_users=config['n_users'],
            n_movies=config['n_movies'],
            embedding_dim=config['embedding_dim'],
            dropout_rate=config.get('dropout_rate', 0.2),
            device=device or config.get('device')
        )
        
        # Load state dict
        model.load_state_dict(checkpoint['model_state_dict'])
        model.eval()
        
        logger.info(f"Loaded model from {path}")
        return model
    
    def clip_gradients(self, max_norm: float = 1.0) -> None:
        """Clip gradients to prevent exploding gradients."""
        if max_norm > 0:
            torch.nn.utils.clip_grad_norm_(self.parameters(), max_norm)
    
    def get_optimizer(self, lr: float = 0.001, weight_decay: float = 1e-5) -> torch.optim.Optimizer:
        """Get an Adam optimizer with weight decay for the model."""
        return torch.optim.Adam(
            self.parameters(),
            lr=lr,
            weight_decay=weight_decay,
            amsgrad=True  # Use AMSGrad variant
        )
        
    def get_scheduler(self, optimizer: torch.optim.Optimizer, **kwargs) -> torch.optim.lr_scheduler._LRScheduler:
        """Get a learning rate scheduler."""
        return torch.optim.lr_scheduler.ReduceLROnPlateau(
            optimizer,
            mode='min',
            patience=5,
            factor=0.5,
            verbose=True,
            **kwargs
        )
