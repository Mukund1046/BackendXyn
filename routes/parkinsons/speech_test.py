# routes/parkinsons/speech_test.py

import joblib
import pandas as pd
import tempfile
import os
import io
import uuid
import numpy as np
import librosa
import tensorflow as tf
from datetime import datetime, timezone
from fastapi import APIRouter, UploadFile, File, HTTPException, Form, Depends, status
from pydub import AudioSegment
import parselmouth
from tensorflow.keras.preprocessing.sequence import pad_sequences
from parselmouth.praat import call
from supabase import Client
from pathlib import Path
import traceback

# Setup FFmpeg for pydub
try:
    from imageio_ffmpeg import get_ffmpeg_exe
    ffmpeg_path = get_ffmpeg_exe()
    AudioSegment.ffmpeg = ffmpeg_path
    AudioSegment.converter = ffmpeg_path
    AudioSegment.ffprobe = ffmpeg_path
    print(f"✅ Using imageio-ffmpeg for audio processing: {ffmpeg_path}")
except ImportError:
    print("⚠️ imageio-ffmpeg not found. Install with: pip install imageio-ffmpeg")
    print("⚠️ Or install FFmpeg system-wide: choco install ffmpeg")

# Import dependencies (avoiding circular import with main.py)
from .dependencies import get_supabase_client, get_current_user_id

router = APIRouter(
    prefix="/parkinsons/tests",
    tags=["Parkinson's Tests"]
)

# --- Model Loading ---
MODEL_PATH = Path(__file__).parent.parent.parent / "models/parkinsons/final_bidi_lstm_model.keras"
SCALER_PATH = Path(__file__).parent.parent.parent / "models/parkinsons/final_data_scaler.joblib"

# Model parameters (must match training)
OPTIMAL_THRESHOLD = 0.65
WINDOW_SIZE_S = 2.0
HOP_SIZE_S = 1.0
MAX_LEN = 40

try:
    model = tf.keras.models.load_model(MODEL_PATH)
    # NOTE: The scaler at SCALER_PATH expects 5 features, but we extract 34
    # For now, we'll use StandardScaler or no scaling (LSTM models often work without normalization)
    # Try to load the scaler, but if it doesn't match feature count, we'll skip it
    try:
        scaler = joblib.load(SCALER_PATH)
        print(f"✅ Speech test scaler loaded (expects {scaler.n_features_in_} features)")
    except Exception as e:
        print(f"⚠️ Could not load scaler: {e}")
        scaler = None
    print("✅ Speech test LSTM model loaded successfully.")
except FileNotFoundError:
    print(f"❌ Error: Speech test model not found.")
    model = None
    scaler = None

# --- Audio Processing Helper Function ---

def process_audio_file(uploaded_file: UploadFile) -> str:
    """Convert uploaded audio to WAV format - simplified to match working connected_speech.py"""
    temp_original_path = None
    temp_wav_path = None
    
    try:
        # Step 1: Save uploaded file to disk first
        with tempfile.NamedTemporaryFile(delete=False, suffix=f"_{uploaded_file.filename}") as temp_file:
            temp_original_path = temp_file.name
            temp_file.write(uploaded_file.file.read())
        
        # Step 2: Convert to WAV using pydub
        temp_wav_path = os.path.join(tempfile.gettempdir(), f"{uuid.uuid4()}.wav")
        audio = AudioSegment.from_file(temp_original_path)
        audio.export(temp_wav_path, format="wav")
        
        return temp_wav_path
                
    except Exception as e:
        traceback.print_exc()
        
        # Cleanup on error
        if temp_wav_path and os.path.exists(temp_wav_path):
            try:
                os.unlink(temp_wav_path)
            except:
                pass
                
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process audio file: {str(e)}"
        )
    finally:
        # Always cleanup original temp file
        if temp_original_path and os.path.exists(temp_original_path):
            try:
                os.unlink(temp_original_path)
            except:
                pass

# --- Feature Extraction Functions ---

def extract_acoustic_features_for_window(y_window, sr):
    """Extract acoustic features from audio window
    
    NOTE: The LSTM model expects exactly 5 features:
    [jitter, shimmer, HNR, F0 mean, F0 std]
    
    The model architecture is: input_shape=(None, 5) 
    NOT 34 features as previously implemented.
    """
    try:
        sound = parselmouth.Sound(y_window, sampling_frequency=sr)
        point_process = call(sound, "To PointProcess (periodic, cc)", 75, 600)

        # Extract the 5 key features that the LSTM model expects
        try:
            local_jitter = call(point_process, "Get jitter (local)", 0, 0, 0.0001, 0.02, 1.3)
        except:
            local_jitter = 0

        try:
            local_shimmer = call([sound, point_process], "Get shimmer (local)", 0, 0, 0.0001, 0.02, 1.3, 1.6)
        except:
            local_shimmer = 0

        try:
            hnr = call(sound, "Get harmonics-to-noise ratio")
        except:
            hnr = 0

        pitch = call(sound, "To Pitch", 0.0, 75, 600)
        f0_mean = call(pitch, "Get mean", 0, 0, "hertz")
        f0_std = call(pitch, "Get standard deviation", 0, 0, "hertz")

        # Return ONLY the 5 features the model expects
        features = [
            local_jitter,
            local_shimmer,
            hnr,
            f0_mean,
            f0_std
        ]

        return np.array(features)

    except Exception as e:
        print(f"Feature extraction error: {e}")
        # Return zero features if extraction fails (5 features, not 34)
        return np.zeros(5)

def extract_sequential_features(audio_path: str):
    """Extract sequential features from audio file"""
    try:
        # Load audio
        y, sr = librosa.load(audio_path, sr=None)
        
        # Check if audio is too short
        audio_duration = len(y) / sr
        if audio_duration < WINDOW_SIZE_S:
            raise ValueError(f"Audio is too short ({audio_duration:.1f}s). Need at least {WINDOW_SIZE_S}s of speech.")
        
        # Calculate window parameters
        window_size = int(WINDOW_SIZE_S * sr)
        hop_size = int(HOP_SIZE_S * sr)
        
        # Extract features for each window
        features_list = []
        for start in range(0, len(y) - window_size + 1, hop_size):
            end = start + window_size
            y_window = y[start:end]
            window_features = extract_acoustic_features_for_window(y_window, sr)
            features_list.append(window_features)
        
        if not features_list:
            raise ValueError(f"No features extracted. Audio duration: {audio_duration:.1f}s, window size: {WINDOW_SIZE_S}s")
        
        return np.array(features_list)
    
    except ValueError as ve:
        error_msg = str(ve) if str(ve) else "ValueError occurred"
        print(f"[ERROR] ValueError in feature extraction: {error_msg}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_msg
        )
    except Exception as e:
        error_msg = str(e) if str(e) else f"{type(e).__name__} occurred"
        print(f"[ERROR] Feature extraction failed: {type(e).__name__}: {error_msg}")
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Feature extraction failed: {error_msg}"
        )

# --- Main API Endpoint ---

@router.post("/speech")
async def perform_speech_test(
    subject_id: str = Form(...),
    sentence: str = Form(...),
    condition_id: str = Form(None),
    audio_file: UploadFile = File(...),
    auth_user_id: str = Depends(get_current_user_id),
    supabase: Client = Depends(get_supabase_client)
):
    """
    Speech test for Parkinson's detection using connected speech audio.
    Uses LSTM model for sequential analysis.
    """
    if not model or not scaler:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, 
            detail="Model is not loaded. Check server startup logs.")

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

    # --- PROCESS AUDIO AND MAKE PREDICTION ---
    temp_audio_path = None
    test_id = str(uuid.uuid4())
    try:
        print(f"[DEBUG] Processing audio file: {audio_file.filename}")
        temp_audio_path = process_audio_file(audio_file)
        print(f"[DEBUG] Audio saved to: {temp_audio_path}")
        
        # Extract sequential features
        print(f"[DEBUG] Extracting features from audio...")
        features = extract_sequential_features(temp_audio_path)
        print(f"[DEBUG] Features extracted: shape {features.shape}")
        
        # Scale features (if scaler is available and matches feature count)
        num_windows = features.shape[0]
        num_features = features.shape[1]
        
        if scaler is not None and hasattr(scaler, 'n_features_in_') and scaler.n_features_in_ == num_features:
            # Scaler matches - use it
            features_flat = features.reshape(-1, num_features)
            features_scaled = scaler.transform(features_flat)
            features_scaled = features_scaled.reshape(num_windows, num_features)
            print(f"[DEBUG] Features scaled using loaded scaler")
        else:
            # Scaler doesn't match or not available - use simple standardization
            # Many LSTM models work well without scaling, or with simple mean/std normalization
            print(f"[DEBUG] Scaler mismatch (expected {scaler.n_features_in_ if scaler else 'N/A'} features, got {num_features})")
            print(f"[DEBUG] Using simple standardization instead")
            features_scaled = (features - features.mean(axis=0)) / (features.std(axis=0) + 1e-8)
            # If all values are same (std=0), just use the original features
            features_scaled = np.where(np.isnan(features_scaled), features, features_scaled)
        
        # Pad sequences
        features_padded = pad_sequences(
            [features_scaled], 
            maxlen=MAX_LEN, 
            dtype='float32', 
            padding='post', 
            truncating='post'
        )
        
        # Make prediction
        prediction_prob = model.predict(features_padded, verbose=0)[0][0]
        prediction_class = 1 if prediction_prob >= OPTIMAL_THRESHOLD else 0
        prediction_label = "Parkinson's Detected" if prediction_class == 1 else "Healthy"
        confidence_score = prediction_prob if prediction_class == 1 else 1.0 - prediction_prob

        # Prepare metrics
        metrics = {
            "num_windows": int(num_windows),
            "sentence": sentence,
            "audio_duration_seconds": float(librosa.get_duration(path=temp_audio_path)),
        }

        # Prepare data for database (matching schema columns)
        # Store sentence and metrics in features JSONB
        features_data = {
            "sentence": sentence,
            "num_windows": int(num_windows),
            "audio_duration_seconds": float(librosa.get_duration(path=temp_audio_path))
        }
        
        db_record = {
            "id": test_id,
            "subject_id": subject_id,
            "condition_id": condition_id,
            "prediction_label": prediction_label,
            "confidence_score": float(confidence_score),
            "probability_parkinsons": float(prediction_prob),
            "features": features_data,  # Store as JSONB
            "audio_file_name": audio_file.filename,
            "recorded_at": datetime.now(timezone.utc).isoformat()
        }

        # Insert into database
        supabase.table("parkinsons_speech_tests").insert(db_record).execute()

        return {
            "test_id": test_id,
            "prediction": prediction_label,
            "probability_parkinsons": float(prediction_prob),
            "confidence_score": float(confidence_score),
            "threshold": OPTIMAL_THRESHOLD,
            "metrics": metrics
        }
    except HTTPException as he:
        # Re-raise HTTP exceptions as-is
        print(f"[ERROR] HTTPException caught: {he.status_code} - {he.detail}")
        raise
    except Exception as e:
        # Catch all other exceptions
        print(f"[ERROR] Unexpected exception: {type(e).__name__}: {str(e)}")
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail=f"An internal error occurred: {type(e).__name__}: {str(e) if str(e) else 'Unknown error'}"
        )
    finally:
        if temp_audio_path and os.path.exists(temp_audio_path):
            os.unlink(temp_audio_path)
