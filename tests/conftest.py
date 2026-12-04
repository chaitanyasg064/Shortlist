"""Runs before any test module is imported, so settings never touch a real database."""
import os
import sys
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ["JWT_SECRET"] = "test-secret-that-is-long-enough-for-hs256"
os.environ.pop("GROQ_API_KEY", None)  # tests must never call the real API

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
