# routes/parkinsons/health_conditions.py

from fastapi import APIRouter, Depends, HTTPException, status
from supabase import Client
from typing import List
import uuid
from datetime import date
from pydantic import BaseModel, Field

# Import dependencies (avoiding circular import with main.py)
from .dependencies import get_supabase_client, get_current_user_id

router = APIRouter(
    prefix="/health-conditions",
    tags=["Health Conditions"]
)

# --- Pydantic Schemas ---

class ConditionBase(BaseModel):
    condition_name: str = Field(..., example="Parkinson's Disease")
    diagnosis_date: date | None = Field(None, example="2024-10-25")

class ConditionCreate(ConditionBase):
    subject_id: uuid.UUID = Field(
        ..., description="The ID of the subject this condition belongs to.")

class Condition(ConditionBase):
    id: uuid.UUID
    subject_id: uuid.UUID

# --- API Endpoints ---

@router.post("", response_model=Condition, status_code=status.HTTP_201_CREATED)
async def add_health_condition(
    condition_data: ConditionCreate,
    supabase: Client = Depends(get_supabase_client),
    auth_user_id: str = Depends(get_current_user_id)
):
    """
    Adds a new health condition to a specific subject's profile, 
    verifying ownership first.
    """
    subject_id_to_check = str(condition_data.subject_id)

    # --- OWNERSHIP CHECK ---
    try:
        response = supabase.table("subjects").select("account_owner_id").eq(
            "id", subject_id_to_check).maybe_single().execute()

        subject_data = response.data

        if not subject_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Subject not found."
            )

        if subject_data.get("account_owner_id") != auth_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied. You do not own this subject profile."
            )
    except Exception as e:
        if isinstance(e, HTTPException):
            raise
        print(f"Error during ownership check in add_health_condition: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="A database error occurred during authorization."
        )

    # If the check passes, proceed with insertion
    new_condition = {
        "subject_id": subject_id_to_check,
        "condition_name": condition_data.condition_name,
        "diagnosis_date": str(condition_data.diagnosis_date) if condition_data.diagnosis_date else None,
        "is_screening_record": False
    }

    try:
        new_condition["id"] = str(uuid.uuid4())
        response = supabase.table("health_conditions").insert(
            new_condition).execute()

        if not response.data:
            raise Exception("Insert operation failed to return data.")

        return response.data[0]
    except Exception as e:
        print(f"Error inserting health condition: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.get("/by-subject/{subject_id}", response_model=List[Condition])
async def get_conditions_for_subject(
    subject_id: uuid.UUID,
    supabase: Client = Depends(get_supabase_client),
    auth_user_id: str = Depends(get_current_user_id)
):
    """
    Retrieves all health conditions for a specific subject, 
    verifying ownership first.
    """
    subject_id_str = str(subject_id)

    # --- OWNERSHIP CHECK ---
    try:
        response = supabase.table("subjects").select("account_owner_id").eq(
            "id", subject_id_str).maybe_single().execute()

        subject_data = response.data

        if not subject_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Subject not found."
            )

        if subject_data.get("account_owner_id") != auth_user_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Subject not found."
            )

    except Exception as e:
        if isinstance(e, HTTPException):
            raise
        print(f"Error during ownership check in get_conditions_for_subject: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="A database error occurred during authorization."
        )

    # If the check passes, retrieve conditions
    try:
        response = supabase.table("health_conditions").select(
            "*").eq("subject_id", subject_id_str).eq("is_screening_record", False).execute()
        return response.data
    except Exception as e:
        print(f"Error retrieving health conditions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
