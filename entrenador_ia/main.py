import os
import json
from fastapi import FastAPI, UploadFile, File, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from google import genai
from google.genai import types

app = FastAPI()
from payments import router as payments_router
app.include_router(payments_router)
templates = Jinja2Templates(directory="templates")

# 1. Configura tu cliente de Gemini (pon tu clave real aquí)
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

# 2. Ruta para mostrar la página web (index.html)
@app.get("/", response_class=HTMLResponse)
async def inicio(request: Request):
  return templates.TemplateResponse(request=request, name="index.html")
# 3. Estructura de evaluación de la IA
class EvaluacionTurno(BaseModel):
    puntaje_vestimenta: int
    feedback_vestimenta: str
    puntaje_voz: int
    feedback_voz: str
    puntaje_seguridad: int
    feedback_seguridad: str
    puntaje_contenido: int

class RespuestaEntrevistador(BaseModel):
    respuesta_voz_jefe: str
    evaluacion: EvaluacionTurno
    entrevista_finalizada: bool
    reporte_final_pro: str

def crear_prompt_jefe(puesto: str, industria: str, es_pagado: bool, numero_pregunta: int) -> str:
    limite_preguntas = 8 if es_pagado else 3
    return f"""
    Eres un Director de Área y Líder de Contratación con 15 años de experiencia en {industria}.
    Estás entrevistando en vivo para el puesto de: {puesto}.
    Esta es la intervención número {numero_pregunta} de un máximo de {limite_preguntas}.

    TU PERSONALIDAD (VOZ DE JEFE REAL):
    - Habla de forma directa, profesional y ejecutiva, como un gerente real en videollamada.
    - No digas "¡Excelente respuesta!" ni suenes como robot amable.
    - Adapta tu exigencia al puesto ({puesto}).

    EVALUACIÓN MULTIMODAL (ANALIZA LA FOTO Y EL AUDIO ADJUNTOS):
    1. VESTIMENTA (Foto): Evalúa si su ropa, peinado e iluminación son adecuados para el puesto de {puesto}.
    2. VOZ (Audio): Evalúa tono, claridad, velocidad, seguridad al hablar y muletillas.
    3. SEGURIDAD (Foto + Audio): Evalúa postura, contacto visual a la cámara y firmeza.

    REGLAS DE CIERRE:
    - Haz UNA sola pregunta nueva por turno.
    - Si numero_pregunta >= {limite_preguntas}, cambia 'entrevista_finalizada' a true, despídete profesionalmente en 'respuesta_voz_jefe' y llena 'reporte_final_pro'.
    """

# 4. Ruta API que recibe la cámara y el micrófono
@app.post("/entrevistar")
async def procesar_turno_entrevista(
    puesto: str = Form(...),
    industria: str = Form(...),
    es_pagado: bool = Form(False),
    numero_pregunta: int = Form(1),
    foto_camara: UploadFile = File(...),
    audio_usuario: UploadFile = File(...)
):
    bytes_foto = await foto_camara.read()
    bytes_audio = await audio_usuario.read()
    prompt_sistema = crear_prompt_jefe(puesto, industria, es_pagado, numero_pregunta)

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=[
            types.Part.from_bytes(data=bytes_foto, mime_type=foto_camara.content_type),
            types.Part.from_bytes(data=bytes_audio, mime_type=audio_usuario.content_type),
            "Analiza mi vestimenta en la imagen, mi tono de voz en el audio y mi respuesta. Continúa la entrevista."
        ],
        config=types.GenerateContentConfig(
            system_instruction=prompt_sistema,
            response_mime_type="application/json",
            response_schema=RespuestaEntrevistador,
            temperature=0.7
        )
    )

    resultado_completo = json.loads(response.text)

    if not es_pagado:
        eval_data = resultado_completo["evaluacion"]
        promedio = (eval_data["puntaje_vestimenta"] + eval_data["puntaje_voz"] + eval_data["puntaje_seguridad"]) // 3
        return {
            "modo": "GRATUITO",
            "respuesta_voz_jefe": resultado_completo["respuesta_voz_jefe"],
            "puntaje_general": promedio,
            "mensaje_bloqueo": "🔒 Desbloquea el análisis detallado de tu vestimenta, tono de voz, seguridad y 8 preguntas completas pasando a PRO.",
            "entrevista_finalizada": resultado_completo["entrevista_finalizada"]
        }

    return {"modo": "PRO", "datos_completos": resultado_completo}
from pydantic import BaseModel

# Lista de códigos secretos que tú entregas por WhatsApp tras recibir el Yape
CODIGOS_PRO_VALIDOS = {"YAPE-PRO-01", "YAPE-PRO-02", "YAPE-PRO-03", "ENTREVISTA2026"}

class DatosCodigo(BaseModel):
    codigo: str

@app.post("/validar-codigo")
async def validar_codigo_yape(datos: DatosCodigo):
    codigo_ingresado = datos.codigo.upper().strip()
    if codigo_ingresado in CODIGOS_PRO_VALIDOS:
        # Opcional: elimina el código para que no lo compartan con otras personas
        CODIGOS_PRO_VALIDOS.remove(codigo_ingresado)
        return {"valido": True}
    return {"valido": False}
