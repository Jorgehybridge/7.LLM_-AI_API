import os
import re
from pathlib import Path
from dotenv import load_dotenv
from twilio.rest import Client

# Carga variables de entorno
_ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=_ENV_PATH, override=True)

_cached_client: dict[str, str | Client | None] = {
    "sid": None,
    "token": None,
    "client": None,
}


def _normalize_destinatario(numero: str, default_country_code: str = "+52") -> tuple[bool, str, str]:
    """Normaliza un numero a formato WhatsApp E.164. Devuelve (ok, numero_whatsapp, mensaje_error)."""
    if not numero:
        return False, "", "Numero destinatario vacio"

    # Quitar espacios, guiones, parentesis y puntos
    cleaned = re.sub(r"[\s().-]", "", numero)

    # Convertir prefijo 00 a +
    if cleaned.startswith("00"):
        cleaned = "+" + cleaned[2:]

    if cleaned.startswith("+"):
        e164 = cleaned
    elif cleaned.isdigit():
        e164 = f"{default_country_code}{cleaned}"
    else:
        return False, "", "El numero solo debe contener digitos y opcionalmente un prefijo +"

    return True, f"whatsapp:{e164}", ""


def _get_twilio_client(account_sid: str, auth_token: str) -> Client:
    """Reutiliza el cliente para acelerar envios consecutivos."""
    global _cached_client

    if (
        _cached_client["sid"] == account_sid
        and _cached_client["token"] == auth_token
        and _cached_client["client"] is not None
    ):
        return _cached_client["client"]  # type: ignore

    client = Client(account_sid, auth_token)
    _cached_client = {"sid": account_sid, "token": auth_token, "client": client}
    return client


def enviar_whatsapp(
    numero_destinatario: str,
    mensaje: str,
    account_sid: str | None = None,
    auth_token: str | None = None,
    numero_whatsapp: str | None = None,
    default_country_code: str = "+52"
) -> dict:
    """
    Envía un mensaje por WhatsApp usando Twilio.
    
    Args:
        numero_destinatario (str): Número de teléfono del destinatario. Acepta 10 dígitos locales y agrega default_country_code.
        mensaje (str): Contenido del mensaje
        account_sid (str): SID de cuenta Twilio. Si es None, toma de TWILIO_ACCOUNT_SID en .env
        auth_token (str): Token de autenticación Twilio. Si es None, toma de TWILIO_AUTH_TOKEN en .env
        numero_whatsapp (str): Número de WhatsApp Twilio (formato: whatsapp:+34612345678). Si es None, toma de TWILIO_WHATSAPP_NUMBER en .env
        default_country_code (str): Prefijo por defecto para convertir números locales a E.164. Por defecto +52.
    
    Returns:
        dict: {"éxito": bool, "mensaje": str, "sid": str (si fue exitoso)}
    
    Ejemplo de uso:
        resultado = enviar_whatsapp(
            numero_destinatario="+34612345678",
            mensaje="Hola, aquí está la información solicitada..."
        )
    
    Configuración necesaria en .env:
        TWILIO_ACCOUNT_SID=tu_account_sid
        TWILIO_AUTH_TOKEN=tu_auth_token
        TWILIO_WHATSAPP_NUMBER=whatsapp:+34612345678
    
    Para obtener credenciales:
        1. Crear cuenta en https://www.twilio.com/
        2. Verificar el número de WhatsApp
        3. Copiar Account SID y Auth Token desde el dashboard
        4. Habilitar WhatsApp Sandbox o usar número verificado
    """
    
    try:
        # Obtener credenciales del .env si no se proporcionan
        if account_sid is None:
            account_sid = os.getenv("TWILIO_ACCOUNT_SID")
            if not account_sid:
                return {
                    "éxito": False,
                    "mensaje": "TWILIO_ACCOUNT_SID no encontrado en .env. Configura: TWILIO_ACCOUNT_SID=tu_sid"
                }
        
        if auth_token is None:
            auth_token = os.getenv("TWILIO_AUTH_TOKEN")
            if not auth_token:
                return {
                    "éxito": False,
                    "mensaje": "TWILIO_AUTH_TOKEN no encontrado en .env. Configura: TWILIO_AUTH_TOKEN=tu_token"
                }
        
        if numero_whatsapp is None:
            numero_whatsapp = os.getenv("TWILIO_WHATSAPP_NUMBER")
            if not numero_whatsapp:
                return {
                    "éxito": False,
                    "mensaje": "TWILIO_WHATSAPP_NUMBER no encontrado en .env. Configura: TWILIO_WHATSAPP_NUMBER=whatsapp:+34612345678"
                }

        # Asegurar prefijo whatsapp: en el numero remitente
        if not numero_whatsapp.startswith("whatsapp:"):
            numero_whatsapp = f"whatsapp:{numero_whatsapp}"

        # Normalizar el destinatario (acepta 10 digitos locales y agrega default_country_code)
        ok_num, numero_destino_whatsapp, err_num = _normalize_destinatario(numero_destinatario, default_country_code)
        if not ok_num:
            return {"éxito": False, "mensaje": f"Número inválido: {err_num}"}

        # Reutiliza el cliente para hacer mas rapido el envio
        client = _get_twilio_client(account_sid, auth_token)

        # Enviar mensaje
        resultado_mensaje = client.messages.create(
            from_=numero_whatsapp,
            body=mensaje,
            to=numero_destino_whatsapp
        )
        
        return {
            "éxito": True,
            "mensaje": f"Mensaje enviado exitosamente a {numero_destinatario}",
            "sid": resultado_mensaje.sid
        }
    
    except Exception as e:
        error_msg = str(e)
        
        if "401" in error_msg or "Unauthorized" in error_msg:
            return {
                "éxito": False,
                "mensaje": f"Error de autenticación. Verifica TWILIO_ACCOUNT_SID y TWILIO_AUTH_TOKEN. Detalle: {error_msg}"
            }
        elif "Invalid From and To pair" in error_msg or "21910" in error_msg:
            return {
                "éxito": False,
                "mensaje": (
                    "El remitente y destinatario deben ser del mismo canal (WhatsApp). "
                    "Verifica que TWILIO_WHATSAPP_NUMBER tenga prefijo whatsapp: "
                    "y que el destinatario haya enviado el codigo 'join' al sandbox. "
                    f"Detalle: {error_msg}"
                )
            }
        elif "400" in error_msg or "Invalid" in error_msg:
            return {
                "éxito": False,
                "mensaje": f"Formato de número inválido. Usa formato internacional (ej: +34612345678). Detalle: {error_msg}"
            }
        else:
            return {
                "éxito": False,
                "mensaje": f"Error al enviar mensaje WhatsApp: {error_msg}"
            }


def enviar_whatsapp_a_multiples(
    numeros_destinatarios: list[str],
    mensaje: str,
    account_sid: str | None = None,
    auth_token: str | None = None,
    numero_whatsapp: str | None = None
) -> dict:
    """
    Envía el mismo mensaje a múltiples números de WhatsApp.
    
    Args:
        numeros_destinatarios (list[str]): Lista de números en formato +34612345678
        mensaje (str): Contenido del mensaje
        account_sid (str): SID de cuenta Twilio (opcional, usa .env)
        auth_token (str): Token de autenticación Twilio (opcional, usa .env)
        numero_whatsapp (str): Número de WhatsApp Twilio (opcional, usa .env)
    
    Returns:
        dict: {"éxito": bool, "mensaje": str, "enviados": int, "fallidos": int, "detalles": list}
    """
    
    enviados = 0
    fallidos = 0
    detalles = []
    
    for numero in numeros_destinatarios:
        resultado = enviar_whatsapp(
            numero_destinatario=numero,
            mensaje=mensaje,
            account_sid=account_sid,
            auth_token=auth_token,
            numero_whatsapp=numero_whatsapp
        )
        
        if resultado["éxito"]:
            enviados += 1
        else:
            fallidos += 1
        
        detalles.append({
            "numero": numero,
            "éxito": resultado["éxito"],
            "mensaje": resultado["mensaje"]
        })
    
    return {
        "éxito": fallidos == 0,
        "mensaje": f"Enviados: {enviados}, Fallidos: {fallidos}",
        "enviados": enviados,
        "fallidos": fallidos,
        "detalles": detalles
    }
