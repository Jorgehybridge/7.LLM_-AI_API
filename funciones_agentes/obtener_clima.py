import requests
from typing import Optional


WEATHER_CODE_MAP = {
    0: "cielo despejado",
    1: "principalmente despejado",
    2: "parcialmente nublado",
    3: "nublado",
    45: "neblina",
    48: "neblina con depósitos de escarcha",
    51: "llovizna ligera",
    53: "llovizna moderada",
    55: "llovizna intensa",
    61: "lluvia ligera",
    63: "lluvia moderada",
    65: "lluvia intensa",
    71: "caída de nieve ligera",
    73: "caída de nieve moderada",
    75: "caída de nieve intensa",
    80: "chubascos ligeros",
    81: "chubascos moderados",
    82: "chubascos fuertes",
    95: "tormenta eléctrica",
}


def _geocode(ciudad: str) -> Optional[dict]:
    """Usa la API de geocodificación de Open-Meteo para obtener lat/lon."""
    url = "https://geocoding-api.open-meteo.com/v1/search"
    try:
        r = requests.get(url, params={"name": ciudad, "count": 1, "language": "es"}, timeout=10)
        r.raise_for_status()
        data = r.json()
        results = data.get("results")
        if not results:
            return None
        return results[0]
    except Exception:
        return None


def _fetch_current_weather(lat: float, lon: float) -> Optional[dict]:
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current_weather": True,
        "temperature_unit": "celsius",
        "windspeed_unit": "kmh",
        "timezone": "auto",
    }
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        return r.json().get("current_weather")
    except Exception:
        return None


def obtener_clima(ciudad: str) -> str:
    """Devuelve una descripción breve del clima en la ciudad solicitada.

    Ejemplo de salida: "En Madrid, España: 12.3°C, viento 15 km/h, cielo despejado."
    """
    if not ciudad or not ciudad.strip():
        return "Indica una ciudad válida. Ej: 'clima madrid'"

    geo = _geocode(ciudad)
    if not geo:
        return f"No pude localizar la ciudad '{ciudad}'. Intenta con un nombre más específico."

    name = geo.get("name")
    country = geo.get("country")
    lat = geo.get("latitude")
    lon = geo.get("longitude")

    weather = _fetch_current_weather(lat, lon)
    if not weather:
        return f"No pude obtener el clima en {name}, {country} en este momento."

    temp = weather.get("temperature")
    wind = weather.get("windspeed")
    code = weather.get("weathercode")
    desc = WEATHER_CODE_MAP.get(code, "condiciones variables")

    return f"En {name}, {country}: {temp}°C, viento {wind} km/h, {desc}."
