from flask import Blueprint, render_template, request
from app.search import execute_search, parse_search_query

bp = Blueprint('search', __name__)

@bp.route('/search')
def index():
    """Render search page and show results."""
    query = request.args.get('q', '').strip()
    results = []
    parsed_query = None
    
    if query:
        results = execute_search(query)
        parsed_query = parse_search_query(query)
        
    return render_template(
        'views/search.html',
        query=query,
        results=results,
        parsed_query=parsed_query
    )
