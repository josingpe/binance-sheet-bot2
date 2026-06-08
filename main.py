import requests
import pandas as pd

import gspread
import requests
import numpy as np

from oauth2client.service_account import ServiceAccountCredentials


url = "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search"

headers = {
    "User-Agent": "Mozilla/5.0"
}

# =========================
# MERCADOS (SOLO FIAT)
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
# OBTENER PRECIOS
# =========================
def obtener_precio(fiat, trade_type):

    payload = {
        "page": 1,
        "rows": 20,
        "asset": "USDT",
        "tradeType": trade_type,
        "fiat": fiat
    }

    response = requests.post(url, json=payload, headers=headers)
    data = response.json()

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
    # LÓGICA TIPO TU CÁLCULO MANUAL
    # =========================

    if trade_type == "BUY":
        # pagas más caro para comprar USDT
        return float(np.percentile(prices, 95))

    if trade_type == "SELL":
        # recibes más barato al vender USDT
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
# RANKING FINAL
# =========================
resultados = sorted(resultados, key=lambda x: x["spread"], reverse=True)

print("\n===== 🔥 SPREAD ENTRE PAÍSES =====\n")

for r in resultados:

    print(r["pais"])
    print("COMPRA (BUY):", r["buy"])
    print("VENTA (SELL):", r["sell"])
    print("SPREAD:", r["spread"])
    print("---------------------")


    #from google.colab import auth
#auth.authenticate_user()

import gspread
#from google.auth import default

#creds, _ = default()
#gc = gspread.authorize(creds)



#sheet = gc.open("OI_Automatizado").worksheet("TasasAutomatizadas")


datos = [["País", "Compra", "Venta", "Spread"]]

for r in resultados:
    datos.append([
        r["pais"],
        r["buy"],
        r["sell"],
        r["spread"]
    ])

scope = [
"https://spreadsheets.google.com/feeds",
"https://www.googleapis.com/auth/drive"
]

creds = ServiceAccountCredentials.from_json_keyfile_name(
"credenciales.json",
scope
)

client = gspread.authorize(creds)

#Abrir Google Sheet

sheet = client.open("OI_Automatizado").worksheet("TasasAutomatizadas")

sheet.update(datos, "A20:D40")