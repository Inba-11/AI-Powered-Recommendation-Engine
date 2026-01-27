export interface Stats {
  total_users: number
  total_movies: number
  total_ratings: number
  embedding_dim: number
}

export interface AnalyticsData {
  train_loss: number[]
  epochs_eval: number[]
  train_rmse: number[]
  test_rmse: number[]
  test_topk: number[]
  best_test_rmse: number
  final_test_rmse: number
  final_train_rmse: number
}

export interface Recommendation {
  movie_id: number
  movie_name: string
  predicted_rating: number
}

export interface SimilarUser {
  user_id: number
  user_name: string
  age: number
  gender: string
  occupation: string
  similarity: number
}

export interface SimilarMovie {
  movie_id: number
  movie_name: string
}

export interface Movie {
  id: number
  title: string
}
