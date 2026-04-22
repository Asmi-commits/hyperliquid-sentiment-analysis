# Hyperliquid × Bitcoin Sentiment — Analytics CLI

Explores the relationship between **Bitcoin market sentiment** (Fear & Greed Index) and **trader performance** on Hyperliquid, across 211,224 trades from May 2023 to May 2025.

---

## Datasets Used

| Dataset | Rows | Source |
|---|---|---|
| Hyperliquid Historical Trades | 211,224 | Hyperliquid |
| Bitcoin Fear & Greed Index | 852 days | Alternative.me |

---

## Setup

```bash
# 1. Clone the repo
git clone https://github.com/Asmi-commits/hyperliquid-sentiment-analysis.git
cd hyperliquid-sentiment-analysis

# 2. Install dependencies
pip install pandas numpy tabulate colorama

# 3. Run any command
python trade_analytics.py summary
```

---

## CLI Commands

```bash
python trade_analytics.py summary       # Portfolio-wide overview
python trade_analytics.py sentiment     # PnL & win-rate by Fear/Greed regime
python trade_analytics.py traders       # Leaderboard of all 32 traders
python trade_analytics.py coins         # Top coins by PnL and volume
python trade_analytics.py monthly       # Month-by-month trends vs FG index
python trade_analytics.py directions    # Long vs Short by sentiment
python trade_analytics.py extremes      # Best & worst single trading days
python trade_analytics.py insights      # 7 key strategy insights
python trade_analytics.py all           # Run every report

# Deep-dives
python trade_analytics.py trader 0xb123   # Any partial wallet address
python trade_analytics.py coin BTC
python trade_analytics.py coin HYPE
```

---

## Key Findings

| Finding | Detail |
|---|---|
| **Fear = most profitable regime** | $3.36M total PnL, short sellers avg $207/trade |
| **Extreme Greed = highest win rate** | 89.2% of trades profitable |
| **Fear = biggest position sizes** | Avg $7,816/trade — 2.5× larger than Extreme Greed |
| **Best coin in Fear** | ETH avg $472/trade, SOL avg $360/trade |
| **Most traded coin** | HYPE — 68,005 trades |
| **Top trader** | $2.14M PnL across 6,279 trades |
| **FG correlation** | Near-zero (0.009) at trade level — regime patterns matter, not daily values |

---

## Project Structure

```
├── trade_analytics.py     # CLI analytics tool (all reports)
├── analytics_merged.csv   # Pre-merged dataset (trades + sentiment)
├── trader_data.csv        # Raw Hyperliquid trade data
├── fear_greed.csv         # Bitcoin Fear & Greed Index
└── README.md
```

---


```