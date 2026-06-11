
import requests
import numpy as np
import gspread
import os
import json

from oauth2client.service_account import ServiceAccountCredentials


# =========================
# CONFIG BINANCE
# =========================

url = "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search"

headers = {
    "User-Agent": "Mozilla/5.0"
}


# =========================
# MERCADOS
# =========================

mercados = [
    {"fiat": "CLP", "nombre": "Chile"},
    {"fiat": "PEN", "nombre": "Perú"},
    {"fiat": "COP", "nombre": "Colombia"},
    {"fiat": "ARS", "nombre": "Argentina"},
    {"fiat": "USD", "nombre": "USA (Zelle)"},
    {"fiat": "USD", "nombre": "Ecuador"},
    {"fiat": "EUR", "nombre": "Europa"},
    {"fiat": "MXN", "nombre": "México"},
    {"fiat": "GBP", "nombre": "UK"},
    {"fiat": "VES", "nombre": "Venezuela"},
]


# =========================
# FUNCIÓN PRECIOS BINANCE
# =========================

def obtener_precio(fiat, trade_type):

    payload = {
        "page": 1,
        "rows": 20,
        "asset": "USDT",
        "tradeType": trade_type,
        "fiat": fiat
    }

    try:

        response = requests.post(
            url,
            json=payload,
            headers=headers,
            timeout=20
        )

        data = response.json()

    except Exception as e:

        print(f"❌ Error Binance {fiat} {trade_type}: {e}")
        return None

    prices = []

    if "data" not in data:
        return None

    for item in data["data"]:

        try:
            prices.append(float(item["adv"]["price"]))

        except:
            continue

    if len(prices) < 3:
        return None

    prices.sort()

    # =========================
    # LÓGICA DE SPREAD
    # =========================

    if trade_type == "BUY":
        return float(np.percentile(prices, 95))

    if trade_type == "SELL":
        return float(np.percentile(prices, 5))


# =========================
# RECOLECCIÓN GLOBAL
# =========================

resultados = []

for m in mercados:

    buy_price = obtener_precio(m["fiat"], "BUY")
    sell_price = obtener_precio(m["fiat"], "SELL")

    if buy_price and sell_price:

        spread = abs(buy_price - sell_price)

        resultados.append({
            "pais": m["nombre"],
            "buy": round(buy_price, 2),
            "sell": round(sell_price, 2),
            "spread": round(spread, 2)
        })


# =========================
# ORDENAR RESULTADOS
# =========================

resultados = sorted(
    resultados,
    key=lambda x: x["spread"],
    reverse=True
)


# =========================
# MOSTRAR EN CONSOLA
# =========================

print("\n===== 🔥 SPREAD ENTRE PAÍSES =====\n")

for r in resultados:

    print(r["pais"])
    print("COMPRA:", r["buy"])
    print("VENTA:", r["sell"])
    print("SPREAD:", r["spread"])
    print("---------------------")


# =========================
# FORMATO PARA SHEETS
# =========================

datos = [["País", "Compra", "Venta", "Spread"]]

for r in resultados:

    datos.append([
        r["pais"],
        r["buy"],
        r["sell"],
        r["spread"]
    ])


# =========================
# GOOGLE SHEETS
# =========================

scope = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive"
]


# =========================
# LOCAL O RENDER
# =========================

if "GOOGLE_CREDENTIALS" in os.environ:

    print("🌐 Modo Render")

    credenciales_dict = json.loads(
        os.environ["GOOGLE_CREDENTIALS"]
    )

    creds = ServiceAccountCredentials.from_json_keyfile_dict(
        credenciales_dict,
        scope
    )

else:

    print("💻 Modo Local")

    creds = ServiceAccountCredentials.from_json_keyfile_name(
        r"C:\Users\josin\OneDrive\Escritorio\binance-sheet-bot\credenciales.json",
        scope
    )


# =========================
# CONECTAR SHEET
# =========================

client = gspread.authorize(creds)

sheet = client.open(
    "OI_Automatizado"
).worksheet(
    "TasasAutomatizadas"
)


# =========================
# ENVIAR DATOS
# =========================

sheet.update(range_name="A40:D60", values=datos)

print("✅ Datos enviados al Sheet")

