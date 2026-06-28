import os
import sqlite3
import uuid
from datetime import datetime
from flask import g, current_app

def get_db():
    """Get or establish database connection."""
    if 'db' not in g:
        db_path = current_app.config['DATABASE']
        # Ensure parent directory exists
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        g.db = sqlite3.connect(
            db_path,
            detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row
        # Enable foreign key support in SQLite
        g.db.execute("PRAGMA foreign_keys = ON;")
    return g.db

def close_db(e=None):
    """Close database connection."""
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    """Initialize database tables and triggers."""
    db = get_db()
    
    # 1. Life Chapters Table
    db.execute("""
    CREATE TABLE IF NOT EXISTS life_chapters (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        summary TEXT,
        start_date TEXT NOT NULL,
        end_date TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    """)

    # 2. Entries Table
    db.execute("""
    CREATE TABLE IF NOT EXISTS entries (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        subtitle TEXT,
        slug TEXT UNIQUE NOT NULL,
        entry_type TEXT NOT NULL,
        body_content TEXT NOT NULL,
        confidence_score REAL DEFAULT 0.5,
        epistemic_status TEXT DEFAULT 'Hypothesis',
        energy_metric INTEGER DEFAULT 3,
        mood_valence TEXT DEFAULT 'Analytical',
        historical_anchor_date TEXT,
        review_cycle_interval INTEGER DEFAULT 365,
        life_chapter_id TEXT REFERENCES life_chapters(id) ON DELETE SET NULL,
        parent_id TEXT REFERENCES entries(id) ON DELETE SET NULL,
        aliases TEXT,
        defined_by TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        last_reviewed_at TEXT NOT NULL
    );
    """)

    # Safe migration for existing databases:
    try:
        db.execute("ALTER TABLE entries ADD COLUMN defined_by TEXT;")
    except sqlite3.OperationalError:
        pass


    # 3. Entry Connections Table (Graph Edges)
    db.execute("""
    CREATE TABLE IF NOT EXISTS entry_connections (
        origin_id TEXT NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
        target_id TEXT NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
        link_type TEXT NOT NULL,
        PRIMARY KEY (origin_id, target_id, link_type)
    );
    """)

    # 4. Entry Tags Table
    db.execute("""
    CREATE TABLE IF NOT EXISTS entry_tags (
        entry_id TEXT NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
        tag_slug TEXT NOT NULL,
        PRIMARY KEY (entry_id, tag_slug)
    );
    """)

    # 5. Revisions Table
    db.execute("""
    CREATE TABLE IF NOT EXISTS revisions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        entry_id TEXT NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
        markdown_text TEXT NOT NULL,
        changed_at TEXT NOT NULL
    );
    """)

    # 6. SQLite FTS5 Virtual Table
    db.execute("""
    CREATE VIRTUAL TABLE IF NOT EXISTS entries_fts USING fts5(
        id UNINDEXED,
        title,
        subtitle,
        aliases,
        body_content,
        tokenize='porter'
    );
    """)

    # 7. Triggers to keep FTS5 table in sync with entries table
    db.execute("DROP TRIGGER IF EXISTS entries_ai;")
    db.execute("""
    CREATE TRIGGER entries_ai AFTER INSERT ON entries BEGIN
        INSERT INTO entries_fts(id, title, subtitle, aliases, body_content)
        VALUES (new.id, new.title, new.subtitle, new.aliases, new.body_content);
    END;
    """)

    db.execute("DROP TRIGGER IF EXISTS entries_ad;")
    db.execute("""
    CREATE TRIGGER entries_ad AFTER DELETE ON entries BEGIN
        DELETE FROM entries_fts WHERE id = old.id;
    END;
    """)

    db.execute("DROP TRIGGER IF EXISTS entries_au;")
    db.execute("""
    CREATE TRIGGER entries_au AFTER UPDATE ON entries BEGIN
        DELETE FROM entries_fts WHERE id = old.id;
        INSERT INTO entries_fts(id, title, subtitle, aliases, body_content)
        VALUES (new.id, new.title, new.subtitle, new.aliases, new.body_content);
    END;
    """)

    # 8. Settings Table
    db.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    );
    """)
    
    # Seed default settings values if not already present
    default_settings = {
        'brand_title': 'AATMAKOSH',
        'brand_subtitle': 'आत्मकोश',
        'user_name': 'Journalist',
        'default_confidence': '0.5',
        'default_review_interval': '365',
        'ui_theme': 'system',
        'ui_font': 'sans',
        'ui_font_size': 'standard',
        'ui_sidebar_width': 'standard',
        'ui_content_width': 'standard',
        'ui_accent_color': 'charcoal',
        'ui_line_height': 'standard',
        'ui_graph_labels': 'hover',
        'ui_custom_accent': '#27272a',
        'gemini_enable': 'false',
        'gemini_api_key': '',
        'gemini_api_url': 'https://generativelanguage.googleapis.com/v1beta/openai',
        'gemini_model': 'gemini-1.5-flash'
    }
    for key, val in default_settings.items():
        db.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, val))

    db.commit()

def query_db(query, args=(), one=False):
    """Utility to query database and return dictionary-like Rows."""
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv

def init_app(app):
    """Register database cleanup and CLI commands with the Flask app."""
    app.teardown_appcontext(close_db)
    
    @app.cli.command('init-db')
    def init_db_command():
        """Clear the existing data and create new tables."""
        init_db()
        print('Initialized the database.')
