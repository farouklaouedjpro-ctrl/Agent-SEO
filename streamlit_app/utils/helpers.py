"""
Helper utilities for SEO Agent Streamlit app.
Provides common utility functions.
"""

from typing import Dict, List
from datetime import datetime


def format_analysis_type(analysis_type: str) -> str:
    """
    Format analysis type for display.

    Args:
        analysis_type: Internal analysis type key

    Returns:
        Formatted display string
    """
    type_map = {
        'quick': '🚀 Rapide',
        'technical': '🔧 Technique',
        'full': '📊 Complète'
    }
    return type_map.get(analysis_type, analysis_type)


def get_demo_urls() -> Dict[str, str]:
    """
    Get dictionary of demo URLs for testing.

    Returns:
        Dictionary mapping demo names to URLs
    """
    return {
        "Google": "https://www.google.com",
        "GitHub": "https://github.com",
        "Stack Overflow": "https://stackoverflow.com",
        "Wikipedia": "https://www.wikipedia.org"
    }


def format_score(score: int, with_emoji: bool = True) -> str:
    """
    Format score with color indicator.

    Args:
        score: Score value (0-100)
        with_emoji: Whether to include emoji

    Returns:
        Formatted score string
    """
    if with_emoji:
        if score >= 80:
            return f"🟢 {score}/100"
        elif score >= 60:
            return f"🔵 {score}/100"
        elif score >= 40:
            return f"🟡 {score}/100"
        else:
            return f"🔴 {score}/100"
    else:
        return f"{score}/100"


def get_score_color(score: int) -> str:
    """
    Get color code based on score.

    Args:
        score: Score value (0-100)

    Returns:
        Hex color code
    """
    if score >= 80:
        return "#28a745"  # Green
    elif score >= 60:
        return "#20c997"  # Teal
    elif score >= 40:
        return "#ffc107"  # Yellow
    else:
        return "#dc3545"  # Red


def truncate_text(text: str, max_length: int = 100) -> str:
    """
    Truncate text with ellipsis.

    Args:
        text: Text to truncate
        max_length: Maximum length

    Returns:
        Truncated text
    """
    if not text:
        return ""
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."


def format_duration(seconds: float) -> str:
    """
    Format duration in human-readable format.

    Args:
        seconds: Duration in seconds

    Returns:
        Formatted duration string
    """
    if seconds < 60:
        return f"{seconds:.1f} secondes"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.1f} minutes"
    else:
        hours = seconds / 3600
        return f"{hours:.1f} heures"


def extract_domain(url: str) -> str:
    """
    Extract domain from URL.

    Args:
        url: Full URL

    Returns:
        Domain name
    """
    from urllib.parse import urlparse

    try:
        parsed = urlparse(url)
        return parsed.netloc or parsed.path.split('/')[0]
    except:
        return url


def generate_filename(prefix: str = "seo_report", extension: str = "json") -> str:
    """
    Generate a timestamped filename.

    Args:
        prefix: File name prefix
        extension: File extension

    Returns:
        Generated filename
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{timestamp}.{extension}"


def calculate_reading_time(word_count: int, words_per_minute: int = 200) -> int:
    """
    Calculate estimated reading time.

    Args:
        word_count: Number of words
        words_per_minute: Average reading speed

    Returns:
        Reading time in minutes
    """
    if word_count <= 0:
        return 0
    return max(1, round(word_count / words_per_minute))


def format_number(number: int) -> str:
    """
    Format large numbers with separators.

    Args:
        number: Number to format

    Returns:
        Formatted number string
    """
    if number >= 1000000:
        return f"{number / 1000000:.1f}M"
    elif number >= 1000:
        return f"{number / 1000:.1f}K"
    return str(number)


def get_priority_label(priority: str) -> str:
    """
    Get formatted priority label.

    Args:
        priority: Priority level (high, medium, low)

    Returns:
        Formatted label with emoji
    """
    labels = {
        'high': '🔴 Haute',
        'medium': '🟡 Moyenne',
        'low': '🟢 Basse'
    }
    return labels.get(priority.lower(), priority)


def get_priority_color(priority: str) -> str:
    """
    Get color for priority level.

    Args:
        priority: Priority level

    Returns:
        Hex color code
    """
    colors = {
        'high': '#dc3545',
        'medium': '#ffc107',
        'low': '#28a745'
    }
    return colors.get(priority.lower(), '#6c757d')


def flatten_dict(d: Dict, parent_key: str = '', sep: str = '.') -> Dict:
    """
    Flatten a nested dictionary.

    Args:
        d: Dictionary to flatten
        parent_key: Parent key for recursion
        sep: Separator for key names

    Returns:
        Flattened dictionary
    """
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep).items())
        else:
            items.append((new_key, v))
    return dict(items)


def merge_dicts_deep(base: Dict, override: Dict) -> Dict:
    """
    Deep merge two dictionaries.

    Args:
        base: Base dictionary
        override: Override dictionary

    Returns:
        Merged dictionary
    """
    result = base.copy()

    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = merge_dicts_deep(result[key], value)
        else:
            result[key] = value

    return result
