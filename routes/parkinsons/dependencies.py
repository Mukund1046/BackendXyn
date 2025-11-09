# routes/parkinsons/dependencies.py
"""
Shared dependencies for Parkinson's detection routes.
This file exists to avoid circular imports with main.py
"""

import os
from supabase import create_client, Client
from fastapi import HTTPException

def get_supabase_client() -> Client:
    """Get Supabase client instance."""
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not key:
        raise HTTPException(status_code=503, detail="Database service not configured.")
    return create_client(url, key)

async def get_current_user_id() -> str:
    """
    Get current authenticated user ID.
    WARNING: This is a development stub. In production, extract from JWT token.
    """
    return "c0486446-db88-41e7-9e5c-0166b1c58b3b"
