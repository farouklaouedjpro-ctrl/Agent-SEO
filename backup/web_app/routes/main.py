from flask import render_template, request, jsonify
from routes import main_bp
from models import db, Audit, KeywordTracking, Notification, ScheduledAudit
from datetime import datetime, timedelta
import json

@main_bp.route('/')
def index():
    """Home page - quick audit form."""
    # Get recent audits for display
    recent_audits = Audit.query.order_by(Audit.created_at.desc()).limit(5).all()
    return render_template('index.html', recent_audits=recent_audits)

@main_bp.route('/api/status')
def api_status():
    """API status endpoint."""
    return jsonify({
        'status': 'ok',
        'version': '1.0.0',
        'timestamp': datetime.utcnow().isoformat(),
        'stats': {
            'total_audits': Audit.query.count(),
            'total_notifications': Notification.query.count(),
            'active_scheduled_audits': ScheduledAudit.query.filter_by(is_active=True).count()
        }
    })

@main_bp.route('/api/stats')
def api_stats():
    """Get dashboard statistics."""
    # Calculate stats for the last 30 days
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    
    audits_last_30 = Audit.query.filter(Audit.created_at >= thirty_days_ago).all()
    
    if not audits_last_30:
        return jsonify({
            'total_audits': 0,
            'avg_score': 0,
            'score_trend': [],
            'recent_audits': []
        })
    
    # Calculate average score
    scores = [a.overall_score for a in audits_last_30 if a.overall_score]
    avg_score = sum(scores) / len(scores) if scores else 0
    
    # Group by date for trend
    score_by_date = {}
    for audit in audits_last_30:
        if audit.overall_score:
            date_str = audit.created_at.strftime('%Y-%m-%d')
            if date_str not in score_by_date:
                score_by_date[date_str] = []
            score_by_date[date_str].append(audit.overall_score)
    
    # Calculate daily averages
    trend_data = []
    for date_str, scores_list in score_by_date.items():
        trend_data.append({
            'date': date_str,
            'score': sum(scores_list) / len(scores_list)
        })
    
    # Sort by date
    trend_data.sort(key=lambda x: x['date'])
    
    return jsonify({
        'total_audits': len(audits_last_30),
        'avg_score': round(avg_score, 1),
        'score_trend': trend_data,
        'recent_audits': [audit.to_dict() for audit in audits_last_30[:10]]
    })

@main_bp.route('/settings')
def settings():
    """Settings page."""
    scheduled_audits = ScheduledAudit.query.filter_by(is_active=True).all()
    return render_template('settings.html', scheduled_audits=scheduled_audits)

@main_bp.route('/api/settings', methods=['POST'])
def update_settings():
    """Update application settings."""
    data = request.get_json()
    
    # Handle scheduled audit updates
    if 'scheduled_audits' in data:
        for audit_data in data['scheduled_audits']:
            audit = ScheduledAudit.query.get(audit_data.get('id'))
            if audit:
                audit.frequency = audit_data.get('frequency', audit.frequency)
                audit.is_active = audit_data.get('is_active', audit.is_active)
                db.session.commit()
    
    return jsonify({'success': True})