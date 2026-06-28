import os
from app import create_app
from app.database import init_db

app = create_app()

# Auto-initialize database on startup if SQLite file is missing
db_path = app.config['DATABASE']
if not os.path.exists(db_path):
    with app.app_context():
        init_db()
        print(f"Database initialized automatically at: {db_path}")

if __name__ == '__main__':
    # Listen on localhost:5000
    app.run(debug=True, host='127.0.0.1', port=5000)
