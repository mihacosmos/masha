import logging
import logging.handlers
import os
from datetime import datetime
from typing import Optional

from config.settings import settings


def setup_logging(log_level: Optional[str] = None, log_file: Optional[str] = None):
    """Setup logging configuration."""
    level = log_level or settings.log_level
    log_file_path = log_file or settings.log_file
    
    # Create logs directory if it doesn't exist
    log_dir = os.path.dirname(log_file_path)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level.upper()))
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    simple_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(simple_formatter)
    root_logger.addHandler(console_handler)
    
    # File handler with rotation
    if log_file_path:
        file_handler = logging.handlers.RotatingFileHandler(
            log_file_path,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(getattr(logging, level.upper()))
        file_handler.setFormatter(detailed_formatter)
        root_logger.addHandler(file_handler)
    
    # Error file handler
    error_log_file = log_file_path.replace('.log', '_errors.log') if log_file_path else 'bot_errors.log'
    error_handler = logging.handlers.RotatingFileHandler(
        error_log_file,
        maxBytes=5 * 1024 * 1024,  # 5MB
        backupCount=3,
        encoding='utf-8'
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(detailed_formatter)
    root_logger.addHandler(error_handler)
    
    # Set specific loggers
    logging.getLogger('aiogram').setLevel(logging.WARNING)
    logging.getLogger('aiosqlite').setLevel(logging.WARNING)
    logging.getLogger('apscheduler').setLevel(logging.WARNING)
    
    # Log startup message
    logger = logging.getLogger(__name__)
    logger.info(f"Logging configured - Level: {level}, File: {log_file_path}")


class RequestLogger:
    """Logger for HTTP requests and bot interactions."""
    
    def __init__(self, name: str = "request"):
        self.logger = logging.getLogger(name)
    
    def log_message(self, user_id: int, username: str, message_text: str, 
                   handler: str, processing_time: float = None):
        """Log incoming message."""
        log_data = {
            "type": "message",
            "user_id": user_id,
            "username": username,
            "text": message_text[:100],  # Truncate long messages
            "handler": handler
        }
        
        if processing_time:
            log_data["processing_time"] = f"{processing_time:.3f}s"
        
        self.logger.info(f"Message: {log_data}")
    
    def log_callback(self, user_id: int, username: str, callback_data: str, 
                    handler: str, processing_time: float = None):
        """Log callback query."""
        log_data = {
            "type": "callback",
            "user_id": user_id,
            "username": username,
            "data": callback_data,
            "handler": handler
        }
        
        if processing_time:
            log_data["processing_time"] = f"{processing_time:.3f}s"
        
        self.logger.info(f"Callback: {log_data}")
    
    def log_booking(self, user_id: int, username: str, booking_id: str, 
                   date: str, time: str, status: str):
        """Log booking event."""
        log_data = {
            "type": "booking",
            "user_id": user_id,
            "username": username,
            "booking_id": booking_id,
            "date": date,
            "time": time,
            "status": status
        }
        
        self.logger.info(f"Booking: {log_data}")
    
    def log_post(self, user_id: int, username: str, post_id: str, 
                post_type: str, channel_id: int):
        """Log post event."""
        log_data = {
            "type": "post",
            "user_id": user_id,
            "username": username,
            "post_id": post_id,
            "post_type": post_type,
            "channel_id": channel_id
        }
        
        self.logger.info(f"Post: {log_data}")
    
    def log_error(self, error_type: str, user_id: int = None, 
                 username: str = None, error_message: str = None):
        """Log error event."""
        log_data = {
            "type": "error",
            "error_type": error_type,
            "user_id": user_id,
            "username": username,
            "message": error_message
        }
        
        self.logger.error(f"Error: {log_data}")


class MetricsLogger:
    """Logger for metrics and statistics."""
    
    def __init__(self, name: str = "metrics"):
        self.logger = logging.getLogger(name)
    
    def log_stats(self, stats: dict):
        """Log bot statistics."""
        self.logger.info(f"Stats: {stats}")
    
    def log_health_check(self, health_status: dict):
        """Log health check results."""
        self.logger.info(f"Health: {health_status}")
    
    def log_performance(self, performance_data: dict):
        """Log performance metrics."""
        self.logger.info(f"Performance: {performance_data}")


# Global loggers
request_logger = RequestLogger()
metrics_logger = MetricsLogger()


def get_request_logger() -> RequestLogger:
    """Get global request logger."""
    return request_logger


def get_metrics_logger() -> MetricsLogger:
    """Get global metrics logger."""
    return metrics_logger



