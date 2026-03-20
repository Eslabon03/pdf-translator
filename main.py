import os
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import pdfplumber
from deep_translator import GoogleTranslator

app = FastAPI()

# Para permitir llamadas internas
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return FileResponse('index.html')

@app.get("/style.css")
def read_css():
    return FileResponse('style.css')

@app.post("/api/translate")
async def translate_pdf(file: UploadFile = File(...)):
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Solo se permiten archivos PDF.")

    temp_path = f"temp_{file.filename}"
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        extracted_text = ""
        # Procesamiento del PDF (Extracción)
        with pdfplumber.open(temp_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text: 
                    extracted_text += text + "\n\n"

        if not extracted_text.strip():
            raise HTTPException(status_code=400, detail="El PDF está vacío, o es una foto escaneada sin texto seleccionable.")

        # Traducción
        translator = GoogleTranslator(source='auto', target='es')
        
        max_chunk = 4500 # Tamaño seguro para evitar límites de la API
        paragraphs = extracted_text.split('\n')
        
        translated_text = ""
        current_chunk = ""
        
        # Traducir en fragmentos evitando romper oraciones bruscas
        for p in paragraphs:
            if len(current_chunk) + len(p) < max_chunk:
                current_chunk += p + "\n"
            else:
                if current_chunk.strip():
                    translated_text += translator.translate(current_chunk) + "\n"
                current_chunk = p + "\n"
                
        if current_chunk.strip():
            translated_text += translator.translate(current_chunk) + "\n"

    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

    return {"original": extracted_text, "translated": translated_text}
