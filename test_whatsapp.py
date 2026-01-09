#/usr/bin/env python3 ...

"""Script para probar el envío de mensajes por WhatsApp"""

from enviar_whatsapp import enviar_whatsapp, enviar_whatsapp_a_multiples

print("=" * 60)
print("PRUEBA DE ENVÍO DE WHATSAPP")
print("=" * 60)

# Prueba simple
resultado = enviar_whatsapp(
    numero_destinatario="+523329660756",  # Cambia por un número real
    mensaje="Hola, este es un mensaje de prueba desde el sistema IA."
)

print(f"\nResultado:")
print(f"  Éxito: {resultado['éxito']}")
print(f"  Mensaje: {resultado['mensaje']}")
if "sid" in resultado:
    print(f"  SID: {resultado['sid']}")

if not resultado['éxito']:
    print("\n⚠️  El mensaje no se envió. Posibles causas:")
    print("  1. Credenciales de Twilio incorrectas")
    print("  2. Número en formato incorrecto (debe ser +34612345678)")
    print("  3. Cuenta Twilio sin saldo o sin WhatsApp habilitado")
    print("  4. Número no verificado en Twilio Sandbox")
    
    print("\n💡 Para configurar WhatsApp con Twilio:")
    print("  1. Crear cuenta en https://www.twilio.com/")
    print("  2. Obtener Account SID y Auth Token del dashboard")
    print("  3. Habilitar WhatsApp Sandbox o verificar número")
    print("  4. Configurar en .env:")
    print("     TWILIO_ACCOUNT_SID=tu_sid")
    print("     TWILIO_AUTH_TOKEN=tu_token")
    print("     TWILIO_WHATSAPP_NUMBER=whatsapp:+34612345678")

# Prueba con múltiples números (comentada)
"""
print("\n" + "=" * 60)
print("PRUEBA DE ENVÍO A MÚLTIPLES NÚMEROS")
print("=" * 60)

resultado_multiple = enviar_whatsapp_a_multiples(
    numeros_destinatarios=[
        "+34612345678",
        "+34987654321"
    ],
    mensaje="Mensaje de prueba enviado a múltiples números"
)

print(f"\nResultado:")
print(f"  Éxito: {resultado_multiple['éxito']}")
print(f"  Mensaje: {resultado_multiple['mensaje']}")
print(f"  Enviados: {resultado_multiple['enviados']}")
print(f"  Fallidos: {resultado_multiple['fallidos']}")
"""
