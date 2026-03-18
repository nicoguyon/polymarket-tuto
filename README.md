# Bot de Trading Polymarket - Tutoriel

Bot Python pour trader sur les marches predictifs Polymarket (blockchain Polygon).

## Structure du tutoriel

| Etape | Fichier | Ce qu'on apprend |
|-------|---------|------------------|
| 1 | `01_explorer.py` | Appeler l'API, lister les marches, chercher |
| 2 | `02_analyser.py` | Lire l'orderbook, calculer le spread, evaluer un marche |
| 3 | `03_signaux.py` | Moteur de signaux crypto (5 indicateurs externes) |
| 4 | `04_portfolio.py` | Lire le wallet on-chain, suivre les positions |
| 5 | `05_trader.py` | Placer des ordres (buy/sell) via le CLOB |
| 6 | `bot.py` | Bot complet CLI qui combine tout |

## Setup

```bash
cd polymarket-tuto
pip install requests py-clob-client web3 eth-account curl_cffi python-dotenv
cp .env.example .env   # Remplir avec ses cles
```

## APIs utilisees

| API | URL | Auth | Usage |
|-----|-----|------|-------|
| Gamma | gamma-api.polymarket.com | Aucune | Marches, recherche |
| CLOB | clob.polymarket.com | Cle privee | Trading, orderbook |
| Data | data-api.polymarket.com | Aucune | Positions, portfolio |
| CoinGecko | api.coingecko.com | Aucune | Prix crypto |
| Alternative.me | alternative.me/crypto | Aucune | Fear & Greed Index |

## Important

- Polymarket est geo-bloque en France/US/UK → proxy residentiel Canada obligatoire pour trader
- Les etapes 1-4 fonctionnent SANS proxy (lecture seule)
- L'etape 5+ necessite un proxy + wallet avec des fonds
