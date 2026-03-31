from flask import Blueprint

# Define all blueprints here to avoid circular imports
main_bp = Blueprint('main', __name__)
audit_bp = Blueprint('audit', __name__)
dashboard_bp = Blueprint('dashboard', __name__)
notifications_bp = Blueprint('notifications', __name__)
export_bp = Blueprint('export', __name__)