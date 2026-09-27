#!/usr/bin/env python
import os
from app.core.config import Settings

# Check for env var
print("CORS_ORIGINS env var:", repr(os.environ.get("CORS_ORIGINS")))

# Create fresh instance
settings = Settings()
print("Settings.CORS_ORIGINS:", repr(settings.CORS_ORIGINS))

# Check field info
print("\nField info:")
print("  Field type:", Settings.model_fields["CORS_ORIGINS"].annotation)
print("  Default:", Settings.model_fields["CORS_ORIGINS"].default)
