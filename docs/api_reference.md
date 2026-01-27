# NextWatch API Documentation

## Base URL

```
http://localhost:5000
```

## Authentication

No authentication required for MVP. All endpoints are public.

---

## Endpoints

### 1. Health Check

**Endpoint**: `GET /health`

**Description**: Check if API is running

**Response** (200 OK):
```json
{
  "status": "healthy",
  "service": "NextWatch API",
  "version": "1.0.0"
}
```

---

### 2. Get System Statistics

**Endpoint**: `GET /api/stats`

**Description**: Get system overview statistics

**Response** (200 OK):
```json
{
  "total_users": 943,
  "total_movies": 1682,
  "total_ratings": 100000,
  "min_rating": 1.0,
  "max_rating": 5.0,
  "embedding_dim": 50
}
```

---

### 3. Get All Users

**Endpoint**: `GET /api/users`

**Description**: Get list of all available user IDs

**Response** (200 OK):
```json
{
  "users": [1, 2, 3, ..., 943],
  "count": 943
}
```

---

### 4. Get Movies

**Endpoint**: `GET /api/movies?limit=20`

**Query Parameters**:
- `limit` (optional): Number of movies to return (default: 20)

**Response** (200 OK):
```json
{
  "movies": [1, 2, 3, ..., 20],
  "count": 20,
  "total": 1682
}
```

---

### 5. Get Recommendations

**Endpoint**: `POST /api/recommend`

**Description**: Get personalized movie recommendations for a user

**Request Body**:
```json
{
  "user_id": 42,
  "n_recommendations": 10,
  "exclude_rated": true
}
```

**Parameters**:
- `user_id` (required): Integer user ID (1-943)
- `n_recommendations` (optional): Number of recommendations (default: 10)
- `exclude_rated` (optional): Filter out already-rated movies (default: true)

**Response** (200 OK):
```json
{
  "user_id": 42,
  "recommendations": [
    {
      "movie_id": 296,
      "title": "Pulp Fiction (1994)",
      "predicted_rating": 4.85
    },
    {
      "movie_id": 318,
      "title": "Shawshank Redemption, The (1994)",
      "predicted_rating": 4.78
    }
  ],
  "count": 10
}
```

**Error Responses**:
- 400: Missing user_id
- 404: User not found in training data
- 500: Server error

---

### 6. Find Similar Users

**Endpoint**: `POST /api/similar-users`

**Description**: Find users most similar to a given user

**Request Body**:
```json
{
  "user_id": 42,
  "n_similar": 5
}
```

**Parameters**:
- `user_id` (required): Integer user ID (1-943)
- `n_similar` (optional): Number of similar users to return (default: 5)

**Response** (200 OK):
```json
{
  "user_id": 42,
  "similar_users": [
    {
      "user_id": 123,
      "user_name": "User 123 (28yrs, M)",
      "age": 28,
      "gender": "M",
      "occupation": "engineer",
      "similarity": 0.8742
    }
  ],
  "count": 5
}
```

**Error Responses**:
- 400: Missing user_id
- 404: User not found
- 500: Server error

---

### 7. Find Similar Movies

**Endpoint**: `POST /api/similar-movies`

**Description**: Find movies most similar to a given movie

**Request Body**:
```json
{
  "movie_id": 296,
  "n_similar": 5
}
```

**Parameters**:
- `movie_id` (required): Integer movie ID (1-1682)
- `n_similar` (optional): Number of similar movies to return (default: 5)

**Response** (200 OK):
```json
{
  "movie_id": 296,
  "movie_title": "Pulp Fiction (1994)",
  "similar_movies": [
    {
      "movie_id": 318,
      "title": "Shawshank Redemption, The (1994)",
      "similarity": 0.8261
    }
  ],
  "count": 5
}
```

**Error Responses**:
- 400: Missing movie_id
- 404: Movie not found
- 500: Server error

---

### 8. Get Analytics Metrics

**Endpoint**: `GET /api/analytics/metrics`

**Description**: Get training metrics and model performance data

**Response** (200 OK):
```json
{
  "train_loss": [0.5234, 0.4892, 0.4512, ...],
  "train_rmse": [0.3412, 0.3201, ...],
  "test_rmse": [0.3521, 0.3298, ...],
  "test_topk": [0.2412, 0.2634, ...],
  "epochs_eval": [5, 10, 15, 20, ...],
  "best_test_rmse": 0.2344,
  "final_test_rmse": 0.2398,
  "final_train_rmse": 0.1119
}
```

---

### 9. Get User Rating History

**Endpoint**: `GET /api/user/<user_id>/ratings`

**Description**: Get top-20 movies rated by a specific user

**URL Parameters**:
- `user_id`: Integer user ID (1-943)

**Response** (200 OK):
```json
{
  "user_id": 42,
  "ratings": [
    {
      "movie_id": 100,
      "title": "Fargo (1996)",
      "rating": 5.0,
      "timestamp": 964982703
    }
  ],
  "total_ratings": 45
}
```

**Error Responses**:
- 404: User has no ratings
- 500: Server error

---

## Error Handling

All errors return JSON with following format:

```json
{
  "error": "Error message describing what went wrong"
}
```

**Common HTTP Status Codes**:
- 200: Success
- 400: Bad request (missing/invalid parameters)
- 404: Resource not found
- 500: Server error

---

## Rate Limits

No rate limits in MVP. Production deployment should implement:
- 100 requests per minute per IP
- 10,000 requests per day per API key

---

## Examples

### Using cURL

```bash
# Get recommendations for user 42
curl -X POST http://localhost:5000/api/recommend \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 42,
    "n_recommendations": 10,
    "exclude_rated": true
  }'

# Find similar users
curl -X POST http://localhost:5000/api/similar-users \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 42,
    "n_similar": 5
  }'
```

### Using Python

```python
import requests

api_url = 'http://localhost:5000'

# Get recommendations
response = requests.post(f'{api_url}/api/recommend', json={
    'user_id': 42,
    'n_recommendations': 10
})
print(response.json())
```

### Using JavaScript/Fetch

```javascript
const apiUrl = 'http://localhost:5000';

// Get recommendations
const response = await fetch(`${apiUrl}/api/recommend`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    user_id: 42,
    n_recommendations: 10
  })
});

const data = await response.json();
console.log(data);
```

---

## Performance Notes

- Average response time: <500ms
- Concurrent users supported: 100+
- Recommendations cached: No (fresh calculation each time)

---

## Future Enhancements

- [ ] Authentication & API keys
- [ ] Rate limiting
- [ ] Caching layer (Redis)
- [ ] Batch recommendations endpoint
- [ ] User feedback API (update ratings)
- [ ] Model retraining endpoint
- [ ] WebSocket for real-time updates

---

**Last Updated**: January 27, 2026
