import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Dict, List, Tuple
import numpy as np


class HybridRecommender(nn.Module):
    """Advanced Hybrid Recommender combining:
    - Neural Collaborative Filtering (NCF)
    - Content-based features (genres, metadata)
    - Attention mechanism for feature importance
    - Multi-task learning (rating prediction + ranking)
    """
    
    def __init__(self,
                 n_users: int,
                 n_movies: int,
                 n_genres: int,
                 embedding_dim: int = 128,
                 hidden_dims: List[int] = [256, 128, 64],
                 dropout: float = 0.2,
                 use_attention: bool = True):
        super(HybridRecommender, self).__init__()
        
        self.n_users = n_users
        self.n_movies = n_movies
        self.embedding_dim = embedding_dim
        self.use_attention = use_attention
        
        # === User & Movie Embeddings (GMF path) ===
        self.user_embedding_gmf = nn.Embedding(n_users, embedding_dim)
        self.movie_embedding_gmf = nn.Embedding(n_movies, embedding_dim)
        
        # === User & Movie Embeddings (MLP path) ===
        self.user_embedding_mlp = nn.Embedding(n_users, embedding_dim)
        self.movie_embedding_mlp = nn.Embedding(n_movies, embedding_dim)
        
        # === Content Features ===
        self.genre_embedding = nn.Embedding(n_genres, 32)
        
        # === MLP Layers ===
        mlp_input_dim = embedding_dim * 2 + 32  # user + movie + genre
        self.mlp_layers = nn.ModuleList()
        prev_dim = mlp_input_dim
        
        for hidden_dim in hidden_dims:
            self.mlp_layers.append(nn.Linear(prev_dim, hidden_dim))
            self.mlp_layers.append(nn.BatchNorm1d(hidden_dim))
            self.mlp_layers.append(nn.ReLU())
            self.mlp_layers.append(nn.Dropout(dropout))
            prev_dim = hidden_dim
        
        # === Attention Mechanism ===
        if use_attention:
            self.attention = nn.Sequential(
                nn.Linear(embedding_dim, embedding_dim // 2),
                nn.Tanh(),
                nn.Linear(embedding_dim // 2, 1)
            )
        
        # === Final Prediction Layers ===
        # Combine GMF and MLP outputs
        final_input_dim = embedding_dim + hidden_dims[-1]
        self.final_layer = nn.Sequential(
            nn.Linear(final_input_dim, 64),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, 1)
        )
        
        # === Bias Terms ===
        self.user_bias = nn.Embedding(n_users, 1)
        self.movie_bias = nn.Embedding(n_movies, 1)
        self.global_bias = nn.Parameter(torch.zeros(1))
        
        # Initialize weights
        self._init_weights()
    
    def _init_weights(self):
        """Xavier initialization for better convergence"""
        for m in self.modules():
            if isinstance(m, nn.Embedding):
                nn.init.xavier_normal_(m.weight)
            elif isinstance(m, nn.Linear):
                nn.init.xavier_normal_(m.weight)
                if m.bias is not None:
                    nn.init.zeros_(m.bias)
    
    def forward(self, user_ids: torch.Tensor, movie_ids: torch.Tensor,
                genre_ids: torch.Tensor = None) -> torch.Tensor:
        """Forward pass
        
        Args:
            user_ids: (batch_size,)
            movie_ids: (batch_size,)
            genre_ids: (batch_size, n_genres_per_movie) - multi-hot encoded genres
            
        Returns:
            predictions: (batch_size,) - predicted ratings in [0, 1]
        """
        # === GMF Path (Element-wise Product) ===
        user_emb_gmf = self.user_embedding_gmf(user_ids)  # (batch, embed_dim)
        movie_emb_gmf = self.movie_embedding_gmf(movie_ids)
        
        if self.use_attention:
            # Apply attention to movie embeddings
            attn_weights = self.attention(movie_emb_gmf)  # (batch, 1)
            attn_weights = F.softmax(attn_weights, dim=0)
            movie_emb_gmf = movie_emb_gmf * attn_weights
        
        gmf_output = user_emb_gmf * movie_emb_gmf  # (batch, embed_dim)
        
        # === MLP Path ===
        user_emb_mlp = self.user_embedding_mlp(user_ids)
        movie_emb_mlp = self.movie_embedding_mlp(movie_ids)
        
        # Process genre features
        if genre_ids is not None:
            # genre_ids is multi-hot: (batch, n_genres_per_movie)
            genre_embs = self.genre_embedding(genre_ids)  # (batch, n_genres, 32)
            genre_features = genre_embs.mean(dim=1)  # Average pooling: (batch, 32)
        else:
            genre_features = torch.zeros(user_ids.size(0), 32, device=user_ids.device)
        
        # Concatenate all features for MLP
        mlp_input = torch.cat([user_emb_mlp, movie_emb_mlp, genre_features], dim=1)
        
        # Pass through MLP layers
        mlp_output = mlp_input
        for layer in self.mlp_layers:
            mlp_output = layer(mlp_output)
        
        # === Combine GMF and MLP ===
        combined = torch.cat([gmf_output, mlp_output], dim=1)
        prediction = self.final_layer(combined).squeeze()
        
        # === Add Bias Terms ===
        user_b = self.user_bias(user_ids).squeeze()
        movie_b = self.movie_bias(movie_ids).squeeze()
        prediction = prediction + user_b + movie_b + self.global_bias
        
        # Clamp to [0, 1]
        return torch.sigmoid(prediction)
    
    def get_user_embedding(self, user_ids: torch.Tensor) -> torch.Tensor:
        """Get combined user embeddings for similarity computation"""
        emb_gmf = self.user_embedding_gmf(user_ids)
        emb_mlp = self.user_embedding_mlp(user_ids)
        return torch.cat([emb_gmf, emb_mlp], dim=1)
    
    def get_movie_embedding(self, movie_ids: torch.Tensor) -> torch.Tensor:
        """Get combined movie embeddings for similarity computation"""
        emb_gmf = self.movie_embedding_gmf(movie_ids)
        emb_mlp = self.movie_embedding_mlp(movie_ids)
        return torch.cat([emb_gmf, emb_mlp], dim=1)


class TrendAwareRecommender(nn.Module):
    """Extends HybridRecommender with temporal dynamics
    Models changing user preferences over time
    """
    
    def __init__(self,
                 n_users: int,
                 n_movies: int,
                 n_genres: int,
                 embedding_dim: int = 128,
                 time_bins: int = 12  # e.g., months
                 ):
        super(TrendAwareRecommender, self).__init__()
        
        # Base hybrid model
        self.base_model = HybridRecommender(n_users, n_movies, n_genres, embedding_dim)
        
        # Temporal components
        self.time_embedding = nn.Embedding(time_bins, 32)
        self.temporal_adjustment = nn.Sequential(
            nn.Linear(32, 64),
            nn.ReLU(),
            nn.Linear(64, 1)
        )
    
    def forward(self,
                user_ids: torch.Tensor,
                movie_ids: torch.Tensor,
                genre_ids: torch.Tensor = None,
                time_ids: torch.Tensor = None) -> torch.Tensor:
        """Forward pass with temporal adjustment"""
        # Get base prediction
        base_pred = self.base_model(user_ids, movie_ids, genre_ids)
        
        if time_ids is not None:
            # Add temporal adjustment
            time_emb = self.time_embedding(time_ids)
            temporal_adj = self.temporal_adjustment(time_emb).squeeze()
            base_pred = base_pred + 0.1 * torch.tanh(temporal_adj)  # Small adjustment
        
        return torch.clamp(base_pred, 0, 1)