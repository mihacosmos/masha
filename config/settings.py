import os
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Telegram Bot Configuration
    bot_token: str = Field(..., env="BOT_TOKEN")
    admin_ids: str = Field(default="", env="ADMIN_IDS")
    channel_id: int = Field(..., env="CHANNEL_ID")
    
    # Database Configuration
    database_url: str = Field(default="sqlite:///./masha.db", env="DATABASE_URL")
    
    # Application Settings
    booking_limit_per_day: int = Field(default=2, env="BOOKING_LIMIT_PER_DAY")
    time_slots: str = Field(default="10:00,12:00,15:00,18:00", env="TIME_SLOTS")
    
    # Logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_file: str = Field(default="bot.log", env="LOG_FILE")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Parse comma-separated values
        self._admin_ids_list = [int(x.strip()) for x in self.admin_ids.split(",") if x.strip()] if self.admin_ids else []
        self._time_slots_list = [x.strip() for x in self.time_slots.split(",") if x.strip()] if self.time_slots else ["10:00", "12:00", "15:00", "18:00"]
    
    @property
    def admin_ids_list(self) -> List[int]:
        """Get admin IDs as list."""
        return self._admin_ids_list
    
    @property
    def time_slots_list(self) -> List[str]:
        """Get time slots as list."""
        return self._time_slots_list


# Global settings instance
settings = Settings()
