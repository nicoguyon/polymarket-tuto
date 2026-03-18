"""
ETAPE 2 — Analyser un marche en profondeur
============================================
On apprend a :
- Lire l'orderbook (bids/asks) via l'API CLOB
- Calculer le spread (ecart achat/vente)
- Evaluer la liquidite reelle
- Detecter les opportunites (scoring simple)

Toujours sans wallet ni proxy (lecture seule).
"""

import json
from py_clob_client.client import ClobClient

# Le CLOB client en mode L0 (lecture seule, pas de cle privee)
CLOB_HOST = "https://clob.polymarket.com"
CHAIN_ID = 137  # Polygon

client = ClobClient(CLOB_HOST, chain_id=CHAIN_ID)


def lire_orderbook(token_id):
    """Recupere l'orderbook (bids + asks) pour un token donne."""
    book = client.get_order_book(token_id)
    return book


def afficher_orderbook(book, titre=""):
    """Affiche l'orderbook de facon lisible."""
    asks = sorted(book.asks, key=lambda x: float(x.price))[:5]
    bids = sorted(book.bids, key=lambda x: float(x.price), reverse=True)[:5]

    print(f"\n📊 ORDERBOOK {titre}")
    print(f"{'─'*45}")

    # Asks (vendeurs) — du plus bas au plus haut
    print("  ASKS (vendeurs)")
    for ask in reversed(asks):
        prix = float(ask.price)
        taille = float(ask.size)
        barre = "█" * min(int(taille / 10), 20)
        print(f"    ${prix:.2f}  {taille:>8.1f} shares  {barre}")

    print(f"  {'- - - '*7} SPREAD")

    # Bids (acheteurs) — du plus haut au plus bas
    print("  BIDS (acheteurs)")
    for bid in bids:
        prix = float(bid.price)
        taille = float(bid.size)
        barre = "█" * min(int(taille / 10), 20)
        print(f"    ${prix:.2f}  {taille:>8.1f} shares  {barre}")

    return bids, asks


def calculer_spread(book):
    """Calcule le spread entre le meilleur bid et le meilleur ask."""
    if not book.bids or not book.asks:
        return None, None, None

    meilleur_bid = max(float(b.price) for b in book.bids)
    meilleur_ask = min(float(a.price) for a in book.asks)
    spread = meilleur_ask - meilleur_bid

    return meilleur_bid, meilleur_ask, spread


def evaluer_opportunite(marche):
    """
    Score simple d'opportunite (0-5) base sur :
    - Volume 24h (liquidite)
    - Prix pres de 50/50 (incertitude = edge potentiel)
    - Prix extreme (<15% ou >85%)
    - Spread serre
    """
    score = 0
    raisons = []

    # Volume
    volume = float(marche.get("volume24hr", 0))
    if volume > 100_000:
        score += 2
        raisons.append(f"gros volume (${volume:,.0f})")
    elif volume > 10_000:
        score += 1
        raisons.append(f"volume correct (${volume:,.0f})")

    # Prix Yes
    prices = marche.get("outcomePrices", "[]")
    if isinstance(prices, str):
        prices = json.loads(prices)
    if prices:
        yes_price = float(prices[0])

        # Pres de 50/50 → marche incertain
        if 0.35 < yes_price < 0.65:
            score += 1
            raisons.append(f"incertain ({yes_price:.0%})")

        # Prix extreme → jeu contrarian
        if yes_price < 0.10 or yes_price > 0.90:
            score += 1
            raisons.append(f"prix extreme ({yes_price:.0%})")

    # Liquidite
    liquidity = float(marche.get("liquidityClob", 0))
    if liquidity > 50_000:
        score += 1
        raisons.append(f"bonne liquidite (${liquidity:,.0f})")

    return score, raisons


# -------------------------------------------------------------------
# Demo : analyser les top marches
# -------------------------------------------------------------------
if __name__ == "__main__":
    import importlib
    mod = importlib.import_module("01_explorer")
    lister_marches = mod.lister_marches
    afficher_marche = mod.afficher_marche

    print("\n📈 ANALYSE DES TOP MARCHES")
    print("=" * 60)

    marches = lister_marches(limite=3)

    for m in marches:
        afficher_marche(m)

        # Recuperer les token IDs pour l'orderbook
        token_ids = m.get("clobTokenIds", "[]")
        if isinstance(token_ids, str):
            token_ids = json.loads(token_ids)

        outcomes = m.get("outcomes", "[]")
        if isinstance(outcomes, str):
            outcomes = json.loads(outcomes)

        # Orderbook du premier outcome (Yes)
        if token_ids:
            book = lire_orderbook(token_ids[0])
            bid, ask, spread = calculer_spread(book)
            if spread is not None:
                afficher_orderbook(book, titre=outcomes[0] if outcomes else "")
                print(f"\n  Spread: ${spread:.3f} ({spread*100:.1f}%)")

        # Score d'opportunite
        score, raisons = evaluer_opportunite(m)
        etoiles = "⭐" * score + "☆" * (5 - score)
        print(f"\n  Score: {etoiles} ({score}/5)")
        for r in raisons:
            print(f"    → {r}")

    print("\n✅ Etape 2 terminee ! Tu sais analyser un marche.")
