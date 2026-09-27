#!/usr/bin/env python
from app.core.config import settings
print("CORS_ORIGINS raw:", repr(settings.CORS_ORIGINS))
print("cors_origins_list:", settings.cors_origins_list)
print("Has 127.0.0.1:8000:", "http://127.0.0.1:8000" in settings.cors_origins_list)
print("Has localhost:5173:", "http://localhost:5173" in settings.cors_origins_list)
