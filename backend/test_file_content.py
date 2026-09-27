#!/usr/bin/env python
import re

with open("app/core/config.py", "r") as f:
    content = f.read()
    
match = re.search(r'CORS_ORIGINS: str = "(.*?)"', content)
if match:
    print("CORS_ORIGINS from file:")
    print(repr(match.group(1)))
    print("\nSplit by comma:")
    for i, origin in enumerate(match.group(1).split(",")):
        print(f"  {i}: {repr(origin.strip())}")
