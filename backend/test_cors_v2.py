#!/usr/bin/env python
from app.core.config import settings
print("CORS_ORIGINS string:", repr(settings.CORS_ORIGINS))

# Test the same logic as main.py
def get_cors_origins() -> list:
    if isinstance(settings.CORS_ORIGINS, list):
        return settings.CORS_ORIGINS
    if isinstance(settings.CORS_ORIGINS, str) and settings.CORS_ORIGINS:
        return [origin.strip() for origin in settings.CORS_ORIGINS.split(",")]
    return ["http://127.0.0.1:4173", "http://127.0.0.1:5173", "http://127.0.0.1:5174"]

origins = get_cors_origins()
print("Parsed CORS origins:", origins)
print("Total origins:", len(origins))
for origin in origins:
    print(f"  - {origin}")
