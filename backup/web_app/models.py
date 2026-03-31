from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

db = SQLAlchemy()

class Audit(db.Model):
    """Model for storing SEO audit results."""
    id = db.Column(db.Integer, primary_key=True)
    url = db.Column(db.String(500), nullable=False)
    metier = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Audit results stored as JSON
    page_results = db.Column(db.Text)  # JSON string
    competitor_data = db.Column(db.Text)  # JSON string
    report = db.Column(db.Text)
    overall_score = db.Column(db.Float)
    
    # Metadata
    status = db.Column(db.String(20), default='completed')  # pending, running, completed, failed
    error_message = db.Column(db.Text)
    
    # Relationships
    notifications = db.relationship('Notification', backref='audit', lazy=True)
    
    def set_page_results(self, data):
        self.page_results = json.dumps(data)
    
    def get_page_results(self):
        return json.loads(self.page_results) if self.page_results else {}
    
    def set_competitor_data(self, data):
        self.competitor_data = json.dumps(data)
    
    def get_competitor_data(self):
        return json.loads(self.competitor_data) if self.competitor_data else {}
    
    def to_dict(self):
        return {
            'id': self.id,
            'url': self.url,
            'metier': self.metier,
            'created_at': self.created_at.isoformat(),
            'overall_score': self.overall_score,
            'status': self.status,
            'error_message': self.error_message
        }


class KeywordTracking(db.Model):
    """Model for tracking keyword rankings over time."""
    id = db.Column(db.Integer, primary_key=True)
    keyword = db.Column(db.String(200), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Ranking data
    position = db.Column(db.Integer)
    search_volume = db.Column(db.Integer)
    difficulty = db.Column(db.Float)
    previous_position = db.Column(db.Integer)
    position_change = db.Column(db.Integer)
    
    def to_dict(self):
        return {
            'id': self.id,
            'keyword': self.keyword,
            'url': self.url,
            'created_at': self.created_at.isoformat(),
            'position': self.position,
            'search_volume': self.search_volume,
            'difficulty': self.difficulty,
            'previous_position': self.previous_position,
            'position_change': self.position_change
        }


class Notification(db.Model):
    """Model for storing notifications/alerts."""
    id = db.Column(db.Integer, primary_key=True)
    audit_id = db.Column(db.Integer, db.ForeignKey('audit.id'), nullable=True)
    type = db.Column(db.String(50), nullable=False)  # ranking_change, audit_complete, error
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Optional email notification
    email_sent = db.Column(db.Boolean, default=False)
    email_recipient = db.Column(db.String(200))
    
    def to_dict(self):
        return {
            'id': self.id,
            'type': self.type,
            'title': self.title,
            'message': self.message,
            'is_read': self.is_read,
            'created_at': self.created_at.isoformat(),
            'email_sent': self.email_sent
        }


class ScheduledAudit(db.Model):
    """Model for scheduled recurring audits."""
    id = db.Column(db.Integer, primary_key=True)
    url = db.Column(db.String(500), nullable=False)
    metier = db.Column(db.String(100), nullable=False)
    frequency = db.Column(db.String(20), default='daily')  # daily, weekly, monthly
    next_run = db.Column(db.DateTime)
    last_run = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'url': self.url,
            'metier': self.metier,
            'frequency': self.frequency,
            'next_run': self.next_run.isoformat() if self.next_run else None,
            'last_run': self.last_run.isoformat() if self.last_run else None,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat()
        }