"""
ETAPE 5 — Passer des ordres (Buy / Sell)
==========================================
On apprend a :
- Configurer le CLOB client en mode L2 (trading)
- Signer des ordres avec sa cle privee (EIP-712)
- Passer un ordre d'achat (limit order)
- Passer un ordre de vente
- Gerer les ordres ouverts (lister, annuler)

⚠️  NECESSITE :
- Un wallet avec des fonds (USDC.e sur Polygon)
- Un proxy residentiel Canada (France/US/UK geo-bloques)
- curl_cffi installe (pip install curl_cffi)
"""

import os
import json
from dotenv import load_dotenv
from py_clob_client.client import ClobClient
from py_clob_client.clob_types import OrderArgs
from py_clob_client.order_builder.constants import BUY, SELL

load_dotenv()

CLOB_HOST = "https://clob.polymarket.com"
CHAIN_ID = 137


# -------------------------------------------------------------------
# Setup du proxy (obligatoire pour POST)
# -------------------------------------------------------------------
def configurer_proxy():
    """
    Monkey-patch le CLOB client pour router les POST via un proxy.
    Polymarket bloque les IP francaises/US/UK.
    On utilise un proxy residentiel Canada + curl_cffi pour le TLS.
    """
    proxy_url = os.getenv("RESIDENTIAL_PROXY")
    if not proxy_url:
        print("⚠️  RESIDENTIAL_PROXY manquant dans .env")
        print("   Sans proxy, les ordres seront refuses (geo-blocking)")
        return False

    try:
        from curl_cffi import requests as cffi_requests
        import py_clob_client.http_helpers.helpers as helpers

        proxies = {"http": proxy_url, "https": proxy_url}
        original_request = helpers.request

        def proxied_request(endpoint, method, headers=None, data=None, params=None):
            """Intercepte les requetes POST pour les envoyer via le proxy."""
            if method.upper() == "POST":
                resp = cffi_requests.request(
                    method, endpoint,
                    headers=headers,
                    data=data,
                    params=params,
                    proxies=proxies,
                    impersonate="chrome131",
                    timeout=30,
                )
                resp.raise_for_status()
                return resp.json()
            return original_request(endpoint, method, headers, data, params)

        helpers.request = proxied_request
        print("✅ Proxy configure (Canada)")
        return True

    except ImportError:
        print("❌ curl_cffi non installe : pip install curl_cffi")
        return False


# -------------------------------------------------------------------
# Creation du client CLOB en mode L2 (trading)
# -------------------------------------------------------------------
def creer_client_trading():
    """
    Cree un client CLOB authentifie (niveau L2).
    L0 = lecture seule
    L1 = signe mais pas de creds API
    L2 = creds API derives → peut placer des ordres
    """
    private_key = os.getenv("POLYMARKET_PRIVATE_KEY")
    if not private_key:
        print("❌ POLYMARKET_PRIVATE_KEY manquante dans .env")
        return None

    # Configurer le proxy AVANT de creer le client
    configurer_proxy()

    # Creer le client avec la cle privee
    client = ClobClient(
        CLOB_HOST,
        key=private_key,
        chain_id=CHAIN_ID,
    )

    # Deriver les credentials API (signature EIP-712)
    try:
        creds = client.create_or_derive_api_creds()
        client.set_api_creds(creds)
        print(f"✅ Client L2 pret (API key: {creds.api_key[:8]}...)")
        return client
    except Exception as e:
        print(f"❌ Erreur auth: {e}")
        return None


# -------------------------------------------------------------------
# Passer un ordre d'achat
# -------------------------------------------------------------------
def acheter(client, token_id, prix, montant_usd):
    """
    Place un ordre d'achat limit.

    Args:
        token_id: ID du token (Yes ou No) — depuis l'API Gamma
        prix: Prix par share (0.01 a 0.99)
        montant_usd: Montant en dollars a investir

    Le nombre de shares est calcule : shares = montant / prix
    """
    shares = montant_usd / prix

    print(f"\n🛒 ACHAT")
    print(f"   Token  : {token_id[:20]}...")
    print(f"   Prix   : ${prix:.2f} par share")
    print(f"   Montant: ${montant_usd:.2f} → {shares:.0f} shares")

    order = client.create_order(OrderArgs(
        token_id=token_id,
        price=prix,
        size=shares,
        side=BUY,
    ))

    result = client.post_order(order)
    print(f"   ✅ Ordre place ! ID: {result.get('orderID', 'N/A')}")
    return result


# -------------------------------------------------------------------
# Passer un ordre de vente
# -------------------------------------------------------------------
def vendre(client, token_id, prix, shares):
    """
    Place un ordre de vente limit.

    Args:
        token_id: ID du token qu'on possede
        prix: Prix de vente souhaite (0.01 a 0.99)
        shares: Nombre de shares a vendre
    """
    print(f"\n💸 VENTE")
    print(f"   Token  : {token_id[:20]}...")
    print(f"   Prix   : ${prix:.2f} par share")
    print(f"   Shares : {shares:.0f}")

    order = client.create_order(OrderArgs(
        token_id=token_id,
        price=prix,
        size=shares,
        side=SELL,
    ))

    result = client.post_order(order)
    print(f"   ✅ Ordre place ! ID: {result.get('orderID', 'N/A')}")
    return result


# -------------------------------------------------------------------
# Gestion des ordres
# -------------------------------------------------------------------
def lister_ordres(client):
    """Affiche tous les ordres ouverts."""
    ordres = client.get_orders()
    if not ordres:
        print("\n📋 Aucun ordre ouvert")
        return []

    print(f"\n📋 ORDRES OUVERTS ({len(ordres)})")
    for o in ordres:
        side = "BUY" if o.get("side") == "BUY" else "SELL"
        emoji = "🟢" if side == "BUY" else "🔴"
        print(f"   {emoji} {side} {float(o.get('size', 0)):.0f} shares "
              f"@ ${float(o.get('price', 0)):.2f} — ID: {o.get('id', '?')[:12]}...")
    return ordres


def annuler_ordre(client, order_id):
    """Annule un ordre specifique."""
    result = client.cancel(order_id)
    print(f"   🗑️  Ordre {order_id[:12]}... annule")
    return result


def annuler_tous(client):
    """Annule TOUS les ordres ouverts."""
    result = client.cancel_all()
    print("   🗑️  Tous les ordres annules")
    return result


# -------------------------------------------------------------------
# Point d'entree — Demo interactive
# -------------------------------------------------------------------
if __name__ == "__main__":
    print("\n⚡ MODULE DE TRADING POLYMARKET")
    print("=" * 60)
    print("⚠️  Ce module passe de VRAIS ordres avec de VRAI argent !")
    print("   Assure-toi d'avoir configure .env avec ta cle + proxy\n")

    client = creer_client_trading()
    if not client:
        print("\n💡 Pour tester sans risque :")
        print("   1. Cree un nouveau wallet Polygon (MetaMask)")
        print("   2. Envoie quelques $ en USDC.e dessus")
        print("   3. Mets la cle privee dans .env")
        print("   4. Configure un proxy residentiel Canada")
        exit(1)

    # Lister les ordres existants
    lister_ordres(client)

    print("\n💡 Pour acheter, utilise dans ton code :")
    print('   acheter(client, token_id="...", prix=0.55, montant_usd=5)')
    print("\n💡 Pour vendre :")
    print('   vendre(client, token_id="...", prix=0.70, shares=10)')

    print("\n✅ Etape 5 terminee ! Tu sais placer des ordres sur Polymarket.")
