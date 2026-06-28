# AatmaKosh (आत्मकोश) // Delivery Summary

AatmaKosh is a local-first, multi-decadal personal knowledge base application designed to model human consciousness and cognitive associations over a lifetime. It is built using Python, Flask, SQLite (with native FTS5 search extension), Jinja templates, and vanilla Javascript.

## 📁 System Architecture & Directory Layout

The workspace has been structured exactly as specified:

```
pyflak/
├── run.py                       # Workspace root entry point
├── seed.py                      # Database seeding script
├── requirements.txt             # Project dependencies list
└── aatmakosh/
    ├── run.py                   # Package-level entry point
    ├── instance/                # Isolated Local Storage Directory
    │   └── aatmakosh.sqlite     # The Lifelong Relational Database
    ├── data_vault/              # Local Media Storage
    │   └── media/               # Encrypted/Plaintext media assets
    └── app/                     # Primary Application Core
        ├── __init__.py          # App factory configurations & Jinja filters & stats context injector
        ├── database.py          # Relational SQLite schema & triggers
        ├── search.py            # SQLite FTS5 search indexing logic
        ├── parser.py            # Plaintext Markdown & WikiLink parser
        ├── routes/              # Blueprint View Controllers
        │   ├── dashboard.py     # Homepage stats & rotators
        │   ├── entries.py       # CRUD operations, API endpoints, & live markdown preview API
        │   └── search.py        # Advanced filters view
        ├── static/              # Zero-asset pipeline static folder
        │   ├── css/
        │   │   ├── main.css     # Typography & layout styling variables (Sidebar Layout)
        │   │   └── themes.css   # Dark/Light system preferences styling & premium visual themes
        │   └── js/
        │       ├── main.js      # Autocomplete, draft saving, & hover card triggers
        │       └── graph.js     # Force-directed Canvas knowledge graph visualizer
        └── templates/           # Jinja semantic HTML views
            ├── base.html        # Main layouts wrapper with fixed navigation sidebar
            └── views/           # Content-specific templates
                ├── dashboard.html
                ├── entry_view.html
                ├── entry_edit.html
                ├── timeline.html
                ├── calendar.html
                ├── index.html
                ├── tags.html
                ├── graph.html
                ├── search.html
                ├── chapters.html
                ├── chapter_view.html
                ├── chapter_edit.html
                ├── definitions.html    # Personal Dictionary Card Grid (With CRUD)
                ├── settings.html       # Book Branding, Author Profile & Clear Content
                └── personalize.html    # Dedicated Visual Personalization Panel
```

---

## 🗄️ Database Relational Architecture

The relational schema has been built with raw SQL (no ORM layers) to ensure longevity:

```mermaid
erDiagram
    ENTRIES ||--o{ ENTRY_CONNECTIONS : origin
    ENTRIES ||--o{ ENTRY_CONNECTIONS : target
    ENTRIES ||--o{ ENTRY_TAGS : owns
    ENTRIES ||--o{ REVISIONS : has
    LIFE_CHAPTERS ||--o{ ENTRIES : categorizes
    SETTINGS ||--o{ SETTINGS : manages

    ENTRIES {
        string id PK
        string title
        string subtitle
        string slug UNIQUE
        string entry_type
        string body_content
        real confidence_score
        string epistemic_status
        int energy_metric
        string mood_valence
        string historical_anchor_date
        int review_cycle_interval
        string life_chapter_id FK
        string parent_id FK
        string aliases
        string created_at
        string updated_at
        string last_reviewed_at
    }

    ENTRY_CONNECTIONS {
        string origin_id PK, FK
        string target_id PK, FK
        string link_type PK
    }

    ENTRY_TAGS {
        string entry_id PK, FK
        string tag_slug PK
    }

    REVISIONS {
        int id PK
        string entry_id FK
        string markdown_text
        string changed_at
    }

    LIFE_CHAPTERS {
        string id PK
        string title
        string summary
        string start_date
        string end_date
        string created_at
        string updated_at
    }

    SETTINGS {
        string key PK
        string value
    }
```

---

## ✨ Primary Core Features Built

### 1. Dedicated Personalize Visual Controller
- Created a separate route `/personalize` in [navigation.py](file:///C:/Users/CSP SUPPORT CLUB/Desktop/pyflak/aatmakosh/app/routes/navigation.py) and linked it in [base.html](file:///C:/Users/CSP SUPPORT CLUB/Desktop/pyflak/aatmakosh/app/templates/base.html) with a paintbrush palette icon.
- Created [personalize.html](file:///C:/Users/CSP SUPPORT CLUB/Desktop/pyflak/aatmakosh/app/templates/views/personalize.html).
- Supports configuring:
  - **Visual Themes**: Follow System, Light Mode, Dark Mode, **Sepia Cream (Warm Paper)**, **Slate Teal (Cool Marine)**, and **OLED Midnight (Pitch Black)**.
  - **Custom Hex Accent Picker**: Choose a custom hexadecimal color code using an HTML5 color picker. If chosen, the CSS injects this color dynamically as the main theme accent highlight.
  - **Typography Font style**: Modern Sans-Serif, Classic Serif Book, Monospace Typewriter.
  - **Font size overrides**: Compact (14px), Standard (16px), Large (18px) for readability.
  - **Sidebar layout width**: Narrow (220px), Standard (280px), Wide (320px).
  - **Main content reader columns max-width**: Focus Reading (620px), Balanced (750px), Wide Screen (950px).
- **CSS Injection Engine**: Handled via a dynamic `<style>` override block inside [base.html](file:///C:/Users/CSP SUPPORT CLUB/Desktop/pyflak/aatmakosh/app/templates/base.html) head using database-stored settings values.

### 2. Settings Panel & Fresh Start Reset
- Brand Title, Brand Subtitle, Pen Name, default certainty, and default review interval settings inside [settings.html](file:///C:/Users/CSP SUPPORT CLUB/Desktop/pyflak/aatmakosh/app/templates/views/settings.html).
- **Danger Zone reset**: Clear all entries, connections, tags, revisions, chapters, and FTS virtual indexes via POST to `/settings/reset` in [navigation.py](file:///C:/Users/CSP SUPPORT CLUB/Desktop/pyflak/aatmakosh/app/routes/navigation.py).

### 3. Definitions Grid with Full Inline CRUD & Top Reordering
- Reordered the **Definitions** sidebar link to the very top in [base.html](file:///C:/Users/CSP SUPPORT CLUB/Desktop/pyflak/aatmakosh/app/templates/base.html), placing it right below "The Self".
- Grid layout at [definitions.html](file:///C:/Users/CSP SUPPORT CLUB/Desktop/pyflak/aatmakosh/app/templates/views/definitions.html) showing term titles, subtitles, and fully rendered HTML body contents.
- **Full Inline CRUD**: Added Edit and Delete forms inside each definition card on the grid. After deleting a definition, the endpoint redirects the user back to the Definitions grid page.

### 4. Scrollable Sidebar with Custom Scrollbar
- Set `overflow-y: auto;` on the system sidebar in [main.css](file:///C:/Users/CSP SUPPORT CLUB/Desktop/pyflak/aatmakosh/app/static/css/main.css).
- Webkit scrollbar style overrides matching dark/light themes.

### 5. Telemetry Dashboard
- Advanced metrics grid, CSS-scaled type distribution chart, mood landscape tracking, average energy stars rating, and grouped memory tables in [dashboard.html](file:///C:/Users/CSP SUPPORT CLUB/Desktop/pyflak/aatmakosh/app/templates/views/dashboard.html).

### 6. Live Markdown WYSIWYG Editor
- Dual-pane layout splitting markdown editor (left) and live WYSIWYG rendered HTML preview container (right) in [entry_edit.html](file:///C:/Users/CSP SUPPORT CLUB/Desktop/pyflak/aatmakosh/app/templates/views/entry_edit.html).

---

## 🚀 Running & Verification Instructions

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Seed Sample Data
Initialize database and seed settings:
```bash
python seed.py
```

### Step 3: Run the Application
Start the Flask dev server:
```bash
python run.py
```
Open **[http://127.0.0.1:5000](http://127.0.0.1:5000)** in your browser.
