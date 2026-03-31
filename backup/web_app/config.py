import os
from datetime import timedelta

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///seo_agent.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Session
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    
    # API Keys
    GROQ_API_KEY = os.environ.get('GROQ_API_KEY')
    PAGESPEED_API_KEY = os.environ.get('PAGESPEED_API_KEY')
    
    # Notification settings
    SMTP_SERVER = os.environ.get('SMTP_SERVER', 'smtp.gmail.com')
    SMTP_PORT = int(os.environ.get('SMTP_PORT', 587))
    SMTP_USERNAME = os.environ.get('SMTP_USERNAME')
    SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD')
    
    # Scheduler
    AUDIT_SCHEDULER_INTERVAL = int(os.environ.get('AUDIT_SCHEDULER_INTERVAL', 86400))  # 24 hours in seconds