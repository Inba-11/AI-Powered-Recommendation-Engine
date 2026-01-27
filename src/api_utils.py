from functools import wraps
from flask import jsonify, request
import time
from typing import Callable, Any, Dict
import logging
from http import HTTPStatus

logger = logging.getLogger(__name__)


class RateLimiter:
    """Simple rate limiter for API endpoints."""
    
    def __init__(self, max_requests: int, window: int):
        """
        Initialize rate limiter.
        
        Args:
            max_requests: Maximum number of requests allowed in the time window
            window: Time window in seconds
        """
        self.max_requests = max_requests
        self.window = window
        self.requests = []

    def is_allowed(self) -> bool:
        """Check if a request is allowed."""
        current_time = time.time()
        # Remove requests older than window
        self.requests = [t for t in self.requests if current_time - t < self.window]
        
        if len(self.requests) < self.max_requests:
            self.requests.append(current_time)
            return True
        return False


def rate_limit(max_requests: int = 100, window: int = 60) -> Callable:
    """
    Decorator to rate limit API endpoints.
    
    Args:
        max_requests: Maximum number of requests allowed
        window: Time window in seconds
        
    Returns:
        Decorated function
    """
    limiter = RateLimiter(max_requests, window)
    
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def wrapper(*args, **kwargs) -> Any:
            if not limiter.is_allowed():
                return jsonify({
                    'error': 'Too many requests',
                    'message': f'Rate limit exceeded: {max_requests} requests per {window} seconds'
                }), HTTPStatus.TOO_MANY_REQUESTS
            return f(*args, **kwargs)
        return wrapper
    return decorator


def validate_json(schema: Dict[str, type]) -> Callable:
    """
    Validate JSON request body against a schema.
    
    Args:
        schema: Dictionary mapping field names to expected types
        
    Returns:
        Decorated function
    """
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def wrapper(*args, **kwargs) -> Any:
            if not request.is_json:
                return jsonify({
                    'error': 'Invalid content type',
                    'message': 'Request must be JSON'
                }), HTTPStatus.BAD_REQUEST
                
            data = request.get_json()
            for field, field_type in schema.items():
                if field not in data:
                    return jsonify({
                        'error': 'Missing field',
                        'message': f'Missing required field: {field}'
                    }), HTTPStatus.BAD_REQUEST
                    
                if not isinstance(data[field], field_type):
                    return jsonify({
                        'error': 'Invalid type',
                        'message': f'Field {field} must be of type {field_type.__name__}'
                    }), HTTPStatus.BAD_REQUEST
                    
            return f(*args, **kwargs)
        return wrapper
    return decorator


def log_request(f: Callable) -> Callable:
    """Log API requests and responses."""
    @wraps(f)
    def wrapper(*args, **kwargs) -> Any:
        logger.info(f"Request: {request.method} {request.path}")
        logger.debug(f"Headers: {dict(request.headers)}")
        logger.debug(f"Body: {request.get_json(silent=True) or {}}")
        
        try:
            response = f(*args, **kwargs)
            logger.info(f"Response: {response[1]}")
            return response
        except Exception as e:
            logger.error(f"Error processing request: {str(e)}", exc_info=True)
            return jsonify({
                'error': 'Internal server error',
                'message': str(e)
            }), HTTPStatus.INTERNAL_SERVER_ERROR
    return wrapper
