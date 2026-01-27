"""Performance monitoring and metrics for NextWatch"""

import time
import psutil
import logging
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
import json
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class PerformanceMetrics:
    """Performance metrics container"""
    operation: str
    start_time: float
    end_time: Optional[float] = None
    duration: Optional[float] = None
    memory_before: Optional[float] = None
    memory_after: Optional[float] = None
    memory_delta: Optional[float] = None
    metadata: Dict = field(default_factory=dict)
    
    def finish(self):
        """Mark operation as finished and compute metrics"""
        self.end_time = time.time()
        self.duration = self.end_time - self.start_time
        
        if self.memory_before is not None:
            process = psutil.Process()
            self.memory_after = process.memory_info().rss / 1024 / 1024  # MB
            self.memory_delta = self.memory_after - self.memory_before
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'operation': self.operation,
            'duration': self.duration,
            'memory_delta_mb': self.memory_delta,
            'timestamp': datetime.fromtimestamp(self.start_time).isoformat(),
            'metadata': self.metadata
        }


class PerformanceMonitor:
    """Monitor and track performance metrics"""
    
    def __init__(self, metrics_dir: str = "logs/metrics"):
        """
        Initialize performance monitor.
        
        Args:
            metrics_dir: Directory to store metrics
        """
        self.metrics_dir = Path(metrics_dir)
        self.metrics_dir.mkdir(parents=True, exist_ok=True)
        self.metrics: List[PerformanceMetrics] = []
        self.current_operation: Optional[PerformanceMetrics] = None
    
    def start_operation(self, operation: str, track_memory: bool = True, **metadata) -> PerformanceMetrics:
        """
        Start tracking an operation.
        
        Args:
            operation: Operation name
            track_memory: Whether to track memory usage
            **metadata: Additional metadata
            
        Returns:
            PerformanceMetrics instance
        """
        metric = PerformanceMetrics(
            operation=operation,
            start_time=time.time(),
            metadata=metadata
        )
        
        if track_memory:
            process = psutil.Process()
            metric.memory_before = process.memory_info().rss / 1024 / 1024  # MB
        
        self.current_operation = metric
        return metric
    
    def end_operation(self, metric: Optional[PerformanceMetrics] = None):
        """
        End tracking an operation.
        
        Args:
            metric: PerformanceMetrics instance (uses current if None)
        """
        if metric is None:
            metric = self.current_operation
        
        if metric is None:
            logger.warning("No operation to end")
            return
        
        metric.finish()
        self.metrics.append(metric)
        
        logger.info(
            f"Operation '{metric.operation}' completed in {metric.duration:.3f}s"
            + (f" (memory: {metric.memory_delta:+.2f}MB)" if metric.memory_delta else "")
        )
        
        if metric == self.current_operation:
            self.current_operation = None
    
    def get_summary(self) -> Dict:
        """Get summary of all metrics"""
        if not self.metrics:
            return {}
        
        summary = {}
        
        # Group by operation
        by_operation = {}
        for metric in self.metrics:
            if metric.operation not in by_operation:
                by_operation[metric.operation] = []
            by_operation[metric.operation].append(metric)
        
        # Compute statistics
        for operation, metrics_list in by_operation.items():
            durations = [m.duration for m in metrics_list if m.duration]
            memory_deltas = [m.memory_delta for m in metrics_list if m.memory_delta]
            
            summary[operation] = {
                'count': len(metrics_list),
                'total_duration': sum(durations),
                'avg_duration': sum(durations) / len(durations) if durations else 0,
                'min_duration': min(durations) if durations else 0,
                'max_duration': max(durations) if durations else 0,
                'avg_memory_delta_mb': sum(memory_deltas) / len(memory_deltas) if memory_deltas else 0
            }
        
        return summary
    
    def save_metrics(self, filename: Optional[str] = None):
        """Save metrics to file"""
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"metrics_{timestamp}.json"
        
        filepath = self.metrics_dir / filename
        
        data = {
            'summary': self.get_summary(),
            'metrics': [m.to_dict() for m in self.metrics]
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        
        logger.info(f"Metrics saved to {filepath}")
    
    def clear(self):
        """Clear all metrics"""
        self.metrics.clear()
        self.current_operation = None


class PerformanceTimer:
    """Context manager for timing operations"""
    
    def __init__(self, monitor: PerformanceMonitor, operation: str, **metadata):
        """
        Initialize timer.
        
        Args:
            monitor: PerformanceMonitor instance
            operation: Operation name
            **metadata: Additional metadata
        """
        self.monitor = monitor
        self.operation = operation
        self.metadata = metadata
        self.metric = None
    
    def __enter__(self):
        self.metric = self.monitor.start_operation(self.operation, **self.metadata)
        return self.metric
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.monitor.end_operation(self.metric)


# Global monitor instance
_global_monitor = None

def get_monitor(metrics_dir: str = "logs/metrics") -> PerformanceMonitor:
    """Get or create global performance monitor"""
    global _global_monitor
    if _global_monitor is None:
        _global_monitor = PerformanceMonitor(metrics_dir=metrics_dir)
    return _global_monitor


def timed(operation_name: str = None):
    """
    Decorator for timing functions.
    
    Args:
        operation_name: Name of operation (uses function name if None)
    
    Example:
        @timed("get_recommendations")
        def get_recommendations(user_id):
            # expensive operation
            return recommendations
    """
    def decorator(func):
        from functools import wraps
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            monitor = get_monitor()
            op_name = operation_name or func.__name__
            
            with PerformanceTimer(monitor, op_name):
                return func(*args, **kwargs)
        
        return wrapper
    return decorator
