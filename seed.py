import os
import sys
import uuid
from datetime import datetime, timedelta

# Add aatmakosh to python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'aatmakosh'))

from app import create_app
from app.database import get_db, init_db
from app.routes.entries import process_wikilinks, process_tags

def seed_data():
    app = create_app()
    with app.app_context():
        print("Re-initializing database...")
        init_db()
        db = get_db()
        
        # 1. Seed Life Chapters
        chapter1_id = str(uuid.uuid4())
        chapter2_id = str(uuid.uuid4())
        
        now = datetime.utcnow()
        
        print("Seeding Life Chapters...")
        db.execute(
            """
            INSERT INTO life_chapters (id, title, summary, start_date, end_date, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                chapter1_id,
                "University Years & Early Reflections",
                "A foundational epoch spent studying computer science, discovering philosophy, and writing the early fragments of what would become the AatmaKosh schema.",
                "2018-09-01", "2022-06-30",
                (now - timedelta(days=1000)).isoformat(), (now - timedelta(days=1000)).isoformat()
            )
        )
        
        db.execute(
            """
            INSERT INTO life_chapters (id, title, summary, start_date, end_date, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                chapter2_id,
                "The Hanumangarh e-Mitra Kiosk Operation",
                "A period of tactical local enterprise. Managing real-world user services, deploying local databases, and experiencing the raw, non-academic computational needs of rural citizens.",
                "2024-01-15", None,
                (now - timedelta(days=500)).isoformat(), (now - timedelta(days=500)).isoformat()
            )
        )
        
        # 2. Seed Entries
        entries_data = [
            {
                'title': 'The Self',
                'subtitle': 'My Core Definition & Essence',
                'slug': 'the-self',
                'entry_type': 'people',
                'confidence_score': 1.0,
                'epistemic_status': 'Axiom',
                'energy_metric': 5,
                'mood_valence': 'Serene',
                'historical_anchor_date': '2026-06-27',
                'review_cycle_interval': 365,
                'life_chapter_id': chapter2_id,
                'aliases': 'Identity, profile, who am i',
                'tags': 'identity, self, profile',
                'body_content': (
                    "# Who Am I?\n\n"
                    "This is the heart page of my book. Here, I define who I am, my core values, "
                    "and my perspective on life.\n\n"
                    "## Core Values & Rules\n"
                    "- I strive for honesty and integrity in my actions.\n"
                    "- I hold myself to high standards: [[principle:moral-responsibility]].\n\n"
                    "## Core Beliefs\n"
                    "- I believe that conscious choice and agency are real: [[belief:free-will]]."
                )
            },
            {
                'title': 'Definition: My Core Identity',
                'subtitle': 'How I define who I am at my core',
                'slug': 'definition-my-core-identity',
                'entry_type': 'definition',
                'confidence_score': 0.90,
                'epistemic_status': 'Axiom',
                'energy_metric': 4,
                'mood_valence': 'Analytical',
                'historical_anchor_date': '2026-06-27',
                'review_cycle_interval': 365,
                'life_chapter_id': chapter2_id,
                'aliases': 'Self, identity, who am i',
                'defined_by': 'Myself',
                'tags': 'identity, profile, self',
                'body_content': (
                    "I define myself as an analytical explorer, a local-first software builder, and an independent thinker. "
                    "I value cognitive clarity, logical rigor, and intellectual honesty above external recognition. "
                    "My core belief is rooted in [[belief:free-will]] and my actions align with [[principle:moral-responsibility]]."
                )
            },
            {
                'title': 'Definition: The Ideal Mentor',
                'subtitle': 'My definition of a true guide in my life',
                'slug': 'definition-the-ideal-mentor',
                'entry_type': 'definition',
                'confidence_score': 0.85,
                'epistemic_status': 'Theory',
                'energy_metric': 5,
                'mood_valence': 'Serene',
                'historical_anchor_date': '2026-06-27',
                'review_cycle_interval': 365,
                'life_chapter_id': chapter2_id,
                'aliases': 'Mentor, guide, teacher',
                'defined_by': 'University Professor',
                'tags': 'people, mentors',
                'body_content': (
                    "A mentor is not someone who gives direct answers, but someone who acts as a mirror to my own assumptions. "
                    "They challenge my cognitive biases, ask deep Socratic questions, and teach me the value of mental resilience "
                    "and self-reliance."
                )
            },
            {
                'title': 'Belief: Free Will',
                'subtitle': 'The cornerstone of moral accountability',
                'slug': 'belief-free-will',
                'entry_type': 'belief',
                'confidence_score': 0.85,
                'epistemic_status': 'Theory',
                'energy_metric': 4,
                'mood_valence': 'Serene',
                'historical_anchor_date': '2021-06-27',
                'review_cycle_interval': 365,
                'life_chapter_id': chapter1_id,
                'aliases': 'Free will, agency, choice',
                'tags': 'philosophy, metaphysics, agency',
                'body_content': (
                    "I believe in the existence of genuine agentic free will. While determinism describes physical mechanics, "
                    "consciousness operates as an emergent, causal layer that makes choices.\n\n"
                    "This belief is central to my [[principle:moral-responsibility]] and refutes any naive mechanical reductionism. "
                    "See also [[lesson:database-normalization]] which explores how we model these abstract ideas in code.\n\n"
                    "Let's reflect on this as the years go on.[^1]\n\n"
                    "[^1]: This was initially formulated during a university lecture on neurobiology."
                )
            },
            {
                'title': 'Principle: Moral Responsibility',
                'slug': 'principle-moral-responsibility',
                'entry_type': 'principle',
                'confidence_score': 0.95,
                'epistemic_status': 'Axiom',
                'energy_metric': 3,
                'mood_valence': 'Analytical',
                'historical_anchor_date': '2021-08-12',
                'review_cycle_interval': 180,
                'life_chapter_id': chapter1_id,
                'aliases': 'Moral accountability, ethics',
                'tags': 'philosophy, ethics',
                'body_content': (
                    "Moral responsibility is an axiom. If choice is an illusion, ethics becomes empty. "
                    "Therefore, we must act as if choice is real, and hold ourselves accountable to standards of honesty and focus.\n\n"
                    "This principle supports my [[belief:free-will]] and serves as a compass for system designs."
                )
            },
            {
                'title': 'Lesson: Database Normalization',
                'slug': 'lesson-database-normalization',
                'entry_type': 'lesson',
                'confidence_score': 0.90,
                'epistemic_status': 'Established-Fact',
                'energy_metric': 5,
                'mood_valence': 'Resilient',
                'historical_anchor_date': '2024-03-22',
                'review_cycle_interval': 365,
                'life_chapter_id': chapter2_id,
                'aliases': 'Relational design, normalization, DB schemas',
                'tags': 'programming, database, SQLite',
                'body_content': (
                    "In local-first systems designed to last 50 years, ORMs are a vector for system rot. "
                    "Instead, we write raw SQL. Normalization guarantees that schemas remain readable, standard, and easy to migrate "
                    "using basic SQL scripts.\n\n"
                    "By mapping entries to tables like `entry_connections`, we represent complex semantic topologies "
                    "without nesting layers of high-entropy code."
                )
            },
            {
                'title': 'Memory: The Old Coffee Shop Conversation',
                'slug': 'memory-coffee-shop-conversation',
                'entry_type': 'memory',
                'confidence_score': 0.75,
                'epistemic_status': 'Established-Fact',
                'energy_metric': 3,
                'mood_valence': 'Analytical',
                # Set review date to over 1 year ago to trigger Introspective Rotation!
                'last_reviewed_at': (now - timedelta(days=400)).isoformat(),
                'historical_anchor_date': '2021-06-27',
                'review_cycle_interval': 365,
                'life_chapter_id': chapter1_id,
                'aliases': 'Coffee shop, university chats',
                'tags': 'nostalgia, reflection',
                'body_content': (
                    "I remember the smell of roasting beans and the sound of rain on the window pane. "
                    "We talked about determinism and whether code could ever experience agency. "
                    "This conversation catalyzed my eventual draft of [[belief:free-will]]."
                )
            }
        ]
        
        print("Seeding Entries and connections...")
        for entry in entries_data:
            created_dt = (now - timedelta(days=200)).isoformat()
            updated_dt = (now - timedelta(days=100)).isoformat()
            last_rev = entry.get('last_reviewed_at', (now - timedelta(days=100)).isoformat())
            
            # Check if entry already exists (created as a stub by process_wikilinks of another entry)
            existing = db.execute("SELECT id FROM entries WHERE slug = ?", (entry['slug'],)).fetchone()
            
            if existing:
                entry_id = existing['id']
                db.execute(
                    """
                    UPDATE entries SET
                        title = ?, subtitle = ?, entry_type = ?, body_content = ?,
                        confidence_score = ?, epistemic_status = ?, energy_metric = ?,
                        mood_valence = ?, historical_anchor_date = ?, review_cycle_interval = ?,
                        life_chapter_id = ?, defined_by = ?, updated_at = ?, last_reviewed_at = ?
                    WHERE id = ?
                    """,
                    (
                        entry['title'], entry.get('subtitle'), entry['entry_type'], entry['body_content'],
                        entry['confidence_score'], entry['epistemic_status'], entry['energy_metric'],
                        entry['mood_valence'], entry.get('historical_anchor_date'), entry['review_cycle_interval'],
                        entry['life_chapter_id'], entry.get('defined_by'), updated_dt, last_rev, entry_id
                    )
                )
            else:
                entry_id = str(uuid.uuid4())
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
                        entry_id, entry['title'], entry.get('subtitle'), entry['slug'], entry['entry_type'],
                        entry['body_content'], entry['confidence_score'], entry['epistemic_status'],
                        entry['energy_metric'], entry['mood_valence'], entry.get('historical_anchor_date'),
                        entry['review_cycle_interval'], entry['life_chapter_id'], None, entry.get('aliases'),
                        entry.get('defined_by'), created_dt, updated_dt, last_rev
                    )
                )
            
            # Extract wikilinks and tags
            process_wikilinks(entry_id, entry['body_content'])
            process_tags(entry_id, entry['tags'])
            
            # Revision entry
            db.execute(
                "INSERT INTO revisions (entry_id, markdown_text, changed_at) VALUES (?, ?, ?)",
                (entry_id, entry['body_content'], created_dt)
            )
            
        db.commit()
        print("Database seeding completed successfully!")

if __name__ == '__main__':
    seed_data()
