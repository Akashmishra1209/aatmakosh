import random
from datetime import datetime
from flask import Blueprint, render_template, jsonify, request, redirect, url_for, flash, get_flashed_messages
from app.database import get_db, query_db
from app.parser import MarkdownParser
import uuid

bp = Blueprint('navigation', __name__)
parser = MarkdownParser()

@bp.route('/timeline')
def timeline():
    """Render the chronological timeline axis."""
    # Group entries by year and month using COALESCE(historical_anchor_date, created_at)
    entries = query_db(
        """
        SELECT *, COALESCE(historical_anchor_date, created_at) as sort_date
        FROM entries
        ORDER BY sort_date DESC
        """
    )
    
    # Structure timeline data: { year: { month: [entries...] } }
    timeline_data = {}
    for entry in entries:
        dt_str = entry['sort_date']
        # Try parsing date
        try:
            dt = datetime.fromisoformat(dt_str.split('T')[0])
            year = dt.strftime('%Y')
            month = dt.strftime('%B')
        except Exception:
            year = "Undated"
            month = "Undated"
            
        if year not in timeline_data:
            timeline_data[year] = {}
        if month not in timeline_data[year]:
            timeline_data[year][month] = []
            
        timeline_data[year][month].append(entry)
        
    return render_template('views/timeline.html', timeline_data=timeline_data)

@bp.route('/calendar')
def calendar():
    """Render the Calendar Matrix of content density."""
    import calendar as pycalendar
    
    year = request.args.get('year', datetime.utcnow().strftime('%Y'))
    year_int = int(year)
    
    # Query all entries written in the specified year
    entries = query_db(
        """
        SELECT date(COALESCE(historical_anchor_date, created_at)) as entry_date, COUNT(*) as count
        FROM entries
        WHERE COALESCE(historical_anchor_date, created_at) LIKE ?
        GROUP BY entry_date
        """,
        (f"{year}%",)
    )
    
    density_map = {row['entry_date']: row['count'] for row in entries}
    
    # List of years in database for selection
    years_row = query_db(
        """
        SELECT DISTINCT strftime('%Y', COALESCE(historical_anchor_date, created_at)) as yr
        FROM entries
        WHERE yr IS NOT NULL
        ORDER BY yr DESC
        """
    )
    available_years = [y['yr'] for y in years_row] if years_row else [year]
    if year not in available_years:
        available_years.append(year)
    available_years.sort(reverse=True)

    # Generate months structure
    months_data = []
    for m in range(1, 13):
        month_name = pycalendar.month_name[m]
        # Get weeks list (Sunday to Saturday)
        weeks = pycalendar.Calendar(firstweekday=6).monthdayscalendar(year_int, m)
        months_data.append({
            'name': month_name,
            'month_num': m,
            'weeks': weeks
        })

    return render_template(
        'views/calendar.html',
        density_map=density_map,
        current_year=year,
        available_years=available_years,
        months_data=months_data
    )

@bp.route('/index')
def master_index():
    """Render the alphabetical Master Index taxonomy."""
    entries = query_db("SELECT title, slug, entry_type, subtitle FROM entries ORDER BY title ASC")
    
    # Group by first letter
    index_data = {}
    for entry in entries:
        first_char = entry['title'][0].upper() if entry['title'] else '#'
        if not first_char.isalpha():
            first_char = '#'
            
        if first_char not in index_data:
            index_data[first_char] = []
        index_data[first_char].append(entry)
        
    sorted_letters = sorted(index_data.keys())
    
    return render_template(
        'views/index.html',
        index_data=index_data,
        sorted_letters=sorted_letters
    )

@bp.route('/tags')
def tags_matrix():
    """Render tag clouds and category matrices."""
    # Fetch tags with counts
    tags = query_db(
        """
        SELECT tag_slug, COUNT(*) as count
        FROM entry_tags
        GROUP BY tag_slug
        ORDER BY count DESC, tag_slug ASC
        """
    )
    
    # Fetch categories (types) with counts
    types = query_db(
        """
        SELECT entry_type, COUNT(*) as count
        FROM entries
        GROUP BY entry_type
        ORDER BY count DESC, entry_type ASC
        """
    )
    
    return render_template('views/tags.html', tags=tags, types=types)

@bp.route('/graph')
def graph_visualizer():
    """Render the Knowledge Graph visualizer."""
    return render_template('views/graph.html')

@bp.route('/api/graph-data')
def graph_data():
    """Return nodes and edges representing entries and connections."""
    nodes_row = query_db("SELECT id, title, slug, entry_type, confidence_score FROM entries")
    edges_row = query_db("SELECT origin_id, target_id, link_type FROM entry_connections")
    
    nodes = []
    for r in nodes_row:
        nodes.append({
            'id': r['id'],
            'title': r['title'],
            'slug': r['slug'],
            'type': r['entry_type'],
            'confidence': r['confidence_score']
        })
        
    edges = []
    for r in edges_row:
        edges.append({
            'source': r['origin_id'],
            'target': r['target_id'],
            'type': r['link_type']
        })
        
    return jsonify({'nodes': nodes, 'links': edges})

@bp.route('/random')
def random_entry():
    """
    Serendipity Driver (Randomizer):
    Pulls an entry based on probability distribution that favors low-visibility
    or highly mature review-cycle entries.
    """
    entries = query_db("SELECT id, slug, last_reviewed_at, review_cycle_interval, created_at FROM entries")
    if not entries:
        flash("No entries available.")
        return redirect(url_for('dashboard.index'))
        
    now = datetime.utcnow()
    candidates = []
    weights = []
    
    for entry in entries:
        # Calculate days since last review
        review_date_str = entry['last_reviewed_at'] or entry['created_at']
        try:
            review_date = datetime.fromisoformat(review_date_str)
        except ValueError:
            try:
                review_date = datetime.fromisoformat(review_date_str.split('.')[0])
            except ValueError:
                review_date = now
                
        days_since_review = (now - review_date).days
        if days_since_review < 0:
            days_since_review = 0
            
        interval = entry['review_cycle_interval'] or 365
        if interval <= 0:
            interval = 365
            
        # Review urgency weight
        # If it hasn't been reviewed in a long time relative to its cycle, weight should be higher.
        weight = (days_since_review + 1) / interval
        candidates.append(entry)
        weights.append(weight)
        
    # Select entry based on computed weights
    selected = random.choices(candidates, weights=weights, k=1)[0]
    return redirect(url_for('entries.view', slug=selected['slug']))

# --- Life Chapters Routes ---

@bp.route('/chapters')
def chapters_list():
    """List all Life Chapters."""
    chapters = query_db("SELECT * FROM life_chapters ORDER BY start_date DESC")
    return render_template('views/chapters.html', chapters=chapters)

@bp.route('/chapter/new', methods=('GET', 'POST'))
def create_chapter():
    """Create a new life chapter."""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        summary = request.form.get('summary', '').strip()
        start_date = request.form.get('start_date', '').strip()
        end_date = request.form.get('end_date', '').strip() or None

        if not title or not start_date:
            flash('Title and Start Date are required.')
        else:
            db = get_db()
            chapter_id = str(uuid.uuid4())
            now_iso = datetime.utcnow().isoformat()
            
            db.execute(
                """
                INSERT INTO life_chapters (id, title, summary, start_date, end_date, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (chapter_id, title, summary, start_date, end_date, now_iso, now_iso)
            )
            db.commit()
            flash('Life Chapter created successfully.')
            return redirect(url_for('navigation.chapters_list'))
            
    return render_template('views/chapter_edit.html', chapter=None)

@bp.route('/chapter/<chapter_id>')
def view_chapter(chapter_id):
    """View details of a Life Chapter and its bound entries."""
    chapter = query_db("SELECT * FROM life_chapters WHERE id = ?", (chapter_id,), one=True)
    if not chapter:
        flash('Life Chapter not found.')
        return redirect(url_for('navigation.chapters_list'))
        
    # Get entries bound to this chapter
    entries = query_db("SELECT title, slug, entry_type, created_at FROM entries WHERE life_chapter_id = ? ORDER BY created_at DESC", (chapter_id,))
    
    return render_template('views/chapter_view.html', chapter=chapter, entries=entries)

@bp.route('/chapter/<chapter_id>/edit', methods=('GET', 'POST'))
def edit_chapter(chapter_id):
    """Edit an existing life chapter."""
    chapter = query_db("SELECT * FROM life_chapters WHERE id = ?", (chapter_id,), one=True)
    if not chapter:
        flash('Life Chapter not found.')
        return redirect(url_for('navigation.chapters_list'))
        
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        summary = request.form.get('summary', '').strip()
        start_date = request.form.get('start_date', '').strip()
        end_date = request.form.get('end_date', '').strip() or None

        if not title or not start_date:
            flash('Title and Start Date are required.')
        else:
            db = get_db()
            now_iso = datetime.utcnow().isoformat()
            
            db.execute(
                """
                UPDATE life_chapters 
                SET title = ?, summary = ?, start_date = ?, end_date = ?, updated_at = ?
                WHERE id = ?
                """,
                (title, summary, start_date, end_date, now_iso, chapter_id)
            )
            db.commit()
            flash('Life Chapter updated successfully.')
            return redirect(url_for('navigation.chapters_list'))
            
    return render_template('views/chapter_edit.html', chapter=chapter)

@bp.route('/chapter/<chapter_id>/delete', methods=('POST',))
def delete_chapter(chapter_id):
    """Delete a life chapter."""
    chapter = query_db("SELECT id FROM life_chapters WHERE id = ?", (chapter_id,), one=True)
    if chapter:
        db = get_db()
        db.execute("DELETE FROM life_chapters WHERE id = ?", (chapter_id,))
        db.commit()
        flash('Life Chapter deleted successfully.')
    return redirect(url_for('navigation.chapters_list'))

@bp.route('/the-self')
def the_self():
    """Render the special 'The Self' entry representing the user profile."""
    entry = query_db("SELECT * FROM entries WHERE slug = ?", ('the-self',), one=True)
    if not entry:
        db = get_db()
        entry_id = str(uuid.uuid4())
        now_iso = datetime.utcnow().isoformat()
        db.execute(
            """
            INSERT INTO entries (
                id, title, subtitle, slug, entry_type, body_content, confidence_score,
                epistemic_status, energy_metric, mood_valence, created_at,
                updated_at, last_reviewed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry_id, "The Self", "My Core Definition & Essence", "the-self", "people",
                "# Who Am I?\n\nThis is the root page of my identity. Edit this page to define your core values, "
                "essential beliefs, and who you are at this point in your life.\n\n"
                "## Core Anchors\n- **My Primary Values:** [[principle:moral-responsibility]]\n"
                "- **My Core Beliefs:** [[belief:free-will]]\n",
                1.0, "Axiom", 5, "Serene", now_iso, now_iso, now_iso
            )
        )
        db.commit()
    return redirect(url_for('entries.view', slug='the-self'))

@bp.route('/definitions')
def definitions_grid():
    """Display all personal definitions in a beautiful structured grid."""
    from app.parser import MarkdownParser
    p = MarkdownParser()
    entries = query_db("SELECT * FROM entries WHERE entry_type = 'definition' ORDER BY title ASC")
    
    definitions_list = []
    for entry in entries:
        html, _, _ = p.parse(entry['body_content'])
        definitions_list.append({
            'title': entry['title'],
            'subtitle': entry['subtitle'],
            'slug': entry['slug'],
            'html': html,
            'defined_by': entry['defined_by']
        })
        
    return render_template('views/definitions.html', definitions=definitions_list)

@bp.route('/settings', methods=('GET', 'POST'))
def settings_panel():
    """Manage and update global personalization settings."""
    if request.method == 'POST':
        db = get_db()
        for key in ['brand_title', 'brand_subtitle', 'user_name', 'default_confidence', 'default_review_interval']:
            val = request.form.get(key, '').strip()
            if val:
                db.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, val))
        
        # Save Gemini Settings
        gemini_enable = 'true' if request.form.get('gemini_enable') == 'true' else 'false'
        db.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", ('gemini_enable', gemini_enable))
        
        for key in ['gemini_api_key', 'gemini_api_url', 'gemini_model']:
            val = request.form.get(key, '').strip()
            db.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, val))
            
        db.commit()
        flash('Settings updated successfully.')
        return redirect(url_for('navigation.settings_panel'))
        
    return render_template('views/settings.html')

@bp.route('/settings/reset', methods=('POST',))
def settings_reset():
    """Clear all entries, revisions, connections, and chapters to start fresh."""
    db = get_db()
    db.execute("DELETE FROM entry_connections")
    db.execute("DELETE FROM entry_tags")
    db.execute("DELETE FROM revisions")
    db.execute("DELETE FROM entries")
    db.execute("DELETE FROM life_chapters")
    # Clean FTS table too
    db.execute("DELETE FROM entries_fts")
    db.commit()
    flash('All content has been cleared successfully. You can start fresh now!')
    return redirect(url_for('navigation.settings_panel'))

@bp.route('/settings/export')
def settings_export():
    """Export all AatmaKosh database content into a single JSON file."""
    import json
    import io
    from flask import send_file
    
    db = get_db()
    
    def table_to_dicts(table_name):
        rows = db.execute(f"SELECT * FROM {table_name}").fetchall()
        return [dict(row) for row in rows]
        
    export_data = {
        "version": 1,
        "exported_at": datetime.utcnow().isoformat(),
        "life_chapters": table_to_dicts("life_chapters"),
        "entries": table_to_dicts("entries"),
        "entry_connections": table_to_dicts("entry_connections"),
        "entry_tags": table_to_dicts("entry_tags"),
        "revisions": table_to_dicts("revisions"),
        "settings": table_to_dicts("settings")
    }
    
    json_str = json.dumps(export_data, indent=2, ensure_ascii=False)
    mem_file = io.BytesIO(json_str.encode('utf-8'))
    
    filename = f"aatmakosh_backup_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
    return send_file(
        mem_file,
        mimetype='application/json',
        as_attachment=True,
        download_name=filename
    )

@bp.route('/settings/import', methods=('POST',))
def settings_import():
    """Import database backup from uploaded JSON file."""
    import json
    import sqlite3
    
    if 'backup_file' not in request.files:
        flash('No file part selected.')
        return redirect(url_for('navigation.settings_panel'))
        
    file = request.files['backup_file']
    if file.filename == '':
        flash('No selected file.')
        return redirect(url_for('navigation.settings_panel'))
        
    if not file.filename.endswith('.json'):
        flash('Invalid file format. Please upload a JSON backup file.')
        return redirect(url_for('navigation.settings_panel'))
        
    try:
        data = json.load(file)
        
        # Validation
        required_keys = ["entries", "life_chapters", "entry_connections", "entry_tags", "revisions", "settings"]
        for key in required_keys:
            if key not in data:
                flash(f"Invalid backup file structure: missing '{key}' key.")
                return redirect(url_for('navigation.settings_panel'))
                
        db = get_db()
        
        # Clear existing tables (Clean Overwrite)
        db.execute("DELETE FROM entry_connections;")
        db.execute("DELETE FROM entry_tags;")
        db.execute("DELETE FROM revisions;")
        db.execute("DELETE FROM entries;")
        db.execute("DELETE FROM life_chapters;")
        db.execute("DELETE FROM entries_fts;")
        db.execute("DELETE FROM settings;")
        
        # Restore settings
        for row in data.get('settings', []):
            db.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?);", (row['key'], row['value']))
            
        # Restore life chapters
        for row in data.get('life_chapters', []):
            db.execute(
                """
                INSERT INTO life_chapters (id, title, summary, start_date, end_date, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (row['id'], row['title'], row['summary'], row['start_date'], row['end_date'], row['created_at'], row['updated_at'])
            )
            
        # Restore entries
        for row in data.get('entries', []):
            db.execute(
                """
                INSERT INTO entries (
                    id, title, subtitle, slug, entry_type, body_content, confidence_score,
                    epistemic_status, energy_metric, mood_valence, historical_anchor_date,
                    review_cycle_interval, life_chapter_id, parent_id, aliases, defined_by,
                    created_at, updated_at, last_reviewed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    row['id'], row['title'], row.get('subtitle'), row['slug'], row['entry_type'],
                    row['body_content'], row.get('confidence_score', 0.5), row.get('epistemic_status', 'Hypothesis'),
                    row.get('energy_metric', 3), row.get('mood_valence', 'Calm'), row.get('historical_anchor_date'),
                    row.get('review_cycle_interval', 365), row.get('life_chapter_id'), row.get('parent_id'),
                    row.get('aliases'), row.get('defined_by'), row['created_at'], row['updated_at'], row['last_reviewed_at']
                )
            )
            
        # Restore connections
        for row in data.get('entry_connections', []):
            db.execute(
                "INSERT OR IGNORE INTO entry_connections (origin_id, target_id, link_type) VALUES (?, ?, ?);",
                (row['origin_id'], row['target_id'], row['link_type'])
            )
            
        # Restore tags
        for row in data.get('entry_tags', []):
            db.execute(
                "INSERT OR IGNORE INTO entry_tags (entry_id, tag_slug) VALUES (?, ?);",
                (row['entry_id'], row['tag_slug'])
            )
            
        # Restore revisions
        for row in data.get('revisions', []):
            db.execute(
                "INSERT INTO revisions (id, entry_id, markdown_text, changed_at) VALUES (?, ?, ?, ?);",
                (row.get('id'), row['entry_id'], row['markdown_text'], row['changed_at'])
            )
            
        db.commit()
        flash('Data backup imported and restored successfully!')
    except Exception as e:
        try:
            db.rollback()
        except Exception:
            pass
        flash(f"Error during import: {str(e)}")
        
    return redirect(url_for('navigation.settings_panel'))

@bp.route('/personalize', methods=('GET', 'POST'))
def personalize_panel():
    """Manage and update global UI visual settings (theme, fonts, layouts)."""
    if request.method == 'POST':
        db = get_db()
        for key in ['ui_theme', 'ui_font', 'ui_font_size', 'ui_sidebar_width', 'ui_content_width', 'ui_accent_color', 'ui_line_height', 'ui_graph_labels', 'ui_custom_accent']:
            val = request.form.get(key, '').strip()
            if val:
                db.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, val))
        db.commit()
        flash('Personalization settings updated successfully.')
        return redirect(url_for('navigation.personalize_panel'))
        
    return render_template('views/personalize.html')
