import unittest
from datetime import datetime, timezone, timedelta

from utils import format_reading_time_until_next

class TestFormatReadingTime(unittest.TestCase):
    """Tests for the format_reading_time_until_next function in utils.py."""
    
    def test_format_reading_time_until_next_almost_24_hours(self):
        """Test formatting when almost 24 hours remain."""
        # Current time in UTC
        now = datetime.now(timezone.utc)
        
        # Last reading was 5 minutes ago, so next reading is in ~24 hours
        last_reading = now - timedelta(minutes=5)
        
        # Get formatted time
        formatted_time = format_reading_time_until_next(last_reading)
        
        # Extract hours from the formatted time
        hours = int(formatted_time.split('h')[0])
        
        # Check that the hours are approximately 24 (allowing for small variations)
        self.assertTrue(23 <= hours <= 24, f"Expected around 24 hours, got {formatted_time}")
    
    def test_format_reading_time_until_next_half_day(self):
        """Test formatting when half a day remains."""
        # Current time in UTC
        now = datetime.now(timezone.utc)
        
        # Last reading was 12 hours ago, so next reading is in ~12 hours
        last_reading = now - timedelta(hours=12)
        
        # Get formatted time
        formatted_time = format_reading_time_until_next(last_reading)
        
        # Extract hours from the formatted time
        hours = int(formatted_time.split('h')[0])
        
        # Check that the hours are approximately 12 (allowing for small variations)
        self.assertTrue(11 <= hours <= 13, f"Expected around 12 hours, got {formatted_time}")
    
    def test_format_reading_time_until_next_few_hours(self):
        """Test formatting when only a few hours remain."""
        # Current time in UTC
        now = datetime.now(timezone.utc)
        
        # Last reading was 20 hours ago, so next reading is in ~4 hours
        last_reading = now - timedelta(hours=20)
        
        # Get formatted time
        formatted_time = format_reading_time_until_next(last_reading)
        
        # Extract hours from the formatted time
        hours = int(formatted_time.split('h')[0])
        
        # Check that the hours are approximately 4 (allowing for small variations)
        self.assertTrue(3 <= hours <= 5, f"Expected around 4 hours, got {formatted_time}")
    
    def test_format_reading_time_until_next_minutes_only(self):
        """Test formatting when less than an hour remains."""
        # Current time in UTC
        now = datetime.now(timezone.utc)
        
        # Last reading was 23 hours and 30 minutes ago, so next reading is in ~30 minutes
        last_reading = now - timedelta(hours=23, minutes=30)
        
        # Get formatted time
        formatted_time = format_reading_time_until_next(last_reading)
        
        # Extract hours and minutes from the formatted time
        hours = int(formatted_time.split('h')[0])
        minutes = int(formatted_time.split('h')[1].strip().split('m')[0])
        
        # Check that the hours are 0 and minutes are approximately 30
        self.assertEqual(hours, 0, f"Expected 0 hours, got {hours}")
        self.assertTrue(25 <= minutes <= 35, f"Expected around 30 minutes, got {minutes}")
    
    def test_format_reading_time_until_next_timezone_handling(self):
        """Test that the function correctly handles timezone information."""
        # Create a timezone-aware datetime in a non-UTC timezone
        from datetime import timezone, timedelta
        pst = timezone(timedelta(hours=-8))  # PST is UTC-8
        
        # Current time in PST
        now_pst = datetime.now(pst)
        
        # Last reading was 12 hours ago in PST
        last_reading_pst = now_pst - timedelta(hours=12)
        
        # Get formatted time
        formatted_time = format_reading_time_until_next(last_reading_pst)
        
        # Extract hours from the formatted time
        hours = int(formatted_time.split('h')[0])
        
        # Check that the hours are approximately 12 (allowing for small variations)
        self.assertTrue(11 <= hours <= 13, f"Expected around 12 hours, got {formatted_time}")

if __name__ == '__main__':
    unittest.main()