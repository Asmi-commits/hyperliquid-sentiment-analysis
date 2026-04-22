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
## Sample Output

<img width="866" height="421" alt="Screenshot 2026-04-22 at 3 07 52 AM" src="https://github.com/user-attachments/assets/5ac139a0-7f48-42fd-a1b5-1f0bb0844ba7" />

<img width="866" height="357" alt="Screenshot 2026-04-22 at 3 15 41 AM" src="https://github.com/user-attachments/assets/3331eb2d-cff6-4fd3-aa36-912d8da88b94" />


<img width="866" height="444" alt="Screenshot 2026-04-22 at 3 15 57 AM" src="https://github.com/user-attachments/assets/ee8293de-f303-4f3e-9bfc-8b1fa6c41630" />

<img width="893" height="404" alt="Screenshot 2026-04-22 at 3 17 23 AM" src="https://github.com/user-attachments/assets/5e8af371-4fe2-47ab-a59f-1a49df7a897b" />


<img width="893" height="448" alt="Screenshot 2026-04-22 at 3 17 37 AM" src="https://github.com/user-attachments/assets/a674d007-b264-48bf-9e15-c8c640ac8998" />

<img width="893" height="575" alt="Screenshot 2026-04-22 at 9 52 06 AM" src="https://github.com/user-attachments/assets/68b42133-7286-4ee0-abe3-cb7eed7dac91" />


<img width="893" height="464" alt="Screenshot 2026-04-22 at 9 52 20 AM" src="https://github.com/user-attachments/assets/47fe56bc-a7b8-4ce6-91be-c9c70508fca0" />



<img width="893" height="427" alt="Screenshot 2026-04-22 at 9 53 00 AM" src="https://github.com/user-attachments/assets/ea359278-37c5-4ca9-b9f4-d03c887fdf6f" />

```
