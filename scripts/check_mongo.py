"""Check that MONGODB_URI in .env works. Never prints the connection string.

Run: .venv/bin/python scripts/check_mongo.py
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import PyMongoError

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
uri = os.environ.get("MONGODB_URI", "")
if not uri or "<password>" in uri or "<user>" in uri:
    sys.exit("MONGODB_URI is still the placeholder: open .env and paste your Atlas connection string.")

try:
    client = MongoClient(uri, serverSelectionTimeoutMS=8000)
    client.admin.command("ping")
    host = uri.split("@")[-1].split("/")[0].split("?")[0]
    print(f"OK: connected to {host}")
    print("databases:", [d for d in client.list_database_names() if d not in ("admin", "local")])
except PyMongoError as e:
    msg = str(e).split(",")[0]
    print("FAILED:", msg)
    if "auth" in msg.lower():
        print("hint: user name or password in .env is wrong (Atlas → Database Access).")
    else:
        print("hint: your current IP is probably not allowed (Atlas → Network Access → Add Current IP).")
    sys.exit(1)
