import re
from app.database import query_db

def parse_search_query(query_str):
    """
    Parses a unified search query string into structured filter parameters
    and a raw text query for FTS5.
    
    Examples:
      - 'type:Belief tag:rationalism confidence:>0.8 free will'
      - 'confidence:<=0.5 hypothesis'
    """
    # 1. Parse type:value
    type_match = re.search(r'\btype:([a-zA-Z0-9_-]+)\b', query_str, re.IGNORECASE)
    entry_type = type_match.group(1) if type_match else None
    
    # 2. Parse tag:value
    tag_match = re.search(r'\btag:([a-zA-Z0-9_-]+)\b', query_str, re.IGNORECASE)
    tag_slug = tag_match.group(1) if tag_match else None
    
    # 3. Parse confidence:[><=]=?value
    conf_match = re.search(r'\bconfidence:([<>]=?|=)?([0-9.]+)\b', query_str, re.IGNORECASE)
    confidence_op = '='
    confidence_val = None
    if conf_match:
        op = conf_match.group(1)
        if op:
            confidence_op = op
        confidence_val = float(conf_match.group(2))
        
    # Remove matched patterns to extract the remaining FTS query text
    clean_query = query_str
    if type_match:
        clean_query = clean_query.replace(type_match.group(0), "")
    if tag_match:
        clean_query = clean_query.replace(tag_match.group(0), "")
    if conf_match:
        clean_query = clean_query.replace(conf_match.group(0), "")
        
    clean_query = clean_query.strip()
    
    return {
        'type': entry_type,
        'tag': tag_slug,
        'confidence_op': confidence_op,
        'confidence_val': confidence_val,
        'text_query': clean_query
    }

def execute_search(query_str):
    """
    Executes search against entries database. Uses FTS5 if a text query
    is present, otherwise falls back to standard metadata filtering.
    """
    parsed = parse_search_query(query_str)
    
    conditions = []
    params = []
    
    # Apply type filter
    if parsed['type']:
        conditions.append("e.entry_type = ?")
        params.append(parsed['type'].lower())
        
    # Apply tag filter
    if parsed['tag']:
        conditions.append("e.id IN (SELECT entry_id FROM entry_tags WHERE tag_slug = ?)")
        params.append(parsed['tag'].lower())
        
    # Apply confidence filter
    if parsed['confidence_val'] is not None:
        op = parsed['confidence_op']
        # Validate operator to prevent SQL injection
        if op in ('<', '>', '<=', '>=', '='):
            conditions.append(f"e.confidence_score {op} ?")
            params.append(parsed['confidence_val'])
            
    # Compile text search
    if parsed['text_query']:
        # To support Boolean operators (AND, OR, NOT) and proximity (NEAR),
        # we can pass the user's text query directly to SQLite FTS5.
        # However, to avoid syntax errors if a user inputs malformed FTS syntax,
        # we can wrap it or try-catch the query.
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        fts_where = f"entries_fts MATCH ?"
        sql = f"""
            SELECT e.*, fts.rank 
            FROM entries e
            JOIN entries_fts fts ON e.id = fts.id
            WHERE {fts_where} AND {where_clause}
            ORDER BY fts.rank
        """
        # Place FTS parameter first
        final_params = [parsed['text_query']] + params
        try:
            return query_db(sql, final_params)
        except Exception:
            # If FTS syntax error (e.g. invalid boolean operator), fall back to simple double-quoted term matching
            escaped_query = f'"{parsed["text_query"]}"'
            final_params[0] = escaped_query
            try:
                return query_db(sql, final_params)
            except Exception:
                # If still fails, fall back to SQL LIKE query on primary entries table
                conditions.append("(e.title LIKE ? OR e.body_content LIKE ?)")
                params.extend([f"%{parsed['text_query']}%", f"%{parsed['text_query']}%"])
    
    # Metadata-only or fallback search
    where_clause = " AND ".join(conditions) if conditions else "1=1"
    sql = f"""
        SELECT e.* 
        FROM entries e
        WHERE {where_clause}
        ORDER BY e.created_at DESC
    """
    return query_db(sql, params)
