"""
Enhanced recommender wrapper that ensures poster URLs are always included.
This can be used as a temporary fix while fetch_real_posters.py completes.
"""
import json
from pathlib import Path
from typing import Dict, Optional
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

class PosterEnricher:
    """Enriches movie recommendations with poster URLs"""
    
    def __init__(self, tmdb_api_key: str = "8265bd1679663a7ea12ac168da84d2e8"):
        self.api_key = tmdb_api_key
        self.session = self._create_session()
        self.cache = {}  # In-memory cache for this session
    
    def _create_session(self):
        """Create a requests session with retry logic"""
        session = requests.Session()
        retry = Retry(total=3, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
        adapter = HTTPAdapter(max_retries=retry)
        session.mount('http://', adapter)
        session.mount('https://', adapter)
        return session
    
    def get_poster_url(self, title: str, year: Optional[int] = None) -> Optional[str]:
        """Fetch poster URL from TMDB"""
        
        # Check cache
        cache_key = f"{title}_{year}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        try:
            # Clean up title
            clean_title = title
            if '(' in title and ')' in title:
                clean_title = title.split('(')[0].strip()
                if not year:
                    year_str = title.split('(')[1].split(')')[0]
                    try:
                        year = int(year_str)
                    except:
                        pass
            
            url = "https://api.themoviedb.org/3/search/movie"
            params = {'api_key': self.api_key, 'query': clean_title}
            if year:
                params['year'] = year
            
            response = self.session.get(url, params=params, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                if data['results']:
                    movie = data['results'][0]
                    poster_path = movie.get('poster_path')
                    if poster_path:
                        poster_url = f"https://image.tmdb.org/t/p/w500{poster_path}"
                        self.cache[cache_key] = poster_url
                        return poster_url
        
        except Exception as e:
            print(f"Error fetching poster for {title}: {e}")
        
        return None
    
    def enrich_recommendation(self, rec: Dict) -> Dict:
        """Add or update poster_url in a recommendation"""
        # If already has a real TMDB poster, keep it
        if rec.get('poster_url') and 'image.tmdb.org' in rec.get('poster_url', ''):
            return rec
        
        # Try to fetch from TMDB
        title = rec.get('title', '')
        poster_url = self.get_poster_url(title)
        
        if poster_url:
            rec['poster_url'] = poster_url
        elif not rec.get('poster_url'):
            # If still no poster, use a placeholder
            rec['poster_url'] = f"https://via.placeholder.com/300x450/1F1F1F/FFFFFF?text={title[:20]}"
        
        return rec


# Usage example
if __name__ == "__main__":
    enricher = PosterEnricher()
    
    # Test with a sample movie
    test_rec = {
        "movie_id": 1449,
        "title": "Pather Panchali (1955)",
        "predicted_rating": 4.64,
        "confidence": 0.85,
        "genres": ["Drama"],
        "explanation": "Based on your preferences..."
    }
    
    print("Before enrichment:")
    print(json.dumps(test_rec, indent=2))
    
    enriched = enricher.enrich_recommendation(test_rec)
    
    print("\nAfter enrichment:")
    print(json.dumps(enriched, indent=2))
