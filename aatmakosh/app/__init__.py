import os
from flask import Flask

def create_app(test_config=None):
    """Create and configure the Flask application."""
    app = Flask(__name__, instance_relative_config=True)
    
    # Default configuration
    app.config.from_mapping(
        SECRET_KEY='dev-aatmakosh-key-is-secret',
        DATABASE=os.path.join(app.instance_path, 'aatmakosh.sqlite'),
        DATA_VAULT=os.path.join(app.root_path, '../data_vault'),
    )

    if test_config is None:
        # Load the instance config, if it exists, when not testing
        app.config.from_pyfile('config.py', silent=True)
    else:
        # Load the test config if passed in
        app.config.from_mapping(test_config)

    # Ensure the instance and data vault directories exist
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config['DATA_VAULT'], exist_ok=True)
    os.makedirs(os.path.join(app.config['DATA_VAULT'], 'media'), exist_ok=True)

    # Initialize Database
    from . import database
    database.init_app(app)

    # Register Blueprints
    from .routes import dashboard, entries, navigation, search
    app.register_blueprint(dashboard.bp)
    app.register_blueprint(entries.bp)
    app.register_blueprint(navigation.bp)
    app.register_blueprint(search.bp)

    # Register custom template filters
    @app.template_filter('datetimeformat')
    def datetimeformat(value, format='%b %d, %Y %I:%M %p'):
        if not value:
            return ""
        try:
            # Parse ISO-8601 string
            # Handle microsecond/timezone suffixes if any
            clean_val = value.split('.')[0].replace('T', ' ').replace('Z', '')
            dt = datetime.strptime(clean_val, '%Y-%m-%d %H:%M:%S')
            return dt.strftime(format)
        except Exception:
            return value

    @app.template_filter('dateformat')
    def dateformat(value, format='%b %d, %Y'):
        if not value:
            return ""
        try:
            clean_val = value.split('T')[0]
            for fmt in ('%Y-%m-%d', '%Y-%m', '%Y'):
                try:
                    dt = datetime.strptime(clean_val, fmt)
                    if fmt == '%Y':
                        return dt.strftime('%Y')
                    elif fmt == '%Y-%m':
                        return dt.strftime('%B %Y')
                    return dt.strftime(format)
                except ValueError:
                    continue
            return value
        except Exception:
            return value

    from datetime import datetime

    @app.context_processor
    def inject_global_stats():
        from app.database import query_db
        from app.routes.dashboard import calculate_writing_streak
        try:
            total_entries = query_db("SELECT COUNT(*) as count FROM entries", one=True)['count']
            total_connections = query_db("SELECT COUNT(*) as count FROM entry_connections", one=True)['count']
            density = round(total_connections / total_entries, 2) if total_entries > 0 else 0.0
            streak = calculate_writing_streak()
        except Exception:
            total_entries = 0
            density = 0.0
            streak = 0
            
        # Default settings
        settings = {
            'brand_title': 'AATMAKOSH',
            'brand_subtitle': 'आत्मकोश',
            'user_name': 'Journalist',
            'default_confidence': '0.5',
            'default_review_interval': '365',
            'ui_theme': 'system',
            'gemini_enable': 'false',
            'gemini_api_key': '',
            'gemini_api_url': 'https://generativelanguage.googleapis.com/v1beta/openai',
            'gemini_model': 'gemini-1.5-flash'
        }
        try:
            rows = query_db("SELECT key, value FROM settings")
            for row in rows:
                settings[row['key']] = row['value']
        except Exception:
            pass

        return {
            'global_total_entries': total_entries,
            'global_graph_density': density,
            'global_writing_streak': streak,
            'settings': settings
        }

    return app
