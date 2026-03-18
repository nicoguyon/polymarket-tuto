"""
ETAPE 6 — Bot complet CLI
===========================
Combine tout : explorer, analyser, signaux, portfolio, trading.

Usage :
    python3 bot.py search "Trump"
    python3 bot.py top
    python3 bot.py analyze <condition_id>
    python3 bot.py book <token_id>
    python3 bot.py signals
    python3 bot.py portfolio
    python3 bot.py buy <token_id> <prix> <montant>
    python3 bot.py sell <token_id> <prix> <shares>
    python3 bot.py orders
    python3 bot.py cancel <order_id>
    python3 bot.py scan
"""

import sys
import json

# On importe depuis les fichiers numerotes (01_, 02_, etc.)
# Python accepte ces noms via importlib
import importlib
explorer = importlib.import_module("01_explorer")
analyser = importlib.import_module("02_analyser")
signaux = importlib.import_module("03_signaux")
portfolio = importlib.import_module("04_portfolio")
trader = importlib.import_module("05_trader")

# Raccourcis
lister_marches = explorer.lister_marches
chercher_marche = explorer.chercher_marche
afficher_marche = explorer.afficher_marche
details_marche = explorer.details_marche
lire_orderbook = analyser.lire_orderbook
afficher_orderbook = analyser.afficher_orderbook
calculer_spread = analyser.calculer_spread
evaluer_opportunite = analyser.evaluer_opportunite
analyser_signaux = signaux.analyser_signaux
obtenir_wallet = portfolio.obtenir_wallet
afficher_portfolio = portfolio.afficher_portfolio
creer_client_trading = trader.creer_client_trading
acheter = trader.acheter
vendre = trader.vendre
lister_ordres = trader.lister_ordres
annuler_ordre = trader.annuler_ordre


def cmd_top(n=10):
    """Affiche les N marches les plus actifs."""
    print(f"\n🏆 TOP {n} MARCHES POLYMARKET")
    marches = lister_marches(limite=n)
    for m in marches:
        afficher_marche(m)


def cmd_search(query):
    """Cherche des marches par mot-cle."""
    print(f"\n🔎 Recherche : '{query}'")
    resultats = chercher_marche(query)
    if not resultats:
        print("   Aucun resultat.")
        return
    for m in resultats:
        afficher_marche(m)
        score, raisons = evaluer_opportunite(m)
        print(f"   Score: {'⭐'*score}{'☆'*(5-score)} — {', '.join(raisons)}")


def cmd_analyze(condition_id):
    """Analyse detaillee d'un marche."""
    m = details_marche(condition_id)
    if not m:
        print(f"❌ Marche introuvable : {condition_id}")
        return
    afficher_marche(m)

    # Orderbook
    token_ids = m.get("clobTokenIds", "[]")
    if isinstance(token_ids, str):
        token_ids = json.loads(token_ids)
    outcomes = m.get("outcomes", "[]")
    if isinstance(outcomes, str):
        outcomes = json.loads(outcomes)

    for i, tid in enumerate(token_ids):
        nom = outcomes[i] if i < len(outcomes) else f"Outcome {i}"
        book = lire_orderbook(tid)
        afficher_orderbook(book, titre=nom)
        bid, ask, spread = calculer_spread(book)
        if spread is not None:
            print(f"   Spread: ${spread:.3f} ({spread*100:.1f}%)")

    # Score
    score, raisons = evaluer_opportunite(m)
    print(f"\n   Score: {'⭐'*score}{'☆'*(5-score)}")
    for r in raisons:
        print(f"   → {r}")


def cmd_book(token_id):
    """Affiche l'orderbook d'un token."""
    book = lire_orderbook(token_id)
    afficher_orderbook(book)
    bid, ask, spread = calculer_spread(book)
    if spread is not None:
        print(f"\n   Best Bid: ${bid:.3f}")
        print(f"   Best Ask: ${ask:.3f}")
        print(f"   Spread  : ${spread:.3f} ({spread*100:.1f}%)")


def cmd_scan():
    """Scan les marches pour trouver des opportunites."""
    print("\n🔍 SCAN DES OPPORTUNITES")
    print("=" * 60)
    marches = lister_marches(limite=50)

    opportunites = []
    for m in marches:
        score, raisons = evaluer_opportunite(m)
        if score >= 3:
            opportunites.append((score, m, raisons))

    opportunites.sort(key=lambda x: x[0], reverse=True)

    if not opportunites:
        print("   Aucune opportunite forte detectee.")
        return

    print(f"   {len(opportunites)} opportunite(s) trouvee(s) :\n")
    for score, m, raisons in opportunites[:10]:
        question = m.get("question", "?")
        print(f"   {'⭐'*score} {question[:60]}")
        for r in raisons:
            print(f"      → {r}")
        print()


def cmd_buy(token_id, prix, montant):
    """Place un ordre d'achat."""
    client = creer_client_trading()
    if client:
        acheter(client, token_id, float(prix), float(montant))


def cmd_sell(token_id, prix, shares):
    """Place un ordre de vente."""
    client = creer_client_trading()
    if client:
        vendre(client, token_id, float(prix), float(shares))


def cmd_orders():
    """Liste les ordres ouverts."""
    client = creer_client_trading()
    if client:
        lister_ordres(client)


def cmd_cancel(order_id):
    """Annule un ordre."""
    client = creer_client_trading()
    if client:
        annuler_ordre(client, order_id)


def aide():
    """Affiche l'aide."""
    print("""
🤖 BOT POLYMARKET — Commandes disponibles

  EXPLORER (sans wallet)
    python3 bot.py top [N]              Top N marches (defaut: 10)
    python3 bot.py search "query"       Chercher un marche
    python3 bot.py analyze <id>         Analyse detaillee
    python3 bot.py book <token_id>      Orderbook d'un token
    python3 bot.py scan                 Scanner les opportunites

  SIGNAUX
    python3 bot.py signals              5 signaux crypto → decision

  PORTFOLIO (wallet requis)
    python3 bot.py portfolio            Soldes + positions + PnL

  TRADING (wallet + proxy requis)
    python3 bot.py buy <token> <prix> <$>     Acheter
    python3 bot.py sell <token> <prix> <qty>  Vendre
    python3 bot.py orders                     Ordres ouverts
    python3 bot.py cancel <order_id>          Annuler un ordre
""")


# -------------------------------------------------------------------
# Dispatch des commandes
# -------------------------------------------------------------------
if __name__ == "__main__":
    args = sys.argv[1:]

    if not args or args[0] in ("help", "--help", "-h"):
        aide()
    elif args[0] == "top":
        cmd_top(int(args[1]) if len(args) > 1 else 10)
    elif args[0] == "search" and len(args) > 1:
        cmd_search(" ".join(args[1:]))
    elif args[0] == "analyze" and len(args) > 1:
        cmd_analyze(args[1])
    elif args[0] == "book" and len(args) > 1:
        cmd_book(args[1])
    elif args[0] == "scan":
        cmd_scan()
    elif args[0] == "signals":
        analyser_signaux()
    elif args[0] == "portfolio":
        wallet = obtenir_wallet()
        if wallet:
            afficher_portfolio(wallet)
    elif args[0] == "buy" and len(args) == 4:
        cmd_buy(args[1], args[2], args[3])
    elif args[0] == "sell" and len(args) == 4:
        cmd_sell(args[1], args[2], args[3])
    elif args[0] == "orders":
        cmd_orders()
    elif args[0] == "cancel" and len(args) > 1:
        cmd_cancel(args[1])
    else:
        print(f"❌ Commande inconnue : {args[0]}")
        aide()
