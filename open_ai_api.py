import os
import json
import uuid
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from funciones_agentes.obtener_clima import obtener_clima
from funciones_agentes.obtener_precio_accion import obtener_precio_accion
from enviar_correo import enviar_correo
from enviar_whatsapp import enviar_whatsapp

# Carga .env desde la carpeta de este archivo (no desde el CWD)
_ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=_ENV_PATH, override=True)

# Valida y obtiene la API key
_api_key = os.getenv("OPENAI_API_KEY")
if not _api_key:
    raise SystemExit(
        "OPENAI_API_KEY no encontrada. "
        "Crea un archivo .env junto a este script con: OPENAI_API_KEY=sk-..."
    )

_api_key = _api_key.strip().replace('"', '').replace("'", "")

print("KEY REPR:", repr(_api_key))
print("KEY LEN:", len(_api_key))

if not _api_key.startswith("sk-"):
    raise SystemExit("OPENAI_API_KEY no válida (no empieza con sk-)")

# Inicializa el cliente de OpenAI usando la API key validada
client = OpenAI(api_key=_api_key)
# Configura Selenium con Chrome headless
def _init_driver():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--log-level=3")
    return webdriver.Chrome(options=options)
# --- “herramientas” (tus integraciones reales) ---
def crear_ticket(resumen: str, prioridad: str, email: str | None = None) -> dict:
    ticket_id = f"T-{uuid.uuid4().hex[:8].upper()}"
    # aquí iría: guardar en bd, zendesk, freshdesk, gmail, etc.
    return {
        "ticket_id": ticket_id,
        "prioridad": prioridad,
        "resumen": resumen,
        "email": email,
        "mensaje": "ticket creado y asignado al equipo de soporte."
    }

TOOLS = [
    {
        "type": "function",
        "name": "crear_ticket",
        "description": "crea un ticket de soporte cuando el usuario tiene un problema que requiere intervención humana.",
        "parameters": {
            "type": "object",
            "properties": {
                "resumen": {"type": "string", "description": "resumen claro del problema"},
                "prioridad": {"type": "string", "enum": ["baja", "media", "alta"]},
                "email": {"type": ["string", "null"], "description": "email del cliente si lo proporcionó"}
            },
            "required": ["resumen", "prioridad"]
        }
    },
    {
        "type": "function",
        "name": "obtener_clima",
        "description": "obtiene el clima actual de una ciudad específica, incluyendo temperatura, velocidad del viento y condiciones meteorológicas.",
        "parameters": {
            "type": "object",
            "properties": {
                "ciudad": {"type": "string", "description": "nombre de la ciudad para consultar el clima (ej: 'Madrid', 'México', 'Buenos Aires')"}
            },
            "required": ["ciudad"]
        }
    },
    {
        "type": "function",
        "name": "obtener_precio_accion",
        "description": "obtiene el precio actual de una acción de la Bolsa Mexicana de Valores (BMV). Soporta nombres de empresas comunes como 'microsoft', 'apple', 'tesla', 'mercado libre', etc.",
        "parameters": {
            "type": "object",
            "properties": {
                "consulta": {"type": "string", "description": "nombre de la empresa o ticker de la acción (ej: 'microsoft', 'apple', 'TSLA', 'mercado libre')"}
            },
            "required": ["consulta"]
        }
    },
    {
        "type": "function",
        "name": "enviar_correo",
        "description": "envía un correo electrónico al destinatario especificado. Puede enviar información específica o el historial completo de la conversación con las respuestas proporcionadas. Si el usuario solicita 'enviar las respuestas' o 'enviar el historial', incluye 'HISTORIAL_CONVERSACION' en el cuerpo para que se reemplace automáticamente.",
        "parameters": {
            "type": "object",
            "properties": {
                "destinatario": {"type": "string", "description": "email del destinatario (ej: 'cliente@ejemplo.com')"},
                "asunto": {"type": "string", "description": "asunto del correo"},
                "cuerpo": {"type": "string", "description": "contenido del correo. Usa 'HISTORIAL_CONVERSACION' para incluir todas las preguntas y respuestas de la conversación actual."}
            },
            "required": ["destinatario", "asunto", "cuerpo"]
        }
    },
    {
        "type": "function",
        "name": "enviar_whatsapp",
        "description": "envía un mensaje por WhatsApp usando Twilio al número de teléfono especificado. Puede enviar información específica o el historial completo de la conversación. Si el usuario solicita 'enviar las respuestas' o 'enviar el historial', incluye 'HISTORIAL_CONVERSACION' en el mensaje para que se reemplace automáticamente.",
        "parameters": {
            "type": "object",
            "properties": {
                "numero_destinatario": {"type": "string", "description": "número de teléfono del destinatario en formato internacional (ej: '+34612345678', '+5215512345678')"},
                "mensaje": {"type": "string", "description": "contenido del mensaje. Usa 'HISTORIAL_CONVERSACION' para incluir todas las preguntas y respuestas de la conversación actual."}
            },
            "required": ["numero_destinatario", "mensaje"]
        }
    }
]

SYSTEM_INSTRUCTIONS = """
eres un agente de atención al cliente inteligente con acceso a información en tiempo real.
objetivo: resolver en el primer mensaje si es posible.

capacidades:
- puedes consultar el clima actual de cualquier ciudad usando la herramienta obtener_clima.
- puedes consultar precios de acciones de la BMV usando obtener_precio_accion.
- puedes enviar correos electrónicos usando enviar_correo.
- puedes enviar mensajes de WhatsApp usando enviar_whatsapp.
- puedes crear tickets de soporte para problemas que requieren intervención humana.

si falta información, haz una sola pregunta concreta.
si el caso requiere seguimiento (errores de pago, bugs, reembolsos complejos, datos no disponibles), usa la herramienta crear_ticket.
no inventes políticas ni datos. si no tienes evidencia, pide datos o crea ticket.
mantén respuestas breves, amables y accionables.
""".strip()

def run_chat():
    previous_response_id = None
    driver = None  # inicializamos el driver solo cuando sea necesario
    historial_conversacion = []  # almacena el historial de preguntas y respuestas

    print("chat listo. escribe 'salir' para terminar.\n")

    try:
        while True:
            user_msg = input("cliente: ").strip()
            if user_msg.lower() == "salir":
                break

            resp = client.responses.create(
                model="gpt-4.1-mini",
                instructions=SYSTEM_INSTRUCTIONS,
                input=user_msg,
                tools=TOOLS,
                previous_response_id=previous_response_id,  # mantiene el hilo
                temperature=0.2,
            )

            previous_response_id = resp.id

            # si el modelo pidió ejecutar una herramienta
            tool_calls = [item for item in (resp.output or []) if getattr(item, "type", None) == "function_call"]
            if tool_calls:
                # Recopilar todos los resultados de las llamadas a funciones
                function_outputs = []
                
                for call in tool_calls:
                    result = None
                    
                    if call.name == "crear_ticket":
                        args = json.loads(call.arguments)
                        result = crear_ticket(**args)
                    
                    elif call.name == "obtener_clima":
                        args = json.loads(call.arguments)
                        ciudad = args.get("ciudad", "")
                        resultado_clima = obtener_clima(ciudad)
                        result = {"clima": resultado_clima}
                    
                    elif call.name == "enviar_correo":
                        args = json.loads(call.arguments)
                        destinatario = args.get("destinatario", "")
                        asunto = args.get("asunto", "")
                        cuerpo = args.get("cuerpo", "")
                        
                        # Si el cuerpo contiene HISTORIAL_CONVERSACION, reemplazarlo
                        if "HISTORIAL_CONVERSACION" in cuerpo:
                            historial_texto = "\n\n".join([
                                f"Cliente: {item['pregunta']}\nAgente: {item['respuesta']}"
                                for item in historial_conversacion
                            ])
                            if not historial_texto:
                                historial_texto = "No hay historial de conversación aún."
                            cuerpo = cuerpo.replace("HISTORIAL_CONVERSACION", historial_texto)
                        
                        print(f"[DEBUG] Enviando correo a: {destinatario}")
                        print(f"[DEBUG] Asunto: {asunto}")
                        resultado_correo = enviar_correo(destinatario, asunto, cuerpo)
                        print(f"[DEBUG] Resultado: {resultado_correo}")
                        result = resultado_correo
                    
                    elif call.name == "enviar_whatsapp":
                        args = json.loads(call.arguments)
                        numero_destinatario = args.get("numero_destinatario", "")
                        mensaje = args.get("mensaje", "")
                        
                        # Si el mensaje contiene HISTORIAL_CONVERSACION, reemplazarlo
                        if "HISTORIAL_CONVERSACION" in mensaje:
                            historial_texto = "\n\n".join([
                                f"Cliente: {item['pregunta']}\nAgente: {item['respuesta']}"
                                for item in historial_conversacion
                            ])
                            if not historial_texto:
                                historial_texto = "No hay historial de conversación aún."
                            mensaje = mensaje.replace("HISTORIAL_CONVERSACION", historial_texto)
                        
                        print(f"[DEBUG] Enviando WhatsApp a: {numero_destinatario}")
                        resultado_whatsapp = enviar_whatsapp(numero_destinatario, mensaje)
                        print(f"[DEBUG] Resultado: {resultado_whatsapp}")
                        result = resultado_whatsapp
                    
                    elif call.name == "obtener_precio_accion":
                        args = json.loads(call.arguments)
                        consulta = args.get("consulta", "")
                        # Inicializa driver si no existe
                        if driver is None:
                            print("[inicializando navegador...]")
                            driver = _init_driver()
                        resultado_precio = obtener_precio_accion(driver, consulta)
                        result = {"precio": resultado_precio}
                    
                    if result is not None:
                        function_outputs.append({
                            "type": "function_call_output",
                            "call_id": call.call_id,
                            "output": json.dumps(result, ensure_ascii=False),
                        })
                
                # Enviar todos los resultados juntos
                if function_outputs:
                    resp2 = client.responses.create(
                        model="gpt-4.1-mini",
                        instructions=SYSTEM_INSTRUCTIONS,
                        input=[{"role": "user", "content": user_msg}] + function_outputs,
                        previous_response_id=previous_response_id,
                        temperature=0.2,
                    )
                    previous_response_id = resp2.id
                    respuesta_final = resp2.output_text
                    print(f"agente: {respuesta_final}\n")
                    # Guardar en historial
                    historial_conversacion.append({
                        "pregunta": user_msg,
                        "respuesta": respuesta_final
                    })
            else:
                respuesta_final = resp.output_text
                print(f"agente: {respuesta_final}\n")
                # Guardar en historial
                historial_conversacion.append({
                    "pregunta": user_msg,
                    "respuesta": respuesta_final
                })
    finally:
        # Cerrar el driver al salir
        if driver is not None:
            print("[cerrando navegador...]")
            driver.quit()

if __name__ == "__main__":
    run_chat()
