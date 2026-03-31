import markdown
import re
from datetime import datetime

def register_template_filters(app):
    """Register custom template filters."""
    
    @app.template_filter('markdown')
    def markdown_filter(text):
        """Convert markdown text to HTML."""
        if not text:
            return ''
        return markdown.markdown(text, extensions=['tables', 'fenced_code'])
    
    @app.template_filter('wordcount')
    def wordcount_filter(text):
        """Count words in text."""
        if not text:
            return 0
        return len(text.split())
    
    @app.template_filter('timeago')
    def timeago_filter(date):
        """Return human-readable time difference."""
        if not date:
            return ''
        
        now = datetime.utcnow()
        diff = now - date
        
        seconds = diff.total_seconds()
        
        if seconds < 60:
            return 'just now'
        elif seconds < 3600:
            minutes = int(seconds / 60)
            return f'{minutes} minute{"s" if minutes != 1 else ""} ago'
        elif seconds < 86400:
            hours = int(seconds / 3600)
            return f'{hours} hour{"s" if hours != 1 else ""} ago'
        elif seconds < 604800:
            days = int(seconds / 86400)
            return f'{days} day{"s" if days != 1 else ""} ago'
        else:
            return date.strftime('%Y-%m-%d')
    
    @app.template_filter('truncate')
    def truncate_filter(text, length=100):
        """Truncate text to specified length."""
        if not text:
            return ''
        if len(text) <= length:
            return text
        return text[:length] + '...'
    
    @app.template_filter('percentage')
    def percentage_filter(value, total):
        """Calculate percentage."""
        if not total or total == 0:
            return 0
        return round((value / total) * 100, 1)
    
    @app.template_filter('score_color')
    def score_color_filter(score):
        """Return Bootstrap color class based on score."""
        if score is None:
            return 'secondary'
        if score >= 70:
            return 'success'
        elif score >= 40:
            return 'warning'
        else:
            return 'danger'
    
    @app.template_filter('format_date')
    def format_date_filter(date, format='%Y-%m-%d %H:%M'):
        """Format date string."""
        if not date:
            return ''
        return date.strftime(format)
    
    @app.template_filter('json')
    def json_filter(data):
        """Convert data to JSON string."""
        import json
        return json.dumps(data)
    
    @app.template_filter('br')
    def br_filter(text):
        """Replace newlines with <br> tags."""
        if not text:
            return ''
        return text.replace('\n', '<br>')
    
    @app.template_filter('safe')
    def safe_filter(text):
        """Mark text as safe for HTML."""
        from markupsafe import Markup
        return Markup(text)