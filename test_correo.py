#!/usr/bin/env python3
"""Script para probar el envío de correos"""

from enviar_correo import enviar_correo

print("=" * 60)
print("PRUEBA DE ENVÍO DE CORREO")
print("=" * 60)

# Prueba simple
resultado = enviar_correo(
    destinatario="jorgesalcedo078@gmail.com",
    asunto="Prueba de correo automático",
    cuerpo="Este es un mensaje de prueba desde el sistema IA."
)

print(f"\nResultado:")
print(f"  Éxito: {resultado['éxito']}")
print(f"  Mensaje: {resultado['mensaje']}")

if not resultado['éxito']:
    print("\n⚠️  El correo no se envió. Posibles causas:")
    print("  1. Contraseña de aplicación incorrecta (para Gmail)")
    print("  2. Autenticación de dos factores deshabilitada")
    print("  3. Acceso de aplicaciones menos seguras deshabilitado")
    print("\n💡 Para Gmail, debes:")
    print("  - Habilitar autenticación de dos factores")
    print("  - Ir a https://myaccount.google.com/apppasswords")
    print("  - Generar una contraseña de aplicación")
    print("  - Usar esa contraseña en EMAIL_PASSWORD")
