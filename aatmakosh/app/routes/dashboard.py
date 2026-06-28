from flask import Blueprint, render_template, current_app
from datetime import datetime, timedelta
from app.database import query_db

bp = Blueprint('dashboard', __name__)

def calculate_writing_streak():
    """Calculate the current consecutive writing streak in days."""
    rows = query_db("SELECT created_at FROM entries ORDER BY created_at DESC")
    if not rows:
        return 0

    # Extract distinct local/UTC dates (YYYY-MM-DD)
    dates = sorted(list(set(row['created_at'].split('T')[0] for row in rows)), reverse=True)
    if not dates:
        return 0

    today = datetime.utcnow().date()
    yesterday = today - timedelta(days=1)
    
    # Format dates as strings
    today_str = today.strftime('%Y-%m-%d')
    yesterday_str = yesterday.strftime('%Y-%m-%d')

    # Streak starts only if user wrote today or yesterday
    if dates[0] not in (today_str, yesterday_str):
        return 0

    streak = 0
    current_check = datetime.strptime(dates[0], '%Y-%m-%d').date()

    for date_str in dates:
        date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
        if date_obj == current_check:
            streak += 1
            current_check -= timedelta(days=1)
        elif date_obj > current_check:
            # Duplicate date entry on same day, skip
            continue
        else:
            # Gap in streak
            break

    return streak

@bp.route('/')
def index():
    """Render the main system dashboard."""
    # 1. System Snapshot metrics
    total_entries = query_db("SELECT COUNT(*) as count FROM entries", one=True)['count']
    total_connections = query_db("SELECT COUNT(*) as count FROM entry_connections", one=True)['count']
    
    graph_density = 0.0
    if total_entries > 0:
        graph_density = round(total_connections / total_entries, 2)

    writing_streak = calculate_writing_streak()

    # 2. Historical Echo ("On This Day")
    # Search for entries created or anchored on the same month and day in prior years
    now = datetime.utcnow()
    month_day = now.strftime('-%m-%d')
    current_year = now.strftime('%Y')
    
    historical_echoes = query_db(
        """
        SELECT * FROM entries
        WHERE (
            (historical_anchor_date LIKE ? AND historical_anchor_date NOT LIKE ?) OR
            (created_at LIKE ? AND created_at NOT LIKE ?)
        )
        ORDER BY created_at DESC
        """,
        (f'%{month_day}%', f'{current_year}%', f'%{month_day}%', f'{current_year}%')
    )

    # 3. Introspective Rotation
    # Entries with high confidence score (>= 0.7) that haven't been reviewed/updated in over 365 days
    one_year_ago = (now - timedelta(days=365)).isoformat()
    introspective_entries = query_db(
        """
        SELECT * FROM entries
        WHERE confidence_score >= 0.7
          AND last_reviewed_at < ?
        ORDER BY last_reviewed_at ASC, confidence_score DESC
        LIMIT 3
        """,
        (one_year_ago,)
    )

    # If we have less than 3, fall back to any entries ordered by oldest last_reviewed_at
    if len(introspective_entries) < 3:
        needed = 3 - len(introspective_entries)
        existing_ids = [e['id'] for e in introspective_entries]
        placeholders = ",".join("?" for _ in existing_ids)
        exclude_clause = f"AND id NOT IN ({placeholders})" if existing_ids else ""
        
        fallback_entries = query_db(
            f"""
            SELECT * FROM entries
            WHERE 1=1 {exclude_clause}
            ORDER BY last_reviewed_at ASC
            LIMIT ?
            """,
            (*existing_ids, needed)
        )
        introspective_entries = list(introspective_entries) + list(fallback_entries)

    # 4. Recently Evolved Papers
    recent_entries = query_db(
        "SELECT * FROM entries ORDER BY updated_at DESC LIMIT 5"
    )

    # 5. Advanced Analytics Metrics
    # Type counts
    type_counts = query_db("SELECT entry_type, COUNT(*) as count FROM entries GROUP BY entry_type ORDER BY count DESC")
    
    # Mood counts
    mood_counts = query_db("SELECT mood_valence, COUNT(*) as count FROM entries WHERE mood_valence IS NOT NULL AND mood_valence != '' GROUP BY mood_valence ORDER BY count DESC")
    
    # Average energy metric
    avg_energy = query_db("SELECT AVG(energy_metric) as avg FROM entries WHERE energy_metric IS NOT NULL", one=True)['avg']
    avg_energy = round(avg_energy, 1) if avg_energy is not None else 0.0

    # Review coverage %
    all_entries_review = query_db("SELECT last_reviewed_at, review_cycle_interval FROM entries")
    up_to_date_count = 0
    for e in all_entries_review:
        try:
            # Handle microsecond/timezone suffixes
            clean_val = e['last_reviewed_at'].split('.')[0].replace('Z','').replace('T',' ')
            last_rev_dt = datetime.strptime(clean_val, '%Y-%m-%d %H:%M:%S')
            age_days = (datetime.utcnow() - last_rev_dt).days
            if age_days <= (e['review_cycle_interval'] or 365):
                up_to_date_count += 1
        except Exception:
            up_to_date_count += 1
            
    review_coverage = round((up_to_date_count / total_entries * 100), 1) if total_entries > 0 else 100.0

    # 6. Life Chapters list for dropdowns/filters
    life_chapters = query_db("SELECT * FROM life_chapters ORDER BY start_date DESC")

    return render_template(
        'views/dashboard.html',
        total_entries=total_entries,
        graph_density=graph_density,
        writing_streak=writing_streak,
        historical_echoes=historical_echoes,
        introspective_entries=introspective_entries,
        recent_entries=recent_entries,
        type_counts=type_counts,
        mood_counts=mood_counts,
        avg_energy=avg_energy,
        review_coverage=review_coverage,
        life_chapters=life_chapters,
        today_date=now.strftime('%B %d, %Y')
    )
