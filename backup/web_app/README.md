# SEO Agent Web Application

A web interface for the SEO Agent with audit history, dashboard, export capabilities, and ranking notifications.

## Features

### 1. Web Interface (Flask)
- Modern responsive design with Bootstrap 5
- User-friendly forms for SEO audits
- Real-time status updates

### 2. Audit Management
- Run quick or full SEO audits
- View detailed audit results
- Track audit history

### 3. Dashboard
- Visual statistics and trends
- Score history charts
- Top performing pages

### 4. Export Capabilities
- PDF reports (with WeasyPrint)
- HTML reports
- JSON data export
- CSV export for spreadsheets

### 5. Ranking Notifications
- Keyword tracking
- Position change alerts
- Email notifications (optional)
- Scheduled monitoring

### 6. Scheduled Audits
- Set up recurring audits
- Daily/weekly/monthly schedules
- Automated execution

## Installation

1. Install dependencies:
```bash
pip install -r requirements_web.txt
```

2. Set environment variables:
```bash
export SECRET_KEY="your-secret-key"
export GROQ_API_KEY="your-groq-api-key"
export PAGESPEED_API_KEY="your-pagespeed-api-key"  # Optional
```

3. Run the application:
```bash
python app.py
```

4. Open http://localhost:5000 in your browser

## Project Structure

```
web_app/
├── app.py                 # Flask application entry point
├── config.py              # Configuration settings
├── models.py              # Database models
├── ranking_monitor.py     # Background ranking monitor
├── requirements_web.txt   # Python dependencies
├── routes/                # Route blueprints
│   ├── main.py           # Home and settings routes
│   ├── audit.py          # Audit management routes
│   ├── dashboard.py      # Dashboard routes
│   ├── notifications.py  # Notification routes
│   └── export.py         # Export routes
├── templates/            # HTML templates
│   ├── base.html        # Base template
│   ├── index.html       # Home page
│   ├── settings.html    # Settings page
│   ├── audit/           # Audit templates
│   ├── dashboard/       # Dashboard templates
│   ├── notifications/   # Notification templates
│   └── export/          # Export templates
├── static/              # Static files
│   ├── css/style.css    # Custom styles
│   └── js/main.js       # JavaScript utilities
└── utils/               # Utility functions
    └── filters.py       # Template filters
```

## Database

The application uses SQLite by default. The database file is created automatically in the `instance` folder.

### Models:
- `Audit`: Stores audit results
- `KeywordTracking`: Tracks keyword positions
- `Notification`: Stores notifications/alerts
- `ScheduledAudit`: Manages scheduled audits

## API Endpoints

### Audits
- `POST /audit/run` - Run a new audit
- `GET /audit/<id>` - View audit results
- `DELETE /audit/<id>/delete` - Delete an audit

### Dashboard
- `GET /dashboard/api/history` - Get audit history
- `GET /dashboard/api/trends` - Get trends data
- `GET /dashboard/api/compare` - Compare audits

### Notifications
- `GET /notifications/api` - Get notifications
- `POST /notifications/<id>/read` - Mark as read
- `POST /notifications/mark-all-read` - Mark all as read

### Keyword Tracking
- `GET /notifications/api/keywords` - Get tracked keywords
- `POST /notifications/api/keywords` - Add keyword
- `DELETE /notifications/api/keywords/<id>` - Remove keyword
- `POST /notifications/api/keywords/check` - Check rankings

### Export
- `GET /export/pdf/<id>` - Export as PDF
- `GET /export/html/<id>` - Export as HTML
- `GET /export/json/<id>` - Export as JSON
- `GET /export/csv/<id>` - Export as CSV

## Configuration

Edit `config.py` to customize:

```python
class Config:
    SECRET_KEY = 'your-secret-key'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///seo_agent.db'
    GROQ_API_KEY = os.environ.get('GROQ_API_KEY')
    PAGESPEED_API_KEY = os.environ.get('PAGESPEED_API_KEY')
    # Email settings for notifications
    SMTP_SERVER = 'smtp.gmail.com'
    SMTP_PORT = 587
```

## Ranking Monitor

The ranking monitor runs in the background and checks keyword positions at configured intervals.

### Starting the Monitor:
```python
from ranking_monitor import get_monitor

monitor = get_monitor(db.session)
monitor.start_monitoring(interval_seconds=3600)  # Check every hour
```

### Adding Keywords to Track:
```python
monitor.add_keyword_tracking(
    keyword='plumber paris',
    url='https://example.com/plumber'
)
```

## Development

1. Run in development mode:
```bash
export FLASK_ENV=development
export FLASK_DEBUG=1
python app.py
```

2. Database migrations:
```bash
flask db init
flask db migrate -m "Initial migration"
flask db upgrade
```

## Production Deployment

For production deployment:

1. Use a production WSGI server (Gunicorn, uWSGI)
2. Set up a proper database (PostgreSQL, MySQL)
3. Configure email SMTP settings
4. Set up SSL/TLS
5. Use environment variables for secrets

Example with Gunicorn:
```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:create_app()
```

## License

MIT License