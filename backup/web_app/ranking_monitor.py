"""
Ranking Monitor - Background service for tracking keyword positions.
This service periodically checks keyword rankings and sends notifications for changes.
"""

import time
import schedule
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import json
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class RankingMonitor:
    """Monitor keyword rankings and detect changes."""
    
    def __init__(self, db_session=None):
        self.db_session = db_session
        self.is_running = False
        self.check_interval = 3600  # Default: check every hour
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
    def get_google_ranking(self, keyword: str, target_url: str) -> Optional[int]:
        """
        Get ranking position for a keyword on Google.
        Note: This is a simplified version. For production, use Google Search Console API
        or a dedicated SEO API service.
        """
        try:
            # Simplified search simulation
            # In production, you would use:
            # 1. Google Search Console API
            # 2. SERP API service (like SerpApi, DataForSEO)
            # 3. Custom scraping with proper rate limiting
            
            # For demo purposes, we'll simulate ranking detection
            # In a real implementation, this would make actual API calls
            
            logger.info(f"Checking ranking for '{keyword}' - {target_url}")
            
            # Simulate random ranking changes for demo
            import random
            if random.random() > 0.7:  # 30% chance of ranking change
                position = random.randint(1, 50)
                return position
            else:
                return None  # No change detected
                
        except Exception as e:
            logger.error(f"Error checking ranking for '{keyword}': {e}")
            return None
    
    def check_keyword_rankings(self):
        """Check rankings for all tracked keywords."""
        if not self.db_session:
            logger.warning("No database session provided")
            return
            
        from models import KeywordTracking, Notification
        
        # Get all tracked keywords
        tracked_keywords = KeywordTracking.query.all()
        
        logger.info(f"Checking rankings for {len(tracked_keywords)} keywords")
        
        for tracking in tracked_keywords:
            try:
                # Get current ranking
                current_position = self.get_google_ranking(
                    tracking.keyword, 
                    tracking.url
                )
                
                if current_position is None:
                    continue
                
                # Compare with previous position
                if tracking.position != current_position:
                    # Calculate change
                    position_change = tracking.previous_position - current_position
                    
                    # Update tracking record
                    tracking.previous_position = tracking.position
                    tracking.position = current_position
                    tracking.position_change = position_change
                    
                    # Create notification if significant change
                    if abs(position_change) >= 3:  # Significant change threshold
                        notification = Notification(
                            type='ranking_change',
                            title=f'Ranking change for "{tracking.keyword}"',
                            message=f'Position changed from #{tracking.previous_position} to #{current_position} ' +
                                   f'({position_change:+d}) for URL: {tracking.url}',
                            email_recipient=None  # Would be set from user settings
                        )
                        self.db_session.add(notification)
                        logger.info(f"Created notification for ranking change: {tracking.keyword}")
                    
                    self.db_session.commit()
                    
            except Exception as e:
                logger.error(f"Error checking ranking for keyword {tracking.id}: {e}")
                continue
    
    def start_monitoring(self, interval_seconds: int = 3600):
        """Start the ranking monitoring service."""
        self.check_interval = interval_seconds
        self.is_running = True
        
        logger.info(f"Starting ranking monitor with {interval_seconds}s interval")
        
        def run_scheduler():
            schedule.every(interval_seconds).seconds.do(self.check_keyword_rankings)
            
            while self.is_running:
                schedule.run_pending()
                time.sleep(1)
        
        # Run in background thread
        thread = threading.Thread(target=run_scheduler, daemon=True)
        thread.start()
        
        return thread
    
    def stop_monitoring(self):
        """Stop the ranking monitoring service."""
        self.is_running = False
        logger.info("Stopping ranking monitor")
    
    def add_keyword_tracking(self, keyword: str, url: str, user_id: int = None):
        """Add a keyword to track."""
        from models import KeywordTracking
        
        # Check if already tracking
        existing = KeywordTracking.query.filter_by(
            keyword=keyword, 
            url=url
        ).first()
        
        if existing:
            logger.info(f"Already tracking '{keyword}' for {url}")
            return existing
        
        # Create new tracking
        tracking = KeywordTracking(
            keyword=keyword,
            url=url,
            position=None,
            previous_position=None
        )
        
        if self.db_session:
            self.db_session.add(tracking)
            self.db_session.commit()
        
        logger.info(f"Added tracking for '{keyword}' on {url}")
        return tracking
    
    def remove_keyword_tracking(self, tracking_id: int):
        """Remove a keyword from tracking."""
        from models import KeywordTracking
        
        tracking = KeywordTracking.query.get(tracking_id)
        if tracking:
            if self.db_session:
                self.db_session.delete(tracking)
                self.db_session.commit()
            logger.info(f"Removed tracking for keyword {tracking_id}")
            return True
        return False


# Singleton instance
monitor_instance = None

def get_monitor(db_session=None):
    """Get or create the ranking monitor instance."""
    global monitor_instance
    if monitor_instance is None:
        monitor_instance = RankingMonitor(db_session)
    return monitor_instance


if __name__ == "__main__":
    # For testing
    monitor = RankingMonitor()
    monitor.start_monitoring(interval_seconds=60)  # Check every minute for testing
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        monitor.stop_monitoring()
        print("Monitor stopped")