from flask import render_template, request, jsonify
from routes import notifications_bp
from models import db, Notification, KeywordTracking
from datetime import datetime
from ranking_monitor import get_monitor

@notifications_bp.route('/')
def index():
    """Notifications page."""
    notifications = Notification.query.order_by(Notification.created_at.desc()).limit(50).all()
    unread_count = Notification.query.filter_by(is_read=False).count()
    
    return render_template('notifications/index.html',
                         notifications=notifications,
                         unread_count=unread_count)

@notifications_bp.route('/api')
def api_notifications():
    """Get notifications as JSON."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    unread_only = request.args.get('unread_only', 'false').lower() == 'true'
    
    query = Notification.query
    
    if unread_only:
        query = query.filter_by(is_read=False)
    
    notifications = query.order_by(Notification.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'notifications': [n.to_dict() for n in notifications.items],
        'total': notifications.total,
        'pages': notifications.pages,
        'current_page': notifications.page,
        'unread_count': Notification.query.filter_by(is_read=False).count()
    })

@notifications_bp.route('/<int:notification_id>/read', methods=['POST'])
def mark_read(notification_id):
    """Mark a notification as read."""
    notification = Notification.query.get_or_404(notification_id)
    notification.is_read = True
    db.session.commit()
    
    return jsonify({'success': True})

@notifications_bp.route('/mark-all-read', methods=['POST'])
def mark_all_read():
    """Mark all notifications as read."""
    Notification.query.filter_by(is_read=False).update({'is_read': True})
    db.session.commit()
    
    return jsonify({'success': True})

@notifications_bp.route('/<int:notification_id>/delete', methods=['DELETE'])
def delete_notification(notification_id):
    """Delete a notification."""
    notification = Notification.query.get_or_404(notification_id)
    db.session.delete(notification)
    db.session.commit()
    
    return jsonify({'success': True})

@notifications_bp.route('/api/create', methods=['POST'])
def create_notification():
    """Create a new notification."""
    data = request.get_json()
    
    notification = Notification(
        type=data.get('type', 'system'),
        title=data.get('title', ''),
        message=data.get('message', ''),
        audit_id=data.get('audit_id')
    )
    
    db.session.add(notification)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'notification': notification.to_dict()
    })

@notifications_bp.route('/api/unread-count')
def unread_count():
    """Get unread notification count."""
    count = Notification.query.filter_by(is_read=False).count()
    return jsonify({'count': count})

# Keyword Tracking Endpoints
@notifications_bp.route('/keywords')
def keywords_page():
    """Keyword tracking management page."""
    tracked_keywords = KeywordTracking.query.order_by(KeywordTracking.created_at.desc()).all()
    return render_template('notifications/keywords.html', tracked_keywords=tracked_keywords)

@notifications_bp.route('/api/keywords', methods=['GET'])
def api_get_keywords():
    """Get all tracked keywords."""
    keywords = KeywordTracking.query.all()
    return jsonify({
        'keywords': [k.to_dict() for k in keywords]
    })

@notifications_bp.route('/api/keywords', methods=['POST'])
def api_add_keyword():
    """Add a keyword to track."""
    data = request.get_json()
    
    keyword = data.get('keyword', '').strip()
    url = data.get('url', '').strip()
    
    if not keyword or not url:
        return jsonify({'error': 'Keyword and URL are required'}), 400
    
    monitor = get_monitor(db.session)
    tracking = monitor.add_keyword_tracking(keyword, url)
    
    return jsonify({
        'success': True,
        'tracking': tracking.to_dict()
    })

@notifications_bp.route('/api/keywords/<int:tracking_id>', methods=['DELETE'])
def api_remove_keyword(tracking_id):
    """Remove a keyword from tracking."""
    monitor = get_monitor(db.session)
    success = monitor.remove_keyword_tracking(tracking_id)
    
    if success:
        return jsonify({'success': True})
    else:
        return jsonify({'error': 'Tracking not found'}), 404

@notifications_bp.route('/api/keywords/check', methods=['POST'])
def api_check_rankings():
    """Manually trigger a ranking check."""
    monitor = get_monitor(db.session)
    
    try:
        monitor.check_keyword_rankings()
        return jsonify({'success': True, 'message': 'Ranking check completed'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@notifications_bp.route('/api/monitor/start', methods=['POST'])
def api_start_monitor():
    """Start the ranking monitor."""
    data = request.get_json() or {}
    interval = data.get('interval', 3600)
    
    monitor = get_monitor(db.session)
    
    if monitor.is_running:
        return jsonify({'message': 'Monitor is already running'})
    
    monitor.start_monitoring(interval_seconds=interval)
    return jsonify({'success': True, 'message': f'Monitor started with {interval}s interval'})

@notifications_bp.route('/api/monitor/stop', methods=['POST'])
def api_stop_monitor():
    """Stop the ranking monitor."""
    monitor = get_monitor(db.session)
    monitor.stop_monitoring()
    return jsonify({'success': True, 'message': 'Monitor stopped'})

@notifications_bp.route('/api/monitor/status')
def api_monitor_status():
    """Get monitor status."""
    monitor = get_monitor(db.session)
    return jsonify({
        'is_running': monitor.is_running,
        'check_interval': monitor.check_interval,
        'tracked_count': KeywordTracking.query.count()
    })