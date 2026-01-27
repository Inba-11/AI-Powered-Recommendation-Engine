"""Compare traditional MF model with Hybrid Recommender"""

import pandas as pd
import numpy as np
import torch
from pathlib import Path
import json
import time
import sys

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from src.recommend import RecommenderSystem
    from src.hybrid_recommend import HybridRecommenderSystem
except ImportError as e:
    print(f"Import error: {e}")
    print("Make sure you're running from the project root directory")
    print("Also ensure you have trained both models")
    sys.exit(1)


def compare_models():
    """Compare recommendations from both models"""
    
    print("🎬 Model Comparison: Traditional MF vs Hybrid Recommender")
    print("=" * 60)
    
    # Check if models exist
    mf_model_path = Path('models/model.pth')
    hybrid_model_path = Path('models/hybrid_model.pth')
    
    if not mf_model_path.exists():
        print("❌ Traditional MF model not found. Please train it first:")
        print("   python src/train.py")
        return
    
    if not hybrid_model_path.exists():
        print("❌ Hybrid model not found. Please train it first:")
        print("   python src/train_hybrid.py")
        return
    
    # Load models
    print("📥 Loading models...")
    try:
        mf_recommender = RecommenderSystem(
            model_path='models/model.pth',
            movies_path='ml-100k/u.item',
            users_path='ml-100k/u.user'
        )
        print("✅ Traditional MF model loaded")
    except Exception as e:
        print(f"❌ Failed to load MF model: {e}")
        return
    
    try:
        hybrid_recommender = HybridRecommenderSystem(
            model_path='models/hybrid_model.pth',
            metadata_path='models/hybrid_metadata.json',
            movies_path='ml-100k/u.item',
            users_path='ml-100k/u.user'
        )
        print("✅ Hybrid model loaded")
    except Exception as e:
        print(f"❌ Failed to load Hybrid model: {e}")
        return
    
    # Load ratings data
    ratings_df = pd.read_csv('data/ratings.csv')
    
    # Test users
    test_users = [1, 50, 100, 200, 300]
    n_recommendations = 10
    
    print(f"\n🔍 Comparing recommendations for {len(test_users)} users...")
    print("-" * 60)
    
    for user_id in test_users:
        if user_id not in mf_recommender.user_id_map:
            continue
            
        print(f"\n👤 User {user_id}:")
        
        # Get user's rated movies
        user_rated = set(ratings_df[ratings_df['userId'] == user_id]['movieId'].unique())
        print(f"   Has rated {len(user_rated)} movies")
        
        # Time MF recommendations
        start_time = time.time()
        mf_recs = mf_recommender.get_recommendations_with_titles(
            user_id=user_id,
            n_recommendations=n_recommendations,
            exclude_rated=True,
            rated_items=user_rated
        )
        mf_time = time.time() - start_time
        
        # Time Hybrid recommendations
        start_time = time.time()
        hybrid_recs = hybrid_recommender.get_recommendations_with_titles(
            user_id=user_id,
            n_recommendations=n_recommendations,
            exclude_rated=True,
            rated_items=user_rated,
            use_genres=True
        )
        hybrid_time = time.time() - start_time
        
        print(f"   MF Time: {mf_time:.3f}s | Hybrid Time: {hybrid_time:.3f}s")
        
        # Show top 5 recommendations from each
        print("\n   📊 Traditional MF Top 5:")
        for i, rec in enumerate(mf_recs[:5], 1):
            print(f"      {i}. {rec['title'][:40]:<40} | ⭐ {rec['predicted_rating']:.2f}")
        
        print("\n   🧠 Hybrid Model Top 5:")
        for i, rec in enumerate(hybrid_recs[:5], 1):
            genres_str = ', '.join(rec.get('genres', [])[:2])
            print(f"      {i}. {rec['title'][:40]:<40} | ⭐ {rec['predicted_rating']:.2f} | 🎭 {genres_str}")
        
        # Calculate overlap
        mf_movies = {rec['movie_id'] for rec in mf_recs}
        hybrid_movies = {rec['movie_id'] for rec in hybrid_recs}
        overlap = len(mf_movies & hybrid_movies)
        
        print(f"   🔄 Recommendation Overlap: {overlap}/{n_recommendations} ({overlap/n_recommendations*100:.1f}%)")
    
    # Model comparison summary
    print("\n" + "=" * 60)
    print("📈 MODEL COMPARISON SUMMARY")
    print("=" * 60)
    
    # Load training histories if available
    mf_history_path = Path('models/training_history.json')
    hybrid_history_path = Path('models/hybrid_training_history.json')
    
    if mf_history_path.exists():
        with open(mf_history_path, 'r') as f:
            mf_history = json.load(f)
        print(f"Traditional MF - Final Test RMSE: {mf_history['test_rmse'][-1]:.4f}")
    
    if hybrid_history_path.exists():
        with open(hybrid_history_path, 'r') as f:
            hybrid_history = json.load(f)
        print(f"Hybrid Model  - Final Test RMSE: {hybrid_history['test_rmse'][-1]:.4f}")
    
    # Model complexity
    mf_params = sum(p.numel() for p in mf_recommender.model.parameters())
    hybrid_params = sum(p.numel() for p in hybrid_recommender.model.parameters())
    
    print(f"\nModel Complexity:")
    print(f"Traditional MF: {mf_params:,} parameters")
    print(f"Hybrid Model:   {hybrid_params:,} parameters ({hybrid_params/mf_params:.1f}x larger)")
    
    print(f"\n🎯 Key Differences:")
    print(f"• Traditional MF: Simple, fast, collaborative filtering only")
    print(f"• Hybrid Model:   Complex, content-aware, attention mechanism, genre features")
    print(f"• Hybrid provides genre information and potentially better cold-start handling")
    
    print(f"\n✨ Recommendation: Use Hybrid for better accuracy and explainability!")


def test_hybrid_features():
    """Test specific hybrid model features"""
    print("\n🧪 Testing Hybrid Model Features")
    print("=" * 40)
    
    try:
        hybrid_recommender = HybridRecommenderSystem(
            model_path='models/hybrid_model.pth',
            metadata_path='models/hybrid_metadata.json',
            movies_path='ml-100k/u.item',
            users_path='ml-100k/u.user'
        )
        
        # Test explanation feature
        user_id = 1
        movie_id = 50  # Toy Story
        
        explanation = hybrid_recommender.explain_recommendation(user_id, movie_id)
        if explanation:
            print(f"\n🔍 Recommendation Explanation:")
            print(f"User {explanation['user_id']} → {explanation['movie_title']}")
            print(f"Predicted Rating: {explanation['predicted_rating']}/5.0")
            print(f"User-Movie Similarity: {explanation['user_movie_similarity']}")
            print(f"Genres: {', '.join(explanation['genres'])}")
            print(f"Explanation: {explanation['explanation']}")
        
        # Test similar movies with genre info
        print(f"\n🎬 Similar Movies to 'Toy Story' (ID: 1):")
        similar = hybrid_recommender.similar_movies(1, 5)
        for movie_id, similarity in similar:
            title = hybrid_recommender.movie_titles.get(movie_id, f"Movie {movie_id}")
            genres = hybrid_recommender.movie_genres.get(movie_id, [])
            genre_names = [list(hybrid_recommender.genre_map.keys())[gid] for gid in genres[:2]]
            print(f"  {title[:40]:<40} | Sim: {similarity:.3f} | {', '.join(genre_names)}")
        
    except Exception as e:
        print(f"❌ Error testing hybrid features: {e}")


if __name__ == '__main__':
    compare_models()
    test_hybrid_features()