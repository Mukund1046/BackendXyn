# ==============================================================================
# FINAL, UNABRIDGED BACKEND CODE (Version 6.0.7 - Improved Keywords)
# This file contains the complete, working code for ALL endpoints.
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
import tempfile
import os
from supabase import create_client, Client  # pyright: ignore[reportMissingImports]
from dotenv import load_dotenv  # pyright: ignore[reportMissingImports]
from groq import Groq  # pyright: ignore[reportMissingImports]
from transformers import AutoTokenizer, AutoConfig, pipeline  # pyright: ignore[reportMissingImports]
from optimum.onnxruntime import ORTModelForSequenceClassification
import nltk
# --- IMPORTS ADDED FOR BETTER KEYWORD EXTRACTION ---
from nltk.corpus import stopwords
from nltk import FreqDist
from docling.document_converter import DocumentConverter

from game_library import GAME_CATALOG, GameConcept

from fastapi import FastAPI, Depends, HTTPException, status, File, UploadFile  # pyright: ignore[reportMissingImports]
from fastapi.middleware.cors import CORSMiddleware  # pyright: ignore[reportMissingImports]
from pydantic import BaseModel, UUID4, Field
from typing import List, Optional
import json

# Define your health data schema
class Medication(BaseModel):
    name: str
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    prescribing_doctor: Optional[str] = None

class HealthCondition(BaseModel):
    condition_name: str
    diagnosis_date: Optional[str] = None
    severity: Optional[str] = None
    notes: Optional[str] = None

class LabResult(BaseModel):
    test_name: str
    value: str
    unit: Optional[str] = None
    reference_range: Optional[str] = None
    date: Optional[str] = None

class MedicalDocumentData(BaseModel):
    patient_name: Optional[str] = None
    date_of_birth: Optional[str] = None
    document_date: Optional[str] = None
    medications: List[Medication] = Field(default_factory=list)
    conditions: List[HealthCondition] = Field(default_factory=list)
    lab_results: List[LabResult] = Field(default_factory=list)
    insurance_info: Optional[dict] = None  # pyright: ignore[reportMissingImports]


# --- Configuration & Globals ---
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)
screener_pipe = None
groq_client: Optional[Groq] = None
CRISIS_KEYWORDS = ['suicide', 'kill myself', 'end my life', 'hopeless', 'ending it all', 'no reason to live', 'self-harm', 'want to die', "can't go on",'death']
LABEL_MAP = { "LABEL_0": "Anxiety", "LABEL_1": "Autism", "LABEL_2": "Bipolar Disorder", "LABEL_3": "BPD", "LABEL_4": "Depression", "LABEL_5": "PTSD", "LABEL_6": "Schizophrenia", "LABEL_7": "ADHD", "LABEL_8": "Stress" }
GROQ_MODEL_NAME = os.environ.get("GROQ_MODEL_NAME", "openai/gpt-oss-20b")

# --- Pydantic Schemas ---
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

# Import authentication middleware from auth.py
from auth import get_current_user, get_current_user_id

# Old hardcoded user ID removed - now using real JWT authentication

# --- Helper function for Dynamic Difficulty Adjustment (DDA) ---
async def adjust_difficulty_for_user(game: GameConcept, user_id: str, supabase: Client) -> GameConcept:
    try:
        last_performance_res = supabase.table("game_performance") \
            .select("score", "difficulty_level") \
            .eq("user_id", user_id) \
            .eq("game_type", game.game_type) \
            .order("created_at", desc=True) \
            .limit(1).single().execute()

        if last_performance_res.data:
            last_score = last_performance_res.data.get('score', 0)
            last_difficulty = last_performance_res.data.get('difficulty_level', game.difficulty)

            if last_score > 800 and last_difficulty < 5:
                game.difficulty = last_difficulty + 1
            elif last_score < 300 and last_difficulty > 1:
                game.difficulty = last_difficulty - 1
            else:
                game.difficulty = last_difficulty
    except Exception as e:
        print(f"Could not adjust difficulty: {e}")

    return game

# --- AI Service Helper Functions ---
async def extract_entities_with_groq(message: str) -> Optional[Dict[str, Any]]:
    if not groq_client: return None

    # Do not attempt to extract entities from very short, non-medical messages.
    if len(message.split()) < 3:
        return None

    prompt = f'''Extract medical entities (medications, conditions) from: "{message}". Respond in JSON with keys "medications" and "conditions". If no entities are found, return empty lists.'''
    try:
        completion = await asyncio.to_thread(
            groq_client.chat.completions.create,
            messages=[{"role": "user", "content": prompt}],
            model=GROQ_MODEL_NAME,
            response_format={"type": "json_object"}
        )
        return json.loads(completion.choices[0].message.content)
    except Exception as e:
        print(f"Groq entity extraction failed: {e}")
        return None

async def generate_chat_response_with_groq(message: str, history: Optional[List[ChatMessage]] = None) -> str:
    if not groq_client: 
        print("[!] Groq client not initialized")
        raise HTTPException(status_code=503, detail="AI service unavailable.")
    
    messages = [{"role": msg.role, "content": msg.content} for msg in history] if history else []
    messages.append({"role": "user", "content": message})
    system_prompt = "You are a helpful AI assistant specializing in Medicare and healthcare guidance."
    
    print(f"[*] Calling Groq API with model: {GROQ_MODEL_NAME}")
    print(f"[*] Message count: {len(messages) + 1}")
    
    try:
        completion = await asyncio.to_thread(
            groq_client.chat.completions.create, 
            messages=[{"role": "system", "content": system_prompt}] + messages, 
            model=GROQ_MODEL_NAME
        )
        response = completion.choices[0].message.content
        print(f"[✓] Groq API responded successfully")
        return response
    except Exception as e:
        print(f"[✗] Groq chat generation failed: {e}")
        print(f"[✗] Error type: {type(e).__name__}")
        import traceback
        traceback.print_exc()
        raise Exception(f"Groq API error: {str(e)}")

async def generate_structured_stress_response_with_groq(message: str) -> Optional[StructuredChatPayload]:
    if not groq_client: raise HTTPException(status_code=503, detail="AI service unavailable.")

    prompt = f"""
    Based on the user's message about stress: '{message}', provide a structured response.
    The JSON object must have three keys:
    1. 'title': A string (e.g., "Immediate Stress Relief Techniques").
    2. 'summary': A brief, encouraging string summary.
    3. 'options': A list of 3-4 objects.
    Each object in the 'options' list must have two keys:
    1. 'name': A string for the technique's name (e.g., "Box Breathing").
    2. 'details': A string explaining the technique.
    Respond in a valid JSON format.
    """

    try:
        completion = await asyncio.to_thread(
            groq_client.chat.completions.create,
            messages=[{"role": "user", "content": prompt}],
            model=GROQ_MODEL_NAME,
            response_format={"type": "json_object"}
        )
        response_data = json.loads(completion.choices[0].message.content)
        return StructuredChatPayload(**response_data)
    except Exception as e:
        print(f"Groq structured response failed with validation error: {e}")
        return None

# --- FastAPI App & Startup ---
app = FastAPI(title="Cognitive Health App API - DDA Enabled", version="6.0.7")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# Import and include games router
from routes.games import router as games_router
app.include_router(games_router)

# Import and include Parkinson's routers
from routes.parkinsons import subjects, health_conditions, vowel_test, speech_test, drawing_test, tapping_test
app.include_router(subjects.router, prefix="/api")
app.include_router(health_conditions.router, prefix="/api")
app.include_router(vowel_test.router, prefix="/api")
app.include_router(speech_test.router, prefix="/api")
app.include_router(drawing_test.router, prefix="/api")
app.include_router(tapping_test.router, prefix="/api")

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
        # --- NLTK MODEL ADDED FOR STOPWORDS ---
        nltk.download('stopwords', quiet=True)
        print("✅ NLTK models downloaded.")
    except Exception as e: print(f"❌ Could not download NLTK models: {e}")
    print("--- Startup complete ---")

# --- API Endpoints ---
@app.get("/", tags=["Root"])
def read_root():
    return {"message": "Welcome to the Cognitive Health App API (V6.0.7 - Debugged)"}

@app.post("/analysis/symptom-check", tags=["Analysis"], response_model=SymptomAnalysisResponse)
async def analyze_symptoms(symptom_log: SymptomLog):
    if not symptom_log.symptom_text: raise HTTPException(status_code=400, detail="Symptom text cannot be empty.")
    if screener_pipe is None: raise HTTPException(status_code=503, detail="Analysis model not available.")
    user_text = symptom_log.symptom_text
    if any(keyword in user_text.lower() for keyword in CRISIS_KEYWORDS): raise HTTPException(status_code=400, detail="Crisis keywords detected.")
    predictions = await asyncio.to_thread(screener_pipe, user_text)
    all_scores_data = sorted([{"label": LABEL_MAP.get(p['label'], p['label']), "score": round(p['score'] * 100, 2)} for p in predictions[0]], key=lambda x: x['score'], reverse=True)
    detected_concerns = [p['label'] for p in all_scores_data[:3] if p['score'] > 20]
    return SymptomAnalysisResponse(detected_concerns=detected_concerns, all_scores=all_scores_data)

@app.post("/games/generate-suggestions", tags=["Game Generation"], response_model=GameAnalysisResponse)
async def generate_game_suggestions(
    symptom_log: SymptomLog,
    supabase: Client = Depends(get_supabase_client),
    user_id: str = Depends(get_current_user_id)
):
    if not symptom_log.symptom_text: raise HTTPException(status_code=400, detail="Symptom text cannot be empty.")
    if screener_pipe is None: raise HTTPException(status_code=503, detail="Screener model not available.")
    user_text = symptom_log.symptom_text
    if any(keyword in user_text.lower() for keyword in CRISIS_KEYWORDS): raise HTTPException(status_code=400, detail="Crisis keywords detected.")
    predictions = await asyncio.to_thread(screener_pipe, user_text)
    all_scores_data = sorted([{"label": LABEL_MAP.get(p['label'], p['label']), "score": round(p['score'] * 100, 2)} for p in predictions[0]], key=lambda x: x['score'], reverse=True)
    detected_concerns = [p['label'] for p in all_scores_data[:3] if p['score'] > 20]
    suggested_games_raw = []
    game_titles = set()
    if detected_concerns:
        for concern in detected_concerns:
            if concern in GAME_CATALOG:
                game_to_add = random.choice(GAME_CATALOG[concern]).copy(deep=True)
                if game_to_add.title not in game_titles:
                    suggested_games_raw.append(game_to_add)
                    game_titles.add(game_to_add.title)
    while len(suggested_games_raw) < 3 and GAME_CATALOG.get("General"):
        game_to_add = random.choice(GAME_CATALOG["General"]).copy(deep=True)
        if game_to_add.title not in game_titles:
            suggested_games_raw.append(game_to_add)
            game_titles.add(game_to_add.title)
    adjusted_games = [await adjust_difficulty_for_user(game, user_id, supabase) for game in suggested_games_raw]
    return GameAnalysisResponse(game_suggestions=adjusted_games, detected_concerns=detected_concerns, all_scores=all_scores_data)

@app.post("/documents/parse", tags=["Documents"], response_model=DocumentText)
async def parse_document(file: UploadFile = File(...)):
    """
    Parse PDF/DOCX documents with advanced Docling processing.
    Optimized for medical documents with table and image extraction.
    """
    temp_file_path = None
    try:
        # Validate file type
        allowed_extensions = ['.pdf', '.docx', '.doc', '.png', '.jpg', '.jpeg']
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file type: {file_ext}. Allowed: {', '.join(allowed_extensions)}"
            )

        # Save uploaded file to a temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=file.filename) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name

        print(f"[*] Processing document: {file.filename} ({len(content)} bytes)")

        # Configure Docling with optimal settings for medical documents
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        
        pipeline_options = PdfPipelineOptions()
        pipeline_options.do_ocr = True  # Enable OCR for scanned documents
        pipeline_options.do_table_structure = True  # Extract table structures (lab results, medications)
        pipeline_options.images_scale = 2.0  # High-resolution image processing
        pipeline_options.generate_page_images = False  # Don't need page images for text extraction
        
        # Initialize converter with medical document optimization
        from docling.document_converter import DocumentConverter, PdfFormatOption
        
        converter = DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
            }
        )

        # Convert document
        print(f"[*] Converting document with Docling...")
        result = await asyncio.to_thread(converter.convert, source=temp_file_path)

        # Check conversion status
        if result.status.name == "FAILURE":
            error_details = ", ".join([str(e) for e in result.errors]) if result.errors else "Unknown error"
            raise Exception(f"Document conversion failed: {error_details}")
        
        if result.status.name == "PARTIAL_SUCCESS":
            print(f"[!] Warning: Partial conversion success. Some pages may have issues.")
            if result.errors:
                for error in result.errors:
                    print(f"    - {error}")

        # Export to markdown with enhanced formatting
        text = result.document.export_to_markdown()
        
        print(f"[✓] Successfully extracted {len(text)} characters from {file.filename}")

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print(f"[✗] Error processing document:")
        print(traceback.format_exc())
        raise HTTPException(
            status_code=500, 
            detail=f"Error processing document: {str(e)}"
        )
    
    finally:
        # Ensure the temporary file is always deleted
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.remove(temp_file_path)
            except Exception as e:
                print(f"[!] Warning: Could not delete temp file: {e}")
    
    if not text or not text.strip():
        raise HTTPException(
            status_code=400, 
            detail="Could not extract text from document. The document may be empty or corrupted."
        )
    
    return DocumentText(text=text)

# --- REWRITTEN ENDPOINT FOR BETTER KEYWORD EXTRACTION ---
@app.post("/documents/extract-keywords", tags=["Documents"])
async def extract_keywords_from_document(document: DocumentText):
    """
    Extract medical keywords and terms from document text using NLP.
    """
    try:
        # 1. Tokenize and normalize case
        words = nltk.word_tokenize(document.text.lower())

        # 2. Filter out stopwords and non-alphabetic tokens
        stop_words = set(stopwords.words('english'))
        filtered_words = [
            word for word in words
            if word.isalpha() and word not in stop_words
        ]

        # 3. Perform Part-of-Speech (POS) Tagging
        tagged_words = nltk.pos_tag(filtered_words)

        # 4. Extract only nouns (common, plural, and proper nouns)
        nouns = [word for word, tag in tagged_words if tag in ['NN', 'NNS', 'NNP', 'NNPS']]

        # 5. Calculate frequency and get the 10 most common nouns
        fdist = FreqDist(nouns)
        keywords = [word for word, freq in fdist.most_common(10)]

        return {"keywords": keywords}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error extracting keywords: {str(e)}")


@app.post("/documents/extract-medical-data", tags=["Documents"], response_model=MedicalDocumentData)
async def extract_medical_data(file: UploadFile = File(...)):
    """
    Extract structured medical data from documents using Docling + AI.
    Extracts: patient info, medications, conditions, lab results, insurance.
    """
    temp_file_path = None
    try:
        # Validate file type
        allowed_extensions = ['.pdf', '.docx', '.doc']
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {file_ext}. Allowed: {', '.join(allowed_extensions)}"
            )

        # Save uploaded file
        with tempfile.NamedTemporaryFile(delete=False, suffix=file.filename) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name

        print(f"[*] Extracting medical data from: {file.filename}")

        # Configure Docling for medical document processing
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        from docling.document_converter import DocumentConverter, PdfFormatOption
        from docling_core.types.doc import DocItemLabel

        pipeline_options = PdfPipelineOptions()
        pipeline_options.do_ocr = True
        pipeline_options.do_table_structure = True  # Critical for lab results
        
        converter = DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
            }
        )

        # Convert document
        result = await asyncio.to_thread(converter.convert, source=temp_file_path)
        
        if result.status.name == "FAILURE":
            raise Exception("Document conversion failed")

        doc = result.document
        
        # Extract structured text
        full_text = doc.export_to_markdown()
        
        # Extract tables (for lab results, medications list)
        tables_data = []
        for table in doc.tables:
            try:
                df = table.export_to_dataframe()
                tables_data.append({
                    "headers": df.columns.tolist(),
                    "rows": df.values.tolist()
                })
            except Exception as e:
                print(f"[!] Could not export table: {e}")

        print(f"[*] Extracted {len(tables_data)} tables from document")

        # Use Groq AI to extract structured medical data
        if groq_client:
            extraction_prompt = f"""
Extract medical information from this document. Return a JSON object with these exact fields:

- patient_name: string (if found, otherwise null)
- date_of_birth: string in YYYY-MM-DD format (if found, otherwise null)
- document_date: string in YYYY-MM-DD format (if found, otherwise null)
- medications: array of objects with keys: name, dosage, frequency, prescribing_doctor
- conditions: array of objects with keys: condition_name, diagnosis_date, severity, notes
- lab_results: array of objects with keys: test_name, value, unit, reference_range, date
- insurance_info: object with any insurance-related information found

Document Text:
{full_text[:4000]}

Tables Found:
{json.dumps(tables_data[:3])}

Return only valid JSON, no additional text.
"""

            try:
                print(f"[*] Using AI to extract structured medical data...")
                completion = await asyncio.to_thread(
                    groq_client.chat.completions.create,
                    messages=[{"role": "user", "content": extraction_prompt}],
                    model=GROQ_MODEL_NAME,
                    response_format={"type": "json_object"},
                    temperature=0.1  # Low temperature for factual extraction
                )
                
                extracted_json = json.loads(completion.choices[0].message.content)
                print(f"[✓] Successfully extracted structured medical data")
                
                # Validate and return using Pydantic model
                medical_data = MedicalDocumentData(**extracted_json)
                return medical_data
                
            except Exception as e:
                print(f"[!] AI extraction failed: {e}")
                # Return empty structure if AI fails
                return MedicalDocumentData()
        else:
            # No AI available, return basic structure
            return MedicalDocumentData()

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print(f"[✗] Error extracting medical data:")
        print(traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail=f"Error extracting medical data: {str(e)}"
        )
    
    finally:
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.remove(temp_file_path)
            except Exception as e:
                print(f"[!] Warning: Could not delete temp file: {e}")


@app.post("/chat/medical-guidance", tags=["Medical Chat"], response_model=MedicalChatResponse)
async def medical_chat_guidance(request: MedicalChatRequest):
    print(f"[*] Received chat request:")
    print(f"    Message: {request.message[:100]}...")
    print(f"    History length: {len(request.history) if request.history else 0}")
    
    if not request.message.strip(): 
        print(f"[!] Error: Empty message")
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    
    # Extract just the user's actual question (after "User question:" if document context is included)
    actual_user_message = request.message
    if "User question:" in request.message:
        actual_user_message = request.message.split("User question:")[-1].strip()
    
    # Only check for stress in the actual user question, not document context
    stress_keywords = ['stressed', 'anxious', 'overwhelmed', 'panicking', 'worried', 'anxiety', 'panic']
    # Use word boundaries to avoid false positives
    message_words = set(actual_user_message.lower().split())
    if any(keyword in message_words for keyword in stress_keywords):
        print(f"[*] Detected stress keywords in user message, generating structured response")
        structured_payload = await generate_structured_stress_response_with_groq(actual_user_message)
        if not structured_payload: 
            print(f"[!] Failed to generate structured response")
            raise HTTPException(status_code=500, detail="Failed to generate structured response.")
        return MedicalChatResponse(response_type="structured", structured_content=structured_payload)

    print(f"[*] Generating normal chat response with Groq")
    try:
        response_content, extracted_info = await asyncio.gather(
            generate_chat_response_with_groq(request.message, request.history),
            extract_entities_with_groq(request.message)
        )
        print(f"[✓] Generated response: {response_content[:100] if response_content else 'None'}...")
    except Exception as e:
        print(f"[✗] Error generating response: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error generating response: {str(e)}")
    
    if not response_content: 
        print(f"[!] Empty response from Groq")
        raise HTTPException(status_code=500, detail="Failed to generate chat response.")
    
    return MedicalChatResponse(response_type="text", text_content=response_content, extracted_info=extracted_info)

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
        game_data['game_mechanics'] = json.dumps([m.model_dump() for m in game_data['mechanics_list']])
        del game_data['mechanics_list']
        game_data['game_id'] = new_game_id
        supabase.table("games").insert(game_data).execute()
        return {"message": "Game saved successfully.", "game_id": new_game_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error while saving game: {str(e)}")

@app.post("/games/start_session", tags=["Games"])
async def start_game_session(session_data: GameSessionCreate, supabase: Client = Depends(get_supabase_client), user_id: str = Depends(get_current_user_id)):
    try:
        game_type = session_data.game_type
        session_id = str(uuid4())
        supabase.table("game_sessions").insert({
            "id": session_id,
            "user_id": user_id,
            "game_type": game_type,
            "status": "in_progress"
        }).execute()
        return {"session_id": session_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error during session start: {str(e)}")

@app.post("/games/end_session", tags=["Games"])
async def end_game_session(performance: GamePerformance, supabase: Client = Depends(get_supabase_client), user_id: str = Depends(get_current_user_id)):
    try:
        session_id = str(performance.session_id)
        session = supabase.table("game_sessions").update({
            "status": "completed",
            "final_score": performance.score
        }).eq("id", session_id).eq("user_id", user_id).execute()

        if not session.data:
            raise HTTPException(status_code=404, detail="Session ID not found or does not belong to user.")

        game_type = session.data[0]['game_type']

        performance_data = performance.model_dump()
        performance_data.update({
            "performance_id": str(uuid4()),
            "user_id": user_id,
            "session_id": session_id,
            "game_type": game_type,
            "created_at": datetime.now().isoformat()
        })

        supabase.table("game_performance").insert(performance_data).execute()
        return {"message": "Game session completed."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error during session end: {str(e)}")

@app.get("/games/performance/{game_id}", tags=["Games"])
async def get_performance_data(game_id: str, supabase: Client = Depends(get_supabase_client), user_id: str = Depends(get_current_user_id)):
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