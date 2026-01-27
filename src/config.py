"""Configuration management for NextWatch recommendation system"""

import yaml
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
import os


@dataclass
class PathConfig:
    """Path configuration"""
    data_dir: str = "data"
    model_dir: str = "models"
    log_dir: str = "logs"
    cache_dir: str = "cache"
    
    def __post_init__(self):
        """Convert to absolute paths"""
        base_dir = Path(__file__).parent.parent
        self.data_dir = str(base_dir / self.data_dir)
        self.model_dir = str(base_dir / self.model_dir)
        self.log_dir = str(base_dir / self.log_dir)
        self.cache_dir = str(base_dir / self.cache_dir)
    
    def get_data_path(self, filename: str) -> Path:
        """Get path to data file"""
        return Path(self.data_dir) / filename
    
    def get_model_path(self, filename: str) -> Path:
        """Get path to model file"""
        return Path(self.model_dir) / filename


@dataclass
class ModelConfig:
    """Model architecture configuration"""
    type: str = "hybrid"  # basic, hybrid, trend_aware
    embedding_dim: int = 128
    hidden_dims: List[int] = field(default_factory=lambda: [256, 128, 64])
    dropout: float = 0.2
    use_attention: bool = True
    use_genre_features: bool = True


@dataclass
class TrainingConfig:
    """Training configuration"""
    learning_rate: float = 0.001
    weight_decay: float = 1e-5
    epochs: int = 50
    batch_size: int = 64
    eval_every: int = 5
    early_stopping_patience: int = 10
    use_amp: bool = True  # Mixed precision training
    test_size: float = 0.2
    min_ratings: int = 5


@dataclass
class InferenceConfig:
    """Inference configuration"""
    default_n_recommendations: int = 10
    use_cache: bool = True
    cache_ttl: int = 3600  # seconds
    diversity_factor: float = 0.1
    cold_start_strategy: str = "trending"  # trending, popular, random


@dataclass
class APIConfig:
    """API configuration"""
    host: str = "0.0.0.0"
    port: int = 8000
    reload: bool = False
    workers: int = 1
    log_level: str = "info"


@dataclass
class Config:
    """Main configuration class"""
    paths: PathConfig = field(default_factory=PathConfig)
    model: ModelConfig = field(default_factory=ModelConfig)
    training: TrainingConfig = field(default_factory=TrainingConfig)
    inference: InferenceConfig = field(default_factory=InferenceConfig)
    api: APIConfig = field(default_factory=APIConfig)
    
    @classmethod
    def from_yaml(cls, config_path: str) -> 'Config':
        """Load configuration from YAML file"""
        with open(config_path, 'r') as f:
            config_dict = yaml.safe_load(f)
        
        return cls(
            paths=PathConfig(**config_dict.get('paths', {})),
            model=ModelConfig(**config_dict.get('model', {})),
            training=TrainingConfig(**config_dict.get('training', {})),
            inference=InferenceConfig(**config_dict.get('inference', {})),
            api=APIConfig(**config_dict.get('api', {}))
        )
    
    @classmethod
    def from_env(cls) -> 'Config':
        """Load configuration from environment variables"""
        config = cls()
        
        # Override with environment variables if present
        if os.getenv('MODEL_TYPE'):
            config.model.type = os.getenv('MODEL_TYPE')
        if os.getenv('EMBEDDING_DIM'):
            config.model.embedding_dim = int(os.getenv('EMBEDDING_DIM'))
        if os.getenv('LEARNING_RATE'):
            config.training.learning_rate = float(os.getenv('LEARNING_RATE'))
        if os.getenv('API_PORT'):
            config.api.port = int(os.getenv('API_PORT'))
        
        return config
    
    def to_yaml(self, output_path: str):
        """Save configuration to YAML file"""
        config_dict = {
            'paths': {
                'data_dir': 'data',
                'model_dir': 'models',
                'log_dir': 'logs',
                'cache_dir': 'cache'
            },
            'model': {
                'type': self.model.type,
                'embedding_dim': self.model.embedding_dim,
                'hidden_dims': self.model.hidden_dims,
                'dropout': self.model.dropout,
                'use_attention': self.model.use_attention,
                'use_genre_features': self.model.use_genre_features
            },
            'training': {
                'learning_rate': self.training.learning_rate,
                'weight_decay': self.training.weight_decay,
                'epochs': self.training.epochs,
                'batch_size': self.training.batch_size,
                'eval_every': self.training.eval_every,
                'early_stopping_patience': self.training.early_stopping_patience,
                'use_amp': self.training.use_amp,
                'test_size': self.training.test_size,
                'min_ratings': self.training.min_ratings
            },
            'inference': {
                'default_n_recommendations': self.inference.default_n_recommendations,
                'use_cache': self.inference.use_cache,
                'cache_ttl': self.inference.cache_ttl,
                'diversity_factor': self.inference.diversity_factor,
                'cold_start_strategy': self.inference.cold_start_strategy
            },
            'api': {
                'host': self.api.host,
                'port': self.api.port,
                'reload': self.api.reload,
                'workers': self.api.workers,
                'log_level': self.api.log_level
            }
        }
        
        with open(output_path, 'w') as f:
            yaml.dump(config_dict, f, default_flow_style=False, sort_keys=False)
    
    def get_model_path(self, filename: str = "best_model.pth") -> Path:
        """Get path to model file"""
        return self.paths.get_model_path(filename)
    
    def get_data_path(self, filename: str) -> Path:
        """Get path to data file"""
        return self.paths.get_data_path(filename)


# Default configuration instance
def get_default_config() -> Config:
    """Get default configuration"""
    return Config()


def load_config(config_path: Optional[str] = None) -> Config:
    """
    Load configuration from file or environment.
    
    Priority:
    1. config_path (if provided)
    2. CONFIG_PATH environment variable
    3. config/default.yaml
    4. Default configuration
    """
    if config_path:
        return Config.from_yaml(config_path)
    
    env_config_path = os.getenv('CONFIG_PATH')
    if env_config_path and Path(env_config_path).exists():
        return Config.from_yaml(env_config_path)
    
    default_config_path = Path(__file__).parent.parent / 'config' / 'default.yaml'
    if default_config_path.exists():
        return Config.from_yaml(str(default_config_path))
    
    # Fallback to default config with env overrides
    return Config.from_env()


if __name__ == '__main__':
    # Generate default config file
    config = get_default_config()
    output_path = Path(__file__).parent.parent / 'config' / 'default.yaml'
    output_path.parent.mkdir(exist_ok=True)
    config.to_yaml(str(output_path))
    print(f"Default configuration saved to {output_path}")
