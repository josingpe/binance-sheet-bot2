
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

    # Chile
    {
        "fiat": "CLP",
        "nombre": "Chile",
        "payTypes": []
    },

    # Perú
    {
        "fiat": "PEN",
        "nombre": "Perú",
        "payTypes": [
            "Yape",
            "Plin",
            "Interbank",
            "BCP"
        ]
    },

    # Colombia
    {
        "fiat": "COP",
        "nombre": "Colombia",
        "payTypes": [
            "Bancolombia",
            "Nequi",
            "Daviplata"
        ]
    },

    # Argentina
    {
        "fiat": "ARS",
        "nombre": "Argentina",
        "payTypes": []
    },

    # USA
    {
        "fiat": "USD",
        "nombre": "USA (Zelle)",
        "payTypes": [
            "Zelle"
        ]
    },

    # Ecuador
    {
        "fiat": "USD",
        "nombre": "Ecuador",
        "payTypes": [
            "Banco Pichincha",
            "Banco Guayaquil",
            "Banco del Pacifico",
            "Produbanco"
        ]
    },

    # Europa
    {
        "fiat": "EUR",
        "nombre": "Europa",
        "payTypes": [
            "SEPA"
        ]
    },

    # México
    {
        "fiat": "MXN",
        "nombre": "México",
        "payTypes": []
    },

    # Reino Unido
    {
        "fiat": "GBP",
        "nombre": "UK",
        "payTypes": []
    },

    # Venezuela
    {
        "fiat": "VES",
        "nombre": "Venezuela",
        "payTypes": []
    }
]


# =========================
# FUNCIÓN PRECIOS BINANCE
# =========================

def obtener_precio(fiat, trade_type, pay_types):

    payload = {
    "page": 1,
    "rows": 20,
    "asset": "USDT",
    "tradeType": trade_type,
    "fiat": fiat,
    "payTypes": pay_types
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

    buy_price = obtener_precio(
        m["fiat"],
        "BUY",
        m.get("payTypes", [])
    )

    sell_price = obtener_precio(
        m["fiat"],
        "SELL",
        m.get("payTypes", [])
    )

    # Si Binance falla
    if buy_price is None:
        buy_price = 0

    if sell_price is None:
        sell_price = 0


# Ajuste 1%

    buy_price = buy_price * 1.01
    sell_price = sell_price * 0.99

    spread = abs(buy_price - sell_price)

    resultados.append({
        "pais": m["nombre"],
        "buy": round(buy_price, 2),
        "sell": round(sell_price, 2),
        "spread": round(spread, 2)
    })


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

# Limpiar rango anterior
sheet.batch_clear(["A40:D51"])

# Enviar datos nuevos
sheet.update(
    range_name="A40:D51",
    values=datos
)

print("✅ Datos enviados al Sheet")

from datetime import datetime, timedelta

hora_peru = datetime.utcnow() - timedelta(hours=5)

fecha_actual = hora_peru.strftime("%d/%m/%Y %H:%M:%S")

sheet.update(
    range_name="A62",
    values=[["Última actualización: " + fecha_actual]]
)

print("🕒 Fecha de actualización enviada")