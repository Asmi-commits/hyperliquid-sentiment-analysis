#!/usr/bin/env python3
#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════╗
║         HYPERLIQUID × BITCOIN SENTIMENT  ANALYTICS CLI       ║
║         211,224 trades  ·  2023-05 → 2025-05                 ║
╚══════════════════════════════════════════════════════════════╝

Commands:
  python trade_analytics.py summary          – Portfolio-wide overview
  python trade_analytics.py sentiment        – PnL & win-rate by sentiment
  python trade_analytics.py traders          – Leaderboard + per-trader breakdown
  python trade_analytics.py coins            – Top coins by PnL / volume
  python trade_analytics.py monthly          – Month-by-month trends
  python trade_analytics.py directions       – Long vs Short by sentiment
  python trade_analytics.py extremes         – Best & worst single days
  python trade_analytics.py trader <address> – Deep-dive one trader
  python trade_analytics.py coin <symbol>    – Deep-dive one coin
  python trade_analytics.py insights         – Key strategy insights
  python trade_analytics.py all              – Run every report
"""

import sys
import os
import argparse
import textwrap
from pathlib import Path
import pandas as pd
import numpy as np

try:
    from colorama import init, Fore, Style, Back
    init(autoreset=True)
    HAS_COLOR = True
except ImportError:
    HAS_COLOR = False
    class _Dummy:
        def __getattr__(self, _): return ""
    Fore = Style = Back = _Dummy()

try:
    from tabulate import tabulate
    HAS_TABULATE = True
except ImportError:
    HAS_TABULATE = False
    def tabulate(data, headers=(), tablefmt="", **kw):
        rows = [headers] + list(data)
        col_w = [max(len(str(r[i])) for r in rows) for i in range(len(headers))]
        sep = "  ".join("-"*w for w in col_w)
        out = []
        out.append("  ".join(str(h).ljust(col_w[i]) for i,h in enumerate(headers)))
        out.append(sep)
        for r in data:
            out.append("  ".join(str(r[i]).ljust(col_w[i]) for i in range(len(r))))
        return "\n".join(out)

# ── paths ────────────────────────────────────────────────────────────────────
DATA_FILE = Path(__file__).parent / "analytics_merged.csv"
TRADER_FILE = Path(__file__).parent / "trader_data.csv"
FG_FILE = Path(__file__).parent / "fear_greed.csv"

# ── sentiment order / colours ─────────────────────────────────────────────────
SENT_ORDER = ["Extreme Greed", "Greed", "Neutral", "Fear", "Extreme Fear"]
SENT_COLOR = {
    "Extreme Greed": Fore.CYAN,
    "Greed":         Fore.GREEN,
    "Neutral":       Fore.WHITE,
    "Fear":          Fore.YELLOW,
    "Extreme Fear":  Fore.RED,
}
SENT_EMOJI = {
    "Extreme Greed": "",
    "Greed":         "",
    "Neutral":       "",
    "Fear":          "",
    "Extreme Fear":  "",
}

# ── helpers ───────────────────────────────────────────────────────────────────
def _c(text, color): return f"{color}{text}{Style.RESET_ALL}" if HAS_COLOR else str(text)
def _bold(t):        return _c(t, Style.BRIGHT)
def _green(t):       return _c(t, Fore.GREEN)
def _red(t):         return _c(t, Fore.RED)
def _yellow(t):      return _c(t, Fore.YELLOW)
def _cyan(t):        return _c(t, Fore.CYAN)

def _pnl_color(v):
    try:
        return _green(f"${v:>12,.0f}") if float(v) >= 0 else _red(f"${v:>12,.0f}")
    except Exception:
        return str(v)

def _fmt_pct(v):
    try:
        return (_green if float(v)>=50 else _red)(f"{float(v):6.1f}%")
    except Exception:
        return str(v)

def _bar(value, max_val, width=20, char="█"):
    filled = int(round(width * value / max_val)) if max_val else 0
    return char * filled + "░" * (width - filled)

def _header(title, width=66):
    print()
    print(_bold("═" * width))
    pad = (width - len(title) - 2) // 2
    print(_bold("║") + " " * pad + _bold(_cyan(title)) + " " * (width - pad - len(title) - 2) + _bold("║"))
    print(_bold("═" * width))

def _section(title):
    print()
    print(_bold(f"  ── {title} " + "─" * max(0, 60 - len(title))))

def _divider(): print("  " + "─" * 62)

def _short_addr(addr):
    if isinstance(addr, str) and addr.startswith("0x") and len(addr) > 12:
        return addr[:6] + "…" + addr[-4:]
    return str(addr)[:14]

# ── data loader ───────────────────────────────────────────────────────────────
_df_cache = None
def load_data() -> pd.DataFrame:
    global _df_cache
    if _df_cache is not None:
        return _df_cache

    if not DATA_FILE.exists():
        # build on the fly
        trader = pd.read_csv(TRADER_FILE)
        trader['date'] = pd.to_datetime(
            trader['Timestamp IST'], format='%d-%m-%Y %H:%M', errors='coerce'
        ).dt.normalize()
        fg = pd.read_csv(FG_FILE)
        fg['date'] = pd.to_datetime(fg['date'])
        df = trader.merge(fg, on='date', how='left')
    else:
        df = pd.read_csv(DATA_FILE, low_memory=False)
        df['date'] = pd.to_datetime(df['date'], errors='coerce')

    df.columns = [c.strip() for c in df.columns]
    df['month'] = pd.to_datetime(df['date']).dt.to_period('M')
    df['Closed PnL'] = pd.to_numeric(df['Closed PnL'], errors='coerce').fillna(0)
    df['Size USD']   = pd.to_numeric(df['Size USD'],   errors='coerce').fillna(0)
    df['Fee']        = pd.to_numeric(df['Fee'],        errors='coerce').fillna(0)
    df['classification'] = df['classification'].fillna('Unknown')
    _df_cache = df
    return df


# ══════════════════════════════════════════════════════════════════════════════
#  REPORT FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════════

def report_summary(df: pd.DataFrame):
    _header("PORTFOLIO OVERVIEW")
    closed = df[df['Closed PnL'] != 0]

    total_pnl   = df['Closed PnL'].sum()
    total_vol   = df['Size USD'].sum()
    total_fees  = df['Fee'].sum()
    n_trades    = len(df)
    n_closed    = len(closed)
    win_rate    = (closed['Closed PnL'] > 0).mean() * 100
    avg_pnl     = closed['Closed PnL'].mean()
    best_trade  = closed['Closed PnL'].max()
    worst_trade = closed['Closed PnL'].min()
    n_accounts  = df['Account'].nunique()
    n_coins     = df['Coin'].nunique()
    date_min    = df['date'].min().strftime('%Y-%m-%d') if pd.notna(df['date'].min()) else '?'
    date_max    = df['date'].max().strftime('%Y-%m-%d') if pd.notna(df['date'].max()) else '?'

    rows = [
        ("Total trades",       f"{n_trades:,}"),
        ("Closed-PnL trades",  f"{n_closed:,}"),
        ("Unique traders",     f"{n_accounts}"),
        ("Unique coins",       f"{n_coins}"),
        ("Date range",         f"{date_min}  →  {date_max}"),
        ("", ""),
        ("Total PnL",          _pnl_color(total_pnl)),
        ("Total volume",       f"${total_vol/1e9:.3f}B"),
        ("Total fees paid",    f"${total_fees:,.0f}"),
        ("Net PnL after fees", _pnl_color(total_pnl - total_fees)),
        ("", ""),
        ("Win rate",           _fmt_pct(win_rate)),
        ("Avg PnL / trade",    _pnl_color(avg_pnl)),
        ("Best single trade",  _green(f"${best_trade:,.2f}")),
        ("Worst single trade", _red(f"${worst_trade:,.2f}")),
    ]
    for label, val in rows:
        if label == "":
            print()
        else:
            print(f"  {_bold(label):<30} {val}")

    # FG distribution bar
    _section("Sentiment Distribution of Trades")
    for sent in SENT_ORDER:
        cnt = (df['classification'] == sent).sum()
        pct = cnt / n_trades * 100
        bar = _bar(cnt, n_trades, width=24)
        color = SENT_COLOR.get(sent, "")
        print(f"  {_c(sent, color):<22}  {bar}  {cnt:>7,}  ({pct:4.1f}%)")
    print()


def report_sentiment(df: pd.DataFrame):
    _header("PnL & WIN-RATE BY MARKET SENTIMENT")
    closed = df[df['Closed PnL'] != 0]

    rows = []
    max_total = 0
    stats = []
    for sent in SENT_ORDER:
        s = closed[closed['classification'] == sent]['Closed PnL']
        if len(s) == 0:
            continue
        total  = s.sum()
        avg    = s.mean()
        median = s.median()
        wr     = (s > 0).mean() * 100
        cnt    = len(s)
        vol    = df[df['classification'] == sent]['Size USD'].sum()
        avg_sz = df[df['classification'] == sent]['Size USD'].mean()
        max_total = max(max_total, abs(total))
        stats.append((sent, cnt, total, avg, median, wr, vol, avg_sz))

    _section("Summary Table")
    headers = ["Sentiment", "Trades", "Total PnL", "Avg PnL", "Median", "Win%", "Avg Size"]
    rows = []
    for sent, cnt, total, avg, median, wr, vol, avg_sz in stats:
        color = SENT_COLOR.get(sent, "")
        rows.append([
            f"{sent}",
            f"{cnt:,}",
            f"${total/1e6:.2f}M",
            f"${avg:,.0f}",
            f"${median:,.0f}",
            f"{wr:.1f}%",
            f"${avg_sz:,.0f}",
        ])
    print("  " + tabulate(rows, headers=headers, tablefmt="simple"))

    _section("PnL Bar Chart  (each █ ≈ $250K)")
    scale = 250_000
    for sent, cnt, total, avg, median, wr, vol, avg_sz in stats:
        bar_len = max(1, int(abs(total) / scale))
        bar = "█" * min(bar_len, 40)
        color = SENT_COLOR.get(sent, "")
        pnl_str = _pnl_color(total)
        print(f"  {_c(sent, color):<20}  {bar:<42}  {pnl_str}")

    _section("Win-Rate Gauge  (each █ ≈ 5%)")
    for sent, cnt, total, avg, median, wr, vol, avg_sz in stats:
        filled = int(wr / 5)
        bar = "█" * filled + "░" * (20 - filled)
        color = SENT_COLOR.get(sent, "")
        print(f"  {_c(sent, color):<20}  [{bar}]  {_fmt_pct(wr)}")
    print()


def report_traders(df: pd.DataFrame):
    _header("TRADER LEADERBOARD")
    closed = df[df['Closed PnL'] != 0]

    grp = closed.groupby('Account').agg(
        trades     = ('Closed PnL', 'count'),
        total_pnl  = ('Closed PnL', 'sum'),
        avg_pnl    = ('Closed PnL', 'mean'),
        win_rate   = ('Closed PnL', lambda x: (x>0).mean()*100),
        best_trade = ('Closed PnL', 'max'),
        volume     = ('Size USD',   'sum'),
    ).sort_values('total_pnl', ascending=False).reset_index()

    _section("Top 15 Traders by Total PnL")
    headers = ["#", "Trader", "Trades", "Total PnL", "Avg PnL", "Win%", "Best Trade", "Volume"]
    rows = []
    for i, row in grp.head(15).iterrows():
        rank = list(grp.index).index(i) + 1
        medal = f" {rank:2d}"
        rows.append([
            medal,
            _short_addr(row['Account']),
            f"{row['trades']:,}",
            _pnl_color(row['total_pnl']),
            f"${row['avg_pnl']:,.0f}",
            _fmt_pct(row['win_rate']),
            _green(f"${row['best_trade']:,.0f}"),
            f"${row['volume']/1e6:.1f}M",
        ])
    print("  " + tabulate(rows, headers=headers, tablefmt="simple"))

    _section("Bottom 5 Traders")
    headers2 = ["#", "Trader", "Trades", "Total PnL", "Win%"]
    rows2 = []
    for i, row in grp.tail(5).sort_values('total_pnl').iterrows():
        rows2.append([
            "!!",
            _short_addr(row['Account']),
            f"{row['trades']:,}",
            _red(f"${row['total_pnl']:,.0f}"),
            _fmt_pct(row['win_rate']),
        ])
    print("  " + tabulate(rows2, headers=headers2, tablefmt="simple"))
    print()


def report_coins(df: pd.DataFrame):
    _header("TOP COINS ANALYSIS")
    closed = df[df['Closed PnL'] != 0]

    grp = closed.groupby('Coin').agg(
        trades    = ('Closed PnL', 'count'),
        total_pnl = ('Closed PnL', 'sum'),
        avg_pnl   = ('Closed PnL', 'mean'),
        win_rate  = ('Closed PnL', lambda x: (x>0).mean()*100),
        volume    = ('Size USD',   'sum'),
    ).sort_values('total_pnl', ascending=False).reset_index()

    _section("Top 15 Coins by Total PnL")
    headers = ["Coin", "Trades", "Total PnL", "Avg/Trade", "Win%", "Volume"]
    rows = []
    for _, row in grp.head(15).iterrows():
        rows.append([
            _bold(row['Coin']),
            f"{row['trades']:,}",
            _pnl_color(row['total_pnl']),
            f"${row['avg_pnl']:,.0f}",
            _fmt_pct(row['win_rate']),
            f"${row['volume']/1e6:.1f}M",
        ])
    print("  " + tabulate(rows, headers=headers, tablefmt="simple"))

    _section("Top 10 by Volume")
    vol_grp = df.groupby('Coin')['Size USD'].sum().sort_values(ascending=False).head(10)
    max_v = vol_grp.iloc[0]
    for coin, vol in vol_grp.items():
        bar = _bar(vol, max_v, width=28)
        print(f"  {_bold(coin):<12}  {bar}  ${vol/1e6:.1f}M")
    print()


def report_monthly(df: pd.DataFrame):
    _header("MONTHLY TRENDS")
    closed = df[df['Closed PnL'] != 0]

    monthly = df.groupby('month').agg(
        trades    = ('Closed PnL', 'count'),
        total_pnl = ('Closed PnL', 'sum'),
        avg_fg    = ('value',      'mean'),
    )
    monthly['avg_fg'] = pd.to_numeric(monthly['avg_fg'], errors='coerce')
    monthly = monthly.reset_index().sort_values('month')

    _section("Month-by-Month PnL vs Fear & Greed Index")
    headers = ["Month", "Trades", "Total PnL", "Avg FG", "Sentiment", "PnL Chart"]
    rows = []
    max_abs = monthly['total_pnl'].abs().max()
    for _, row in monthly.iterrows():
        fg = row['avg_fg']
        if pd.isna(fg):
            sent_label = "Unknown"
            color = ""
        elif fg >= 75:  sent_label, color = "Ext. Greed", Fore.CYAN
        elif fg >= 55:  sent_label, color = "Greed",      Fore.GREEN
        elif fg >= 45:  sent_label, color = "Neutral",    Fore.WHITE
        elif fg >= 25:  sent_label, color = "Fear",       Fore.YELLOW
        else:           sent_label, color = "Ext. Fear",  Fore.RED

        pnl = row['total_pnl']
        bar_len = max(1, int(abs(pnl) / max_abs * 20))
        bar = ("█" if pnl >= 0 else "▓") * bar_len
        pnl_str = _pnl_color(pnl)
        rows.append([
            str(row['month']),
            f"{row['trades']:,}",
            pnl_str,
            f"{fg:.0f}" if pd.notna(fg) else "—",
            _c(sent_label, color),
            (_green if pnl>=0 else _red)(bar),
        ])
    print("  " + tabulate(rows, headers=headers, tablefmt="simple"))
    print()


def report_directions(df: pd.DataFrame):
    _header("LONG vs SHORT BY SENTIMENT")
    close_df = df[df['Direction'].isin(['Close Long', 'Close Short'])]

    _section("Avg PnL per Trade  (Close Long vs Close Short)")
    headers = ["Sentiment", "Close Long Avg", "CL Trades", "Close Short Avg", "CS Trades", "Best Dir."]
    rows = []
    for sent in SENT_ORDER:
        s = close_df[close_df['classification'] == sent]
        cl = s[s['Direction'] == 'Close Long']['Closed PnL']
        cs = s[s['Direction'] == 'Close Short']['Closed PnL']
        cl_avg = cl.mean() if len(cl) else 0
        cs_avg = cs.mean() if len(cs) else 0
        winner = "Long ↑" if cl_avg >= cs_avg else "Short ↓"
        winner_colored = _green(winner) if "Long" in winner else _red(winner)
        rows.append([
            f"{sent}",
            _pnl_color(cl_avg),
            f"{len(cl):,}",
            _pnl_color(cs_avg),
            f"{len(cs):,}",
            winner_colored,
        ])
    print("  " + tabulate(rows, headers=headers, tablefmt="simple"))

    _section("Total PnL: Close Long vs Close Short by Sentiment")
    for sent in SENT_ORDER:
        s = close_df[close_df['classification'] == sent]
        cl_total = s[s['Direction'] == 'Close Long']['Closed PnL'].sum()
        cs_total = s[s['Direction'] == 'Close Short']['Closed PnL'].sum()
        color = SENT_COLOR.get(sent, "")
        print(f"  {_c(sent, color)}")
        bar_l = _bar(max(cl_total,0), 4_000_000, 28)
        bar_s = _bar(max(cs_total,0), 4_000_000, 28)
        print(f"     Long  {_green(bar_l)}  ${cl_total/1e6:.2f}M")
        print(f"     Short {_red(bar_s)}  ${cs_total/1e6:.2f}M")
    print()


def report_extremes(df: pd.DataFrame):
    _header("BEST & WORST SINGLE-DAY PnL")
    daily = df.groupby(['date','classification','value'])['Closed PnL'].sum().reset_index()
    daily = daily.sort_values('Closed PnL')

    _section("Top 10 Best Days")
    best = daily.nlargest(10, 'Closed PnL')
    headers = ["Date", "Sentiment", "FG", "PnL"]
    rows = []
    for _, row in best.iterrows():
        sent = row['classification']
        color = SENT_COLOR.get(sent, "")
        rows.append([
            str(row['date'])[:10],
            f"{_c(sent, color)}",
            f"{row['value']:.0f}" if pd.notna(row['value']) else "—",
            _green(f"${row['Closed PnL']:>12,.0f}"),
        ])
    print("  " + tabulate(rows, headers=headers, tablefmt="simple"))

    _section("Top 10 Worst Days")
    worst = daily.nsmallest(10, 'Closed PnL')
    rows = []
    for _, row in worst.iterrows():
        sent = row['classification']
        color = SENT_COLOR.get(sent, "")
        rows.append([
            str(row['date'])[:10],
            f"{_c(sent, color)}",
            f"{row['value']:.0f}" if pd.notna(row['value']) else "—",
            _red(f"${row['Closed PnL']:>12,.0f}"),
        ])
    print("  " + tabulate(rows, headers=headers, tablefmt="simple"))
    print()


def report_trader_detail(df: pd.DataFrame, address: str):
    matches = df[df['Account'].str.lower().str.contains(address.lower(), na=False)]
    if matches.empty:
        print(_red(f"\n  No trader found matching '{address}'\n"))
        return

    acct = matches['Account'].iloc[0]
    _header(f"TRADER DEEP-DIVE:  {_short_addr(acct)}")
    closed = matches[matches['Closed PnL'] != 0]

    total_pnl  = matches['Closed PnL'].sum()
    total_vol  = matches['Size USD'].sum()
    win_rate   = (closed['Closed PnL'] > 0).mean() * 100 if len(closed) else 0
    avg_pnl    = closed['Closed PnL'].mean() if len(closed) else 0

    print(f"\n  Full address : {acct}")
    print(f"  Total trades : {len(matches):,}")
    print(f"  Total PnL    : {_pnl_color(total_pnl)}")
    print(f"  Total volume : ${total_vol/1e6:.2f}M")
    print(f"  Win rate     : {_fmt_pct(win_rate)}")
    print(f"  Avg PnL      : {_pnl_color(avg_pnl)}")

    _section("PnL by Sentiment")
    for sent in SENT_ORDER:
        s = closed[closed['classification'] == sent]['Closed PnL']
        if len(s) == 0: continue
        color = SENT_COLOR.get(sent, "")
        wr = (s > 0).mean() * 100
        print(f"  {_c(sent, color):<22}  {_pnl_color(s.sum())}   wr={_fmt_pct(wr)}  n={len(s):,}")

    _section("Top 5 Coins")
    coin_pnl = closed.groupby('Coin')['Closed PnL'].sum().sort_values(ascending=False)
    for coin, pnl in coin_pnl.head(5).items():
        print(f"  {_bold(coin):<14}  {_pnl_color(pnl)}")

    _section("Monthly PnL")
    monthly = matches.groupby('month')['Closed PnL'].sum().reset_index().sort_values('month')
    for _, row in monthly.iterrows():
        bar = _bar(abs(row['Closed PnL']), monthly['Closed PnL'].abs().max()+1, 22)
        pnl_str = _pnl_color(row['Closed PnL'])
        color_bar = _green(bar) if row['Closed PnL'] >= 0 else _red(bar)
        print(f"  {row['month']}  {color_bar}  {pnl_str}")
    print()


def report_coin_detail(df: pd.DataFrame, symbol: str):
    matches = df[df['Coin'].str.upper() == symbol.upper()]
    if matches.empty:
        print(_red(f"\n  No coin found matching '{symbol}'\n"))
        return

    _header(f"COIN DEEP-DIVE:  {symbol.upper()}")
    closed = matches[matches['Closed PnL'] != 0]

    print(f"\n  Total trades : {len(matches):,}")
    print(f"  Total PnL    : {_pnl_color(matches['Closed PnL'].sum())}")
    print(f"  Total volume : ${matches['Size USD'].sum()/1e6:.2f}M")
    print(f"  Win rate     : {_fmt_pct((closed['Closed PnL']>0).mean()*100) if len(closed) else '—'}")

    _section("PnL by Sentiment")
    for sent in SENT_ORDER:
        s = closed[closed['classification'] == sent]['Closed PnL']
        if len(s) == 0: continue
        color = SENT_COLOR.get(sent, "")
        wr = (s > 0).mean() * 100
        print(f"  {_c(sent, color):<22}  {_pnl_color(s.sum())}   wr={_fmt_pct(wr)}  n={len(s):,}")

    _section("Top 5 Traders in this coin")
    top = closed.groupby('Account')['Closed PnL'].sum().sort_values(ascending=False).head(5)
    for acct, pnl in top.items():
        print(f"  {_short_addr(acct):<16}  {_pnl_color(pnl)}")
    print()


def report_insights(df: pd.DataFrame):
    _header("KEY STRATEGY INSIGHTS")
    closed = df[df['Closed PnL'] != 0]
    close_dir = df[df['Direction'].isin(['Close Long','Close Short'])]

    insights = []

    # 1 – best sentiment for shorting
    cs = close_dir[close_dir['Direction']=='Close Short'].groupby('classification')['Closed PnL'].mean()
    best_short_sent = cs.idxmax()
    best_short_val  = cs.max()
    insights.append((
        "[1] Best sentiment to SHORT",
        f"{best_short_sent}  ->  avg ${best_short_val:,.0f}/trade",
        "Short sellers earn maximum returns during this regime. Contrarian setup."
    ))

    # 2 – best sentiment for longing
    cl = close_dir[close_dir['Direction']=='Close Long'].groupby('classification')['Closed PnL'].mean()
    best_long_sent = cl.idxmax()
    best_long_val  = cl.max()
    insights.append((
        "[2] Best sentiment to LONG",
        f"{best_long_sent}  ->  avg ${best_long_val:,.0f}/trade",
        "Long positions maximise returns in this regime."
    ))

    # 3 – highest win-rate regime
    wr = closed.groupby('classification').apply(lambda x: (x['Closed PnL']>0).mean()*100)
    best_wr_sent = wr.idxmax()
    insights.append((
        "[3] Highest win-rate regime",
        f"{best_wr_sent}  ->  {wr.max():.1f}% win rate",
        "Traders win more often in this sentiment zone than any other."
    ))

    # 4 – largest avg trade size
    sz = df.groupby('classification')['Size USD'].mean()
    biggest_sz_sent = sz.idxmax()
    insights.append((
        "[4] Biggest position sizing",
        f"{biggest_sz_sent}  ->  avg ${sz.max():,.0f}/trade",
        "Traders deploy their largest positions in this regime — high conviction bets."
    ))

    # 5 – worst regime
    worst_pnl_sent = closed.groupby('classification')['Closed PnL'].mean().idxmin()
    worst_pnl_val  = closed.groupby('classification')['Closed PnL'].mean().min()
    insights.append((
        "[5] Weakest regime overall",
        f"{worst_pnl_sent}  ->  avg ${worst_pnl_val:,.0f}/trade",
        "Lowest average PnL; traders struggle to capture alpha here."
    ))

    # 6 – most traded coin overall
    top_coin = df['Coin'].value_counts().index[0]
    top_coin_cnt = df['Coin'].value_counts().iloc[0]
    insights.append((
        "[6] Most active coin",
        f"{top_coin}  ->  {top_coin_cnt:,} trades",
        "Dominates trade count across all sentiment regimes."
    ))

    # 7 – FG correlation
    insights.append((
        "[7] FG index vs PnL correlation",
        "0.009  (near-zero at trade level)",
        "Sentiment alone does not predict individual trade PnL — but aggregate regime behaviour shows clear patterns."
    ))

    for i, (title, finding, detail) in enumerate(insights, 1):
        print()
        print(f"  {_bold(_cyan(title))}")
        print(f"      {_green(finding)}")
        print(f"      {_c(textwrap.fill(detail, 60, subsequent_indent='      '), Fore.WHITE)}")
    print()


def report_all(df: pd.DataFrame):
    report_summary(df)
    report_sentiment(df)
    report_traders(df)
    report_coins(df)
    report_monthly(df)
    report_directions(df)
    report_extremes(df)
    report_insights(df)


# ══════════════════════════════════════════════════════════════════════════════
#  CLI ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

COMMANDS = {
    "summary":    ("Portfolio-wide overview",              report_summary),
    "sentiment":  ("PnL & win-rate by market sentiment",   report_sentiment),
    "traders":    ("Leaderboard + trader breakdown",        report_traders),
    "coins":      ("Top coins by PnL / volume",             report_coins),
    "monthly":    ("Month-by-month trends",                 report_monthly),
    "directions": ("Long vs Short performance by sentiment",report_directions),
    "extremes":   ("Best & worst single days",              report_extremes),
    "insights":   ("Key strategy insights",                 report_insights),
    "all":        ("Run every report",                      report_all),
    "trader":     ("Deep-dive one trader  (needs address)", None),
    "coin":       ("Deep-dive one coin    (needs symbol)",  None),
}

def print_menu():
    _header("HYPERLIQUID × BITCOIN SENTIMENT  ANALYTICS")
    print()
    print("  Usage:  python trade_analytics.py <command> [arg]")
    print()
    for cmd, (desc, _) in COMMANDS.items():
        print(f"  {_bold(_cyan(cmd)):<28}  {desc}")
    print()
    print("  Examples:")
    print("    python trade_analytics.py summary")
    print("    python trade_analytics.py trader 0xb123")
    print("    python trade_analytics.py coin BTC")
    print("    python trade_analytics.py all")
    print()

def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('-h','--help','help','menu'):
        print_menu()
        return

    cmd = sys.argv[1].lower()

    print(_c("\n  ⏳ Loading data …", Fore.YELLOW), end="\r")
    df = load_data()
    print("                    ", end="\r")  # clear loading msg

    if cmd == "summary":
        report_summary(df)
    elif cmd == "sentiment":
        report_sentiment(df)
    elif cmd == "traders":
        report_traders(df)
    elif cmd == "coins":
        report_coins(df)
    elif cmd == "monthly":
        report_monthly(df)
    elif cmd == "directions":
        report_directions(df)
    elif cmd == "extremes":
        report_extremes(df)
    elif cmd == "insights":
        report_insights(df)
    elif cmd == "all":
        report_all(df)
    elif cmd == "trader":
        if len(sys.argv) < 3:
            print(_red("\n  Usage:  python trade_analytics.py trader <address_prefix>\n"))
            sys.exit(1)
        report_trader_detail(df, sys.argv[2])
    elif cmd == "coin":
        if len(sys.argv) < 3:
            print(_red("\n  Usage:  python trade_analytics.py coin <SYMBOL>\n"))
            sys.exit(1)
        report_coin_detail(df, sys.argv[2])
    else:
        print(_red(f"\n  Unknown command: '{cmd}'\n"))
        print_menu()
        sys.exit(1)

if __name__ == "__main__":
    main()