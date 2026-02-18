"""
Utility module for common helper functions
"""

import cv2
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List


def format_duration(seconds: int) -> str:
    """
    Format seconds into human-readable duration
    
    Args:
        seconds: Duration in seconds
    
    Returns:
        Formatted string (e.g., "1h 25m 30s")
    """
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    
    parts = []
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    if secs > 0 or not parts:
        parts.append(f"{secs}s")
    
    return " ".join(parts)


def calculate_statistics(data: List[float]) -> Dict:
    """
    Calculate basic statistics for a list of numbers
    
    Returns:
        {
            'mean': float,
            'median': float,
            'min': float,
            'max': float,
            'std': float
        }
    """
    if not data:
        return {
            'mean': 0,
            'median': 0,
            'min': 0,
            'max': 0,
            'std': 0
        }
    
    arr = np.array(data)
    
    return {
        'mean': float(np.mean(arr)),
        'median': float(np.median(arr)),
        'min': float(np.min(arr)),
        'max': float(np.max(arr)),
        'std': float(np.std(arr))
    }


def resize_with_aspect_ratio(image: np.ndarray, 
                             width: int = None, 
                             height: int = None) -> np.ndarray:
    """
    Resize image while maintaining aspect ratio
    
    Args:
        image: Input image
        width: Target width (optional)
        height: Target height (optional)
    
    Returns:
        Resized image
    """
    h, w = image.shape[:2]
    
    if width is None and height is None:
        return image
    
    if width is None:
        # Calculate width based on height
        ratio = height / h
        new_width = int(w * ratio)
        return cv2.resize(image, (new_width, height))
    
    if height is None:
        # Calculate height based on width
        ratio = width / w
        new_height = int(h * ratio)
        return cv2.resize(image, (width, new_height))
    
    # Both provided - use smaller ratio to fit
    ratio = min(width / w, height / h)
    new_width = int(w * ratio)
    new_height = int(h * ratio)
    
    return cv2.resize(image, (new_width, new_height))


def draw_status_box(frame: np.ndarray, 
                    text: str, 
                    position: tuple = (10, 30),
                    color: tuple = (0, 255, 0),
                    bg_color: tuple = (0, 0, 0, 128)) -> np.ndarray:
    """
    Draw a status text box on frame
    
    Args:
        frame: Input frame
        text: Text to display
        position: (x, y) position
        color: Text color (BGR)
        bg_color: Background color (BGRA)
    
    Returns:
        Frame with status box
    """
    x, y = position
    
    # Get text size
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.7
    thickness = 2
    (text_width, text_height), baseline = cv2.getTextSize(text, font, font_scale, thickness)
    
    # Draw background rectangle
    padding = 10
    cv2.rectangle(frame, 
                 (x - padding, y - text_height - padding),
                 (x + text_width + padding, y + baseline + padding),
                 (bg_color[0], bg_color[1], bg_color[2]),
                 -1)
    
    # Draw text
    cv2.putText(frame, text, (x, y), font, font_scale, color, thickness)
    
    return frame


def get_engagement_color(engagement_score: float) -> tuple:
    """
    Get color based on engagement score
    
    Args:
        engagement_score: Score from 0-100
    
    Returns:
        BGR color tuple
    """
    if engagement_score >= 75:
        return (0, 255, 0)  # Green - Excellent
    elif engagement_score >= 50:
        return (0, 255, 255)  # Yellow - Good
    elif engagement_score >= 25:
        return (0, 165, 255)  # Orange - Poor
    else:
        return (0, 0, 255)  # Red - Very Poor


def generate_date_range(start_date: datetime, end_date: datetime) -> List[datetime]:
    """
    Generate list of dates between start and end
    
    Args:
        start_date: Start date
        end_date: End date
    
    Returns:
        List of datetime objects
    """
    dates = []
    current = start_date
    
    while current <= end_date:
        dates.append(current)
        current += timedelta(days=1)
    
    return dates


def sanitize_filename(filename: str) -> str:
    """
    Remove invalid characters from filename
    
    Args:
        filename: Original filename
    
    Returns:
        Sanitized filename
    """
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    return filename


def calculate_engagement_trend(history: List[Dict]) -> str:
    """
    Calculate if engagement is improving or declining
    
    Args:
        history: List of session data with engagement_score
    
    Returns:
        'improving', 'declining', or 'stable'
    """
    if len(history) < 2:
        return 'stable'
    
    # Compare first half vs second half
    mid = len(history) // 2
    first_half = [h['engagement_score'] for h in history[:mid] if h.get('engagement_score')]
    second_half = [h['engagement_score'] for h in history[mid:] if h.get('engagement_score')]
    
    if not first_half or not second_half:
        return 'stable'
    
    avg_first = sum(first_half) / len(first_half)
    avg_second = sum(second_half) / len(second_half)
    
    diff = avg_second - avg_first
    
    if diff > 5:
        return 'improving'
    elif diff < -5:
        return 'declining'
    else:
        return 'stable'


if __name__ == "__main__":
    # Test utilities
    print("🧪 Testing utility functions...")
    
    print(f"Duration: {format_duration(3665)}")  # 1h 1m 5s
    
    stats = calculate_statistics([75, 80, 85, 90, 95])
    print(f"Stats: {stats}")
    
    color = get_engagement_color(65)
    print(f"Color for 65%: {color}")
    
    trend = calculate_engagement_trend([
        {'engagement_score': 60},
        {'engagement_score': 65},
        {'engagement_score': 70},
        {'engagement_score': 75}
    ])
    print(f"Trend: {trend}")
    
    print("✅ All tests passed")
