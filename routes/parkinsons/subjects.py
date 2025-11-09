# routes/parkinsons/subjects.py

from fastapi import APIRouter, Depends, HTTPException, status
from supabase import Client
from typing import List
import uuid
from datetime import date
from pydantic import BaseModel, Field

# Import dependencies (avoiding circular import with main.py)
from .dependencies import get_supabase_client, get_current_user_id

router = APIRouter(
    prefix="/subjects",
    tags=["Subjects (Profiles)"]
)

# --- Pydantic Schemas ---

class SubjectBase(BaseModel):
    name: str = Field(..., example="My Child's Profile")
    date_of_birth: date | None = Field(None, example="2015-08-20")

class SubjectCreate(SubjectBase):
    pass

class Subject(SubjectBase):
    id: uuid.UUID
    account_owner_id: uuid.UUID

# --- API Endpoints ---

@router.post("", response_model=Subject, status_code=status.HTTP_201_CREATED)
async def create_subject(
    subject_data: SubjectCreate,
    supabase: Client = Depends(get_supabase_client),
    user_id: str = Depends(get_current_user_id)
):
    """Creates a new subject profile under the current user's account."""
    new_subject = {
        "account_owner_id": user_id,
        "name": subject_data.name,
        "date_of_birth": str(subject_data.date_of_birth) if subject_data.date_of_birth else None
    }
    try:
        response = supabase.table("subjects").insert(new_subject).execute()
        return response.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/me", response_model=List[Subject])
async def get_my_subjects(
    supabase: Client = Depends(get_supabase_client),
    user_id: str = Depends(get_current_user_id)
):
    """Retrieves all subject profiles managed by the current user."""
    try:
        response = supabase.table("subjects").select(
            "*").eq("account_owner_id", user_id).execute()
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
