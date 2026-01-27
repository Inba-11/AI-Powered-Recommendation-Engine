"""Streamlit UI for AI Movie Recommendation Engine"""

import streamlit as st
import pandas as pd
import numpy as np
import json
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.recommend import RecommenderSystem
from src.evaluation import Evaluator

# Page configuration
st.set_page_config(
    page_title="AI Movie Recommender",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-title {
        color: #FF6B6B;
        font-size: 3em;
        font-weight: bold;
        margin-bottom: 10px;
    }
    .subtitle {
        color: #666;
        font-size: 1.2em;
        margin-bottom: 30px;
    }
    .recommendation-card {
        background-color: #f0f2f6;
        padding: 15px;
        border-radius: 8px;
        margin-bottom: 10px;
        border-left: 4px solid #FF6B6B;
    }
    .metric-box {
        background-color: #fff;
        padding: 20px;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def load_recommender():
    """Load recommender system (cached)"""
    try:
        return RecommenderSystem(model_path='models/model.pth', movies_path='ml-100k/u.item')
    except FileNotFoundError:
        return None


@st.cache_data
def load_movies_data():
    """Load movies data"""
    try:
        ratings_df = pd.read_csv('data/ratings.csv')
        
        # Try to load movies data if available
        if Path('data/movies.csv').exists():
            movies_df = pd.read_csv('data/movies.csv')
            movie_titles = dict(zip(movies_df['movieId'], movies_df['title']))
        else:
            movie_titles = {mid: f"Movie {mid}" for mid in ratings_df['movieId'].unique()}
        
        return ratings_df, movie_titles
    except FileNotFoundError:
        return None, {}


@st.cache_data
def load_model_metrics():
    """Load training metrics"""
    metrics_path = Path('models/training_history.json')
    if metrics_path.exists():
        with open(metrics_path, 'r') as f:
            return json.load(f)
    return None


def main():
    # Header
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown('<div class="main-title">🎬 AI Movie Recommender</div>', unsafe_allow_html=True)
        st.markdown('<div class="subtitle">Powered by Matrix Factorization</div>', unsafe_allow_html=True)
    
    with col2:
        st.image("https://cdn-icons-png.flaticon.com/512/1384/1384060.png", width=80)

    # Sidebar
    st.sidebar.title("⚙️ Options")
    page = st.sidebar.radio(
        "Select a page:",
        ["🏠 Home", "🎯 Recommendations", "📊 Analytics", "🔬 Similar Items", "ℹ️ About"]
    )

    # Load data
    recommender = load_recommender()
    ratings_df, movie_titles = load_movies_data()

    # ===== HOME PAGE =====
    if page == "🏠 Home":
        st.markdown("## Welcome!")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Users", len(ratings_df['userId'].unique()) if ratings_df is not None else 0)
        with col2:
            st.metric("Total Movies", len(ratings_df['movieId'].unique()) if ratings_df is not None else 0)
        with col3:
            st.metric("Total Ratings", len(ratings_df) if ratings_df is not None else 0)

        st.markdown("""
        ### About This System
        This is a **Matrix Factorization-based collaborative filtering** system for movie recommendations.
        
        **Key Features:**
        - ✅ Collaborative filtering using latent factors
        - ✅ PyTorch-based matrix factorization model
        - ✅ Real-time inference
        - ✅ Similar users/movies discovery
        - ✅ Multiple evaluation metrics (RMSE, Recall@K, NDCG)
        
        **How it works:**
        1. Users and movies are represented as latent vectors
        2. Predictions are made by factorizing the user-item interaction matrix
        3. Top recommendations are personalized per user
        """)

    # ===== RECOMMENDATIONS PAGE =====
    elif page == "🎯 Recommendations":
        st.markdown("## Get Personalized Recommendations")
        
        if recommender is None:
            st.error("❌ Model not found. Please train the model first using `python src/train.py`")
        else:
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### Select User")
                unique_users = sorted(ratings_df['userId'].unique())
                user_id = st.selectbox("Choose a user:", unique_users)
            
            with col2:
                st.markdown("### Preferences")
                n_recommendations = st.slider("Number of recommendations:", 1, 20, 10)
                exclude_rated = st.checkbox("Exclude already-rated movies", value=True)

            if st.button("🎯 Get Recommendations", width='stretch'):
                # Get user's rated movies
                user_rated = set(ratings_df[ratings_df['userId'] == user_id]['movieId'].unique())
                
                # Get recommendations with movie titles
                recommendations = recommender.get_recommendations_with_titles(
                    user_id=user_id,
                    n_recommendations=n_recommendations,
                    exclude_rated=exclude_rated,
                    rated_items=user_rated if exclude_rated else None
                )

                if recommendations:
                    st.success(f"✅ Found {len(recommendations)} recommendations!")
                    
                    # Display recommendations
                    for i, rec in enumerate(recommendations, 1):
                        col1, col2, col3 = st.columns([0.5, 3, 1])
                        with col1:
                            st.write(f"#{i}")
                        with col2:
                            st.write(f"**{rec['title']}** (ID: {rec['movie_id']})")
                        with col3:
                            st.write(f"⭐ {rec['predicted_rating']:.2f}/5.0")
                else:
                    st.warning("⚠️ No recommendations available for this user.")

    # ===== ANALYTICS PAGE =====
    elif page == "📊 Analytics":
        st.markdown("## Model Performance Analytics")
        
        metrics = load_model_metrics()
        
        if metrics:
            # Metrics display
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                if metrics['test_rmse']:
                    final_rmse = metrics['test_rmse'][-1]
                    st.metric("Final Test RMSE", f"{final_rmse:.4f}")
            
            with col2:
                if metrics['train_rmse']:
                    st.metric("Final Train RMSE", f"{metrics['train_rmse'][-1]:.4f}")
            
            with col3:
                if metrics['test_topk']:
                    final_topk = metrics['test_topk'][-1]
                    st.metric("Top-10 Recall", f"{final_topk:.4f}")
            
            with col4:
                total_epochs = len(metrics['train_loss'])
                st.metric("Training Epochs", total_epochs)

            # Loss and RMSE plots
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### Training Loss")
                loss_df = pd.DataFrame({
                    'Epoch': range(1, len(metrics['train_loss']) + 1),
                    'Loss': metrics['train_loss']
                })
                st.line_chart(loss_df.set_index('Epoch'), width='stretch')
            
            with col2:
                st.markdown("### RMSE Over Time")
                rmse_data = {
                    'Epoch': [i * 5 for i in range(1, len(metrics['test_rmse']) + 1)],
                    'Train RMSE': metrics['train_rmse'],
                    'Test RMSE': metrics['test_rmse']
                }
                rmse_df = pd.DataFrame(rmse_data).set_index('Epoch')
                st.line_chart(rmse_df, width='stretch')

        else:
            st.info("ℹ️ No training metrics available. Train the model first.")

    # ===== SIMILAR ITEMS PAGE =====
    elif page == "🔬 Similar Items":
        st.markdown("## Discover Similar Users & Movies")
        
        if recommender is None:
            st.error("❌ Model not found. Please train the model first.")
        else:
            tab1, tab2 = st.tabs(["👥 Similar Users", "🎬 Similar Movies"])
            
            with tab1:
                st.markdown("### Find Similar Users")
                unique_users = sorted(ratings_df['userId'].unique())
                user_id = st.selectbox("Select a user:", unique_users, key="user_similar")
                n_similar = st.slider("Number of similar users:", 1, 10, 5, key="n_similar_users")
                
                if st.button("🔍 Find Similar Users", width='stretch'):
                    similar = recommender.similar_users(user_id, n_similar)
                    if similar:
                        st.success(f"Found {len(similar)} similar users:")
                        
                        # Display as table
                        similar_df = pd.DataFrame(similar)
                        if 'user_name' in similar_df.columns:
                            display_cols = ['user_name', 'age', 'gender', 'occupation', 'similarity']
                            available_cols = [col for col in display_cols if col in similar_df.columns]
                            st.dataframe(similar_df[available_cols], width='stretch', hide_index=True)
                        else:
                            st.write(similar_df)
                        
                        # Display as individual cards
                        for idx, user_info in enumerate(similar, 1):
                            with st.container():
                                col1, col2, col3, col4 = st.columns(4)
                                with col1:
                                    st.metric("Rank", f"#{idx}")
                                with col2:
                                    user_display = user_info.get('user_name', f"User {user_info['user_id']}")
                                    st.write(f"**{user_display}**")
                                with col3:
                                    st.write(f"Age: {user_info.get('age', 'N/A')}")
                                with col4:
                                    st.write(f"⭐ {user_info.get('similarity', 0):.4f}")
                    else:
                        st.warning("No similar users found.")
            
            with tab2:
                st.markdown("### Find Similar Movies")
                unique_movies = sorted(ratings_df['movieId'].unique())
                movie_id = st.selectbox("Select a movie:", unique_movies, key="movie_similar")
                n_similar = st.slider("Number of similar movies:", 1, 10, 5, key="n_similar_movies")
                
                if st.button("🔍 Find Similar Movies", width='stretch'):
                    similar = recommender.similar_movies(movie_id, n_similar)
                    if similar:
                        st.success(f"Found {len(similar)} similar movies:")
                        for i, (sim_movie_id, similarity) in enumerate(similar, 1):
                            title = movie_titles.get(sim_movie_id, f"Movie {sim_movie_id}")
                            st.write(f"{i}. {title} - Similarity: {similarity:.4f}")
                    else:
                        st.warning("No similar movies found.")

    # ===== ABOUT PAGE =====
    elif page == "ℹ️ About":
        st.markdown("## About This Project")
        
        st.markdown("""
        ### 🎯 Project Overview
        This is an AI-powered movie recommendation system built for the MovieLens dataset using:
        
        - **Matrix Factorization**: Collaborative filtering with latent factors
        - **PyTorch**: Deep learning framework for model implementation
        - **Streamlit**: Interactive web UI for recommendations
        - **Python**: Backend implementation and data processing
        
        ### 📊 Technical Stack
        - **Model**: Neural Matrix Factorization with embeddings
        - **Framework**: PyTorch
        - **Frontend**: Streamlit
        - **Evaluation**: RMSE, Top-K Recall, NDCG, Hit Rate
        
        ### 🏗️ Architecture
        ```
        Input (User, Movie) → Embeddings → Dot Product → Output (Rating)
                              + Biases → Sigmoid/ReLU → Prediction
        ```
        
        ### 📈 Metrics
        - **RMSE**: Root Mean Squared Error on test set
        - **Recall@K**: Fraction of relevant items in top-K recommendations
        - **NDCG**: Normalized Discounted Cumulative Gain
        - **Hit Rate**: Percentage of users with at least one hit in top-K
        
        ### 👨‍💻 Author
        Created as an educational project for AI/ML applications in recommendation systems.
        
        ### 📁 Project Structure
        ```
        AI-Recommendation engine/
        ├── app.py                    # Streamlit UI
        ├── src/
        │   ├── model.py             # PyTorch MF model
        │   ├── train.py             # Training script
        │   ├── recommend.py         # Inference engine
        │   ├── evaluation.py        # Metrics
        │   └── data_preprocessing.py # Data pipeline
        ├── models/
        │   ├── model.pth            # Trained weights
        │   └── metadata.json        # Model metadata
        ├── data/
        │   └── ratings.csv          # MovieLens ratings
        └── requirements.txt         # Dependencies
        ```
        """)


if __name__ == "__main__":
    main()
