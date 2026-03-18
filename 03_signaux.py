"""
ETAPE 3 — Moteur de signaux crypto
====================================
On apprend a :
- Recuperer des donnees de marche depuis plusieurs APIs
- Calculer des indicateurs techniques (RSI, MACD)
- Combiner des signaux pour prendre une decision
- Appliquer une regle de vote majoritaire

5 signaux → vote a la majorite → BUY / SELL / SKIP
"""

import requests
from datetime import datetime


# -------------------------------------------------------------------
# Signal 1 : Fear & Greed Index
# -------------------------------------------------------------------
def signal_fear_greed():
    """
    Fear & Greed Index (0-100).
    - <= 20 : Extreme Fear → BULLISH (les gens vendent trop)
    - >= 80 : Extreme Greed → BEARISH (les gens achetent trop)
    """
    try:
        resp = requests.get("https://api.alternative.me/fng/", timeout=10)
        data = resp.json()["data"][0]
        valeur = int(data["value"])
        label = data["value_classification"]

        if valeur <= 20:
            return "BULLISH", valeur, f"Extreme Fear ({label})"
        elif valeur >= 80:
            return "BEARISH", valeur, f"Extreme Greed ({label})"
        else:
            return "NEUTRE", valeur, label
    except Exception as e:
        return "ERREUR", 0, str(e)


# -------------------------------------------------------------------
# Signal 2 : Funding Rate BTC (OKX)
# -------------------------------------------------------------------
def signal_funding_rate():
    """
    Funding rate des perpetuels BTC.
    - Negatif : shorts surcharges → BULLISH
    - > 0.03% : longs surcharges → BEARISH
    """
    try:
        resp = requests.get(
            "https://www.okx.com/api/v5/public/funding-rate",
            params={"instId": "BTC-USDT-SWAP"},
            timeout=10,
        )
        data = resp.json()["data"][0]
        rate = float(data["fundingRate"]) * 100  # En pourcentage

        if rate < 0:
            return "BULLISH", rate, f"Funding negatif ({rate:.4f}%)"
        elif rate > 0.03:
            return "BEARISH", rate, f"Funding eleve ({rate:.4f}%)"
        else:
            return "NEUTRE", rate, f"Funding normal ({rate:.4f}%)"
    except Exception as e:
        return "ERREUR", 0, str(e)


# -------------------------------------------------------------------
# Signal 3 : Momentum 24h (CoinGecko)
# -------------------------------------------------------------------
def signal_momentum():
    """
    Variation du prix BTC sur 24h.
    - > +1.5% : momentum haussier → BULLISH
    - < -1.5% : momentum baissier → BEARISH
    """
    try:
        resp = requests.get(
            "https://api.coingecko.com/api/v3/simple/price",
            params={
                "ids": "bitcoin",
                "vs_currencies": "usd",
                "include_24hr_change": "true",
            },
            timeout=10,
        )
        data = resp.json()["bitcoin"]
        change = data["usd_24h_change"]

        if change > 1.5:
            return "BULLISH", change, f"Hausse {change:+.1f}%"
        elif change < -1.5:
            return "BEARISH", change, f"Baisse {change:+.1f}%"
        else:
            return "NEUTRE", change, f"Stable {change:+.1f}%"
    except Exception as e:
        return "ERREUR", 0, str(e)


# -------------------------------------------------------------------
# Signal 4 & 5 : RSI et MACD (calcules depuis l'historique CoinGecko)
# -------------------------------------------------------------------
def _recuperer_prix_historiques(jours=30):
    """Recupere les prix de cloture BTC sur N jours."""
    resp = requests.get(
        "https://api.coingecko.com/api/v3/coins/bitcoin/market_chart",
        params={"vs_currency": "usd", "days": jours},
        timeout=10,
    )
    prix = [p[1] for p in resp.json()["prices"]]
    return prix


def _calculer_rsi(prix, periode=14):
    """
    RSI (Relative Strength Index) sur N periodes.
    < 30 = survendu (BULLISH)
    > 70 = surachete (BEARISH)
    """
    if len(prix) < periode + 1:
        return 50  # Pas assez de donnees

    deltas = [prix[i] - prix[i - 1] for i in range(1, len(prix))]
    gains = [d if d > 0 else 0 for d in deltas]
    pertes = [-d if d < 0 else 0 for d in deltas]

    avg_gain = sum(gains[:periode]) / periode
    avg_perte = sum(pertes[:periode]) / periode

    for i in range(periode, len(deltas)):
        avg_gain = (avg_gain * (periode - 1) + gains[i]) / periode
        avg_perte = (avg_perte * (periode - 1) + pertes[i]) / periode

    if avg_perte == 0:
        return 100

    rs = avg_gain / avg_perte
    rsi = 100 - (100 / (1 + rs))
    return rsi


def _calculer_macd(prix):
    """
    MACD = EMA(12) - EMA(26), signal = EMA(9) du MACD.
    Histogramme positif = BULLISH, negatif = BEARISH.
    """
    def ema(data, periode):
        k = 2 / (periode + 1)
        result = [data[0]]
        for i in range(1, len(data)):
            result.append(data[i] * k + result[-1] * (1 - k))
        return result

    if len(prix) < 26:
        return 0

    ema12 = ema(prix, 12)
    ema26 = ema(prix, 26)
    macd_line = [ema12[i] - ema26[i] for i in range(len(prix))]
    signal_line = ema(macd_line, 9)
    histogramme = macd_line[-1] - signal_line[-1]
    return histogramme


def signal_rsi():
    """Signal base sur le RSI 14 jours."""
    try:
        prix = _recuperer_prix_historiques(30)
        rsi = _calculer_rsi(prix)

        if rsi < 30:
            return "BULLISH", rsi, f"Survendu (RSI={rsi:.0f})"
        elif rsi > 70:
            return "BEARISH", rsi, f"Surachete (RSI={rsi:.0f})"
        else:
            return "NEUTRE", rsi, f"Neutre (RSI={rsi:.0f})"
    except Exception as e:
        return "ERREUR", 0, str(e)


def signal_macd():
    """Signal base sur l'histogramme MACD."""
    try:
        prix = _recuperer_prix_historiques(60)
        histo = _calculer_macd(prix)

        if histo > 0:
            return "BULLISH", histo, f"Histogramme positif ({histo:.0f})"
        else:
            return "BEARISH", histo, f"Histogramme negatif ({histo:.0f})"
    except Exception as e:
        return "ERREUR", 0, str(e)


# -------------------------------------------------------------------
# Combinaison des 5 signaux → Decision
# -------------------------------------------------------------------
def analyser_signaux():
    """
    Execute les 5 signaux et vote a la majorite.
    3+ BULLISH → BUY
    3+ BEARISH → SELL
    Sinon → SKIP
    """
    signaux = [
        ("Fear & Greed", signal_fear_greed()),
        ("Funding Rate", signal_funding_rate()),
        ("Momentum 24h", signal_momentum()),
        ("RSI (14j)", signal_rsi()),
        ("MACD", signal_macd()),
    ]

    bullish = 0
    bearish = 0

    print(f"\n🧠 SIGNAUX CRYPTO — {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    print("=" * 60)

    for nom, (direction, valeur, detail) in signaux:
        emoji = {"BULLISH": "🟢", "BEARISH": "🔴", "NEUTRE": "⚪", "ERREUR": "❌"}
        print(f"  {emoji.get(direction, '?')} {nom:20s} → {direction:8s}  {detail}")

        if direction == "BULLISH":
            bullish += 1
        elif direction == "BEARISH":
            bearish += 1

    print(f"\n  {'─'*50}")
    print(f"  Bullish: {bullish}/5  |  Bearish: {bearish}/5")

    if bullish >= 3:
        decision = "📈 BUY (marches haussiers)"
    elif bearish >= 3:
        decision = "📉 SELL (marches baissiers)"
    else:
        decision = "⏸️  SKIP (pas de signal clair)"

    print(f"\n  DECISION : {decision}")
    return decision


# -------------------------------------------------------------------
# Point d'entree
# -------------------------------------------------------------------
if __name__ == "__main__":
    analyser_signaux()
    print("\n✅ Etape 3 terminee ! Tu as un moteur de signaux fonctionnel.")
