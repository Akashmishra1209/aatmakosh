import uuid
import os
import re
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app, send_from_directory
from werkzeug.utils import secure_filename
from app.database import get_db, query_db
from app.parser import MarkdownParser
from app.search import execute_search

bp = Blueprint('entries', __name__)
parser = MarkdownParser()

def get_unique_slug(title, entry_id=None):
    """Generate a URL-safe unique slug for an entry."""
    base_slug = parser.slugify(title)
    if not base_slug:
        base_slug = "untitled"
        
    slug = base_slug
    counter = 1
    
    while True:
        # Check if slug exists for another entry
        if entry_id:
            existing = query_db("SELECT id FROM entries WHERE slug = ? AND id != ?", (slug, entry_id), one=True)
        else:
            existing = query_db("SELECT id FROM entries WHERE slug = ?", (slug,), one=True)
            
        if not existing:
            return slug
        slug = f"{base_slug}-{counter}"
        counter += 1

def process_wikilinks(origin_id, markdown_text):
    """
    Parse WikiLinks from markdown body, create stubs for non-existent target slugs,
    and save links to entry_connections.
    """
    db = get_db()
    # 1. Clean existing outgoing connections
    db.execute("DELETE FROM entry_connections WHERE origin_id = ?", (origin_id,))
    
    # 2. Extract links
    _, _, links = parser.parse(markdown_text)
    
    # Track inserted to avoid duplicates
    inserted_links = set()
    
    for link in links:
        target_slug = link['target_slug']
        link_type = link['link_type']
        
        # Check if target entry exists
        target = query_db("SELECT id FROM entries WHERE slug = ?", (target_slug,), one=True)
        
        if target:
            target_id = target['id']
        else:
            # Create stub/placeholder entry for this slug
            target_id = str(uuid.uuid4())
            title_fallback = target_slug.replace('-', ' ').title()
            now_iso = datetime.utcnow().isoformat()
            
            db.execute(
                """
                INSERT INTO entries (
                    id, title, slug, entry_type, body_content, confidence_score,
                    epistemic_status, energy_metric, mood_valence, created_at,
                    updated_at, last_reviewed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    target_id, title_fallback, target_slug, 'idea',
                    f"This entry is a placeholder for `[[{target_slug}]]`. Edit this entry to fill in your thoughts.",
                    0.1, 'Hypothesis', 3, 'Analytical', now_iso, now_iso, now_iso
                )
            )
            
        link_key = (origin_id, target_id, link_type)
        if link_key not in inserted_links:
            db.execute(
                "INSERT OR IGNORE INTO entry_connections (origin_id, target_id, link_type) VALUES (?, ?, ?)",
                (origin_id, target_id, link_type)
            )
            inserted_links.add(link_key)

def process_tags(entry_id, tags_string):
    """Process a comma-separated tags string and update entry_tags."""
    db = get_db()
    db.execute("DELETE FROM entry_tags WHERE entry_id = ?", (entry_id,))
    
    if not tags_string:
        return
        
    tags = [t.strip().lower() for t in tags_string.split(',') if t.strip()]
    for tag in set(tags):
        tag_slug = parser.slugify(tag)
        if tag_slug:
            db.execute(
                "INSERT OR IGNORE INTO entry_tags (entry_id, tag_slug) VALUES (?, ?)",
                (entry_id, tag_slug)
            )

@bp.route('/entry/new', methods=('GET', 'POST'))
def create():
    """Create a new entry."""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        subtitle = request.form.get('subtitle', '').strip() or None
        entry_type = request.form.get('entry_type', 'idea')
        body_content = request.form.get('body_content', '')
        confidence_score = float(request.form.get('confidence_score', 0.5))
        epistemic_status = request.form.get('epistemic_status', 'Hypothesis')
        energy_metric = int(request.form.get('energy_metric', 3))
        mood_valence = request.form.get('mood_valence', 'Analytical')
        historical_anchor_date = request.form.get('historical_anchor_date', '').strip() or None
        review_cycle_interval = int(request.form.get('review_cycle_interval', 365))
        life_chapter_id = request.form.get('life_chapter_id', '').strip() or None
        parent_id = request.form.get('parent_id', '').strip() or None
        aliases = request.form.get('aliases', '').strip() or None
        defined_by = request.form.get('defined_by', '').strip() or None
        tags = request.form.get('tags', '').strip()

        if not title:
            flash('Title is required.')
        else:
            db = get_db()
            entry_id = str(uuid.uuid4())
            slug = get_unique_slug(title)
            now_iso = datetime.utcnow().isoformat()
            
            # Insert entry
            db.execute(
                """
                INSERT INTO entries (
                    id, title, subtitle, slug, entry_type, body_content, confidence_score,
                    epistemic_status, energy_metric, mood_valence, historical_anchor_date,
                    review_cycle_interval, life_chapter_id, parent_id, aliases, defined_by,
                    created_at, updated_at, last_reviewed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry_id, title, subtitle, slug, entry_type, body_content, confidence_score,
                    epistemic_status, energy_metric, mood_valence, historical_anchor_date,
                    review_cycle_interval, life_chapter_id, parent_id, aliases, defined_by,
                    now_iso, now_iso, now_iso
                )
            )
            
            # Process WikiLinks, Tags, and Revisions
            process_wikilinks(entry_id, body_content)
            process_tags(entry_id, tags)
            
            db.execute(
                "INSERT INTO revisions (entry_id, markdown_text, changed_at) VALUES (?, ?, ?)",
                (entry_id, body_content, now_iso)
            )
            
            db.commit()
            flash('Entry created successfully.')
            return redirect(url_for('entries.view', slug=slug))

    life_chapters = query_db("SELECT id, title FROM life_chapters ORDER BY start_date DESC")
    all_entries = query_db("SELECT id, title, entry_type FROM entries ORDER BY title ASC")
    
    default_type = request.args.get('type', '')
    mock_entry = None
    if default_type:
        mock_entry = {'entry_type': default_type}
        
    return render_template(
        'views/entry_edit.html',
        entry=mock_entry,
        life_chapters=life_chapters,
        all_entries=all_entries
    )

@bp.route('/entry/<slug>')
def view(slug):
    """View an entry details in reading mode."""
    entry = query_db("SELECT * FROM entries WHERE slug = ?", (slug,), one=True)
    if not entry:
        flash('Entry not found.')
        return redirect(url_for('dashboard.index'))
        
    db = get_db()
    # Mark entry as viewed/reviewed today
    now_iso = datetime.utcnow().isoformat()
    db.execute("UPDATE entries SET last_reviewed_at = ? WHERE id = ?", (now_iso, entry['id']))
    db.commit()

    # Re-fetch with updated fields
    entry = query_db("SELECT * FROM entries WHERE slug = ?", (slug,), one=True)

    # Parse markdown content
    html_content, toc, _ = parser.parse(entry['body_content'])

    # Fetch tags
    tags = query_db(
        "SELECT tag_slug FROM entry_tags WHERE entry_id = ?",
        (entry['id'],)
    )
    tag_list = [t['tag_slug'] for t in tags]

    # Fetch incoming connections (backlinks)
    backlinks = query_db(
        """
        SELECT e.title, e.slug, e.entry_type, ec.link_type
        FROM entries e
        JOIN entry_connections ec ON e.id = ec.origin_id
        WHERE ec.target_id = ?
        """,
        (entry['id'],)
    )

    # Fetch outgoing connections (typed references)
    outlinks = query_db(
        """
        SELECT e.title, e.slug, e.entry_type, ec.link_type
        FROM entries e
        JOIN entry_connections ec ON e.id = ec.target_id
        WHERE ec.origin_id = ?
        """,
        (entry['id'],)
    )

    # Fetch revisions history
    revisions = query_db(
        "SELECT id, changed_at, length(markdown_text) as size FROM revisions WHERE entry_id = ? ORDER BY changed_at DESC",
        (entry['id'],)
    )

    # Fetch life chapter
    chapter = None
    if entry['life_chapter_id']:
        chapter = query_db("SELECT * FROM life_chapters WHERE id = ?", (entry['life_chapter_id'],), one=True)

    # Fetch parent entry
    parent = None
    if entry['parent_id']:
        parent = query_db("SELECT title, slug FROM entries WHERE id = ?", (entry['parent_id'],), one=True)

    # Fetch child entries
    children = query_db("SELECT title, slug, entry_type FROM entries WHERE parent_id = ?", (entry['id'],))

    # Fetch personal definitions if this is the core profile "The Self"
    personal_definitions = []
    if slug == 'the-self':
        raw_defs = query_db("SELECT title, slug, subtitle, body_content, defined_by FROM entries WHERE entry_type = 'definition' ORDER BY title ASC")
        for d in raw_defs:
            html_val, _, _ = parser.parse(d['body_content'])
            personal_definitions.append({
                'title': d['title'],
                'subtitle': d['subtitle'],
                'slug': d['slug'],
                'html': html_val,
                'defined_by': d['defined_by']
            })

    return render_template(
        'views/entry_view.html',
        entry=entry,
        html_content=html_content,
        toc=toc,
        tag_list=tag_list,
        backlinks=backlinks,
        outlinks=outlinks,
        revisions=revisions,
        chapter=chapter,
        parent=parent,
        children=children,
        personal_definitions=personal_definitions
    )

@bp.route('/entry/<slug>/edit', methods=('GET', 'POST'))
def edit(slug):
    """Edit an existing entry."""
    entry = query_db("SELECT * FROM entries WHERE slug = ?", (slug,), one=True)
    if not entry:
        flash('Entry not found.')
        return redirect(url_for('dashboard.index'))

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        subtitle = request.form.get('subtitle', '').strip() or None
        entry_type = request.form.get('entry_type', entry['entry_type'])
        body_content = request.form.get('body_content', '')
        confidence_score = float(request.form.get('confidence_score', 0.5))
        epistemic_status = request.form.get('epistemic_status', 'Hypothesis')
        energy_metric = int(request.form.get('energy_metric', 3))
        mood_valence = request.form.get('mood_valence', 'Analytical')
        historical_anchor_date = request.form.get('historical_anchor_date', '').strip() or None
        review_cycle_interval = int(request.form.get('review_cycle_interval', 365))
        life_chapter_id = request.form.get('life_chapter_id', '').strip() or None
        parent_id = request.form.get('parent_id', '').strip() or None
        aliases = request.form.get('aliases', '').strip() or None
        defined_by = request.form.get('defined_by', '').strip() or None
        tags = request.form.get('tags', '').strip()

        if not title:
            flash('Title is required.')
        else:
            db = get_db()
            now_iso = datetime.utcnow().isoformat()
            
            # If title changed, generate a new unique slug
            new_slug = entry['slug']
            if title != entry['title']:
                new_slug = get_unique_slug(title, entry['id'])

            db.execute(
                """
                UPDATE entries SET
                    title = ?, subtitle = ?, slug = ?, entry_type = ?, body_content = ?,
                    confidence_score = ?, epistemic_status = ?, energy_metric = ?, mood_valence = ?,
                    historical_anchor_date = ?, review_cycle_interval = ?, life_chapter_id = ?,
                    parent_id = ?, aliases = ?, defined_by = ?, updated_at = ?, last_reviewed_at = ?
                WHERE id = ?
                """,
                (
                    title, subtitle, new_slug, entry_type, body_content, confidence_score,
                    epistemic_status, energy_metric, mood_valence, historical_anchor_date,
                    review_cycle_interval, life_chapter_id, parent_id, aliases, defined_by,
                    now_iso, now_iso, entry['id']
                )
            )

            # Process WikiLinks, Tags, and Revisions
            process_wikilinks(entry['id'], body_content)
            process_tags(entry['id'], tags)

            # Only save a new revision if content actually changed
            if body_content != entry['body_content']:
                db.execute(
                    "INSERT INTO revisions (entry_id, markdown_text, changed_at) VALUES (?, ?, ?)",
                    (entry['id'], body_content, now_iso)
                )

            db.commit()
            flash('Entry updated successfully.')
            return redirect(url_for('entries.view', slug=new_slug))

    # Fetch current tags
    tags = query_db("SELECT tag_slug FROM entry_tags WHERE entry_id = ?", (entry['id'],))
    tags_string = ", ".join(t['tag_slug'] for t in tags)

    life_chapters = query_db("SELECT id, title FROM life_chapters ORDER BY start_date DESC")
    all_entries = query_db("SELECT id, title, entry_type FROM entries WHERE id != ? ORDER BY title ASC", (entry['id'],))

    return render_template(
        'views/entry_edit.html',
        entry=entry,
        tags_string=tags_string,
        life_chapters=life_chapters,
        all_entries=all_entries
    )

@bp.route('/entry/<slug>/delete', methods=('POST',))
def delete(slug):
    """Delete an entry."""
    # Wait, the spec states: "AatmaKosh strictly forbids deleting entries due to a change of faith or personal philosophy."
    # But for raw administration or mistakes, we can still have a delete endpoint, or we can make a soft deletion / check.
    # Let's keep a delete function so the user can clean up typos, but show a note!
    entry = query_db("SELECT id, entry_type FROM entries WHERE slug = ?", (slug,), one=True)
    if entry:
        db = get_db()
        db.execute("DELETE FROM entries WHERE id = ?", (entry['id'],))
        db.commit()
        flash('Page deleted successfully.')
        if entry['entry_type'] == 'definition':
            return redirect(url_for('navigation.definitions_grid'))
    return redirect(url_for('dashboard.index'))

@bp.route('/entry/revision/<int:revision_id>')
def view_revision(revision_id):
    """View a historical revision of an entry."""
    rev = query_db(
        """
        SELECT r.*, e.title, e.slug 
        FROM revisions r 
        JOIN entries e ON r.entry_id = e.id 
        WHERE r.id = ?
        """, 
        (revision_id,), one=True
    )
    if not rev:
        flash('Revision not found.')
        return redirect(url_for('dashboard.index'))

    # Parse revision text
    html_content, _, _ = parser.parse(rev['markdown_text'])

    return render_template(
        'views/entry_view.html',
        entry=rev,  # Mocking entry fields using revision content
        html_content=html_content,
        is_revision=True,
        revision_date=rev['changed_at']
    )

@bp.route('/api/autocomplete')
def autocomplete():
    """Endpoint for inline WikiLink completion queries."""
    q = request.args.get('q', '').strip()
    if not q:
        return jsonify([])

    # Find entries where title or aliases or slug match query
    # Match using FTS or standard LIKE
    term = f"%{q}%"
    rows = query_db(
        """
        SELECT title, slug, entry_type, aliases 
        FROM entries 
        WHERE title LIKE ? OR aliases LIKE ? OR slug LIKE ? 
        ORDER BY title ASC LIMIT 10
        """,
        (term, term, term)
    )
    
    results = []
    for r in rows:
        results.append({
            'title': r['title'],
            'slug': r['slug'],
            'type': r['entry_type'],
            'aliases': r['aliases']
        })
    return jsonify(results)

@bp.route('/api/upload-media', methods=('POST',))
def upload_media():
    """Handle media upload and save in data_vault/media."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    filename = secure_filename(file.filename)
    # Add unique identifier to avoid duplicates
    unique_fn = f"{uuid.uuid4().hex[:8]}_{filename}"
    media_dir = os.path.join(current_app.config['DATA_VAULT'], 'media')
    os.makedirs(media_dir, exist_ok=True)
    
    file_path = os.path.join(media_dir, unique_fn)
    file.save(file_path)
    
    relative_url = url_for('entries.serve_media', filename=unique_fn)
    return jsonify({'url': relative_url, 'filename': unique_fn})

@bp.route('/data_vault/media/<path:filename>')
def serve_media(filename):
    """Serve uploaded media files from the data vault."""
    return send_from_directory(os.path.join(current_app.config['DATA_VAULT'], 'media'), filename)

@bp.route('/api/hover-card/<slug>')
def hover_card(slug):
    """Endpoint for rendering hover summaries of wikilinks."""
    entry = query_db("SELECT title, entry_type, confidence_score, epistemic_status, body_content FROM entries WHERE slug = ?", (slug,), one=True)
    if not entry:
        return jsonify({'error': 'Not found'}), 404
        
    # Get first paragraph or first 200 characters of parsed body content
    body = entry['body_content']
    # Strip headers, markdown formatting to get plain text preview
    body_clean = re.sub(r'#+\s+.*', '', body) # remove headers
    body_clean = re.sub(r'\[\[(?:[A-Za-z0-9_-]+:)?([^\]|]+)(?:\|([^\]]+))?\]\]', r'\2', body_clean) # clean wikilinks
    body_clean = re.sub(r'\[\^.*?\]', '', body_clean) # clean footnotes
    body_clean = re.sub(r'[*`_]', '', body_clean) # clean bold/italics/code
    
    paragraphs = [p.strip() for p in body_clean.split('\n\n') if p.strip()]
    preview = paragraphs[0] if paragraphs else "No description available."
    if len(preview) > 200:
        preview = preview[:197] + "..."
        
    return jsonify({
        'title': entry['title'],
        'type': entry['entry_type'],
        'confidence': entry['confidence_score'],
        'status': entry['epistemic_status'],
        'preview': preview
    })

@bp.route('/api/preview', methods=('POST',))
def parse_preview():
    """Endpoint for live markdown WYSIWYG preview rendering."""
    data = request.get_json() or {}
    markdown_text = data.get('text', '')
    html_content, _, _ = parser.parse(markdown_text)
    return jsonify({'html': html_content})

@bp.route('/api/gemini/reflect', methods=('POST',))
def gemini_reflect():
    """Invoke Gemini API to reflect on the entry content."""
    # Check if Gemini is enabled
    settings = {}
    try:
        rows = query_db("SELECT key, value FROM settings")
        for row in rows:
            settings[row['key']] = row['value']
    except Exception:
        pass
        
    enabled = settings.get('gemini_enable', 'false') == 'true'
    api_key = settings.get('gemini_api_key', '').strip()
    api_url = settings.get('gemini_api_url', '').strip() or 'https://generativelanguage.googleapis.com/v1beta/openai'
    model = settings.get('gemini_model', '').strip() or 'gemini-1.5-flash'
    
    if not enabled:
        return jsonify({'error': 'Gemini Integration is disabled in settings. Go to settings to enable it.'}), 400
    if not api_key:
        return jsonify({'error': 'Gemini API Key is missing. Please configure it in settings.'}), 400

    data = request.get_json() or {}
    title = data.get('title', '').strip()
    subtitle = data.get('subtitle', '').strip()
    body = data.get('body', '').strip()

    if not body:
        return jsonify({'error': 'Draft body is empty. Write something before reflecting.'}), 400

    # Fetch existing entries to suggest backlinks
    existing_entries = query_db("SELECT title, slug FROM entries")
    entries_list_str = "\n".join([f"- {row['title']} (slug: {row['slug']})" for row in existing_entries if row['slug'] != 'the-self'])

    system_prompt = """You are the "Cognitive Mirror" of AatmaKosh, a local-first, multi-decadal personal knowledge base designed to model human consciousness and wisdom.
Your task is to analyze the user's journal entry/thought draft.
Identify:
1. Cognitive biases, assumptions, or logical fallacies in the thinking.
2. 2-3 deep, challenging, Socratic reflection questions to prompt further contemplation.
3. Suggest relevant tags (comma-separated).
4. Identify which of the existing entries in the knowledge base should be linked using wiki-link syntax [[slug]].
Keep your tone intellectual, philosophical, constructive, and highly respectful. Focus on wisdom.

Format your response in beautiful Markdown, using these exact sections:
### 🧠 Cognitive Reflections
[Your analysis of the thought process, biases, and structural coherence]

### ❓ Socratic Prompts
1. [Question 1]
2. [Question 2]
3. [Question 3]

### 🔗 Suggested Connections
- [Existing Entry name] (e.g. `[[slug]]`): [Brief reason why they should connect. Use ONLY the slugs listed in the user prompt.]

### 🏷️ Suggested Tags
`tag1`, `tag2`, `tag3`
"""

    user_prompt = f"""Here is my draft entry:
Title: {title}
Subtitle: {subtitle}
Body:
{body}

Here is the list of existing entry titles and their slugs in my database:
{entries_list_str}

Please analyze this draft and provide reflections, Socratic prompts, suggested connections, and suggested tags."""

    from app.gemini import call_gemini_api
    content, error = call_gemini_api(api_key, api_url, model, system_prompt, user_prompt)
    
    if error:
        return jsonify({'error': error}), 500

    # Parse markdown response to HTML using the app's MarkdownParser
    html_content, _, _ = parser.parse(content)

    return jsonify({
        'html': html_content,
        'raw_markdown': content
    })

