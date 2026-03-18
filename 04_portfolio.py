"""
ETAPE 4 — Suivi du portfolio on-chain
=======================================
On apprend a :
- Se connecter a la blockchain Polygon via Web3
- Lire le solde USDC.e d'un wallet
- Recuperer les positions ouvertes (API Data)
- Calculer la valeur totale du portfolio
- Afficher un resume clair

Necessite un wallet (cle privee dans .env) mais PAS de proxy.
"""

import os
import requests
from dotenv import load_dotenv
from web3 import Web3
from eth_account import Account

load_dotenv()

# -------------------------------------------------------------------
# Configuration blockchain
# -------------------------------------------------------------------
POLYGON_RPC = "https://polygon-rpc.com"
USDC_E_ADDRESS = "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174"
DATA_API = "https://data-api.polymarket.com"

# ABI minimal pour lire le solde USDC.e (juste balanceOf + decimals)
ERC20_ABI = [
    {
        "constant": True,
        "inputs": [{"name": "_owner", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"name": "balance", "type": "uint256"}],
        "type": "function",
    },
    {
        "constant": True,
        "inputs": [],
        "name": "decimals",
        "outputs": [{"name": "", "type": "uint8"}],
        "type": "function",
    },
]


def obtenir_wallet():
    """Derive l'adresse du wallet depuis la cle privee .env."""
    private_key = os.getenv("POLYMARKET_PRIVATE_KEY")
    if not private_key:
        print("⚠️  POLYMARKET_PRIVATE_KEY manquante dans .env")
        print("   → Copie .env.example en .env et remplis ta cle privee")
        return None
    account = Account.from_key(private_key)
    return account.address


def lire_solde_usdc(wallet_address):
    """Lit le solde USDC.e on-chain via Web3."""
    w3 = Web3(Web3.HTTPProvider(POLYGON_RPC))
    if not w3.is_connected():
        print("❌ Impossible de se connecter a Polygon RPC")
        return 0

    contrat = w3.eth.contract(
        address=Web3.to_checksum_address(USDC_E_ADDRESS),
        abi=ERC20_ABI,
    )
    solde_raw = contrat.functions.balanceOf(
        Web3.to_checksum_address(wallet_address)
    ).call()
    decimals = contrat.functions.decimals().call()
    solde = solde_raw / (10 ** decimals)
    return solde


def lire_solde_matic(wallet_address):
    """Lit le solde MATIC (gas token) on-chain."""
    w3 = Web3(Web3.HTTPProvider(POLYGON_RPC))
    solde_wei = w3.eth.get_balance(Web3.to_checksum_address(wallet_address))
    return w3.from_wei(solde_wei, "ether")


def lire_positions(wallet_address):
    """Recupere les positions ouvertes via l'API Data."""
    try:
        resp = requests.get(
            f"{DATA_API}/positions",
            params={"user": wallet_address.lower()},
            timeout=15,
        )
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"⚠️  Erreur positions: {e}")
        return []


def afficher_portfolio(wallet_address):
    """Affiche un resume complet du portfolio."""
    print(f"\n💰 PORTFOLIO")
    print(f"{'='*60}")
    print(f"  Wallet : {wallet_address}")
    print(f"  Chain  : Polygon (MATIC)")
    print(f"{'─'*60}")

    # Soldes on-chain
    usdc = lire_solde_usdc(wallet_address)
    matic = lire_solde_matic(wallet_address)
    print(f"\n  📦 SOLDES ON-CHAIN")
    print(f"     USDC.e : ${usdc:,.2f}")
    print(f"     MATIC  : {matic:,.4f}")

    # Positions
    positions = lire_positions(wallet_address)
    positions_actives = [p for p in positions if float(p.get("size", 0)) > 0]

    valeur_positions = 0
    if positions_actives:
        print(f"\n  📊 POSITIONS OUVERTES ({len(positions_actives)})")
        for pos in positions_actives:
            titre = pos.get("title", pos.get("asset", "?"))
            taille = float(pos.get("size", 0))
            prix_actuel = float(pos.get("curPrice", 0))
            prix_achat = float(pos.get("avgPrice", 0))
            valeur = taille * prix_actuel
            pnl = (prix_actuel - prix_achat) * taille if prix_achat > 0 else 0
            pnl_pct = ((prix_actuel / prix_achat) - 1) * 100 if prix_achat > 0 else 0

            emoji_pnl = "🟢" if pnl >= 0 else "🔴"
            print(f"     {emoji_pnl} {titre[:40]:40s}")
            print(f"        {taille:.0f} shares @ ${prix_actuel:.2f} = ${valeur:.2f}  "
                  f"(PnL: {pnl:+.2f}$ / {pnl_pct:+.1f}%)")
            valeur_positions += valeur
    else:
        print(f"\n  📊 Aucune position ouverte")

    # Total
    total = usdc + valeur_positions
    print(f"\n  {'─'*50}")
    print(f"  💵 Cash      : ${usdc:,.2f}")
    print(f"  📈 Positions : ${valeur_positions:,.2f}")
    print(f"  {'━'*50}")
    print(f"  🏦 TOTAL     : ${total:,.2f}")

    return total


# -------------------------------------------------------------------
# Point d'entree
# -------------------------------------------------------------------
if __name__ == "__main__":
    wallet = obtenir_wallet()
    if wallet:
        afficher_portfolio(wallet)
    else:
        # Demo avec un wallet public connu (lecture seule)
        print("\n💡 Mode demo (pas de .env) — utilise un wallet public")
        demo_wallet = "0x03665Cb130Bbb1DAECA93A5d5A944afee61E631C"
        afficher_portfolio(demo_wallet)

    print("\n✅ Etape 4 terminee ! Tu sais lire un portfolio on-chain.")
