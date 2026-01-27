"""NextWatch Flask API - Wrapper around ML recommendation engine"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import logging
from pathlib import Path
import numpy as np

from src.recommend import RecommenderSystem
from src.data_preprocessing import DataPreprocessor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Global instances (loaded once)
recommender = None
ratings_df = None
metadata = None


def _project_paths() -> dict:
    """Centralize default file paths (relative to project root)."""
    return {
        "model_path": "models/model.pth",
        "metadata_path": "models/metadata.json",
        "ratings_path": "data/ratings.csv",
        "movies_path": "data/ml-100k/u.item",
        "users_path": "data/ml-100k/u.user",
        "training_history_path": "models/training_history.json",
    }


def init_models():
    """Initialize recommender system and load data"""
    global recommender, ratings_df, metadata
    
    try:
        paths = _project_paths()

        # Load recommender
        recommender = RecommenderSystem(
            model_path=paths["model_path"],
            movies_path=paths["movies_path"],
            users_path=paths["users_path"],
        )
        
        # Load ratings data
        import pandas as pd
        ratings_df = pd.read_csv(paths["ratings_path"])
        
        # Load metadata
        with open(paths["metadata_path"], 'r') as f:
            metadata = json.load(f)
        
        logger.info("✅ Models and data loaded successfully")
        return True
    except Exception as e:
        logger.error(f"❌ Error initializing models: {e}")
        return False

# ============ UTILITY ENDPOINTS ============

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'NextWatch API',
        'version': '1.0.0'
    }), 200

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get system statistics"""
    if not ratings_df is None and recommender:
        return jsonify({
            'total_users': int(metadata['n_users']),
            'total_movies': int(metadata['n_movies']),
            'total_ratings': len(ratings_df),
            'min_rating': float(metadata['min_rating']),
            'max_rating': float(metadata['max_rating']),
            'embedding_dim': int(metadata['embedding_dim'])
        }), 200
    return jsonify({'error': 'Models not loaded'}), 500

@app.route('/api/users', methods=['GET'])
def get_users():
    """Get list of all user IDs"""
    if ratings_df is None:
        return jsonify({'error': 'Data not loaded'}), 500
    
    users = sorted(ratings_df['userId'].unique().tolist())
    return jsonify({
        'users': users,
        'count': len(users)
    }), 200

@app.route('/api/movies', methods=['GET'])
def get_movies():
    """Get list of all movie IDs"""
    if ratings_df is None:
        return jsonify({'error': 'Data not loaded'}), 500
    
    limit = request.args.get('limit', 20, type=int)
    movies = sorted(ratings_df['movieId'].unique().tolist())[:limit]
    return jsonify({
        'movies': movies,
        'count': len(movies),
        'total': len(set(ratings_df['movieId']))
    }), 200

# ============ RECOMMENDATION ENDPOINTS ============

@app.route('/api/recommend', methods=['POST'])
def get_recommendations():
    """
    Get personalized recommendations for a user
    
    Request body:
    {
        "user_id": 42,
        "n_recommendations": 10,
        "exclude_rated": true
    }
    """
    try:
        data = request.json
        user_id = data.get('user_id')
        n_recommendations = data.get('n_recommendations', 10)
        exclude_rated = data.get('exclude_rated', True)
        
        if not user_id:
            return jsonify({'error': 'user_id is required'}), 400
        
        if user_id not in recommender.user_id_map:
            return jsonify({
                'error': f'User {user_id} not found in training data',
                'valid_users': sorted(recommender.user_id_map.keys())[:10]
            }), 404
        
        # Get user's rated movies
        user_rated = set(ratings_df[ratings_df['userId'] == user_id]['movieId'].unique())
        
        # Get recommendations
        recommendations = recommender.get_recommendations_with_titles(
            user_id=user_id,
            n_recommendations=n_recommendations,
            exclude_rated=exclude_rated,
            rated_items=user_rated if exclude_rated else None
        )
        
        return jsonify({
            'user_id': user_id,
            'recommendations': recommendations,
            'count': len(recommendations)
        }), 200
        
    except Exception as e:
        logger.error(f"Error in /recommend: {e}")
        return jsonify({'error': str(e)}), 500

# ============ SIMILARITY ENDPOINTS ============

@app.route('/api/similar-users', methods=['POST'])
def get_similar_users():
    """
    Find similar users
    
    Request body:
    {
        "user_id": 42,
        "n_similar": 5
    }
    """
    try:
        data = request.json
        user_id = data.get('user_id')
        n_similar = data.get('n_similar', 5)
        
        if not user_id:
            return jsonify({'error': 'user_id is required'}), 400
        
        if user_id not in recommender.user_id_map:
            return jsonify({'error': f'User {user_id} not found'}), 404
        
        similar = recommender.similar_users(user_id, n_similar)
        
        return jsonify({
            'user_id': user_id,
            'similar_users': similar,
            'count': len(similar)
        }), 200
        
    except Exception as e:
        logger.error(f"Error in /similar-users: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/similar-movies', methods=['POST'])
def get_similar_movies():
    """
    Find similar movies
    
    Request body:
    {
        "movie_id": 296,
        "n_similar": 5
    }
    """
    try:
        data = request.json
        movie_id = data.get('movie_id')
        n_similar = data.get('n_similar', 5)
        
        if not movie_id:
            return jsonify({'error': 'movie_id is required'}), 400
        
        if movie_id not in recommender.movie_id_map:
            return jsonify({'error': f'Movie {movie_id} not found'}), 404
        
        similar = recommender.similar_movies(movie_id, n_similar)
        
        # Format response with titles
        similar_with_titles = [
            {
                'movie_id': sim_id,
                'title': recommender.movie_titles.get(sim_id, f'Movie {sim_id}'),
                'similarity': float(sim_score)
            }
            for sim_id, sim_score in similar
        ]
        
        return jsonify({
            'movie_id': movie_id,
            'movie_title': recommender.movie_titles.get(movie_id, f'Movie {movie_id}'),
            'similar_movies': similar_with_titles,
            'count': len(similar_with_titles)
        }), 200
        
    except Exception as e:
        logger.error(f"Error in /similar-movies: {e}")
        return jsonify({'error': str(e)}), 500

# ============ ANALYTICS ENDPOINTS ============

@app.route('/api/analytics/metrics', methods=['GET'])
def get_analytics_metrics():
    """Get training metrics and performance data"""
    try:
        history_path = Path('models/training_history.json')
        if not history_path.exists():
            return jsonify({'error': 'Training history not found'}), 404
        
        with open(history_path, 'r') as f:
            history = json.load(f)
        
        # Process data for chart display
        epochs_eval = [i * 5 for i in range(1, len(history['test_rmse']) + 1)]
        
        return jsonify({
            'train_loss': history['train_loss'],
            'train_rmse': history['train_rmse'],
            'test_rmse': history['test_rmse'],
            'test_topk': history['test_topk'],
            'epochs_eval': epochs_eval,
            'best_test_rmse': min(history['test_rmse']) if history['test_rmse'] else None,
            'final_test_rmse': history['test_rmse'][-1] if history['test_rmse'] else None,
            'final_train_rmse': history['train_rmse'][-1] if history['train_rmse'] else None
        }), 200
        
    except Exception as e:
        logger.error(f"Error in /analytics/metrics: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/user/<int:user_id>/ratings', methods=['GET'])
def get_user_ratings(user_id):
    """Get user's rated movies"""
    try:
        user_ratings = ratings_df[ratings_df['userId'] == user_id]
        
        if user_ratings.empty:
            return jsonify({'error': f'User {user_id} has no ratings'}), 404
        
        # Sort by rating descending
        user_ratings = user_ratings.sort_values('rating', ascending=False)
        
        ratings_list = []
        for _, row in user_ratings.head(20).iterrows():
            movie_id = int(row['movieId'])
            ratings_list.append({
                'movie_id': movie_id,
                'title': recommender.movie_titles.get(movie_id, f'Movie {movie_id}'),
                'rating': float(row['rating']),
                'timestamp': int(row['timestamp'])
            })
        
        return jsonify({
            'user_id': user_id,
            'ratings': ratings_list,
            'total_ratings': len(user_ratings)
        }), 200
        
    except Exception as e:
        logger.error(f"Error in /user/<id>/ratings: {e}")
        return jsonify({'error': str(e)}), 500

# ============ ERROR HANDLERS ============

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

# ============ INITIALIZATION ============

def create_app() -> Flask:
    """WSGI-friendly factory: loads model + data once."""
    if not init_models():
        raise RuntimeError("Failed to initialize models/data for NextWatch API")
    return app


if __name__ == '__main__':
    print("🚀 NextWatch API Starting...")
    create_app()
    print("🎬 Running on http://localhost:5000")
    app.run(debug=True, port=5000, threaded=True)
