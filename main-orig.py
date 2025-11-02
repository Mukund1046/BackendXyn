# ==============================================================================
# All-in-One FastAPI Application (V6.0.2 - Final, All Endpoints)
# ==============================================================================

import os
import json
from pathlib import Path
from uuid import uuid4
from datetime import datetime, date
from typing import Optional, List, Dict, Any
import io
import asyncio
import random

from fastapi import FastAPI, Depends, HTTPException, status, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, UUID4, Field
from supabase import create_client, Client
from dotenv import load_dotenv
from groq import Groq
from transformers import AutoTokenizer, AutoConfig, pipeline
from optimum.onnxruntime import ORTModelForSequenceClassification  # pyright: ignore[reportMissingImports]
import fitz
from PIL import Image
import pytesseract
import nltk

from game_library import GAME_CATALOG, GameConcept

# --- Configuration ---
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)

# --- GLOBAL MODEL & CLIENT VARIABLES ---
screener_pipe = None
groq_client: Optional[Groq] = None

CRISIS_KEYWORDS = [
    'suicide', 'kill myself', 'end my life', 'hopeless', 'ending it all',
    'no reason to live', 'self-harm', 'want to die', 'can\'t go on','death'
]
LABEL_MAP = { "LABEL_0": "Anxiety", "LABEL_1": "Autism", "LABEL_2": "Bipolar Disorder", "LABEL_3": "BPD", "LABEL_4": "Depression", "LABEL_5": "PTSD", "LABEL_6": "Schizophrenia", "LABEL_7": "ADHD", "LABEL_8": "Stress" }
GROQ_MODEL_NAME = os.environ.get("GROQ_MODEL_NAME", "openai/gpt-oss-20b")

# --- Pydantic Schemas (Complete) ---
class GameMechanicsDetail(BaseModel):
    step_number: int
    instruction: str
    duration_seconds: Optional[int] = None

class SymptomLog(BaseModel):
    symptom_text: str

class ConcernScore(BaseModel): 
    label: str
    score: float

class GameAnalysisResponse(BaseModel): 
    game_suggestions: List[GameConcept]
    detected_concerns: List[str]
    all_scores: List[ConcernScore]

class SymptomAnalysisResponse(BaseModel):
    detected_concerns: List[str]
    all_scores: List[ConcernScore]

class DocumentText(BaseModel): 
    text: str
    
class ChatMessage(BaseModel): 
    role: str
    content: str
    
class MedicalChatRequest(BaseModel): 
    message: str
    history: Optional[List[ChatMessage]] = None
    
class StructuredChatOption(BaseModel):
    name: str
    details: str

class StructuredChatPayload(BaseModel):
    title: str
    summary: str
    options: List[StructuredChatOption]

class MedicalChatResponse(BaseModel):
    response_type: str = "text"
    text_content: Optional[str] = None
    structured_content: Optional[StructuredChatPayload] = None
    extracted_info: Optional[Dict[str, Any]] = None

class KnownConditionInput(BaseModel):
    condition: str

class DailyCheckIn(BaseModel):
    user_id: str
    mood_rating: int = Field(..., ge=1, le=10)
    symptom_summary: Optional[str] = None

class GameSessionCreate(BaseModel):
    game_type: str

class GamePerformance(BaseModel):
    session_id: UUID4
    score: int
    completion_time: float
    difficulty_level: int
    accuracy_percentage: float
    mistakes_count: int

class ProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    age: Optional[int] = None

# --- Dependencies ---
def get_supabase_client() -> Client:
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not key:
        raise HTTPException(status_code=503, detail="Database service not configured.")
    return create_client(url, key)

async def get_current_user_id() -> str:
    return "cd2508c0-69ff-4029-aef5-07741cfdaefa" # WARNING: For development only

# --- AI Service Helper Functions ---
async def extract_entities_with_groq(message: str) -> Optional[Dict[str, Any]]:
    if not groq_client: return None
    prompt = f'Extract medical entities (medications, conditions) from: "{message}". Respond in JSON with keys "medications" and "conditions".'
    schema = {"type": "object", "properties": {"medications": {"type": "array", "items": {"type": "string"}}, "conditions": {"type": "array", "items": {"type": "string"}}}, "required": ["medications", "conditions"]}
    try:
        completion = await asyncio.to_thread(
            groq_client.chat.completions.create, messages=[{"role": "user", "content": prompt}], model=GROQ_MODEL_NAME, response_format={"type": "json_object", "schema": schema})
        return json.loads(completion.choices[0].message.content)
    except Exception as e:
        print(f"Groq entity extraction failed: {e}")
        return None

async def generate_chat_response_with_groq(message: str, history: Optional[List[ChatMessage]] = None) -> str:
    if not groq_client: raise HTTPException(status_code=503, detail="AI service unavailable.")
    messages = [{"role": msg.role, "content": msg.content} for msg in history] if history else []
    messages.append({"role": "user", "content": message})
    system_prompt = "You are a helpful AI assistant."
    try:
        completion = await asyncio.to_thread(groq_client.chat.completions.create, messages=[{"role": "system", "content": system_prompt}] + messages, model=GROQ_MODEL_NAME)
        return completion.choices[0].message.content
    except Exception as e:
        print(f"Groq chat generation failed: {e}")
        return "I am having trouble connecting to my services right now."

async def generate_structured_stress_response_with_groq(message: str) -> Optional[StructuredChatPayload]:
    if not groq_client: raise HTTPException(status_code=503, detail="AI service unavailable.")
    prompt = f"Based on the user's message about stress: '{message}', provide a structured response with a title, summary, and 3-4 stress management techniques with 'name' and 'details'."
    schema = StructuredChatPayload.model_json_schema()
    try:
        completion = await asyncio.to_thread(groq_client.chat.completions.create, messages=[{"role": "user", "content": prompt}], model=GROQ_MODEL_NAME, response_format={"type": "json_object", "schema": schema})
        return StructuredChatPayload(**json.loads(completion.choices[0].message.content))
    except Exception as e:
        print(f"Groq structured response failed: {e}")
        return None

# --- FastAPI App ---
app = FastAPI(title="Cognitive Health App API - Fast Library Version", version="6.0.2")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
async def startup_event():
    global screener_pipe, groq_client
    print("--- Starting up Application (Fast Version) ---")
    try:
        groq_client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
        print("✅ Groq client initialized.")
    except Exception as e: print(f"❌ Could not initialize Groq client: {e}")

    onnx_path = "./onnx_production_model"
    print(f"[*] Loading screener model...")
    try:
        config = AutoConfig.from_pretrained(onnx_path)
        onnx_model = ORTModelForSequenceClassification.from_pretrained(onnx_path)
        tokenizer = AutoTokenizer.from_pretrained(onnx_path)
        screener_pipe = pipeline("text-classification", model=onnx_model, tokenizer=tokenizer, top_k=None, config=config)
        print("✅ ONNX screener model loaded.")
    except Exception as e: print(f"❌ ERROR: Could not load ONNX screener model: {e}")

    print("[*] Downloading NLTK models...")
    try:
        nltk.download('punkt', quiet=True)
        nltk.download('averaged_perceptron_tagger', quiet=True)
        print("✅ NLTK models downloaded.")
    except Exception as e: print(f"❌ Could not download NLTK models: {e}")
    print("--- Startup complete ---")
    
# --- API Endpoints ---
@app.get("/", tags=["Root"])
def read_root():
    return {"message": "Welcome to the Cognitive Health App API (V6.0.2)"}

@app.post("/analysis/symptom-check", tags=["Analysis"], response_model=SymptomAnalysisResponse)
async def analyze_symptoms(symptom_log: SymptomLog):
    if not symptom_log.symptom_text:
        raise HTTPException(status_code=400, detail="Symptom text cannot be empty.")
    if screener_pipe is None:
        raise HTTPException(status_code=503, detail="Analysis model not available.")
        
    user_text = symptom_log.symptom_text
    if any(keyword in user_text.lower() for keyword in CRISIS_KEYWORDS):
        raise HTTPException(status_code=400, detail="Crisis keywords detected. Please seek immediate professional support.")

    predictions = await asyncio.to_thread(screener_pipe, user_text)
    all_scores_data = sorted(
        [{"label": LABEL_MAP.get(p['label'], p['label']), "score": round(p['score'] * 100, 2)} for p in predictions[0]],
        key=lambda x: x['score'],
        reverse=True
    )
    detected_concerns = [p['label'] for p in all_scores_data[:3] if p['score'] > 20]

    return SymptomAnalysisResponse(
        detected_concerns=detected_concerns,
        all_scores=all_scores_data
    )

@app.post("/games/generate-suggestions", tags=["Game Generation"], response_model=GameAnalysisResponse)
async def generate_game_suggestions(symptom_log: SymptomLog):
    if not symptom_log.symptom_text: raise HTTPException(status_code=400, detail="Symptom text cannot be empty.")
    if screener_pipe is None: raise HTTPException(status_code=503, detail="Screener model not available.")
    
    user_text = symptom_log.symptom_text
    if any(keyword in user_text.lower() for keyword in CRISIS_KEYWORDS):
        raise HTTPException(status_code=400, detail="Crisis keywords detected. Seek professional support.")

    predictions = await asyncio.to_thread(screener_pipe, user_text)
    all_scores_data = sorted(
        [{"label": LABEL_MAP.get(p['label'], p['label']), "score": round(p['score'] * 100, 2)} for p in predictions[0]],
        key=lambda x: x['score'],
        reverse=True
    )
    detected_concerns = [p['label'] for p in all_scores_data[:3] if p['score'] > 20]

    suggested_games = []
    game_titles = set()
    if detected_concerns:
        for concern in detected_concerns:
            if concern in GAME_CATALOG:
                game_to_add = random.choice(GAME_CATALOG[concern])
                if game_to_add.title not in game_titles:
                    suggested_games.append(game_to_add)
                    game_titles.add(game_to_add.title)
    
    while len(suggested_games) < 3 and GAME_CATALOG.get("General"):
        game_to_add = random.choice(GAME_CATALOG["General"])
        if game_to_add.title not in game_titles:
            suggested_games.append(game_to_add)
            game_titles.add(game_to_add.title)

    return GameAnalysisResponse(
        game_suggestions=suggested_games,
        detected_concerns=detected_concerns,
        all_scores=all_scores_data
    )

@app.post("/documents/parse", tags=["Documents"], response_model=DocumentText)
async def parse_document(file: UploadFile = File(...)):
    content = await file.read()
    text = ""
    try:
        if file.content_type == "application/pdf":
            with fitz.open(stream=content, filetype="pdf") as pdf_doc:
                for page in pdf_doc:
                    text += page.get_text()
        elif file.content_type and file.content_type.startswith("image/"):
            text = pytesseract.image_to_string(Image.open(io.BytesIO(content)))
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported file type: {file.content_type}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")
    
    if not text.strip():
        raise HTTPException(status_code=400, detail="Could not extract text from document.")
    
    return DocumentText(text=text)

@app.post("/documents/extract-keywords", tags=["Documents"])
async def extract_keywords_from_document(document: DocumentText):
    try:
        words = nltk.word_tokenize(document.text)
        tagged_words = nltk.pos_tag(words)
        keywords = [word for word, tag in tagged_words if tag.startswith('NN')]
        unique_keywords = list(dict.fromkeys(keywords))[:10]
        return {"keywords": unique_keywords}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error extracting keywords: {str(e)}")

@app.post("/chat/medical-guidance", tags=["Medical Chat"], response_model=MedicalChatResponse)
async def medical_chat_guidance(request: MedicalChatRequest):
    if not request.message.strip(): raise HTTPException(status_code=400, detail="Message cannot be empty.")
    
    stress_keywords = ['stress', 'anxious', 'overwhelmed', 'panicking', 'worried']
    if any(keyword in request.message.lower() for keyword in stress_keywords):
        structured_payload = await generate_structured_stress_response_with_groq(request.message)
        if not structured_payload: raise HTTPException(status_code=500, detail="Failed to generate structured response.")
        return MedicalChatResponse(response_type="structured", structured_content=structured_payload)
    
    response_content, extracted_info = await asyncio.gather(
        generate_chat_response_with_groq(request.message, request.history),
        extract_entities_with_groq(request.message)
    )
    if not response_content: raise HTTPException(status_code=500, detail="Failed to generate chat response.")
    return MedicalChatResponse(response_type="text", text_content=response_content, extracted_info=extracted_info)

# --- All Remaining Endpoints ---

@app.post("/checkin", tags=["User Data"])
async def add_daily_check_in(check_in_data: DailyCheckIn, supabase: Client = Depends(get_supabase_client)):
    try:
        supabase.table('daily_check_ins').insert(check_in_data.model_dump()).execute()
        return {"message": "Daily check-in recorded successfully."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.post("/games/save-suggestion", tags=["Games"])
async def save_chosen_game(chosen_game: GameConcept, supabase: Client = Depends(get_supabase_client), user_id: str = Depends(get_current_user_id)):
    try:
        new_game_id = str(uuid4())
        game_data = chosen_game.model_dump()
        game_data['game_mechanics'] = json.dumps(game_data['mechanics_list'])
        del game_data['mechanics_list'] 
        game_data['game_id'] = new_game_id
        supabase.table("games").insert(game_data).execute()
        return {"message": "Game saved successfully.", "game_id": new_game_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error while saving game: {str(e)}")
        
@app.post("/games/start_session", tags=["Games"])
async def start_game_session(session_data: GameSessionCreate, supabase: Client = Depends(get_supabase_client), user_id: str = Depends(get_current_user_id)):
    try:
        game_id = session_data.game_type
        game_record = supabase.table("games").select("title, game_mechanics").eq("game_id", game_id).single().execute()
        if not game_record.data:
            raise HTTPException(status_code=404, detail=f"Game with id {game_id} not found.")
        snapshot = {"title": game_record.data.get("title"), "game_mechanics": json.loads(game_record.data.get("game_mechanics", "[]"))}
        session_id = str(uuid4())
        supabase.table("game_sessions").insert({"id": session_id, "user_id": user_id, "game_type": game_id, "status": "in_progress", "initial_game_data": snapshot}).execute()
        return {"session_id": session_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error during session start: {str(e)}")

@app.post("/games/end_session", tags=["Games"])
async def end_game_session(performance: GamePerformance, supabase: Client = Depends(get_supabase_client), user_id: str = Depends(get_current_user_id)):
    try:
        session_id = str(performance.session_id)
        session = supabase.table("game_sessions").update({"status": "completed", "final_score": performance.score}).eq("id", session_id).execute()
        if not session.data:
            raise HTTPException(status_code=404, detail="Session ID not found.")
        game_type = session.data[0]['game_type']
        performance_data = performance.model_dump()
        performance_data.update({"performance_id": str(uuid4()), "user_id": user_id, "session_id": session_id, "game_type": game_type, "created_at": datetime.now().isoformat()})
        supabase.table("game_performance").insert(performance_data).execute()
        return {"message": "Game session completed."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error during session end: {str(e)}")

@app.get("/games/performance/{game_id}", tags=["Games"])
async def get_performance_data(
    game_id: str, 
    supabase: Client = Depends(get_supabase_client), 
    user_id: str = Depends(get_current_user_id)
):
    try:
        perf = supabase.table("game_performance").select("score, created_at").eq("user_id", user_id).eq("game_type", game_id).order("created_at", desc=False).execute()
        return perf.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.put("/profile/me", status_code=status.HTTP_200_OK, tags=["Profile"])
async def update_my_profile(profile_data: ProfileUpdate, supabase: Client = Depends(get_supabase_client), user_id: str = Depends(get_current_user_id)):
    update_data = profile_data.model_dump(exclude_unset=True)
    if not update_data: raise HTTPException(status_code=400, detail="No update data provided.")
    try:
        supabase.table("user_profiles").update(update_data).eq("id", user_id).execute()
        return {"message": "Profile updated successfully."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



