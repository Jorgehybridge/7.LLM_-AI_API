import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
from pathlib import Path

# Carga variables de entorno
_ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=_ENV_PATH, override=True)


def enviar_correo(
    destinatario: str,
    asunto: str,
    cuerpo: str,
    es_html: bool = False,
    remitente: str | None = None,
    contrasena: str | None = None,
    servidor_smtp: str | None = None,
    puerto: int | None = None
) -> dict:
    """
    Envía un correo electrónico.
    
    Args:
        destinatario (str): Email del destinatario
        asunto (str): Asunto del correo
        cuerpo (str): Contenido del correo (texto o HTML)
        es_html (bool): Si True, interpreta el cuerpo como HTML. Default: False
        remitente (str): Email del remitente. Si es None, toma de EMAIL_USER en .env
        contrasena (str): Contraseña del email. Si es None, toma de EMAIL_PASSWORD en .env
        servidor_smtp (str): Servidor SMTP. Si es None, toma de SMTP_SERVER en .env, sino intenta detectarlo
        puerto (int): Puerto SMTP. Si es None, toma de SMTP_PORT en .env, sino usa 587
    
    Returns:
        dict: {"éxito": bool, "mensaje": str}
    
    Ejemplo de uso:
        resultado = enviar_correo(
            destinatario="cliente@ejemplo.com",
            asunto="Información de tu consulta",
            cuerpo="Hola, aquí está la información solicitada..."
        )
    """
    
    try:
        # Obtener credenciales del .env si no se proporcionan
        if remitente is None:
            remitente = os.getenv("EMAIL_USER")
            if not remitente:
                return {
                    "éxito": False,
                    "mensaje": "EMAIL_USER no encontrado en .env. Configura: EMAIL_USER=tu_email@empresa.com"
                }
        
        if contrasena is None:
            contrasena = os.getenv("EMAIL_PASSWORD")
            if not contrasena:
                return {
                    "éxito": False,
                    "mensaje": "EMAIL_PASSWORD no encontrado en .env. Configura: EMAIL_PASSWORD=tu_contraseña"
                }
        
        # Obtener servidor SMTP
        if servidor_smtp is None:
            servidor_smtp = os.getenv("SMTP_SERVER")
            if not servidor_smtp:
                # Intentar detectar por dominio del email
                dominio = remitente.split("@")[1].lower()
                if "gmail" in dominio:
                    servidor_smtp = "smtp.gmail.com"
                elif "outlook" in dominio or "hotmail" in dominio:
                    servidor_smtp = "smtp.office365.com"
                elif "hybridge" in dominio:
                    servidor_smtp = "smtp.office365.com"  # Asume Office 365
                else:
                    servidor_smtp = f"smtp.{dominio}"
                
                print(f"[servidor SMTP detectado: {servidor_smtp}]")
        
        # Obtener puerto
        if puerto is None:
            puerto_env = os.getenv("SMTP_PORT")
            puerto = int(puerto_env) if puerto_env else 587
        
        # Crear mensaje
        mensaje = MIMEMultipart()
        mensaje["From"] = remitente
        mensaje["To"] = destinatario
        mensaje["Subject"] = asunto
        
        # Agregar cuerpo
        tipo_contenido = "html" if es_html else "plain"
        mensaje.attach(MIMEText(cuerpo, tipo_contenido, "utf-8"))
        
        # Conectar al servidor SMTP y enviar
        with smtplib.SMTP(servidor_smtp, puerto) as servidor:
            servidor.starttls()  # Iniciar conexión segura TLS
            servidor.login(remitente, contrasena)
            servidor.send_message(mensaje)
        
        return {
            "éxito": True,
            "mensaje": f"Correo enviado exitosamente a {destinatario}"
        }
    
    except smtplib.SMTPAuthenticationError as e:
        return {
            "éxito": False,
            "mensaje": f"Error de autenticación. Verifica EMAIL_USER y EMAIL_PASSWORD en .env. Detalle: {str(e)}"
        }
    except smtplib.SMTPException as e:
        return {
            "éxito": False,
            "mensaje": f"Error SMTP: {str(e)}"
        }
    except Exception as e:
        return {
            "éxito": False,
            "mensaje": f"Error al enviar correo: {str(e)}"
        }


def enviar_correo_html(
    destinatario: str,
    asunto: str,
    cuerpo_html: str,
    remitente: str | None = None,
    contrasena: str | None = None
) -> dict:
    """
    Envía un correo electrónico con formato HTML.
    Versión simplificada que asume HTML automáticamente.
    
    Args:
        destinatario (str): Email del destinatario
        asunto (str): Asunto del correo
        cuerpo_html (str): Contenido HTML del correo
        remitente (str): Email del remitente (opcional, usa .env)
        contrasena (str): Contraseña del email (opcional, usa .env)
    
    Returns:
        dict: {"éxito": bool, "mensaje": str}
    """
    return enviar_correo(
        destinatario=destinatario,
        asunto=asunto,
        cuerpo=cuerpo_html,
        es_html=True,
        remitente=remitente,
        contrasena=contrasena
    )


from enviar_correo import enviar_correo

resultado = enviar_correo(
    destinatario="cliente@ejemplo.com",
    asunto="Información solicitada",
    cuerpo="Aquí está tu información..."
)
