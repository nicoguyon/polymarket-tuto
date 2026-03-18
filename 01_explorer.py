"""
ETAPE 1 — Explorer les marches Polymarket
==========================================
On apprend a :
- Appeler l'API Gamma (donnees publiques, pas d'auth)
- Lister les marches les plus actifs
- Chercher un marche par mot-cle
- Afficher les details d'un marche

Aucun wallet ni proxy necessaire.
"""

import requests
import json
from datetime import datetime

# -------------------------------------------------------------------
# API Gamma : donnees publiques sur les marches Polymarket
# -------------------------------------------------------------------
GAMMA_API = "https://gamma-api.polymarket.com"


def lister_marches(limite=10):
    """Recupere les marches les plus actifs (tries par volume 24h)."""
    resp = requests.get(f"{GAMMA_API}/markets", params={
        "active": "true",
        "closed": "false",
        "limit": limite,
        "order": "volume24hr",
        "ascending": "false",
    })
    resp.raise_for_status()
    return resp.json()


def chercher_marche(query, limite=5):
    """Cherche des marches par mot-cle dans la question."""
    # On recupere un lot de marches et on filtre cote client
    tous = lister_marches(limite=200)
    resultats = [
        m for m in tous
        if query.lower() in m.get("question", "").lower()
    ]
    return resultats[:limite]


def afficher_marche(marche):
    """Affiche les infos principales d'un marche."""
    question = marche.get("question", "?")
    outcomes = marche.get("outcomes", "")
    prices = marche.get("outcomePrices", "")
    volume = float(marche.get("volume24hr", 0))
    liquidity = float(marche.get("liquidityClob", 0))
    end_date = marche.get("endDate", "")

    # Parser les prix (string JSON → liste)
    if isinstance(prices, str):
        try:
            prices = json.loads(prices)
        except json.JSONDecodeError:
            prices = []

    if isinstance(outcomes, str):
        try:
            outcomes = json.loads(outcomes)
        except json.JSONDecodeError:
            outcomes = []

    print(f"\n{'='*60}")
    print(f"  {question}")
    print(f"{'='*60}")

    # Afficher chaque issue (Yes/No ou multi-outcome)
    for i, outcome in enumerate(outcomes):
        prix = float(prices[i]) if i < len(prices) else 0
        barre = "#" * int(prix * 30)
        print(f"  {outcome:12s} {prix:6.1%}  {barre}")

    print(f"  {'─'*50}")
    print(f"  Volume 24h : ${volume:>12,.0f}")
    print(f"  Liquidite  : ${liquidity:>12,.0f}")
    if end_date:
        print(f"  Fin        : {end_date[:10]}")


def details_marche(condition_id):
    """Recupere les details complets d'un marche par son conditionId."""
    resp = requests.get(f"{GAMMA_API}/markets", params={
        "condition_id": condition_id
    })
    resp.raise_for_status()
    data = resp.json()
    return data[0] if data else None


# -------------------------------------------------------------------
# Point d'entree : tester les fonctions
# -------------------------------------------------------------------
if __name__ == "__main__":
    print("\n🔍 TOP 5 MARCHES POLYMARKET (par volume 24h)")
    print("=" * 60)

    marches = lister_marches(limite=5)
    for m in marches:
        afficher_marche(m)

    print("\n\n🔎 RECHERCHE : 'Bitcoin'")
    print("=" * 60)

    resultats = chercher_marche("Bitcoin", limite=3)
    if resultats:
        for m in resultats:
            afficher_marche(m)
    else:
        print("  Aucun marche trouve.")

    print("\n✅ Etape 1 terminee ! Tu sais maintenant explorer les marches.")
