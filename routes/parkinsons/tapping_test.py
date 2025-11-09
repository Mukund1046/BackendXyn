# routes/parkinsons/tapping_test.py

import joblib
import pandas as pd
import uuid
import numpy as np
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel, Field
from typing import List, Dict
from supabase import Client
from pathlib import Path
import traceback

# Import dependencies (avoiding circular import with main.py)
from .dependencies import get_supabase_client, get_current_user_id

router = APIRouter(
    prefix="/parkinsons/tests",
    tags=["Parkinson's Tests"]
)

# --- Model Loading ---
MODEL_PATH = Path(__file__).parent.parent.parent / "models/parkinsons/ultimate_model.joblib"
SCALER_PATH = Path(__file__).parent.parent.parent / "models/parkinsons/ultimate_scaler.joblib"

try:
    model = joblib.load(MODEL_PATH)
    scaler = joblib.load(SCALER_PATH)
    print("✅ Tapping test model and scaler loaded successfully.")
except FileNotFoundError:
    print(f"❌ Error: Tapping test model or scaler not found.")
    model = None
    scaler = None

# --- Pydantic Models ---

class TapData(BaseModel):
    timestamp: float
    x: float
    y: float

class TappingTestRequest(BaseModel):
    subject_id: str = Field(..., description="The unique ID of the subject")
    hand: str = Field(..., description="Hand used for tapping: 'left' or 'right'")
    duration: float = Field(..., description="Test duration in milliseconds")
    taps: List[TapData] = Field(..., description="Array of tap data with timestamps and coordinates")
    tap_count: int = Field(..., description="Total number of taps")
    condition_id: str = Field(None, description="Optional condition ID")

# --- Feature Extraction Functions ---

def extract_tapping_features(taps: List[TapData], duration_ms: float) -> Dict[str, float]:
    """
    Extract features from tapping data for ML prediction.
    Features must match the model's expected input:
    - tapping_speed_taps_sec, tapping_rhythm_std_dev_s, tap_count, duration_s
    - mean/std/sum Hold_time, Latency_time, Flight_time
    """
    try:
        if len(taps) < 2:
            raise ValueError("At least 2 taps are required for analysis")
        
        tap_count = len(taps)
        duration_s = duration_ms / 1000.0  # Convert to seconds
        
        # Extract timestamps (in ms)
        timestamps = [tap.timestamp for tap in taps]
        
        # Calculate inter-tap intervals (ITI) in milliseconds
        intervals = []
        for i in range(1, len(timestamps)):
            intervals.append(timestamps[i] - timestamps[i-1])
        
        intervals_array = np.array(intervals)
        
        # Convert intervals to seconds for model compatibility
        intervals_s = intervals_array / 1000.0
        
        # Tapping speed (taps per second)
        tapping_speed_taps_sec = tap_count / duration_s if duration_s > 0 else 0
        
        # Tapping rhythm (standard deviation in seconds)
        tapping_rhythm_std_dev_s = np.std(intervals_s) if len(intervals_s) > 0 else 0
        
        # For the Hold_time, Latency_time, and Flight_time features:
        # Since we don't have press/release events, we'll estimate these based on intervals
        # Hold_time: Assume average hold duration is ~100ms (typical tap duration)
        # Latency_time: Time from one release to next press (interval - hold)
        # Flight_time: Time between taps (similar to latency)
        
        # Estimate hold times (assuming constant ~100ms per tap)
        estimated_hold_time_ms = 100  # milliseconds
        hold_times = np.full(tap_count, estimated_hold_time_ms / 1000.0)  # Convert to seconds
        
        # Estimate latency times (interval - hold time)
        latency_times = []
        for interval in intervals_s:
            latency = max(0, interval - (estimated_hold_time_ms / 1000.0))
            latency_times.append(latency)
        
        latency_times = np.array(latency_times) if latency_times else np.array([0])
        
        # Flight time (time between taps, similar to intervals)
        flight_times = intervals_s
        
        # Calculate statistics for each timing component
        features = {
            'tapping_speed_taps_sec': float(tapping_speed_taps_sec),
            'tapping_rhythm_std_dev_s': float(tapping_rhythm_std_dev_s),
            'tap_count': float(tap_count),
            'duration_s': float(duration_s),
            'mean_Hold_time': float(np.mean(hold_times)),
            'std_Hold_time': float(np.std(hold_times)),
            'sum_Hold_time': float(np.sum(hold_times)),
            'mean_Latency_time': float(np.mean(latency_times)),
            'std_Latency_time': float(np.std(latency_times)),
            'sum_Latency_time': float(np.sum(latency_times)),
            'mean_Flight_time': float(np.mean(flight_times)),
            'std_Flight_time': float(np.std(flight_times)),
            'sum_Flight_time': float(np.sum(flight_times))
        }
        
        return features
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Feature extraction failed: {str(e)}"
        )

# --- Main API Endpoint ---

@router.post("/tapping")
async def perform_tapping_test(
    request: TappingTestRequest,
    auth_user_id: str = Depends(get_current_user_id),
    supabase: Client = Depends(get_supabase_client)
):
    """
    Tapping test for Parkinson's detection.
    Analyzes finger tapping speed, rhythm, and consistency.
    """
    if not model or not scaler:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, 
            detail="Model is not loaded. Check server startup logs.")

    # Validate input
    if len(request.taps) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least 2 taps are required for analysis."
        )

    # --- AUTHORIZATION (OWNERSHIP CHECK) ---
    try:
        response = supabase.table("subjects").select("account_owner_id").eq(
            "id", request.subject_id).maybe_single().execute()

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
        print(f"Error during ownership check: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="A database error occurred during authorization."
        )

    # --- PROCESS TAPPING DATA AND MAKE PREDICTION ---
    test_id = str(uuid.uuid4())
    try:
        # Extract features
        features_dict = extract_tapping_features(request.taps, request.duration)
        
        # Prepare features for prediction (must match model's expected order)
        feature_names = [
            'tapping_speed_taps_sec', 'tapping_rhythm_std_dev_s', 'tap_count',
            'duration_s', 'mean_Hold_time', 'std_Hold_time', 'sum_Hold_time',
            'mean_Latency_time', 'std_Latency_time', 'sum_Latency_time',
            'mean_Flight_time', 'std_Flight_time', 'sum_Flight_time'
        ]
        
        features_df = pd.DataFrame([features_dict])
        features_for_prediction = features_df[feature_names]
        
        # Scale features
        features_scaled = scaler.transform(features_for_prediction)
        
        # Make prediction
        prediction_prob = model.predict_proba(features_scaled)[0][1]
        prediction_class = 1 if prediction_prob >= 0.5 else 0
        prediction_label = "Parkinson's Detected" if prediction_class == 1 else "Healthy"
        confidence_score = prediction_prob if prediction_class == 1 else 1.0 - prediction_prob

        # Prepare metrics for response
        metrics = {
            "tap_count": request.tap_count,
            "taps_per_second": features_dict['tapping_speed_taps_sec'],
            "rhythm_std_dev": features_dict['tapping_rhythm_std_dev_s'],
            "mean_flight_time": features_dict['mean_Flight_time'],
            "std_flight_time": features_dict['std_Flight_time'],
            "hand": request.hand
        }

        # Prepare data for database (matching schema columns)
        db_record = {
            "id": test_id,
            "subject_id": request.subject_id,
            "condition_id": request.condition_id,
            "prediction_label": prediction_label,
            "confidence_score": float(confidence_score),
            "tapping_speed_taps_sec": features_dict.get('tapping_speed_taps_sec'),
            "tapping_rhythm_std_dev_s": features_dict.get('tapping_rhythm_std_dev_s'),
            "tap_count": request.tap_count,
            "duration_s": request.duration / 1000.0,  # Convert milliseconds to seconds
            "detailed_features": features_dict,  # Store all features as JSONB
            "recorded_at": datetime.now(timezone.utc).isoformat()
        }

        # Insert into database
        supabase.table("parkinsons_tapping_tests").insert(db_record).execute()

        return {
            "test_id": test_id,
            "prediction": prediction_label,
            "probability_parkinsons": float(prediction_prob),
            "confidence_score": float(confidence_score),
            "threshold": 0.5,
            "metrics": metrics
        }
    except Exception as e:
        traceback.print_exc()
        if not isinstance(e, HTTPException):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
                detail=f"An internal error occurred: {str(e)}")
        raise
