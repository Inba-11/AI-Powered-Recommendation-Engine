"""Add poster URLs to movies using placeholder images"""
import json
from pathlib import Path
import urllib.parse

# Load movies
movies_path = Path('data/movies.json')
with open(movies_path, 'r') as f:
    movies = json.load(f)

print(f"Updating {len(movies)} movies with poster URLs...")

# Update each movie with a poster URL
updated_count = 0
for movie_id, movie_data in movies.items():
    title = movie_data.get('title', f'Movie {movie_id}')
    
    # Use a placeholder image service with movie title
    # Using picsum.photos for random images with seed based on movie_id
    # This gives consistent images for each movie
    poster_url = f"https://picsum.photos/seed/{movie_id}/300/450"
    
    # Alternative: Use a gradient placeholder with movie emoji
    # poster_url = f"https://via.placeholder.com/300x450/667eea/ffffff?text={urllib.parse.quote(title[:20])}"
    
    movie_data['poster_url'] = poster_url
    updated_count += 1

# Save updated movies
with open(movies_path, 'w') as f:
    json.dump(movies, f, indent=2)

print(f"✅ Updated {updated_count} movies with poster URLs!")
print(f"\nSample posters:")
for movie_id in list(movies.keys())[:5]:
    print(f"  {movies[movie_id]['title']}: {movies[movie_id]['poster_url']}")
