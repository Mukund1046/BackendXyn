# routes/parkinsons/drawing_test.py

import joblib
import pandas as pd
import io
import uuid
import numpy as np
from datetime import datetime, timezone
from fastapi import APIRouter, UploadFile, File, HTTPException, Form, Depends, status
from supabase import Client
from pathlib import Path
import traceback
from typing import Dict
from PIL import Image
import base64
from scipy import ndimage

# Import dependencies (avoiding circular import with main.py)
from .dependencies import get_supabase_client, get_current_user_id

router = APIRouter(
    prefix="/parkinsons/tests",
    tags=["Parkinson's Tests"]
)

# --- Model Loading ---
MODEL_PATH = Path(__file__).parent.parent.parent / "models/parkinsons/parkinsons_final_model.joblib"

FEATURE_ORDER = [
    'drawing_width', 'drawing_height', 'mean_velocity', 'std_velocity',
    'mean_acceleration', 'std_acceleration', 'mean_jerk', 'std_jerk',
    'mean_pressure', 'std_pressure'
]

try:
    model = joblib.load(MODEL_PATH)
    print("✅ Drawing test model loaded successfully.")
except FileNotFoundError:
    print(f"❌ Error: Drawing test model not found at {MODEL_PATH}")
    model = None

# --- Feature Extraction Functions ---

def extract_features_from_drawing_data(drawing_data: str) -> Dict[str, float]:
    """
    Extract features from drawing CSV data.
    Expected format: X;Y;Z;Pressure;TiltX;TiltY;Timestamp (semicolon-separated)
    """
    try:
        # Parse CSV data
        data_buffer = io.StringIO(drawing_data)
        df = pd.read_csv(data_buffer, sep=';', header=None)
        
        if df.shape[1] < 7:
            raise ValueError(f"Invalid data format. Expected 7 columns, got {df.shape[1]}.")
        
        df.columns = ['X', 'Y', 'Z', 'Pressure', 'TiltX', 'TiltY', 'Timestamp']
        
        # Center the coordinates
        df['centered_X'] = df['X'] - df['X'].mean()
        df['centered_Y'] = df['Y'] - df['Y'].mean()
        
        # Calculate time deltas (in seconds)
        dt = df['Timestamp'].diff().fillna(0) / 1000.0
        
        # Calculate position deltas
        dx = df['centered_X'].diff().fillna(0)
        dy = df['centered_Y'].diff().fillna(0)
        
        # Calculate velocity
        velocity = (np.sqrt(dx**2 + dy**2) / dt).replace([np.inf, -np.inf], 0).fillna(0)
        
        # Calculate acceleration
        acceleration = (velocity.diff().fillna(0) / dt).replace([np.inf, -np.inf], 0).fillna(0)
        
        # Calculate jerk
        jerk = (acceleration.diff().fillna(0) / dt).replace([np.inf, -np.inf], 0).fillna(0)
        
        # Calculate drawing dimensions
        drawing_width = df['centered_X'].max() - df['centered_X'].min()
        drawing_height = df['centered_Y'].max() - df['centered_Y'].min()
        
        # Extract features
        features = {
            'drawing_width': float(drawing_width),
            'drawing_height': float(drawing_height),
            'mean_velocity': float(velocity.mean()),
            'std_velocity': float(velocity.std()),
            'mean_acceleration': float(acceleration.mean()),
            'std_acceleration': float(acceleration.std()),
            'mean_jerk': float(jerk.mean()),
            'std_jerk': float(jerk.std()),
            'mean_pressure': float(df['Pressure'].mean()),
            'std_pressure': float(df['Pressure'].std())
        }
        
        return features
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Feature extraction failed: {str(e)}"
        )

def extract_features_from_image(image_bytes: bytes) -> Dict[str, float]:
    """
    Extract features from an uploaded image by analyzing the drawn path.
    Detects tremor, smoothness, and drawing quality.
    """
    try:
        image = Image.open(io.BytesIO(image_bytes))
        
        # Convert to grayscale
        gray_image = image.convert('L')
        pixels = np.array(gray_image)
        
        # Threshold to binary (separate drawn lines from background)
        threshold = 250  # White background
        binary = (pixels < threshold).astype(np.uint8)
        
        # Find contours of the drawn path
        from scipy import ndimage
        
        # Detect edges
        edges_y = np.abs(np.diff(binary, axis=0))
        edges_x = np.abs(np.diff(binary, axis=1))
        
        # Get coordinates of drawn pixels
        y_coords, x_coords = np.where(binary > 0)
        
        if len(x_coords) < 10:
            # Not enough drawing data - return default values
            raise ValueError("Drawing too small or empty. Please draw a complete spiral/wave.")
        
        # Calculate drawing dimensions
        drawing_width = float(x_coords.max() - x_coords.min())
        drawing_height = float(y_coords.max() - y_coords.min())
        
        # Analyze path smoothness by looking at pixel transitions
        # Sort points roughly by distance from start (simplified path following)
        points = np.column_stack((x_coords, y_coords))
        
        # Sample points along the path (to reduce noise)
        num_samples = min(len(points), 500)
        sample_indices = np.linspace(0, len(points)-1, num_samples, dtype=int)
        sampled_points = points[sample_indices]
        
        # Calculate velocities (pixel distance between consecutive points)
        diffs = np.diff(sampled_points, axis=0)
        distances = np.sqrt((diffs**2).sum(axis=1))
        velocities = distances  # In pixels per step
        
        # Calculate accelerations
        accelerations = np.diff(velocities)
        
        # Calculate jerk (rate of change of acceleration)
        jerks = np.diff(accelerations)
        
        # Analyze line thickness variation (indicates tremor)
        # Count pixels in small windows along the path
        line_thickness_variations = []
        window_size = 20
        for i in range(0, len(sampled_points) - window_size, window_size):
            window_points = sampled_points[i:i+window_size]
            x_range = (int(window_points[:, 0].min()), int(window_points[:, 0].max()))
            y_range = (int(window_points[:, 1].min()), int(window_points[:, 1].max()))
            
            x_range = (max(0, x_range[0]), min(binary.shape[1], x_range[1]+1))
            y_range = (max(0, y_range[0]), min(binary.shape[0], y_range[1]+1))
            
            if x_range[1] > x_range[0] and y_range[1] > y_range[0]:
                window_pixels = binary[y_range[0]:y_range[1], x_range[0]:x_range[1]]
                thickness = window_pixels.sum()
                line_thickness_variations.append(thickness)
        
        # Estimate pressure from line thickness (darker/thicker = more pressure)
        line_thickness_array = np.array(line_thickness_variations) if line_thickness_variations else np.array([1.0])
        mean_pressure = float(np.mean(line_thickness_array) / 100.0)  # Normalize
        std_pressure = float(np.std(line_thickness_array) / 100.0)
        
        # Create features dict with meaningful measurements
        features = {
            'drawing_width': drawing_width,
            'drawing_height': drawing_height,
            'mean_velocity': float(np.mean(velocities)) if len(velocities) > 0 else 0.0,
            'std_velocity': float(np.std(velocities)) if len(velocities) > 0 else 0.0,
            'mean_acceleration': float(np.mean(np.abs(accelerations))) if len(accelerations) > 0 else 0.0,
            'std_acceleration': float(np.std(accelerations)) if len(accelerations) > 0 else 0.0,
            'mean_jerk': float(np.mean(np.abs(jerks))) if len(jerks) > 0 else 0.0,
            'std_jerk': float(np.std(jerks)) if len(jerks) > 0 else 0.0,
            'mean_pressure': mean_pressure,
            'std_pressure': std_pressure
        }
        
        return features
    
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(ve)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Image processing failed: {str(e)}"
        )

# --- Main API Endpoint ---

@router.post("/drawing")
async def perform_drawing_test(
    subject_id: str = Form(...),
    drawing_type: str = Form(...),  # 'spiral' or 'wave'
    drawing_data: str = Form(None),  # CSV data from canvas
    image_file: UploadFile = File(None),  # Or uploaded image
    drawing_file: UploadFile = File(None),  # Alternative name for uploaded image
    condition_id: str = Form(None),
    auth_user_id: str = Depends(get_current_user_id),
    supabase: Client = Depends(get_supabase_client)
):
    """
    Drawing test for Parkinson's detection.
    Accepts either CSV drawing data or an image file.
    """
    if not model:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, 
            detail="Model is not loaded. Check server startup logs.")

    # Validate input - accept either image_file or drawing_file
    upload_file = image_file or drawing_file
    if not drawing_data and not upload_file:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either drawing_data or an image file must be provided."
        )

    # --- AUTHORIZATION (OWNERSHIP CHECK) ---
    try:
        response = supabase.table("subjects").select("account_owner_id").eq(
            "id", subject_id).maybe_single().execute()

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

    # --- PROCESS DRAWING AND MAKE PREDICTION ---
    test_id = str(uuid.uuid4())
    try:
        # Extract features based on input type
        if drawing_data:
            features_dict = extract_features_from_drawing_data(drawing_data)
            input_type = "canvas_data"
        else:
            upload_file = image_file or drawing_file
            image_bytes = await upload_file.read()
            features_dict = extract_features_from_image(image_bytes)
            input_type = "image_file"
        
        # Prepare features for prediction
        features_df = pd.DataFrame([features_dict])
        features_for_prediction = features_df[FEATURE_ORDER]
        
        # Make prediction
        prediction_prob = model.predict_proba(features_for_prediction)[0][1]
        prediction_class = 1 if prediction_prob >= 0.5 else 0
        prediction_label = "Parkinson's Detected" if prediction_class == 1 else "Healthy"
        confidence_score = prediction_prob if prediction_class == 1 else 1.0 - prediction_prob

        # Prepare data for database
        db_record = {
            "id": test_id,
            "subject_id": subject_id,
            "condition_id": condition_id,
            "pattern": drawing_type,
            "input_type": input_type,
            "prediction_label": prediction_label,
            "confidence_score": float(confidence_score),
            "probability_parkinsons": float(prediction_prob),
            "features": features_dict,
            "recorded_at": datetime.now(timezone.utc).isoformat()
        }

        # Insert into database
        # Map to the correct schema expected by parkinsons_drawing_tests table
        db_record_parkinsons = {
            "id": test_id,
            "subject_id": subject_id,
            "condition_id": condition_id,
            "prediction_label": prediction_label,
            "drawing_analysis_score": float(confidence_score * 100),  # Convert to percentage
            "tremor_frequency_hz": features_dict.get('std_jerk'),
            "tremor_amplitude": features_dict.get('std_velocity'),
            "raw_sensor_data": features_dict,  # Store features as sensor data
            "recorded_at": datetime.now(timezone.utc).isoformat()
        }
        
        supabase.table("parkinsons_drawing_tests").insert(db_record_parkinsons).execute()

        return {
            "test_id": test_id,
            "prediction": prediction_label,
            "probability_parkinsons": float(prediction_prob),
            "confidence_score": float(confidence_score),
            "threshold": 0.5,
            "metrics": {
                "pattern": drawing_type,
                "input_type": input_type,
                "drawing_dimensions": {
                    "width": features_dict['drawing_width'],
                    "height": features_dict['drawing_height']
                }
            }
        }
    except Exception as e:
        traceback.print_exc()
        if not isinstance(e, HTTPException):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
                detail=f"An internal error occurred: {str(e)}")
        raise
