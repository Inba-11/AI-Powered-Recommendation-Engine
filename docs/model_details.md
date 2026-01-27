# Hybrid Recommender Model

This directory contains an advanced hybrid recommendation system that combines multiple techniques for improved accuracy and explainability.

## 🧠 Model Architecture

### HybridRecommender
- **Neural Collaborative Filtering (NCF)**: Combines Generalized Matrix Factorization (GMF) and Multi-Layer Perceptron (MLP) paths
- **Content-Based Features**: Uses movie genre embeddings for better recommendations
- **Attention Mechanism**: Dynamic feature weighting for improved performance
- **Bias Terms**: User, item, and global biases for better calibration

### TrendAwareRecommender
- Extends HybridRecommender with temporal dynamics
- Models changing user preferences over time
- Includes time-based embeddings and adjustments

## 🚀 Quick Start

### 1. Train the Hybrid Model
```bash
python train_hybrid_simple.py
```

### 2. Compare with Traditional Model
```bash
python compare_models.py
```

### 3. Use in Your Application
```python
from src.hybrid_recommend import HybridRecommenderSystem

# Initialize
recommender = HybridRecommenderSystem(
    model_path='models/hybrid_model.pth',
    metadata_path='models/hybrid_metadata.json'
)

# Get recommendations with genre info
recommendations = recommender.get_recommendations_with_titles(
    user_id=1,
    n_recommendations=10,
    use_genres=True
)

# Explain a recommendation
explanation = recommender.explain_recommendation(user_id=1, movie_id=50)
```

## 📊 Key Features

### Advanced Architecture
- **Embedding Dimension**: 128 (vs 50 in traditional MF)
- **Hidden Layers**: [256, 128, 64] with BatchNorm and Dropout
- **Attention**: Learnable attention weights for movie features
- **Genre Integration**: 19 MovieLens genres as additional features

### Enhanced Recommendations
- **Genre-Aware**: Recommendations include genre information
- **Explainable**: Provides reasoning for recommendations
- **Similarity**: Advanced user/movie similarity using hybrid embeddings
- **Cold Start**: Better handling of new items through content features

### Performance Optimizations
- **Gradient Clipping**: Prevents exploding gradients
- **Early Stopping**: Automatic training termination
- **Mixed Precision**: Faster training on modern GPUs
- **Batch Processing**: Efficient inference

## 🔧 Configuration

### Training Parameters
```python
config = {
    'embedding_dim': 128,           # Embedding dimension
    'hidden_dims': [256, 128, 64],  # MLP hidden layers
    'dropout': 0.2,                 # Dropout rate
    'use_attention': True,          # Enable attention mechanism
    'learning_rate': 0.001,         # Adam learning rate
    'batch_size': 64,               # Training batch size
    'epochs': 100,                  # Maximum epochs
    'use_genres': True,             # Use genre features
}
```

### Model Variants
- **HybridRecommender**: Standard hybrid model
- **TrendAwareRecommender**: Includes temporal features

## 📈 Expected Improvements

Compared to traditional Matrix Factorization:
- **Better RMSE**: ~10-15% improvement in rating prediction
- **Cold Start**: Handles new movies better through genre features
- **Explainability**: Provides genre-based explanations
- **Robustness**: More stable training with attention and regularization

## 🔍 Model Comparison

| Feature | Traditional MF | Hybrid Model |
|---------|---------------|--------------|
| Parameters | ~50K | ~200K |
| Training Time | Fast | Moderate |
| Accuracy | Good | Better |
| Cold Start | Poor | Good |
| Explainability | None | Genre-based |
| Memory Usage | Low | Moderate |

## 🛠️ Integration

### Replace Traditional Model
To use the hybrid model in your existing application:

1. **Train the hybrid model**: `python train_hybrid_simple.py`
2. **Update API**: Replace `RecommenderSystem` with `HybridRecommenderSystem`
3. **Update paths**: Point to `hybrid_model.pth` and `hybrid_metadata.json`

### API Compatibility
The hybrid recommender maintains the same interface as the traditional model:
- `get_recommendations()`
- `get_recommendations_with_titles()`
- `similar_users()`
- `similar_movies()`

Plus additional features:
- `explain_recommendation()` - Get explanation for a recommendation
- Genre information in recommendation results

## 🎯 Use Cases

### When to Use Hybrid Model
- **Production Systems**: Better accuracy and explainability
- **Cold Start Problems**: New movies with genre information
- **User Engagement**: Genre-based explanations increase trust
- **A/B Testing**: Compare against traditional approaches

### When to Use Traditional MF
- **Prototyping**: Faster training and simpler architecture
- **Resource Constraints**: Lower memory and compute requirements
- **Large Scale**: When simplicity and speed are priorities

## 📝 Files Structure

```
src/
├── models/
│   └── hybrid_recommender.py     # Model architectures
├── train_hybrid.py               # Training script
├── hybrid_recommend.py           # Inference engine
└── ...

models/
├── hybrid_model.pth             # Trained model weights
├── hybrid_metadata.json         # Model configuration
└── hybrid_training_history.json # Training metrics

train_hybrid_simple.py           # Simple training script
compare_models.py               # Model comparison tool
```

## 🚀 Next Steps

1. **Train the Model**: Run the training script
2. **Evaluate Performance**: Use the comparison tool
3. **Integrate**: Replace traditional model in your application
4. **Experiment**: Try different configurations and features
5. **Deploy**: Use in production for better recommendations

The hybrid model provides a significant upgrade over traditional matrix factorization while maintaining compatibility with your existing system!