"""
FastAPI application for NextWatch recommendation system.
Updated with CORS support and optimized endpoints.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional
import logging

from src.inference.recommender import RecommenderEngine, Recommendation
from src.config import load_config
from src.logging_config import setup_logging

# Setup logging
setup_logging(log_level="INFO")
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="NextWatch API",
    description="AI-powered movie recommendation system",
    version="2.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:8080", 
        "https://nextwatch-frontend.onrender.com",  # Production frontend
        "https://nextwatch-api.onrender.com",  # Production API docs
        "*"  # Allow all for development (remove in strict production)
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load configuration
config = load_config()

# Initialize recommender (lazy loading)
recommender: Optional[RecommenderEngine] = None


def get_recommender() -> RecommenderEngine:
    """Get or create recommender instance"""
    global recommender
    if recommender is None:
        model_path = config.get_model_path("best_model.pth")
        logger.info(f"Initializing recommender with model: {model_path}")
        recommender = RecommenderEngine(
            model_path=str(model_path),
            config=config,
            use_cache=True,
            precompute_embeddings=True
        )
    return recommender


# Pydantic models
class RecommendationRequest(BaseModel):
    user_id: int
    n_recommendations: int = Field(default=10, ge=1, le=50)
    exclude_rated: bool = True
    strategy: str = "auto"


class RecommendationResponse(BaseModel):
    movie_id: int
    title: str
    predicted_rating: float
    confidence: float
    genres: List[str]
    explanation: str


class SimilarMoviesRequest(BaseModel):
    movie_id: int
    n_similar: int = Field(default=10, ge=1, le=50)


class HealthResponse(BaseModel):
    status: str
    version: str
    cache_stats: dict


@app.get("/", response_model=dict)
async def root():
    """Root endpoint"""
    return {
        "message": "NextWatch API - AI-Powered Movie Recommendations",
        "version": "2.0.0",
        "docs": "/docs"
    }


@app.get("/health", response_model=HealthResponse)
async def health():
    """Health check endpoint"""
    rec = get_recommender()
    return HealthResponse(
        status="healthy",
        version="2.0.0",
        cache_stats=rec.get_cache_stats()
    )


@app.post("/recommendations", response_model=dict)
async def get_recommendations(request: RecommendationRequest):
    """
    Get personalized movie recommendations.
    
    Args:
        request: Recommendation request with user_id and parameters
        
    Returns:
        List of recommended movies with explanations
    """
    try:
        rec = get_recommender()
        
        recommendations = rec.recommend(
            user_id=request.user_id,
            n=request.n_recommendations,
            exclude_rated=request.exclude_rated,
            strategy=request.strategy
        )
        
        return {
            "user_id": request.user_id,
            "recommendations": [
                {
                    "movie_id": int(r.movie_id),
                    "title": str(r.title),
                    "predicted_rating": float(round(r.predicted_rating, 2)),
                    "confidence": float(round(r.confidence, 2)),
                    "genres": [str(g) for g in r.genres],
                    "explanation": str(r.explanation),
                    "poster_url": str(r.poster_url) if hasattr(r, 'poster_url') and r.poster_url else None
                }
                for r in recommendations
            ],
            "count": len(recommendations)
        }
        
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        logger.error(f"Error getting recommendations: {e}")
        logger.error(f"Full traceback:\n{error_trace}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/similar-movies", response_model=dict)
async def get_similar_movies(request: SimilarMoviesRequest):
    """
    Get similar movies based on a given movie.
    
    Args:
        request: Similar movies request with movie_id
        
    Returns:
        List of similar movies
    """
    try:
        rec = get_recommender()
        
        similar = rec.get_similar_movies(
            movie_id=request.movie_id,
            n=request.n_similar
        )
        
        return {
            "movie_id": request.movie_id,
            "similar_movies": [
                {
                    "movie_id": r.movie_id,
                    "title": r.title,
                    "similarity": round(r.similarity, 3) if r.similarity else 0.0,
                    "genres": r.genres
                }
                for r in similar
            ],
            "count": len(similar)
        }
        
    except Exception as e:
        logger.error(f"Error getting similar movies: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/clear-cache")
async def clear_cache():
    """Clear recommendation cache"""
    try:
        rec = get_recommender()
        rec.clear_cache()
        return {"message": "Cache cleared successfully"}
    except Exception as e:
        logger.error(f"Error clearing cache: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats")
async def get_stats():
    """Get system statistics"""
    try:
        rec = get_recommender()
        cache_stats = rec.get_cache_stats()
        
        return {
            "cache": cache_stats,
            "model": {
                "n_users": rec.metadata['n_users'],
                "n_movies": rec.metadata['n_movies']
            }
        }
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=config.api.host,
        port=config.api.port,
        reload=config.api.reload,
        log_level=config.api.log_level
    )