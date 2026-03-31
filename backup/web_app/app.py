from flask import Flask
from flask_migrate import Migrate
from flask_login import LoginManager
from config import Config
from models import db
import os

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize extensions
    db.init_app(app)
    migrate = Migrate(app, db)
    login_manager = LoginManager(app)
    login_manager.login_view = 'auth.login'
    
    # Create database tables
    with app.app_context():
        db.create_all()
    
    # Register blueprints
    from routes.main import main_bp
    from routes.audit import audit_bp
    from routes.dashboard import dashboard_bp
    from routes.notifications import notifications_bp
    from routes.export import export_bp
    
    app.register_blueprint(main_bp)
    app.register_blueprint(audit_bp, url_prefix='/audit')
    app.register_blueprint(dashboard_bp, url_prefix='/dashboard')
    app.register_blueprint(notifications_bp, url_prefix='/notifications')
    app.register_blueprint(export_bp, url_prefix='/export')
    
    # Create upload folder
    os.makedirs(app.config.get('UPLOAD_FOLDER', 'uploads'), exist_ok=True)
    
    # Register template filters
    from utils.filters import register_template_filters
    register_template_filters(app)
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)