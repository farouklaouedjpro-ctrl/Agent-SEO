from flask import render_template, request, jsonify, send_file, make_response
from routes import export_bp
from models import db, Audit
from datetime import datetime
import io
import json

@export_bp.route('/pdf/<int:audit_id>')
def export_pdf(audit_id):
    """Export audit report as PDF."""
    audit = Audit.query.get_or_404(audit_id)
    
    # Generate HTML for PDF
    html_content = render_template('export/pdf.html', 
                                 audit=audit,
                                 page_results=audit.get_page_results(),
                                 competitor_data=audit.get_competitor_data())
    
    try:
        # Try to use weasyprint if available
        from weasyprint import HTML
        
        pdf = HTML(string=html_content).write_pdf()
        
        response = make_response(pdf)
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename=seo-audit-{audit_id}.pdf'
        
        return response
        
    except ImportError:
        # Fallback to HTML export if weasyprint is not available
        return export_html(audit_id)

@export_bp.route('/html/<int:audit_id>')
def export_html(audit_id):
    """Export audit report as HTML."""
    audit = Audit.query.get_or_404(audit_id)
    
    html_content = render_template('export/html.html',
                                 audit=audit,
                                 page_results=audit.get_page_results(),
                                 competitor_data=audit.get_competitor_data())
    
    response = make_response(html_content)
    response.headers['Content-Type'] = 'text/html'
    response.headers['Content-Disposition'] = f'attachment; filename=seo-audit-{audit_id}.html'
    
    return response

@export_bp.route('/json/<int:audit_id>')
def export_json(audit_id):
    """Export audit data as JSON."""
    audit = Audit.query.get_or_404(audit_id)
    
    data = {
        'audit': audit.to_dict(),
        'report': audit.report,
        'page_results': audit.get_page_results(),
        'competitor_data': audit.get_competitor_data(),
        'exported_at': datetime.utcnow().isoformat()
    }
    
    response = make_response(json.dumps(data, indent=2))
    response.headers['Content-Type'] = 'application/json'
    response.headers['Content-Disposition'] = f'attachment; filename=seo-audit-{audit_id}.json'
    
    return response

@export_bp.route('/csv/<int:audit_id>')
def export_csv(audit_id):
    """Export audit summary as CSV."""
    import csv
    
    audit = Audit.query.get_or_404(audit_id)
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow(['Metric', 'Value'])
    
    # Basic info
    writer.writerow(['URL', audit.url])
    writer.writerow(['Business Type', audit.metier])
    writer.writerow(['Audit Date', audit.created_at.strftime('%Y-%m-%d %H:%M:%S')])
    writer.writerow(['Overall Score', audit.overall_score or 'N/A'])
    writer.writerow(['Status', audit.status])
    
    # Page results summary
    page_results = audit.get_page_results()
    if page_results:
        writer.writerow([])
        writer.writerow(['Page Results'])
        writer.writerow(['Page Name', 'Title', 'Word Count', 'Performance Score', 'Mobile Friendly'])
        
        for page_name, result in page_results.items():
            if result.get('content'):
                content = result['content']
                technical = content.get('technical', {})
                
                writer.writerow([
                    page_name,
                    content.get('title', 'N/A'),
                    technical.get('word_count', 0),
                    result.get('speed', {}).get('performance_score', 'N/A'),
                    'Yes' if result.get('mobile', {}).get('is_mobile_friendly') else 'No'
                ])
    
    output.seek(0)
    
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = f'attachment; filename=seo-audit-{audit_id}.csv'
    
    return response

@export_bp.route('/api/preview/<int:audit_id>/<format>')
def preview_export(audit_id, format):
    """Preview export in different formats."""
    audit = Audit.query.get_or_404(audit_id)
    
    if format == 'html':
        html_content = render_template('export/html.html',
                                     audit=audit,
                                     page_results=audit.get_page_results(),
                                     competitor_data=audit.get_competitor_data())
        return jsonify({'html': html_content})
    elif format == 'json':
        data = {
            'audit': audit.to_dict(),
            'report': audit.report,
            'page_results': audit.get_page_results(),
            'competitor_data': audit.get_competitor_data()
        }
        return jsonify(data)
    else:
        return jsonify({'error': 'Unsupported format'}), 400