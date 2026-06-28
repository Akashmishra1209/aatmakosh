import urllib.request
import urllib.error
import json
import logging

logger = logging.getLogger(__name__)

def call_gemini_api(api_key, api_url, model, system_prompt, user_prompt):
    """
    Sends a request to the Gemini API (using OpenAI-compatible endpoint
    or compatible local/cloud endpoint) using Python's standard library urllib.
    """
    if not api_key:
        return None, "Gemini API Key is not configured. Please configure it in Settings."

    # Parse and clean endpoint URL
    # Default is Google generative language OpenAI-compatible API base:
    # https://generativelanguage.googleapis.com/v1beta/openai
    url = api_url.strip() if api_url else "https://generativelanguage.googleapis.com/v1beta/openai"
    url = url.rstrip('/')
    if not (url.endswith('/chat/completions') or url.endswith('/chat/completions/')):
        url = url + '/chat/completions'

    payload = {
        "model": model or "gemini-1.5-flash",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.7
    }

    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {api_key}'
        },
        method='POST'
    )

    try:
        # 30 seconds timeout
        with urllib.request.urlopen(req, timeout=30) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            if 'choices' in res_data and len(res_data['choices']) > 0:
                content = res_data['choices'][0]['message']['content']
                return content, None
            else:
                return None, f"Unexpected API Response structure: {res_data}"
    except urllib.error.HTTPError as e:
        try:
            error_body = e.read().decode('utf-8')
            err_json = json.loads(error_body)
            error_msg = err_json.get('error', {}).get('message', str(e))
        except Exception:
            error_msg = f"HTTP Error {e.code}: {e.reason}"
        return None, error_msg
    except Exception as e:
        return None, f"Connection failed: {str(e)}"
