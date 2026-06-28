import os
import sys

# Add the aatmakosh directory to sys.path to enable smooth package resolving
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'aatmakosh'))

# Import the app object
from aatmakosh.run import app

if __name__ == '__main__':
    # Start the Flask development server
    print("Starting AatmaKosh Dev Server on http://127.0.0.1:5000 ...")
    app.run(debug=True, host='127.0.0.1', port=5000)
