from flask import render_template, request, jsonify, current_app
from routes import audit_bp
from models import db, Audit, KeywordTracking, Notification
from datetime import datetime
import sys
import os
import json
import re

# Add parent directory to path to import SEO modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import SEO modules from parent directory
try:
    from seo_agent_advanced import (
        ContentFetcher,
        TechnicalAnalyzer,
        CompetitorAnalyzer,
        KeywordDatabase,
        analyser_page_complete,
        generer_rapport_final
    )
except ImportError as e:
    print(f"Warning: Could not import SEO modules: {e}")

@audit_bp.route('/')
def index():
    """Audit dashboard."""
    audits = Audit.query.order_by(Audit.created_at.desc()).limit(20).all()
    return render_template('audit/index.html', audits=audits)

@audit_bp.route('/new')
def new_audit():
    """New audit form."""
    return render_template('audit/new.html')

@audit_bp.route('/run', methods=['POST'])
def run_audit():
    """Run a new SEO audit."""
    data = request.get_json()
    
    url = data.get('url', '').strip()
    metier = data.get('metier', '').strip()
    pages = data.get('pages', ['Accueil'])
    analysis_type = data.get('analysis_type', 'quick')
    
    if not url:
        return jsonify({'error': 'URL is required'}), 400
    
    if not url.startswith('http'):
        url = 'https://' + url
    
    # Create audit record
    audit = Audit(
        url=url,
        metier=metier,
        status='running'
    )
    db.session.add(audit)
    db.session.commit()
    
    try:
        # Run the audit
        results = run_seo_audit(url, metier, pages, analysis_type)
        
        # Update audit with results
        audit.set_page_results(results.get('page_results', {}))
        audit.set_competitor_data(results.get('competitor_data', {}))
        audit.report = results.get('report', '')
        audit.overall_score = results.get('overall_score', 0)
        audit.status = 'completed'
        db.session.commit()
        
        # Create notification
        notification = Notification(
            audit_id=audit.id,
            type='audit_complete',
            title=f'Audit completed for {url}',
            message=f'Overall score: {audit.overall_score}/100'
        )
        db.session.add(notification)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'audit_id': audit.id,
            'redirect_url': f'/audit/{audit.id}'
        })
        
    except Exception as e:
        audit.status = 'failed'
        audit.error_message = str(e)
        db.session.commit()
        
        return jsonify({'error': str(e)}), 500

@audit_bp.route('/<int:audit_id>')
def view_audit(audit_id):
    """View audit results."""
    audit = Audit.query.get_or_404(audit_id)
    return render_template('audit/view.html', audit=audit)

@audit_bp.route('/api/<int:audit_id>')
def api_audit(audit_id):
    """Get audit data as JSON."""
    audit = Audit.query.get_or_404(audit_id)
    return jsonify(audit.to_dict())

@audit_bp.route('/api/<int:audit_id>/report')
def api_audit_report(audit_id):
    """Get audit report as JSON."""
    audit = Audit.query.get_or_404(audit_id)
    return jsonify({
        'report': audit.report,
        'page_results': audit.get_page_results(),
        'competitor_data': audit.get_competitor_data()
    })

@audit_bp.route('/<int:audit_id>/delete', methods=['DELETE'])
def delete_audit(audit_id):
    """Delete an audit."""
    audit = Audit.query.get_or_404(audit_id)
    db.session.delete(audit)
    db.session.commit()
    return jsonify({'success': True})

def run_seo_audit(url, metier, pages, analysis_type):
    """Run SEO audit using the existing modules."""
    
    page_results = {}
    
    # Analyze each page
    for page_name in pages:
        # Construct full URL based on page name
        if page_name == 'Accueil':
            page_url = url
        else:
            # Simple mapping - in production this would be more sophisticated
            page_map = {
                'À propos': '/about',
                'Services': '/services',
                'Contact': '/contact',
                'Blog': '/blog'
            }
            page_url = url.rstrip('/') + page_map.get(page_name, '/' + page_name.lower())
        
        try:
            # Run page analysis
            result = analyser_page_complete(
                url=page_url,
                metier=metier,
                page_name=page_name,
                pagespeed_key=current_app.config.get('PAGESPEED_API_KEY')
            )
            page_results[page_name] = result
        except Exception as e:
            page_results[page_name] = {
                'error': str(e),
                'page_name': page_name,
                'url': page_url
            }
    
    # Run competitor analysis if full analysis
    competitor_data = None
    if analysis_type == 'full':
        try:
            from seo_agent_advanced import analyser_concurrence
            competitor_data = analyser_concurrence(metier, [])
        except Exception as e:
            print(f"Competitor analysis failed: {e}")
    
    # Generate final report
    report = ""
    overall_score = 0
    
    try:
        report = generer_rapport_final(url, metier, page_results, competitor_data)
        
        # Extract score from report (simple extraction)
        score_match = re.search(r'(\d+)/100', report)
        if score_match:
            overall_score = int(score_match.group(1))
    except Exception as e:
        print(f"Report generation failed: {e}")
    
    return {
        'page_results': page_results,
        'competitor_data': competitor_data,
        'report': report,
        'overall_score': overall_score
    }