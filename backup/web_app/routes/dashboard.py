from flask import render_template, request, jsonify
from routes import dashboard_bp
from models import db, Audit, KeywordTracking, Notification, ScheduledAudit
from datetime import datetime, timedelta
import json

@dashboard_bp.route('/')
def index():
    """Dashboard home."""
    # Get statistics
    total_audits = Audit.query.count()
    completed_audits = Audit.query.filter_by(status='completed').count()
    
    # Get average score
    completed = Audit.query.filter_by(status='completed').all()
    scores = [a.overall_score for a in completed if a.overall_score]
    avg_score = sum(scores) / len(scores) if scores else 0
    
    # Get recent audits
    recent_audits = Audit.query.order_by(Audit.created_at.desc()).limit(10).all()
    
    # Get notifications
    unread_notifications = Notification.query.filter_by(is_read=False).count()
    
    # Get scheduled audits
    scheduled_audits = ScheduledAudit.query.filter_by(is_active=True).all()
    
    return render_template('dashboard/index.html',
                         total_audits=total_audits,
                         completed_audits=completed_audits,
                         avg_score=avg_score,
                         recent_audits=recent_audits,
                         unread_notifications=unread_notifications,
                         scheduled_audits=scheduled_audits)

@dashboard_bp.route('/history')
def history():
    """Audit history."""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    audits = Audit.query.order_by(Audit.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('dashboard/history.html', audits=audits)

@dashboard_bp.route('/api/history')
def api_history():
    """Get audit history as JSON."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    audits = Audit.query.order_by(Audit.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'audits': [audit.to_dict() for audit in audits.items],
        'total': audits.total,
        'pages': audits.pages,
        'current_page': audits.page
    })

@dashboard_bp.route('/trends')
def trends():
    """Trends and analytics."""
    # Get data for the last 90 days
    ninety_days_ago = datetime.utcnow() - timedelta(days=90)
    
    audits = Audit.query.filter(
        Audit.created_at >= ninety_days_ago,
        Audit.status == 'completed'
    ).order_by(Audit.created_at.asc()).all()
    
    # Group by date
    daily_data = {}
    for audit in audits:
        date_str = audit.created_at.strftime('%Y-%m-%d')
        if date_str not in daily_data:
            daily_data[date_str] = {
                'count': 0,
                'scores': []
            }
        daily_data[date_str]['count'] += 1
        if audit.overall_score:
            daily_data[date_str]['scores'].append(audit.overall_score)
    
    # Calculate daily averages
    trend_data = []
    for date_str, data in daily_data.items():
        avg_score = sum(data['scores']) / len(data['scores']) if data['scores'] else 0
        trend_data.append({
            'date': date_str,
            'audits': data['count'],
            'avg_score': round(avg_score, 1)
        })
    
    return render_template('dashboard/trends.html', trend_data=trend_data)

@dashboard_bp.route('/api/trends')
def api_trends():
    """Get trends data as JSON."""
    days = request.args.get('days', 30, type=int)
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    audits = Audit.query.filter(
        Audit.created_at >= start_date,
        Audit.status == 'completed'
    ).order_by(Audit.created_at.asc()).all()
    
    # Group by date
    daily_data = {}
    for audit in audits:
        date_str = audit.created_at.strftime('%Y-%m-%d')
        if date_str not in daily_data:
            daily_data[date_str] = []
        if audit.overall_score:
            daily_data[date_str].append(audit.overall_score)
    
    # Calculate daily averages
    trend_data = []
    for date_str, scores in daily_data.items():
        avg_score = sum(scores) / len(scores) if scores else 0
        trend_data.append({
            'date': date_str,
            'avg_score': round(avg_score, 1),
            'count': len(scores)
        })
    
    return jsonify(trend_data)

@dashboard_bp.route('/api/compare')
def api_compare():
    """Compare multiple audits."""
    audit_ids = request.args.get('ids', '')
    
    if not audit_ids:
        return jsonify({'error': 'No audit IDs provided'}), 400
    
    try:
        ids = [int(id.strip()) for id in audit_ids.split(',')]
    except ValueError:
        return jsonify({'error': 'Invalid audit IDs'}), 400
    
    audits = Audit.query.filter(Audit.id.in_(ids)).all()
    
    if not audits:
        return jsonify({'error': 'No audits found'}), 404
    
    # Prepare comparison data
    comparison = {
        'audits': [],
        'metrics': {}
    }
    
    for audit in audits:
        audit_data = audit.to_dict()
        audit_data['page_results'] = audit.get_page_results()
        comparison['audits'].append(audit_data)
    
    # Calculate metrics for comparison
    if len(audits) > 1:
        # Calculate average scores
        scores = [a.overall_score for a in audits if a.overall_score]
        if scores:
            comparison['metrics']['avg_score'] = sum(scores) / len(scores)
            comparison['metrics']['score_range'] = {
                'min': min(scores),
                'max': max(scores)
            }
    
    return jsonify(comparison)