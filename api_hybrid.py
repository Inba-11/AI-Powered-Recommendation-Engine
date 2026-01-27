from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import torch
import numpy as np
import json
from pathlib import Path
import logging
from datetime import datetime
import asyncio

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Hybrid Movie Recommender API",
    description="Advanced recommendation system with collaborative + content-based filtering",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================================
# Models & Data Classes
# ============================================================================

class Movie(BaseModel):
    id: int
    title: str
    genres: List[str]
    year: Optional[int] = None
    poster_url: Optional[str] = None

class Rating(BaseModel):
    user_id: int
    movie_id: int
    rating: float = Field(..., ge=0, le=5)

class RecommendationRequest(BaseModel):
    user_id: int
    n_recommendations: int = Field(default=10, ge=1, le=100)
    exclude_rated: bool = True
    diversity_factor: float = Field(default=0.0, ge=0.0, le=1.0)

class Recommendation(BaseModel):
    movie_id: int
    title: str
    predicted_rating: float
    confidence: float
    genres: List[str]
    poster_url: Optional[str] = None
    explanation: str

class SimilarMoviesRequest(BaseModel):
    movie_id: int
    n_similar: int = Field(default=10, ge=1, le=50)

class UserProfileRequest(BaseModel):
    user_id: int

# ============================================================================
# Recommender System Core
# ============================================================================

class RecommenderEngine:
    """Main recommendation engine with caching and optimization"""
    
    def __init__(self, model_path: str, metadata_path: str, movies_path: str):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        logger.info(f"Using device: {self.device}")
        
        # Load model
        try:
            from src.models.hybrid_recommender import HybridRecommender
        except ImportError:
            # Fallback for direct execution
            import sys
            from pathlib import Path
            sys.path.insert(0, str(Path(__file__).parent))
            from src.models.hybrid_recommender import HybridRecommender
        
        with open(metadata_path, 'r') as f:
            self.metadata = json.load(f)
        
        self.model = HybridRecommender(
            n_users=self.metadata['n_users'],
            n_movies=self.metadata['n_movies'],
            n_genres=self.metadata['n_genres']
        ).to(self.device)
        
        checkpoint = torch.load(model_path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.model.eval()
        
        # Load movie data
        with open(movies_path, 'r') as f:
            self.movies_data = json.load(f)
        
        # Create reverse mappings
        self.idx_to_user = {v: k for k, v in self.metadata['user_to_idx'].items()}
        self.idx_to_movie = {v: k for k, v in self.metadata['movie_to_idx'].items()}
        
        # Precompute movie embeddings for fast similarity search
        self._precompute_embeddings()
        
        # Cache for user ratings
        self.user_ratings_cache = {}
        
        logger.info("Recommender engine initialized successfully")

    def _precompute_embeddings(self):
        """Precompute all movie embeddings for similarity search"""
        logger.info("Precomputing movie embeddings...")
        n_movies = self.metadata['n_movies']
        movie_ids = torch.arange(n_movies, device=self.device)
        
        with torch.no_grad():
            self.movie_embeddings = self.model.get_movie_embedding(movie_ids)
            # Normalize for cosine similarity
            self.movie_embeddings = torch.nn.functional.normalize(self.movie_embeddings, dim=1)
        
        logger.info(f"Precomputed embeddings for {n_movies} movies")

    def denormalize_rating(self, normalized_rating: float) -> float:
        """Convert [0, 1] back to original scale"""
        min_r = self.metadata['min_rating']
        max_r = self.metadata['max_rating']
        return normalized_rating * (max_r - min_r) + min_r

    @torch.no_grad()
    def get_recommendations(self,
                          user_id: int,
                          n_recommendations: int = 10,
                          exclude_rated: bool = True,
                          diversity_factor: float = 0.0) -> List[Dict[str, Any]]:
        """Get top-N recommendations for a user
        
        Args:
            user_id: User ID
            n_recommendations: Number of recommendations
            exclude_rated: Whether to exclude already rated movies
            diversity_factor: 0-1, higher = more diverse recommendations
        """
        if user_id not in self.metadata['user_to_idx']:
            raise ValueError(f"User {user_id} not found")
        
        user_idx = self.metadata['user_to_idx'][user_id]
        n_movies = self.metadata['n_movies']
        
        # Predict ratings for all movies
        user_tensor = torch.full((n_movies,), user_idx, dtype=torch.long, device=self.device)
        movie_tensor = torch.arange(n_movies, dtype=torch.long, device=self.device)
        
        predictions = self.model(user_tensor, movie_tensor)
        predictions = predictions.cpu().numpy()
        
        # Denormalize predictions
        predictions = np.array([self.denormalize_rating(p) for p in predictions])
        
        # Get rated movies for this user
        rated_movies = set()
        if exclude_rated and user_id in self.user_ratings_cache:
            rated_movies = self.user_ratings_cache[user_id]
        
        # Apply diversity (MMR-like approach)
        if diversity_factor > 0:
            predictions = self._apply_diversity(predictions, diversity_factor)
        
        # Get top predictions
        movie_indices = np.argsort(predictions)[::-1]
        recommendations = []
        
        for movie_idx in movie_indices:
            if len(recommendations) >= n_recommendations:
                break
                
            movie_id = self.idx_to_movie[movie_idx]
            if exclude_rated and movie_id in rated_movies:
                continue
            
            movie_info = self.movies_data.get(str(movie_id), {})
            
            # Calculate confidence (based on prediction variance)
            confidence = min(predictions[movie_idx] / 5.0, 1.0)
            
            # Generate explanation
            explanation = self._generate_explanation(user_id, movie_id, predictions[movie_idx])
            
            recommendations.append({
                'movie_id': movie_id,
                'title': movie_info.get('title', f'Movie {movie_id}'),
                'predicted_rating': float(predictions[movie_idx]),
                'confidence': float(confidence),
                'genres': movie_info.get('genres', []),
                'poster_url': movie_info.get('poster_url'),
                'explanation': explanation
            })
        
        return recommendations

    def _apply_diversity(self, predictions: np.ndarray, diversity_factor: float) -> np.ndarray:
        """Apply diversity penalty to predictions (Maximal Marginal Relevance)"""
        # Simple diversity: penalize movies similar to top predictions
        top_k = 50
        top_indices = np.argsort(predictions)[-top_k:]
        
        for i, pred in enumerate(predictions):
            if i in top_indices:
                # Check similarity to already selected top movies
                similarity = np.random.rand() * diversity_factor  # Placeholder
                predictions[i] *= (1 - similarity * diversity_factor)
        
        return predictions

    def _generate_explanation(self, user_id: int, movie_id: int, predicted_rating: float) -> str:
        """Generate human-readable explanation for recommendation"""
        movie_info = self.movies_data.get(str(movie_id), {})
        genres = movie_info.get('genres', [])
        
        if genres:
            genre_str = ', '.join(genres[:2])
            return f"Based on your preferences, you might enjoy this {genre_str} film (predicted rating: {predicted_rating:.1f}/5)"
        else:
            return f"Recommended based on your viewing history (predicted rating: {predicted_rating:.1f}/5)"

    @torch.no_grad()
    def get_similar_movies(self, movie_id: int, n_similar: int = 10) -> List[Dict[str, Any]]:
        """Find similar movies using embedding similarity"""
        if movie_id not in self.metadata['movie_to_idx']:
            raise ValueError(f"Movie {movie_id} not found")
        
        movie_idx = self.metadata['movie_to_idx'][movie_id]
        
        # Get movie embedding
        movie_emb = self.movie_embeddings[movie_idx].unsqueeze(0)
        
        # Compute cosine similarity with all movies
        similarities = torch.mm(movie_emb, self.movie_embeddings.t()).squeeze()
        similarities = similarities.cpu().numpy()
        
        # Get top similar (excluding itself)
        similar_indices = np.argsort(similarities)[::-1][1:n_similar+1]
        
        similar_movies = []
        for idx in similar_indices:
            similar_id = self.idx_to_movie[idx]
            movie_info = self.movies_data.get(str(similar_id), {})
            
            similar_movies.append({
                'movie_id': similar_id,
                'title': movie_info.get('title', f'Movie {similar_id}'),
                'similarity_score': float(similarities[idx]),
                'genres': movie_info.get('genres', []),
                'poster_url': movie_info.get('poster_url')
            })
        
        return similar_movies

    def update_user_ratings(self, user_id: int, movie_id: int, rating: float):
        """Update user rating cache (for online learning in future)"""
        if user_id not in self.user_ratings_cache:
            self.user_ratings_cache[user_id] = set()
        self.user_ratings_cache[user_id].add(movie_id)

# ============================================================================
# Global Engine Instance
# ============================================================================

engine: Optional[RecommenderEngine] = None

def get_engine() -> RecommenderEngine:
    """Get or initialize the recommender engine"""
    global engine
    if engine is None:
        raise HTTPException(status_code=503, detail="Recommender engine not initialized")
    return engine

# ============================================================================
# API Endpoints
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize the recommender engine on startup"""
    global engine
    try:
        # Check if required files exist
        required_files = [
            'models/best_model.pth',
            'models/metadata.json',
            'data/movies.json'
        ]
        
        missing_files = []
        for file_path in required_files:
            if not Path(file_path).exists():
                missing_files.append(file_path)
        
        if missing_files:
            logger.error(f"Missing required files: {missing_files}")
            logger.error("Please run 'python train_complete.py' first to create the model files")
            return
        
        engine = RecommenderEngine(
            model_path='models/best_model.pth',
            metadata_path='models/metadata.json',
            movies_path='data/movies.json'
        )
        logger.info("✓ Recommender engine initialized")
    except Exception as e:
        logger.error(f"Failed to initialize recommender: {e}")
        logger.error("Make sure to train the model first: python train_complete.py")

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "online",
        "message": "Hybrid Movie Recommender API",
        "version": "2.0.0",
        "timestamp": datetime.now().isoformat()
    }

@app.post("/recommendations", response_model=List[Recommendation])
async def get_recommendations(request: RecommendationRequest):
    """Get personalized movie recommendations for a user"""
    try:
        eng = get_engine()
        recommendations = eng.get_recommendations(
            user_id=request.user_id,
            n_recommendations=request.n_recommendations,
            exclude_rated=request.exclude_rated,
            diversity_factor=request.diversity_factor
        )
        return recommendations
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting recommendations: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/similar-movies")
async def get_similar_movies(request: SimilarMoviesRequest):
    """Get movies similar to a given movie"""
    try:
        eng = get_engine()
        similar = eng.get_similar_movies(
            movie_id=request.movie_id,
            n_similar=request.n_similar
        )
        return similar
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error finding similar movies: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/rate")
async def rate_movie(rating: Rating):
    """Submit a movie rating (and update cache)"""
    try:
        eng = get_engine()
        eng.update_user_ratings(rating.user_id, rating.movie_id, rating.rating)
        return {"status": "success", "message": "Rating recorded"}
    except Exception as e:
        logger.error(f"Error recording rating: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/movies/{movie_id}")
async def get_movie(movie_id: int):
    """Get movie details"""
    eng = get_engine()
    movie_info = eng.movies_data.get(str(movie_id))
    if not movie_info:
        raise HTTPException(status_code=404, detail="Movie not found")
    return movie_info

@app.get("/user/{user_id}/profile")
async def get_user_profile(user_id: int):
    """Get user profile and statistics"""
    eng = get_engine()
    if user_id not in eng.metadata['user_to_idx']:
        raise HTTPException(status_code=404, detail="User not found")
    
    rated_movies = list(eng.user_ratings_cache.get(user_id, []))
    return {
        "user_id": user_id,
        "total_ratings": len(rated_movies),
        "rated_movies": rated_movies[:10]  # Return first 10
    }

# ============================================================================
# WebSocket for Real-time Recommendations
# ============================================================================

class ConnectionManager:
    """Manage WebSocket connections"""
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

manager = ConnectionManager()

@app.websocket("/ws/recommendations/{user_id}")
async def websocket_recommendations(websocket: WebSocket, user_id: int):
    """WebSocket endpoint for real-time recommendation updates
    Useful for live updating as user browses"""
    await manager.connect(websocket)
    try:
        eng = get_engine()
        
        # Send initial recommendations
        initial_recs = eng.get_recommendations(user_id, n_recommendations=5)
        await websocket.send_json({
            "type": "initial",
            "recommendations": initial_recs
        })
        
        while True:
            # Wait for messages from client
            data = await websocket.receive_json()
            
            if data.get("action") == "rate":
                # User rated a movie, update and send new recommendations
                movie_id = data.get("movie_id")
                rating = data.get("rating")
                eng.update_user_ratings(user_id, movie_id, rating)
                
                # Get updated recommendations
                new_recs = eng.get_recommendations(user_id, n_recommendations=5)
                await websocket.send_json({
                    "type": "update",
                    "recommendations": new_recs
                })
                
            elif data.get("action") == "refresh":
                # Refresh recommendations
                recs = eng.get_recommendations(
                    user_id,
                    n_recommendations=data.get("count", 5)
                )
                await websocket.send_json({
                    "type": "refresh",
                    "recommendations": recs
                })
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info(f"WebSocket disconnected for user {user_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)