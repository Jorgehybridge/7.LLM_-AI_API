
# Código para obtener el precio de una acción en la Bolsa Mexicana de Valores (BMV)
from selenium.webdriver.common.by import By
# Código para obtener el precio de una acción en la Bolsa Mexicana de Valores (BMV)
from selenium.webdriver.common.by import By
from time import sleep


# === Mapeo simple nombre → ticker (BMV) ===
# (agrega más según necesites; en BMV usan el mismo ticker con sufijo :BMV)
TICKERS_BMV = {
    "microsoft": "MSFT",
    "apple": "AAPL",
    "amazon": "AMZN",
    "ibm": "IBM",
    "intel": "INTC",
    "mercado libre": "MELI",
    "mercado": "MELI",
    "meli": "MELI",
    "tesla": "TSLA",
    "testla": "TSLA",
}


def _scrape_bmv_finance(driver, ticker: str):
    """Intenta leer precio MXN en Google Finance (BMV)."""
    url = f"https://www.google.com/finance/quote/{ticker}:BMV?hl=es-419"
    driver.get(url)
    sleep(1.0)

    # Precio suele estar en <div class="YMlKec fxKbKc">9,416.92</div>
    price = driver.find_element(By.CSS_SELECTOR, "div.YMlKec.fxKbKc").text

    # Nombre de empresa (varía poco; h1 o primer div grande)
    name_selectors = [
        "div.zzDege",
        "h1 div",
        "div.e1Ysmc h1",
    ]
    nombre = None
    for sel in name_selectors:
        try:
            nombre = driver.find_element(By.CSS_SELECTOR, sel).text.strip()
            if nombre:
                break
        except Exception:
            pass
    if not nombre:
        nombre = ticker

    return nombre, price


def _scrape_google_fallback(driver, empresa: str):
    """Respaldo usando la card de búsqueda de Google."""
    driver.get(f"https://www.google.com/search?q=precio+acción+{empresa}")
    sleep(1.0)
    empresa_txt = driver.find_element(By.CSS_SELECTOR, "div.PZPZlf.ssJ7i.B5dxMb").text
    precio_txt = driver.find_element(By.CSS_SELECTOR, "span[jsname='vWLAgc']").text
    return empresa_txt, precio_txt


def obtener_precio_accion(driver, consulta: str) -> str:
    """Interfaz pública: intenta obtener precio para `consulta` usando `driver`.

    - Primero intenta como ticker en BMV (convierte con `TICKERS_BMV`).
    - Si falla, usa la card de Google como respaldo.
    Devuelve una cadena con el resultado o un mensaje de error.
    """
    ticker = TICKERS_BMV.get(consulta.lower(), consulta.upper())
    try:
        empresa, precio = _scrape_bmv_finance(driver, ticker)
        return f"{empresa} [{ticker}]  ${precio} MXN"
    except Exception:
        try:
            empresa, precio = _scrape_google_fallback(driver, consulta)
            return f"{empresa}: ${precio}"
        except Exception:
            return "No se pudo obtener el precio de la acción en este momento."
