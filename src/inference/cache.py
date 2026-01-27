"""Caching layer for NextWatch recommendation system"""

import json
import pickle
import hashlib
from pathlib import Path
from typing import Any, Optional, Callable
from functools import wraps
import time
import logging

logger = logging.getLogger(__name__)


class SimpleCache:
    """Simple file-based cache for recommendations"""
    
    def __init__(self, cache_dir: str = "cache", ttl: int = 3600):
        """
        Initialize cache.
        
        Args:
            cache_dir: Directory to store cache files
            ttl: Time-to-live in seconds (default: 1 hour)
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.ttl = ttl
        self.stats = {"hits": 0, "misses": 0}
    
    def _get_cache_key(self, key: str) -> str:
        """Generate cache key hash"""
        return hashlib.md5(key.encode()).hexdigest()
    
    def _get_cache_path(self, key: str) -> Path:
        """Get path to cache file"""
        cache_key = self._get_cache_key(key)
        return self.cache_dir / f"{cache_key}.pkl"
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found/expired
        """
        cache_path = self._get_cache_path(key)
        
        if not cache_path.exists():
            self.stats["misses"] += 1
            return None
        
        try:
            with open(cache_path, 'rb') as f:
                data = pickle.load(f)
            
            # Check if expired
            if time.time() - data['timestamp'] > self.ttl:
                cache_path.unlink()
                self.stats["misses"] += 1
                return None
            
            self.stats["hits"] += 1
            logger.debug(f"Cache hit for key: {key}")
            return data['value']
        
        except Exception as e:
            logger.warning(f"Cache read error: {e}")
            self.stats["misses"] += 1
            return None
    
    def set(self, key: str, value: Any):
        """
        Set value in cache.
        
        Args:
            key: Cache key
            value: Value to cache
        """
        cache_path = self._get_cache_path(key)
        
        try:
            data = {
                'value': value,
                'timestamp': time.time()
            }
            with open(cache_path, 'wb') as f:
                pickle.dump(data, f)
            logger.debug(f"Cached value for key: {key}")
        except Exception as e:
            logger.warning(f"Cache write error: {e}")
    
    def clear(self):
        """Clear all cache files"""
        for cache_file in self.cache_dir.glob("*.pkl"):
            cache_file.unlink()
        self.stats = {"hits": 0, "misses": 0}
        logger.info("Cache cleared")
    
    def get_stats(self) -> dict:
        """Get cache statistics"""
        total = self.stats["hits"] + self.stats["misses"]
        hit_rate = self.stats["hits"] / total if total > 0 else 0
        return {
            "hits": self.stats["hits"],
            "misses": self.stats["misses"],
            "total_requests": total,
            "hit_rate": hit_rate
        }


def cached(cache_instance: SimpleCache, key_func: Optional[Callable] = None):
    """
    Decorator for caching function results.
    
    Args:
        cache_instance: Cache instance to use
        key_func: Function to generate cache key from args/kwargs
    
    Example:
        @cached(cache, key_func=lambda user_id, n: f"rec_{user_id}_{n}")
        def get_recommendations(user_id, n=10):
            # expensive computation
            return recommendations
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Generate cache key
            if key_func:
                cache_key = key_func(*args, **kwargs)
            else:
                # Default: use function name and args
                cache_key = f"{func.__name__}_{args}_{kwargs}"
            
            # Try to get from cache
            result = cache_instance.get(cache_key)
            if result is not None:
                return result
            
            # Compute and cache
            result = func(*args, **kwargs)
            cache_instance.set(cache_key, result)
            return result
        
        return wrapper
    return decorator


class PrecomputedEmbeddings:
    """Precomputed embeddings for fast similarity search"""
    
    def __init__(self, embeddings_dir: str = "models/embeddings"):
        """
        Initialize precomputed embeddings storage.
        
        Args:
            embeddings_dir: Directory to store embeddings
        """
        self.embeddings_dir = Path(embeddings_dir)
        self.embeddings_dir.mkdir(parents=True, exist_ok=True)
        self.user_embeddings = None
        self.movie_embeddings = None
        self.similarity_matrix = None
    
    def save_embeddings(self, user_embeddings, movie_embeddings):
        """
        Save precomputed embeddings.
        
        Args:
            user_embeddings: User embedding matrix
            movie_embeddings: Movie embedding matrix
        """
        import numpy as np
        
        user_path = self.embeddings_dir / "user_embeddings.npy"
        movie_path = self.embeddings_dir / "movie_embeddings.npy"
        
        np.save(user_path, user_embeddings)
        np.save(movie_path, movie_embeddings)
        
        logger.info(f"Saved embeddings: {user_embeddings.shape}, {movie_embeddings.shape}")
    
    def load_embeddings(self):
        """Load precomputed embeddings"""
        import numpy as np
        
        user_path = self.embeddings_dir / "user_embeddings.npy"
        movie_path = self.embeddings_dir / "movie_embeddings.npy"
        
        if user_path.exists() and movie_path.exists():
            self.user_embeddings = np.load(user_path)
            self.movie_embeddings = np.load(movie_path)
            logger.info(f"Loaded embeddings: {self.user_embeddings.shape}, {self.movie_embeddings.shape}")
            return True
        
        logger.warning("Precomputed embeddings not found")
        return False
    
    def compute_similarity_matrix(self):
        """Precompute similarity matrix for fast lookups"""
        import numpy as np
        
        if self.movie_embeddings is None:
            raise ValueError("Movie embeddings not loaded")
        
        # Compute cosine similarity
        norms = np.linalg.norm(self.movie_embeddings, axis=1, keepdims=True)
        normalized = self.movie_embeddings / (norms + 1e-8)
        self.similarity_matrix = normalized @ normalized.T
        
        logger.info(f"Computed similarity matrix: {self.similarity_matrix.shape}")
    
    def get_similar_items(self, item_id: int, n: int = 10):
        """
        Get similar items using precomputed similarity.
        
        Args:
            item_id: Item ID
            n: Number of similar items
            
        Returns:
            List of (item_id, similarity) tuples
        """
        import numpy as np
        
        if self.similarity_matrix is None:
            raise ValueError("Similarity matrix not computed")
        
        similarities = self.similarity_matrix[item_id]
        # Exclude self
        similarities[item_id] = -1
        
        top_indices = np.argsort(similarities)[::-1][:n]
        return [(int(idx), float(similarities[idx])) for idx in top_indices]


# Global cache instance
_global_cache = None

def get_cache(cache_dir: str = "cache", ttl: int = 3600) -> SimpleCache:
    """Get or create global cache instance"""
    global _global_cache
    if _global_cache is None:
        _global_cache = SimpleCache(cache_dir=cache_dir, ttl=ttl)
    return _global_cache
