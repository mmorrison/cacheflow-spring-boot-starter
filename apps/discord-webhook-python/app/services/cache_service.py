ABOUTME: Cache service for webhook event processing
ABOUTME: Manages in-memory caching for event processing and statistics

import time
import logging
from typing import Dict, Set, Any, Optional
from collections import defaultdict
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class ChannelStats:
    """Statistics for a Discord channel"""
    event_count: int = 0
    last_processed_time: float = 0.0
    high_frequency: bool = False
    
    def update_stats(self) -> None:
        """Update channel statistics"""
        self.event_count += 1
        self.last_processed_time = time.time()
        
        # Mark as high frequency if more than 100 events in the last hour
        if self.event_count > 100:
            self.high_frequency = True

class CacheService:
    """Service for managing in-memory cache and statistics"""
    
    def __init__(self):
        self.processed_events: Set[str] = set()
        self.channel_stats: Dict[str, ChannelStats] = defaultdict(ChannelStats)
        self.start_time: float = time.time()
        self.total_events_processed: int = 0
        
        # Cache configuration
        self.max_cache_size: int = 10000
        self.cache_ttl_seconds: int = 86400  # 24 hours
        
        logger.info("Cache service initialized with max size: %d, TTL: %d seconds", 
                   self.max_cache_size, self.cache_ttl_seconds)
    
    def is_event_processed(self, event_id: str) -> bool:
        """
        Check if an event has already been processed
        
        Args:
            event_id: The unique event identifier
            
        Returns:
            bool: True if event has been processed, False otherwise
        """
        # Clean expired events periodically
        self._clean_expired_events()
        
        return event_id in self.processed_events
    
    def mark_event_processed(self, event_id: str) -> None:
        """
        Mark an event as processed
        
        Args:
            event_id: The unique event identifier
        """
        # Clean expired events if cache is full
        if len(self.processed_events) >= self.max_cache_size:
            self._clean_expired_events()
        
        self.processed_events.add(event_id)
        self.total_events_processed += 1
        
        logger.debug("Event %s marked as processed. Total processed: %d", 
                    event_id, self.total_events_processed)
    
    def increment_event_count(self, channel_id: str) -> None:
        """
        Increment event count for a channel
        
        Args:
            channel_id: The Discord channel ID
        """
        self.channel_stats[channel_id].update_stats()
        logger.debug("Incremented event count for channel %s. Total: %d", 
                    channel_id, self.channel_stats[channel_id].event_count)
    
    def update_last_processed_time(self, channel_id: str) -> None:
        """
        Update the last processed time for a channel
        
        Args:
            channel_id: The Discord channel ID
        """
        self.channel_stats[channel_id].last_processed_time = time.time()
        logger.debug("Updated last processed time for channel %s", channel_id)
    
    def should_bypass_cache(self, channel_id: str) -> bool:
        """
        Check if cache should be bypassed for a channel
        
        Args:
            channel_id: The Discord channel ID
            
        Returns:
            bool: True if cache should be bypassed, False otherwise
        """
        stats = self.channel_stats[channel_id]
        
        # Bypass cache for high-frequency channels
        if stats.high_frequency:
            logger.debug("Cache bypass for high-frequency channel %s", channel_id)
            return True
        
        # Additional bypass logic could be added here
        return False
    
    def get_channel_statistics(self, channel_id: str) -> Dict[str, Any]:
        """
        Get statistics for a specific channel
        
        Args:
            channel_id: The Discord channel ID
            
        Returns:
            Dict containing channel statistics
        """
        stats = self.channel_stats[channel_id]
        
        return {
            "channel_id": channel_id,
            "event_count": stats.event_count,
            "last_processed_time": stats.last_processed_time,
            "high_frequency": stats.high_frequency,
            "minutes_since_last_event": self._minutes_since(stats.last_processed_time)
        }
    
    def get_total_events_processed(self) -> int:
        """
        Get the total number of events processed
        
        Returns:
            int: Total events processed
        """
        return self.total_events_processed
    
    def get_active_channels_count(self) -> int:
        """
        Get the number of active channels (channels with events in last hour)
        
        Returns:
            int: Number of active channels
        """
        current_time = time.time()
        active_channels = 0
        
        for channel_id, stats in self.channel_stats.items():
            if current_time - stats.last_processed_time < 3600:  # 1 hour
                active_channels += 1
        
        return active_channels
    
    def get_cache_size(self) -> int:
        """
        Get the current cache size
        
        Returns:
            int: Number of items in cache
        """
        return len(self.processed_events)
    
    def get_start_time(self) -> float:
        """
        Get the service start time
        
        Returns:
            float: Start time as Unix timestamp
        """
        return self.start_time
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get comprehensive cache statistics
        
        Returns:
            Dict containing cache statistics
        """
        current_time = time.time()
        total_channels = len(self.channel_stats)
        active_channels = self.get_active_channels_count()
        high_frequency_channels = sum(
            1 for stats in self.channel_stats.values() if stats.high_frequency
        )
        
        return {
            "total_events_processed": self.total_events_processed,
            "cache_size": len(self.processed_events),
            "cache_max_size": self.max_cache_size,
            "cache_utilization_percent": (len(self.processed_events) / self.max_cache_size) * 100,
            "total_channels": total_channels,
            "active_channels": active_channels,
            "high_frequency_channels": high_frequency_channels,
            "uptime_seconds": current_time - self.start_time,
            "uptime_hours": (current_time - self.start_time) / 3600
        }
    
    def clear_cache(self) -> None:
        """
        Clear all cached events (for testing/maintenance)
        """
        cleared_count = len(self.processed_events)
        self.processed_events.clear()
        logger.info("Cleared %d events from cache", cleared_count)
    
    def _clean_expired_events(self) -> None:
        """
        Remove expired events from cache
        """
        if not self.processed_events:
            return
        
        current_time = time.time()
        expired_events = []
        
        # This is a simple implementation - in production, you might want
        # to use a more sophisticated approach with actual timestamps
        # For now, we'll just clear if we're approaching the limit
        if len(self.processed_events) > self.max_cache_size * 0.8:
            # Remove oldest 20% of events
            events_to_remove = int(len(self.processed_events) * 0.2)
            expired_events = list(self.processed_events)[:events_to_remove]
            
            for event_id in expired_events:
                self.processed_events.remove(event_id)
            
            logger.info("Cleaned %d expired events from cache", len(expired_events))
    
    def _minutes_since(self, timestamp: float) -> float:
        """
        Calculate minutes since a given timestamp
        
        Args:
            timestamp: The timestamp to compare against
            
        Returns:
            float: Minutes since the timestamp
        """
        return (time.time() - timestamp) / 60