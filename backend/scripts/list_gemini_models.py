import os
import httpx
import json

# Read GEMINI_API_KEY from .env
env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
key = None
with open(env_path, 'r', encoding='utf-8') as f:
    for line in f:
        if line.strip().startswith('GEMINI_API_KEY='):
            key = line.split('=', 1)[1].strip()
            break

if not key:
    print('No GEMINI_API_KEY found in .env')
    raise SystemExit(1)

endpoints = [
    'https://generativelanguage.googleapis.com/v1/models',
    'https://generativelanguage.googleapis.com/v1beta2/models',
]

client = httpx.Client(timeout=30.0)
for url in endpoints:
    try:
        resp = client.get(url, params={'key': key})
        print('Endpoint:', url)
        print('Status:', resp.status_code)
        if resp.status_code == 200:
            data = resp.json()
            models = data.get('models') or data.get('model') or data.get('models', [])
            # models may be in different structures
            if isinstance(models, dict):
                models = [models]
            if not models and isinstance(data, dict):
                # try to extract items
                models = data.get('models') or data.get('availableModels') or []
            print('Found models:', len(models))
            for m in models[:50]:
                # print id and displayName if available
                mid = m.get('name') or m.get('id') or m.get('model') or str(m)
                disp = m.get('displayName') or m.get('description') or ''
                print(' -', mid, ('- ' + disp) if disp else '')
        else:
            # print limited error info
            print('Response body:', resp.text[:1000])
    except Exception as e:
        print('Error calling', url, '->', repr(e))

client.close()
