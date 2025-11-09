# routes/parkinsons/vowel_test.py

import joblib
import pandas as pd
import tempfile
import os
import io
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, UploadFile, File, HTTPException, Form, Depends, status
from pydub import AudioSegment
import parselmouth
from parselmouth.praat import call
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
MODEL_PATH = Path(__file__).parent.parent.parent / "models/parkinsons/final_xgboost_model.pkl"
FEATURES_PATH = Path(__file__).parent.parent.parent / "models/parkinsons/final_parkinsons_features.list"
PREDICTION_THRESHOLD = 0.5

try:
    model = joblib.load(MODEL_PATH)
    feature_list = joblib.load(FEATURES_PATH)
    print("✅ Vowel test model and feature list loaded successfully.")
except FileNotFoundError:
    print(f"❌ Error: Vowel test model or features not found.")
    model = None
    feature_list = None

# --- Audio Processing Helper Function ---

def process_audio_file(uploaded_file: UploadFile) -> str:
    try:
        file_content = uploaded_file.file.read()
        
        # Check if it's already a WAV file - save directly without conversion
        if uploaded_file.filename.lower().endswith('.wav'):
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_wav_file:
                temp_wav_file.write(file_content)
                return temp_wav_file.name
        
        # For other formats, try to convert using pydub (requires ffmpeg)
        try:
            audio = AudioSegment.from_file(io.BytesIO(file_content))
            audio = audio.set_channels(1).set_frame_rate(44100)
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_wav_file:
                audio.export(temp_wav_file.name, format="wav")
                return temp_wav_file.name
        except Exception as conv_error:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
                detail=f"Audio conversion failed. Please install ffmpeg or upload WAV files directly. Error: {str(conv_error)}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail=f"Error processing audio file: {str(e)}")

# --- Feature Extraction Function ---

def extract_features_from_audio(audio_path: str) -> dict:
    sound = parselmouth.Sound(audio_path)
    pitch = call(sound, "To Pitch", 0.0, 75, 600)
    pulses = call([sound, pitch], "To PointProcess (cc)")

    try:
        local_jitter = call(pulses, "Get jitter (local)", 0, 0, 0.0001, 0.02, 1.3)
        local_absolute_jitter = call(pulses, "Get jitter (local, absolute)", 0, 0, 0.0001, 0.02, 1.3)
        rap_jitter = call(pulses, "Get jitter (rap)", 0, 0, 0.0001, 0.02, 1.3)
        ppq5_jitter = call(pulses, "Get jitter (ppq5)", 0, 0, 0.0001, 0.02, 1.3)
        ddp_jitter = call(pulses, "Get jitter (ddp)", 0, 0, 0.0001, 0.02, 1.3)
        local_shimmer = call([sound, pulses], "Get shimmer (local)", 0, 0, 0.0001, 0.02, 1.3, 1.6)
        local_db_shimmer = call([sound, pulses], "Get shimmer (local_dB)", 0, 0, 0.0001, 0.02, 1.3, 1.6)
        apq3_shimmer = call([sound, pulses], "Get shimmer (apq3)", 0, 0, 0.0001, 0.02, 1.3, 1.6)
        apq5_shimmer = call([sound, pulses], "Get shimmer (apq5)", 0, 0, 0.0001, 0.02, 1.3, 1.6)
        apq11_shimmer = call([sound, pulses], "Get shimmer (apq11)", 0, 0, 0.0001, 0.02, 1.3, 1.6)
        dda_shimmer = call([sound, pulses], "Get shimmer (dda)", 0, 0, 0.0001, 0.02, 1.3, 1.6)
    except parselmouth.PraatError:
        print("Warning: Jitter or Shimmer calculation failed. Defaulting all to 0.")
        local_jitter, local_absolute_jitter, rap_jitter, ppq5_jitter, ddp_jitter = 0, 0, 0, 0, 0
        local_shimmer, local_db_shimmer, apq3_shimmer, apq5_shimmer, apq11_shimmer, dda_shimmer = 0, 0, 0, 0, 0, 0

    harmonics = call(sound, "To Harmonicity (cc)", 0.01, 75, 0.1, 1.0)
    hnr = call(harmonics, "Get mean", 0, 0)

    try:
        nhr = call([sound, pitch], "Get noise-to-harmonics ratio", 0.1, 0.2, 1.3, 2.0, 0.03, 0.45)
    except parselmouth.PraatError:
        print("Warning: NHR calculation failed. Defaulting to 0.")
        nhr = 0

    point_process = call(sound, "To PointProcess (periodic, cc)", 75, 600)

    try:
        rpde = call(point_process, "Get Rpde", 10, 2, 0.001, 5)
    except parselmouth.PraatError:
        print("Warning: Rpde calculation failed. Defaulting to 0.")
        rpde = 0

    try:
        dfa = call(point_process, "Get Dfa", 1, 1, 0.5, 5, 0.001)
    except parselmouth.PraatError:
        print("Warning: Dfa calculation failed. Defaulting to 0.")
        dfa = 0

    f0_min = call(pitch, "Get minimum", 0, 0, "hertz", "Parabolic")
    f0_max = call(pitch, "Get maximum", 0, 0, "hertz", "Parabolic")
    f0_mean = call(pitch, "Get mean", 0, 0, "hertz")

    try:
        spread1, spread2, d2, ppe = call(sound, "Voice Analysis", 75.0, 500.0, 6, 0.03, 0.45, 0.1, 0.05)
    except parselmouth.PraatError:
        print("Warning: Voice Analysis failed. Defaulting all to 0.")
        spread1, spread2, d2, ppe = 0, 0, 0, 0

    features = {
        'MDVP:Fo(Hz)': f0_mean, 'MDVP:Fhi(Hz)': f0_max, 'MDVP:Flo(Hz)': f0_min,
        'MDVP:Jitter(%)': local_jitter * 100, 'MDVP:Jitter(Abs)': local_absolute_jitter,
        'MDVP:RAP': rap_jitter, 'MDVP:PPQ': ppq5_jitter, 'Jitter:DDP': ddp_jitter,
        'MDVP:Shimmer': local_shimmer, 'MDVP:Shimmer(dB)': local_db_shimmer,
        'Shimmer:APQ3': apq3_shimmer, 'Shimmer:APQ5': apq5_shimmer,
        'MDVP:APQ': apq11_shimmer, 'Shimmer:DDA': dda_shimmer, 'NHR': nhr, 'HNR': hnr,
        'RPDE': rpde, 'DFA': dfa, 'spread1': spread1, 'spread2': spread2, 'D2': d2, 'PPE': ppe
    }
    return features

# --- Main API Endpoint ---

@router.post("/vowel")
async def perform_vowel_test(
    subject_id: str = Form(...),
    condition_id: str = Form(None),
    audio_file: UploadFile = File(...),
    auth_user_id: str = Depends(get_current_user_id),
    supabase: Client = Depends(get_supabase_client)
):
    """
    Vowel test for Parkinson's detection using sustained vowel audio.
    Extracts acoustic features and predicts using XGBoost model.
    """
    if not model or not feature_list:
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
        temp_audio_path = process_audio_file(audio_file)
        features_dict = extract_features_from_audio(temp_audio_path)

        # Convert all feature values to float for JSON compatibility
        features_dict = {k: float(v) for k, v in features_dict.items()}

        features_df = pd.DataFrame([features_dict])
        features_for_prediction = features_df[feature_list]

        probabilities = model.predict_proba(features_for_prediction)
        positive_probability = probabilities[0, 1]
        prediction_class = 1 if positive_probability >= PREDICTION_THRESHOLD else 0
        prediction_label = "Parkinson's Detected" if prediction_class == 1 else "Healthy"
        confidence_score = positive_probability if prediction_class == 1 else 1.0 - positive_probability

        # Prepare data for database
        db_record = {
            "id": test_id,
            "subject_id": subject_id,
            "condition_id": condition_id,
            "prediction_label": prediction_label,
            "confidence_score": float(confidence_score),
            "probability_parkinsons": float(positive_probability),
            "vocal_features": features_dict,
            "audio_file_name": audio_file.filename,
            "recorded_at": datetime.now(timezone.utc).isoformat()
        }

        # Insert into database
        supabase.table("parkinsons_vowel_tests").insert(db_record).execute()

        return {
            "test_id": test_id,
            "prediction": prediction_label,
            "probability_parkinsons": float(positive_probability),
            "confidence_score": float(confidence_score),
            "threshold": PREDICTION_THRESHOLD
        }
    except Exception as e:
        traceback.print_exc()
        if not isinstance(e, HTTPException):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
                detail=f"An internal error occurred: {str(e)}")
        raise
    finally:
        if temp_audio_path and os.path.exists(temp_audio_path):
            os.unlink(temp_audio_path)
