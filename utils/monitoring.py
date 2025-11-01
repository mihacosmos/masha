import logging
import time
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from collections import defaultdict, deque
import asyncio

logger = logging.getLogger(__name__)


@dataclass
class Metric:
    """Single metric value."""
    name: str
    value: float
    timestamp: datetime
    tags: Dict[str, str] = field(default_factory=dict)


@dataclass
class BotStats:
    """Bot statistics."""
    start_time: datetime = field(default_factory=datetime.now)
    total_messages: int = 0
    total_bookings: int = 0
    total_posts: int = 0
    errors_count: int = 0
    active_users: set = field(default_factory=set)
    daily_stats: Dict[str, Dict[str, int]] = field(default_factory=dict)
    
    def increment_messages(self):
        """Increment message counter."""
        self.total_messages += 1
    
    def increment_bookings(self):
        """Increment booking counter."""
        self.total_bookings += 1
    
    def increment_posts(self):
        """Increment post counter."""
        self.total_posts += 1
    
    def increment_errors(self):
        """Increment error counter."""
        self.errors_count += 1
    
    def add_user(self, user_id: int):
        """Add user to active users."""
        self.active_users.add(user_id)
    
    def update_daily_stats(self, date: str, stat_type: str):
        """Update daily statistics."""
        if date not in self.daily_stats:
            self.daily_stats[date] = defaultdict(int)
        self.daily_stats[date][stat_type] += 1
    
    def get_uptime(self) -> timedelta:
        """Get bot uptime."""
        return datetime.now() - self.start_time
    
    def get_active_users_count(self) -> int:
        """Get count of active users."""
        return len(self.active_users)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "start_time": self.start_time.isoformat(),
            "uptime_seconds": self.get_uptime().total_seconds(),
            "total_messages": self.total_messages,
            "total_bookings": self.total_bookings,
            "total_posts": self.total_posts,
            "errors_count": self.errors_count,
            "active_users_count": self.get_active_users_count(),
            "daily_stats": dict(self.daily_stats)
        }


class MetricsCollector:
    """Metrics collector for monitoring."""
    
    def __init__(self, max_metrics: int = 1000):
        self.metrics: deque = deque(maxlen=max_metrics)
        self.stats = BotStats()
        self._lock = asyncio.Lock()
    
    async def add_metric(self, name: str, value: float, tags: Optional[Dict[str, str]] = None):
        """Add metric."""
        async with self._lock:
            metric = Metric(
                name=name,
                value=value,
                timestamp=datetime.now(),
                tags=tags or {}
            )
            self.metrics.append(metric)
            logger.debug(f"Added metric: {name}={value}")
    
    async def increment_counter(self, name: str, tags: Optional[Dict[str, str]] = None):
        """Increment counter metric."""
        await self.add_metric(f"counter.{name}", 1, tags)
    
    async def record_timing(self, name: str, duration: float, tags: Optional[Dict[str, str]] = None):
        """Record timing metric."""
        await self.add_metric(f"timing.{name}", duration, tags)
    
    async def record_gauge(self, name: str, value: float, tags: Optional[Dict[str, str]] = None):
        """Record gauge metric."""
        await self.add_metric(f"gauge.{name}", value, tags)
    
    def get_metrics(self, name: Optional[str] = None, 
                   since: Optional[datetime] = None) -> list[Metric]:
        """Get metrics with optional filtering."""
        metrics = list(self.metrics)
        
        if name:
            metrics = [m for m in metrics if m.name == name]
        
        if since:
            metrics = [m for m in metrics if m.timestamp >= since]
        
        return metrics
    
    def get_stats_summary(self) -> Dict[str, Any]:
        """Get statistics summary."""
        return self.stats.to_dict()
    
    async def record_message(self, user_id: int):
        """Record message event."""
        self.stats.increment_messages()
        self.stats.add_user(user_id)
        self.stats.update_daily_stats(datetime.now().strftime("%Y-%m-%d"), "messages")
        await self.increment_counter("messages", {"user_id": str(user_id)})
    
    async def record_booking(self, user_id: int):
        """Record booking event."""
        self.stats.increment_bookings()
        self.stats.add_user(user_id)
        self.stats.update_daily_stats(datetime.now().strftime("%Y-%m-%d"), "bookings")
        await self.increment_counter("bookings", {"user_id": str(user_id)})
    
    async def record_post(self, user_id: int):
        """Record post event."""
        self.stats.increment_posts()
        self.stats.add_user(user_id)
        self.stats.update_daily_stats(datetime.now().strftime("%Y-%m-%d"), "posts")
        await self.increment_counter("posts", {"user_id": str(user_id)})
    
    async def record_error(self, error_type: str, user_id: Optional[int] = None):
        """Record error event."""
        self.stats.increment_errors()
        tags = {"error_type": error_type}
        if user_id:
            tags["user_id"] = str(user_id)
        await self.increment_counter("errors", tags)
    
    async def record_processing_time(self, operation: str, duration: float):
        """Record operation processing time."""
        await self.record_timing(f"processing.{operation}", duration)


class HealthChecker:
    """Health checker for monitoring bot status."""
    
    def __init__(self, metrics_collector: MetricsCollector):
        self.metrics = metrics_collector
        self.last_health_check = datetime.now()
        self.health_status = "healthy"
        self.health_issues = []
    
    async def check_health(self) -> Dict[str, Any]:
        """Perform health check."""
        self.last_health_check = datetime.now()
        issues = []
        
        # Check uptime
        uptime = self.metrics.stats.get_uptime()
        if uptime.total_seconds() < 60:  # Less than 1 minute
            issues.append("Bot recently started")
        
        # Check error rate
        total_events = self.metrics.stats.total_messages + self.metrics.stats.total_bookings
        if total_events > 0:
            error_rate = self.metrics.stats.errors_count / total_events
            if error_rate > 0.1:  # More than 10% error rate
                issues.append(f"High error rate: {error_rate:.2%}")
        
        # Check recent activity
        recent_metrics = self.metrics.get_metrics(since=datetime.now() - timedelta(minutes=5))
        if not recent_metrics:
            issues.append("No recent activity")
        
        self.health_issues = issues
        self.health_status = "healthy" if not issues else "degraded"
        
        return {
            "status": self.health_status,
            "issues": issues,
            "last_check": self.last_health_check.isoformat(),
            "uptime_seconds": uptime.total_seconds(),
            "total_events": total_events,
            "error_rate": self.metrics.stats.errors_count / max(total_events, 1)
        }
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get current health status."""
        return {
            "status": self.health_status,
            "issues": self.health_issues,
            "last_check": self.last_health_check.isoformat()
        }


class PerformanceMonitor:
    """Performance monitor for tracking bot performance."""
    
    def __init__(self, metrics_collector: MetricsCollector):
        self.metrics = metrics_collector
        self.operation_times = {}
    
    async def time_operation(self, operation_name: str):
        """Context manager for timing operations."""
        class TimingContext:
            def __init__(self, monitor, name):
                self.monitor = monitor
                self.name = name
                self.start_time = None
            
            async def __aenter__(self):
                self.start_time = time.time()
                return self
            
            async def __aexit__(self, exc_type, exc_val, exc_tb):
                if self.start_time:
                    duration = time.time() - self.start_time
                    await self.monitor.metrics.record_processing_time(self.name, duration)
        
        return TimingContext(self, operation_name)
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary."""
        timing_metrics = self.metrics.get_metrics(name="timing.processing")
        
        if not timing_metrics:
            return {"message": "No timing data available"}
        
        # Group by operation
        operation_times = defaultdict(list)
        for metric in timing_metrics:
            operation = metric.tags.get("operation", "unknown")
            operation_times[operation].append(metric.value)
        
        summary = {}
        for operation, times in operation_times.items():
            summary[operation] = {
                "count": len(times),
                "avg_time": sum(times) / len(times),
                "min_time": min(times),
                "max_time": max(times)
            }
        
        return summary


# Global instances
metrics_collector = MetricsCollector()
health_checker = HealthChecker(metrics_collector)
performance_monitor = PerformanceMonitor(metrics_collector)


def get_metrics_collector() -> MetricsCollector:
    """Get global metrics collector."""
    return metrics_collector


def get_health_checker() -> HealthChecker:
    """Get global health checker."""
    return health_checker


def get_performance_monitor() -> PerformanceMonitor:
    """Get global performance monitor."""
    return performance_monitor



