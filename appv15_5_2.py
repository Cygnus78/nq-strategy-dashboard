import os
import requests
import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
import time
from datetime import datetime
import os
import json
from streamlit_autorefresh import st_autorefresh

def send_push(title, message):

    token = st.secrets["PUSHOVER_TOKEN"]
    user = st.secrets["PUSHOVER_USER"]

    requests.post(
        "https://api.pushover.net/1/messages.json",
        data={
            "token": token,
            "user": user,
            "title": title,
            "message": message
        },
        timeout=10
    )

    
st.set_page_config(
    page_title="CFD NQ Strategy Dashboard V15.5.2 OOS",
    layout="wide"
)
st.title("CFD NQ Strategy Dashboard V15.5.2 OOS")

SETTINGS_FILE = "settings.json"

defaults = {
    "signal_threshold": 4,
    "long_rsi_min": 40,
    "long_rsi_max": 70,
    "atr_factor": 0.9,
    "pullback_threshold": 3,
    "tp_atr_mult": 5.0,
    "trail_atr_mult": 2.5,
    "period": "730d",
    "enable_ema20_filter": True,
    "ema20_distance_max": 0.25,
    "walk_forward": False
}
if os.path.exists(SETTINGS_FILE):
    with open(SETTINGS_FILE, "r") as f:
        defaults.update(json.load(f))
# =====================================================
# SIDEBAR
# =====================================================

st.sidebar.header("Strategy Settings")

# =====================================================
# MARKET
# =====================================================

st.sidebar.subheader("Market")

symbol = st.sidebar.text_input(
    "Ticker",
    "NQ=F"
)

history_options = ["60d", "180d", "365d", "730d"]

period = st.sidebar.selectbox(
    "History",
    history_options,
    index=history_options.index(defaults["period"])
)

# =====================================================
# ENTRY FILTERS
# =====================================================

ADX_MIN = 40
ADX_MAX = 50

st.sidebar.divider()
st.sidebar.subheader("Entry Filters")

# EMA20 Distance Filter
enable_ema20_filter = st.sidebar.checkbox(
    "Enable EMA20 Distance Filter",
    value=defaults["enable_ema20_filter"]
)

ema20_distance_max = st.sidebar.slider(
    "EMA20 Distance Max (%)",
    min_value=0.10,
    max_value=2.00,
    value=float(defaults["ema20_distance_max"]),
    step=0.05
)
enable_short = st.sidebar.checkbox(
    "Enable Short Trades",
    value=False
)

signal_threshold = st.sidebar.slider(
    "Signal Score Threshold",
    1,
    5,
    defaults["signal_threshold"]
)

long_rsi_min = st.sidebar.slider(
    "Long RSI Min",
    20,
    60,
    defaults["long_rsi_min"]
)

long_rsi_max = st.sidebar.slider(
    "Long RSI Max",
    50,
    90,
    defaults["long_rsi_max"]
)

short_rsi_max = st.sidebar.slider(
    "Short RSI Max",
    20,
    80,
    60
)

atr_factor = st.sidebar.slider(
    "ATR Strength",
    0.7,
    1.5,
    defaults["atr_factor"],
    0.05
)
pullback_threshold = st.sidebar.slider(
    "Pullback Threshold",
    2,
    4,
    defaults["pullback_threshold"]
)
# =====================================================
# TRADE MANAGEMENT
# =====================================================

st.sidebar.divider()
st.sidebar.subheader("Trade Management")

tp_atr_mult = st.sidebar.number_input(
    "TP ATR Mult",
    value=defaults["tp_atr_mult"],
    step=0.5
)

trail_atr_mult = st.sidebar.number_input(
    "Trail ATR Mult",
    value=defaults["trail_atr_mult"],
    step=0.5
)

# =====================================================
# RISK MANAGEMENT
# =====================================================

st.sidebar.divider()
st.sidebar.subheader("Risk Management")

# LIVE ACCOUNT EQUITY

actual_account_equity = st.sidebar.number_input(
    "Actual iFOREX Account Equity (EUR)",
    min_value=0.0,
    value=0.0,
    step=100.0,
    format="%.2f"
)

broker_values_confirmed = st.sidebar.checkbox(
    "I verified the CFD point value and margin",
    value=False
)
start_equity = st.sidebar.number_input(
    "Starting Equity (EUR)",
    min_value=100.0,
    value=10000.0,
    step=500.0
)

risk_percent = st.sidebar.slider(
    "Risk %",
    0.5,
    5.0,
    1.0,
    0.5
)

equity_stop = st.sidebar.slider(
    "Equity Stop %",
    5,
    50,
    20
)
# =====================================================
# ADVANCED SETTINGS
# =====================================================

st.sidebar.divider()

with st.sidebar.expander(
    "⚙ Advanced Settings",
    expanded=False
):

    spread = st.number_input(
        "iFOREX Spread (points)",
        min_value=0.0,
        value=2.564,
        step=0.1,
        format="%.3f"
    )

    point_value_eur = st.number_input(
        "EUR per point per 1 CFD",
        min_value=0.0001,
        value=0.95,
        step=0.01,
        format="%.4f"
    )

    min_contracts = 0.05
    contract_step = 0.01
    margin_rate = 0.05

    # iFOREX Overnight Financing
    overnight_enabled = st.checkbox(
        "Enable Overnight Financing",
        value=True
    )

    overnight_long_rate = st.number_input(
        "LONG Overnight Financing (%)",
        value=0.02304,
        step=0.001,
        format="%.5f"
    )

    financing_hour_utc = 22
    financing_minute_utc = 10
    
    session_start = st.slider(
        "Session Start",
        0,
        23,
        15
    )

    session_end = st.slider(
        "Session End",
        0,
        23,
        22
    )

    walk_forward = st.checkbox(
        "Enable Walk Forward",
        value=defaults["walk_forward"]
    )

st.sidebar.divider()
auto_refresh = st.sidebar.checkbox(
    "Auto Refresh",
    value=False
)
if st.sidebar.button("💾 Save Settings"):

    settings = {
        "signal_threshold": signal_threshold,
        "long_rsi_min": long_rsi_min,
        "long_rsi_max": long_rsi_max,
        "atr_factor": atr_factor,
        "pullback_threshold": pullback_threshold,
        "tp_atr_mult": tp_atr_mult,
        "trail_atr_mult": trail_atr_mult,
        "period": period,
        "enable_ema20_filter": enable_ema20_filter,
        "ema20_distance_max": ema20_distance_max,
        "walk_forward": walk_forward
    }

    with open(SETTINGS_FILE, "w") as f:
        json.dump(settings, f)

    st.sidebar.success("Settings Saved")
refresh_interval = st.sidebar.selectbox(
    "Refresh Interval",
    [30, 60, 300],
    index=1
)

if auto_refresh:

    st_autorefresh(
        interval=refresh_interval * 1000,
        key="refresh_timer"
    )
if st.sidebar.button("🔄 Refresh Now"):
    st.cache_data.clear()
    st.rerun()
    
# =====================================================
# V15.5.1 FROZEN CONFIGURATION / OOS BOUNDARY
# =====================================================
# Historical last observed 1H bar START: 2026-12-18 11:00 UTC.
# The first eligible new 1H bar starts 12:00 UTC and closes 13:00 UTC.
OOS_RESEARCH_LAST_BAR_UTC = pd.Timestamp("2026-12-18 11:00:00", tz="UTC")
OOS_START_UTC = OOS_RESEARCH_LAST_BAR_UTC + pd.Timedelta(hours=1)
OOS_BASELINE_REFERENCE = "49f00f5cbea2f398"  # V15.4 manifest identifier, not a live hash

# Includes historical execution settings omitted by the V15.4 manifest.
# Keep them fixed during validation; broker actuals still need verification.
FROZEN_OOS_CONFIG = {
    "symbol": "NQ=F", "period": "730d", "signal_threshold": 4,
    "ADX_MIN": 40, "ADX_MAX": 50,
    "long_rsi_min": 40, "long_rsi_max": 70,
    "atr_factor": 0.90, "pullback_threshold": 3,
    "enable_ema20_filter": True, "ema20_distance_max": 0.25,
    "tp_atr_mult": 5.0, "trail_atr_mult": 2.5,
    "enable_short": False, "overnight_enabled": True,
    "spread": 2.564, "point_value_eur": 0.95,
    "overnight_long_rate": 0.02304,
    "start_equity": 10000.0, "risk_percent": 1.0, "equity_stop": 20,
    "min_contracts": 0.05, "contract_step": 0.01, "margin_rate": 0.05,
    "session_start": 15, "session_end": 22, "walk_forward": False,
}

actual_oos_config = {name: globals()[name] for name in FROZEN_OOS_CONFIG}
config_errors = []
for name, expected in FROZEN_OOS_CONFIG.items():
    actual = actual_oos_config[name]
    if type(expected) is float:
        valid = abs(float(actual) - expected) < 1e-8
    else:
        valid = actual == expected and type(actual) is type(expected)
    if not valid:
        config_errors.append(f"{name}: elvárt {expected!r}, jelenlegi {actual!r}")

st.sidebar.divider()
st.sidebar.subheader("V15.5.1 OOS Lock")
if config_errors:
    st.sidebar.error("FROZEN CONFIG MISMATCH")
    st.error("OOS vizsgálat letiltva: a paraméterek eltérnek a befagyasztott értékektől.")
    with st.expander("Eltérő paraméterek", expanded=True):
        for err in config_errors:
            st.write(err)
    st.stop()
st.sidebar.success("FROZEN CONFIG LOCKED")
st.sidebar.caption("OOS kezdete (UTC): " + OOS_START_UTC.strftime("%Y-%m-%d %H:%M"))

# =====================================================
# DATA DOWNLOAD
# =====================================================

@st.cache_data(ttl=300, max_entries=2)

def load_data(symbol, period):

    df = yf.download(
        symbol,
        period=period,
        interval="1h",
        auto_adjust=True,
        progress=False
    )

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    return df.dropna()
# =====================================================
# ATR
# =====================================================

def calculate_atr(df, period=14):

    tr = pd.concat(
        [
            df["High"] - df["Low"],
            (df["High"] - df["Close"].shift()).abs(),
            (df["Low"] - df["Close"].shift()).abs()
        ],
        axis=1
    ).max(axis=1)

    return tr.rolling(period).mean()


# =====================================================
# ADX
# =====================================================

def calculate_adx(df, period=14):

    up = df["High"].diff()

    down = -df["Low"].diff()

    plus_dm = np.where(
        (up > down) & (up > 0),
        up,
        0
    )

    minus_dm = np.where(
        (down > up) & (down > 0),
        down,
        0
    )

    tr = pd.concat(
        [
            df["High"] - df["Low"],
            (df["High"] - df["Close"].shift()).abs(),
            (df["Low"] - df["Close"].shift()).abs()
        ],
        axis=1
    ).max(axis=1)

    atr = tr.rolling(period).mean()

    plus_di = (
        100
        * pd.Series(
            plus_dm,
            index=df.index
        ).rolling(period).mean()
        / atr
    )

    minus_di = (
        100
        * pd.Series(
            minus_dm,
            index=df.index
        ).rolling(period).mean()
        / atr
    )

    dx = (
        (plus_di - minus_di).abs()
        / (plus_di + minus_di)
    ) * 100

    adx = dx.rolling(period).mean()

    return adx


# =====================================================
# INDICATORS
# =====================================================

def build_indicators(df):

    df["EMA20"] = (
        df["Close"]
        .ewm(span=20)
        .mean()
    )

    df["EMA50"] = (
        df["Close"]
        .ewm(span=50)
        .mean()
    )

    df["EMA200"] = (
        df["Close"]
        .ewm(span=200)
        .mean()
    )

    df["ATR14"] = calculate_atr(
        df,
        14
    )

    df["ATR50"] = (
        df["ATR14"]
        .rolling(50)
        .mean()
    )

    df["ADX"] = calculate_adx(
        df,
        14
    )

    delta = df["Close"].diff()

    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)

    avg_gain = gain.rolling(14).mean()
    avg_loss = loss.rolling(14).mean()

    rs = avg_gain / avg_loss

    df["RSI"] = 100 - (
        100 / (1 + rs)
    )
    return df.dropna()


# =====================================================
# SIGNAL SCORE V7
# =====================================================

def signal_score(row, side="LONG"):

    score = 0

    if side == "LONG":

        if row["Close"] > row["EMA20"]:
            score += 1

        if row["EMA20"] > row["EMA50"]:
            score += 1

        if row["EMA50"] > row["EMA200"]:
            score += 1

    else:

        if row["Close"] < row["EMA20"]:
            score += 1

        if row["EMA20"] < row["EMA50"]:
            score += 1

        if row["EMA50"] < row["EMA200"]:
                score += 1

    if ADX_MIN <= row["ADX"] < ADX_MAX:
        score += 1

    if row["ATR14"] > row["ATR50"]:
        score += 1

    return score

# =====================================================
# SESSION FILTER
# =====================================================

def session_filter(ts):

    hour = ts.hour

    if session_start <= session_end:
        return (
            session_start <= hour <= session_end
        )

    return (
        hour >= session_start
        or hour <= session_end
    )
# =====================================================
# OVERNIGHT FINANCING - LONG
# =====================================================
def check_financing_uncertainty(entry_time, exit_time):
    start = pd.to_datetime(entry_time, utc=True)
    end = pd.to_datetime(exit_time, utc=True)

    # Az OHLC idobelyeg a gyertya kezdetet jeloli.
    # A pontos zarasi perc nem ismert.
    candle_end = end + pd.Timedelta(hours=1)

    dates = pd.date_range(
        start=end.normalize(),
        end=candle_end.normalize(),
        freq="D",
        tz="UTC"
    )

    for day in dates:
        if day.weekday() >= 5:
            continue

        financing_time = day + pd.Timedelta(
            hours=financing_hour_utc,
            minutes=financing_minute_utc
        )

        if end <= financing_time < candle_end:
            return True

    return False

def calculate_overnight_cost(
    entry_time,
    exit_time,
    entry_price,
    contracts,
    price_df
):
    if not overnight_enabled:
        return 0.0, 0

    start = pd.to_datetime(entry_time, utc=True)
    end = pd.to_datetime(exit_time, utc=True)

    if end <= start:
        return 0.0, 0

    total_cost = 0.0
    total_days = 0

    # Hourly candles, converted to UTC
    prices = price_df[["Close"]].copy()
    prices.index = pd.to_datetime(
        prices.index, utc=True
    )
    prices = prices.sort_index()

    # Assume timestamps mark candle opening
    candle_close_times = (
        prices.index + pd.Timedelta(hours=1)
    )

    dates = pd.date_range(
        start=start.normalize(),
        end=end.normalize(),
        freq="D",
        tz="UTC"
    )

    for day in dates:
        if day.weekday() >= 5:
            continue

        financing_time = day + pd.Timedelta(
            hours=financing_hour_utc,
            minutes=financing_minute_utc
        )

        # Count only cutoffs definitely before
        # the recorded exit candle starts
        if not (start < financing_time < end):
            continue

        available = prices.loc[
            candle_close_times <= financing_time,
            "Close"
        ]

        if available.empty:
            reference_price = float(entry_price)
        else:
            reference_price = float(
                available.iloc[-1]
            )

        multiplier = 3 if day.weekday() == 4 else 1

        position_value = (
            reference_price
            * float(contracts)
            * point_value_eur
        )

        daily_cost = (
            position_value
            * overnight_long_rate
            / 100
            * multiplier
        )

        total_cost += daily_cost
        total_days += multiplier

    return total_cost, total_days

# =====================================================
# LOAD DATA
# =====================================================

df = load_data(
    symbol,
    period
)

df = build_indicators(df)

# =====================================================
# V15.5.1 OOS: READ-ONLY, CLOSED-CANDLE DATA STATUS
# =====================================================
# DO NOT replace df: the legacy V15.4 baseline is unchanged.
# A separate OOS backtest/position engine will arrive in V15.5.2.
if df.empty:
    st.error("Nincs érvényes árfolyamadat.")
    st.stop()
if df.index.tz is None:
    st.error("Az árfolyamadatok időzónája hiányzik; OOS letiltva.")
    st.stop()
if not df.index.is_monotonic_increasing or df.index.has_duplicates:
    st.error("Hibás vagy duplikált árfolyam-időbélyegek; OOS letiltva.")
    st.stop()
oos_utc_df = df.copy()
oos_utc_df.index = oos_utc_df.index.tz_convert("UTC")
now_oos_utc = pd.Timestamp.now(tz="UTC")
# The timestamp denotes the candle opening. An hour must pass to close it.
oos_closed_df = oos_utc_df.loc[
    oos_utc_df.index + pd.Timedelta(hours=1) <= now_oos_utc
].copy()
oos_new_df = oos_closed_df.loc[
    oos_closed_df.index >= OOS_START_UTC
].copy()
st.divider()
st.header("V15.5.1 OOS Boundary Monitor")
a, b, c = st.columns(3)
a.metric("OOS Start UTC", OOS_START_UTC.strftime("%Y-%m-%d %H:%M"))
b.metric("New closed 1H bars", len(oos_new_df))
c.metric("OOS trades", "Not enabled")
st.caption("V15.4 research manifest: " + OOS_BASELINE_REFERENCE)
if oos_new_df.empty:
    st.info("Nincs még új, teljesen lezárt OOS gyertya a betöltött adatok között.")
else:
    st.success("Új lezárt OOS gyertyák elkülönítve. Kötésszimuláció még nem fut.")
    st.caption("Utolsó lezárt OOS gyertya kezdete (UTC): " +
               oos_new_df.index[-1].strftime("%Y-%m-%d %H:%M"))
st.warning("V15.5.1 kizárólag konfiguráció- és időhatár-ellenőrzés. "
           "Nem független OOS eredmény, és nem éles kereskedési jóváhagyás.")

# =====================================================
# V15.5.2: FORWARD OOS, COMPLETED CANDLES ONLY
# =====================================================
# Research simulation only: not executable bid/ask fills or live orders.
# All indicators were calculated on the FULL chronological dataset.
# This preserves their historical warm-up without allowing prior OOS trades.

def run_oos_forward(indicator_df, cutoff_utc, initial_equity):
    bars = indicator_df.copy()
    if bars.empty:
        return pd.DataFrame(), pd.Series([initial_equity]), None
    idx = bars.index.tz_convert('UTC')
    # All bars must be fully closed as of now. Do not inspect an incomplete candle.
    valid = idx + pd.Timedelta(hours=1) <= pd.Timestamp.now(tz='UTC')
    bars = bars.loc[valid].copy()
    if len(bars) < 3:
        return pd.DataFrame(), pd.Series([initial_equity]), None
    idx = bars.index.tz_convert('UTC')
    # A signal is evaluated only on a completed bar, entry at next bar OPEN.
    # Begin with the first entry bar whose opening time is in the new OOS range.
    first_entry = int(idx.searchsorted(cutoff_utc, side='left'))
    equity = float(initial_equity)
    curve = [equity]
    peak = equity
    trades = []
    open_position = None
    i = max(1, first_entry - 1)
    while i + 1 < len(bars):
        signal = bars.iloc[i]
        entry_i = i + 1
        signal_time = idx[i]
        entry_time = idx[entry_i]
        # After cutoff, previous completed bar is allowed as signal context.
        if entry_time < cutoff_utc:
            i += 1
            continue
        if (peak - equity) * 100 / peak >= equity_stop:
            break
        long_trend = bool(signal['Close'] > signal['EMA20'] > signal['EMA50'] > signal['EMA200'])
        pb = (int(signal['Low'] <= signal['EMA20']) +
              int(signal['Close'] > signal['Open']) +
              int(signal['RSI'] > 50) +
              int(signal['ATR14'] > signal['ATR50']))
        ema_distance = (signal['Close'] - signal['EMA20']) / signal['EMA20'] * 100
        eligibility = (
            signal_score(signal, 'LONG') >= signal_threshold
            and long_trend and pb >= pullback_threshold
            and signal['ATR14'] > signal['ATR50'] * atr_factor
            and session_filter(bars.index[i])
            and long_rsi_min <= signal['RSI'] <= long_rsi_max
            and ADX_MIN <= signal['ADX'] < ADX_MAX
            and (not enable_ema20_filter or ema_distance <= ema20_distance_max)
        )
        if not eligibility:
            i += 1
            continue
        atr_at_signal = float(signal['ATR14'])
        if not np.isfinite(atr_at_signal) or atr_at_signal <= 0:
            i += 1
            continue
        entry = float(bars.iloc[entry_i]['Open'])
        sl = entry - 2.0 * atr_at_signal
        tp = entry + tp_atr_mult * atr_at_signal
        trail = entry - trail_atr_mult * atr_at_signal
        unit_risk = (2 * atr_at_signal + spread) * point_value_eur
        qty = round(np.floor((equity * risk_percent / 100) /
                             unit_risk / contract_step) * contract_step, 2) if unit_risk > 0 else 0.0
        margin = entry * qty * point_value_eur * margin_rate
        if qty < min_contracts or margin > equity:
            i += 1
            continue
        exit_price = None
        exit_time = None
        reason = None
        # A new position entered at the OPEN of entry_i.
        # On each bar: gap before intrabar SL before TP; update trail at CLOSE.
        for j in range(entry_i, len(bars)):
            b = bars.iloc[j]
            opening, high, low, closing = map(float, (b['Open'], b['High'], b['Low'], b['Close']))
            active_stop = max(sl, trail)
            stop_reason = 'TRAIL' if trail > sl else 'SL'
            if opening <= active_stop:
                exit_price, reason = opening, stop_reason
            elif opening >= tp:
                exit_price, reason = tp, 'TP'
            elif low <= active_stop:
                exit_price, reason = active_stop, stop_reason
            elif high >= tp:
                exit_price, reason = tp, 'TP'
            else:
                trail = max(trail, closing - float(b['ATR14']) * trail_atr_mult)
            if exit_price is not None:
                exit_time = bars.index[j]
                gross = (exit_price - entry - spread) * qty * point_value_eur
                overnight, _ = calculate_overnight_cost(
                    bars.index[entry_i], exit_time, entry, qty, bars)
                pnl = gross - overnight
                equity += pnl
                peak = max(peak, equity)
                curve.append(equity)
                trades.append({
                    'Entry Time': bars.index[entry_i], 'Exit Time': exit_time,
                    'Side': 'LONG', 'Entry': round(entry, 2), 'Exit': round(exit_price, 2),
                    'Contracts': qty, 'PnL': round(pnl, 2), 'Gross PnL': round(gross, 2),
                    'Overnight Cost': round(overnight, 2), 'Reason': reason,
                    'Signal Time': bars.index[i], 'ATR at Signal': round(atr_at_signal, 2),
                })
                i = j + 1  # don't use the exit bar close to open another trade at same bar
                break
        if exit_price is None:
            open_position = {
                'Entry Time': str(bars.index[entry_i]),
                'Entry': round(entry, 2), 'Contracts': qty,
                'Initial SL': round(sl, 2), 'Current Trail': round(trail, 2),
                'Target': round(tp, 2), 'Status': 'OPEN (unrealized PnL omitted)'
            }
            break
    return pd.DataFrame(trades), pd.Series(curve, dtype=float), open_position

st.divider()
st.header('V15.5.2 Forward OOS Validation')
st.caption('Változatlan LONG, BE OFF, új OOS időszak. Kizárólag lezárt 1H OHLC gyertyák.')
with st.spinner('OOS pozíciók szimulálása...'):
    oos_trades, oos_equity, pending_oos = run_oos_forward(df, OOS_START_UTC, float(start_equity))

if len(oos_trades):
    vals = oos_trades['PnL'].astype(float)
    positive = vals[vals > 0].sum()
    negative = -vals[vals < 0].sum()
    pf_val = f'{positive / negative:.2f}' if negative > 0 else 'n/a'
    eq_peak = oos_equity.cummax()
    eq_dd_pct = ((eq_peak - oos_equity) / eq_peak.replace(0, np.nan) * 100).max()
    cols = st.columns(5)
    cols[0].metric('Closed OOS Trades', len(vals))
    cols[1].metric('OOS Net PnL EUR', f'{vals.sum():.2f}')
    cols[2].metric('OOS Win Rate', f'{(vals > 0).mean() * 100:.1f}%')
    cols[3].metric('OOS Profit Factor', pf_val)
    cols[4].metric('OOS Max Closed DD', f'{eq_dd_pct:.2f}%')
    st.dataframe(oos_trades, hide_index=True, use_container_width=True)
    st.download_button('Download OOS trades CSV',
        oos_trades.to_csv(index=False).encode('utf-8-sig'),
        'v1552_oos_trades.csv', mime='text/csv')
    st.line_chart(oos_equity.reset_index(drop=True))
else:
    st.info('Nincs még lezárt OOS ügylet. A teljesítmény jelenleg nem értékelhető.')
if pending_oos is not None:
    st.warning('Nyitott OOS pozíció: még NEM számít lezárt ügyletnek.')
    st.json(pending_oos)
st.caption('OOS: történelmi árfolyamokból végzett, konzervatív sorrendű szimuláció. '
           'Nincs intrabar útvonal, szinkronizált iFOREX ár és garantált fill. '
           'Legfeljebb részleges adatsor esetén az eredmény nem teljes.')

# The legacy full research audit runs many sequential historical simulations.
# Keep it opt-in so it cannot block the initial dashboard render.
st.sidebar.divider()
run_full_research = st.sidebar.checkbox(
    "Run full V15.4 historical audit (slow)",
    value=False,
    key="v1551_full_research"
)
if not run_full_research:
    st.info("OOS ellenőrzés betöltve. A teljes történelmi audit külön indítható az oldalsávon.")
    st.stop()

if walk_forward:

    split = int(len(df) * 0.7)

    train_df = df.iloc[:split]

    test_df = df.iloc[split:]
# =====================================================
# BACKTEST ENGINE
# =====================================================

def run_backtest(df, be_trigger_atr=None, spread_override=None, slippage_points=0.0):
    effective_spread = float(spread if spread_override is None else spread_override)
    effective_slippage = float(slippage_points)
    if effective_spread < 0 or effective_slippage < 0:
        raise ValueError("Spread and slippage must not be negative")

    trades = []

    equity = start_equity
    peak_equity = equity

    equity_curve = [equity]

    score_hits = 0

    i = 1

    while i < len(df):

        row = df.iloc[i]

        current_time = df.index[i]


        long_trend = (
            row["Close"] > row["EMA20"]
            and row["EMA20"] > row["EMA50"]
            and row["EMA50"] > row["EMA200"]
        )

        short_trend = (
            row["Close"] < row["EMA20"]
            and row["EMA20"] < row["EMA50"]
            and row["EMA50"] < row["EMA200"]
        )
        pullback_score = 0

        if row["Low"] <= row["EMA20"]:
            pullback_score += 1

        if row["Close"] > row["Open"]:
            pullback_score += 1

        if row["RSI"] > 50:
            pullback_score += 1

        if row["ATR14"] > row["ATR50"]:
            pullback_score += 1

        long_pullback = (
            pullback_score >= pullback_threshold
        )

        short_pullback_score = 0

        if row["High"] >= row["EMA20"]:
            short_pullback_score += 1

        if row["Close"] < row["Open"]:
            short_pullback_score += 1

        if row["RSI"] < 50:
            short_pullback_score += 1

        if row["ATR14"] > row["ATR50"]:
            short_pullback_score += 1

        short_pullback = short_pullback_score >= 3

        long_score = signal_score(
            row,
            "LONG"
        )

        short_score = signal_score(
            row,
            "SHORT"
        )

        volatility_ok = (
            row["ATR14"]
            >
            row["ATR50"] * atr_factor
        )

        session_ok = session_filter(
            current_time
        )

        rsi_ok = (
            long_rsi_min <= row["RSI"] <= long_rsi_max
        )

        adx_bucket_ok = (
            ADX_MIN <= row["ADX"] < ADX_MAX
        )

        ema20_distance = (
            (row["Close"] - row["EMA20"])
            / row["EMA20"] * 100
        )

        ema20_distance_ok = (
            not enable_ema20_filter
            or ema20_distance <= ema20_distance_max
        )
        
        short_rsi_ok = (
            35 <= row["RSI"] <= short_rsi_max
        )
                
        drawdown = (
            (peak_equity - equity)
            / peak_equity
        ) * 100

        if drawdown >= equity_stop:
            break

        if i + 1 >= len(df):
            break
        # LONG ENTRY
        if long_score >= signal_threshold:
            score_hits += 1
        breakout_ok = (
            row["High"] > df.iloc[i-1]["High"]
        )
        if (
            long_score >= signal_threshold
            and long_trend
            and long_pullback
            and volatility_ok
            and session_ok
            and rsi_ok
            and adx_bucket_ok
            and ema20_distance_ok
  #         and breakout_ok
        ):

            side = "LONG"

            entry_price = float(
                df.iloc[i + 1]["Open"]
            )

            atr = float(row["ATR14"])

            stop_loss = entry_price - atr * 2

            take_profit = entry_price + atr * tp_atr_mult

            trailing_stop = entry_price - atr * trail_atr_mult

            risk_amount = (
                equity * risk_percent / 100
            )

            risk_per_contract = (
                abs(entry_price - stop_loss) + effective_spread + effective_slippage
            ) * point_value_eur

            contracts = (
                risk_amount / risk_per_contract
                if risk_per_contract > 0
                else 0.0
            )

            contracts = (
                np.floor(contracts / contract_step)
                * contract_step
            )

            contracts = round(contracts, 2)

            
        # SHORT ENTRY
    
        elif (
            enable_short
            and short_score >= signal_threshold
            and short_trend
            and short_pullback
            and volatility_ok
            and session_ok
            and short_rsi_ok
        ):

            side = "SHORT"

            atr = float(row["ATR14"])

            entry_price = float(
                df.iloc[i + 1]["Open"]
            )

            stop_loss = entry_price + atr * 2

            take_profit = (
                entry_price
                - atr * tp_atr_mult
            )

            trailing_stop = (
                entry_price
                + atr * trail_atr_mult
            )
            risk_amount = (
                equity * risk_percent / 100
            )

            risk_per_contract = (
                abs(entry_price - stop_loss) + effective_spread + effective_slippage
            ) * point_value_eur

            contracts = (
                risk_amount / risk_per_contract
                if risk_per_contract > 0
                else 0.0
            )

            contracts = (
                np.floor(contracts / contract_step)
                * contract_step
            )

            contracts = round(contracts, 2)
            
        else:
            i += 1
            continue

        if contracts < min_contracts:
            i += 1
            continue

        required_margin = (
            entry_price
            * contracts
            * point_value_eur
            * margin_rate
        )

        if required_margin > equity:
            i += 1
            continue


        entry_time = df.index[i + 1]
        # Diagnostic values; never used to set orders or change fills.
        initial_stop = float(stop_loss)
        initial_target = float(take_profit)
        be_active = False
        be_activation_time = None
        be_stop_price = (entry_price + effective_spread + effective_slippage if side == "LONG" else entry_price - effective_spread - effective_slippage)
        be_exit_count = 0
        initial_risk_eur = float(contracts * risk_per_contract)
        max_favorable = float(entry_price)
        max_adverse = float(entry_price)
        ambiguous_bars = 0
        worst_gap_points = 0.0
        trail_updates = 0
        active_stop_at_exit = float('nan')
        exit_bar_ambiguous = False
        # Evidence flag: exit candle's high/low must not be assumed to precede stop.
        excursion_method = 'completed bars + exit open/fill (conservative)'
        exit_price = None
        exit_reason = None
        exit_time = None

        for j in range(i + 1, len(df)):
                    next_row = df.iloc[j]

                    bar_open = float(next_row["Open"])
                    bar_high = float(next_row["High"])
                    bar_low = float(next_row["Low"])
                    bar_close = float(next_row["Close"])
                    atr2 = float(next_row["ATR14"])

                    # At the start of a bar, opening price is observed before any exit.
                    if side == "LONG":
                        max_favorable = max(max_favorable, bar_open)
                        max_adverse = min(max_adverse, bar_open)
                        audit_active_stop = max(stop_loss, trailing_stop,
                                                be_stop_price if be_active else -np.inf)
                        conflicting = bar_low <= audit_active_stop and bar_high >= take_profit
                        if bar_open < audit_active_stop:
                            worst_gap_points = max(worst_gap_points, audit_active_stop - bar_open)
                    else:
                        max_favorable = min(max_favorable, bar_open)
                        max_adverse = max(max_adverse, bar_open)
                        audit_active_stop = min(stop_loss, trailing_stop,
                                                be_stop_price if be_active else np.inf)
                        conflicting = bar_high >= audit_active_stop and bar_low <= take_profit
                        if bar_open > audit_active_stop:
                            worst_gap_points = max(worst_gap_points, bar_open - audit_active_stop)
                    ambiguous_bars += int(conflicting)
                    # A belepes a j = i+1 gyertya nyitoaran tortenik.
                    # Az aktiv stop szinteket a gyertya elejen rogzitjuk.

                    if side == "LONG":

                        active_stop = max(stop_loss, trailing_stop,
                                          be_stop_price if be_active else -np.inf)
                        stop_reason = (
                            "BE" if be_active and be_stop_price > max(stop_loss, trailing_stop)
                            else ("TRAIL" if trailing_stop > stop_loss else "SL")
                        )

                        # Nyitasi arugras a stop ala
                        if bar_open <= active_stop:
                            exit_price = bar_open
                            exit_reason = stop_reason

                        # Nyitas a celar felett
                        elif bar_open >= take_profit:
                            exit_price = take_profit
                            exit_reason = "TP"

                        # Gyertyan beluli stop erintes
                        elif bar_low <= active_stop:
                            exit_price = active_stop
                            exit_reason = stop_reason

                        # Gyertyan beluli celar erintes
                        elif bar_high >= take_profit:
                            exit_price = take_profit
                            exit_reason = "TP"

                        else:
                            # Trail frissites csak a gyertya zarasa utan
                            new_trail = max(
                                trailing_stop,
                                bar_close - atr2 * trail_atr_mult
                            )
                            if new_trail > trailing_stop:
                                trail_updates += 1
                            trailing_stop = new_trail

                    else:

                        active_stop = min(stop_loss, trailing_stop,
                                          be_stop_price if be_active else np.inf)
                        stop_reason = (
                            "BE" if be_active and be_stop_price < min(stop_loss, trailing_stop)
                            else ("TRAIL" if trailing_stop < stop_loss else "SL")
                        )

                        # Nyitasi arugras a stop fole
                        if bar_open >= active_stop:
                            exit_price = bar_open
                            exit_reason = stop_reason

                        # Nyitas a celar alatt
                        elif bar_open <= take_profit:
                            exit_price = take_profit
                            exit_reason = "TP"

                        # Gyertyan beluli stop erintes
                        elif bar_high >= active_stop:
                            exit_price = active_stop
                            exit_reason = stop_reason

                        # Gyertyan beluli celar erintes
                        elif bar_low <= take_profit:
                            exit_price = take_profit
                            exit_reason = "TP"

                        else:
                            # Trail frissites csak a gyertya zarasa utan
                            new_trail = min(
                                trailing_stop,
                                bar_close + atr2 * trail_atr_mult
                            )
                            if new_trail < trailing_stop:
                                trail_updates += 1
                            trailing_stop = new_trail

                    # Only a surviving CLOSED candle can confirm activation.
                    # BE becomes active on the following bar, never retroactive.
                    if exit_price is None and be_trigger_atr is not None and not be_active:
                        if side == "LONG" and bar_close >= entry_price + atr * be_trigger_atr:
                            be_active = True
                            be_activation_time = df.index[j + 1] if j + 1 < len(df) else None
                        elif side == "SHORT" and bar_close <= entry_price - atr * be_trigger_atr:
                            be_active = True
                            be_activation_time = df.index[j + 1] if j + 1 < len(df) else None
                    if exit_price is not None:
                        # Use the actual simulated fill, but not the unknown path
                        # of the exit bar: its High and Low could be AFTER the stop.
                        active_stop_at_exit = float(active_stop)
                        exit_bar_ambiguous = bool(conflicting)
                        if side == 'LONG':
                            max_favorable = max(max_favorable, float(exit_price))
                            max_adverse = min(max_adverse, float(exit_price))
                        else:
                            max_favorable = min(max_favorable, float(exit_price))
                            max_adverse = max(max_adverse, float(exit_price))
                        exit_time = df.index[j]
                    else:
                        # No exit in this bar means the full OHLC path was lived through.
                        if side == 'LONG':
                            max_favorable = max(max_favorable, bar_high)
                            max_adverse = min(max_adverse, bar_low)
                        else:
                            max_favorable = min(max_favorable, bar_low)
                            max_adverse = max(max_adverse, bar_high)
                    if exit_price is not None:
                        break           


        if exit_price is not None:
            if side == "LONG":
                price_change = exit_price - entry_price
            else:
                price_change = entry_price - exit_price

            gross_pnl = (
                (price_change - effective_spread - effective_slippage)
                * contracts
                * point_value_eur
            )

            if side == "LONG":
                overnight_cost, financing_days = (
                    calculate_overnight_cost(
                        entry_time,
                        exit_time,
                        entry_price,
                        contracts,
                        df
                    )
                )
            else:
                overnight_cost = 0.0
                financing_days = 0

            pnl = gross_pnl - overnight_cost
            financing_uncertain = check_financing_uncertainty(
                entry_time,
                exit_time
            )

            equity += pnl

            equity_curve.append(equity)

            peak_equity = max(
                peak_equity,
                equity
            )

            duration = (
                exit_time
                - entry_time
            ).total_seconds() / 3600

            if side == 'LONG':
                mfe_points = max(0.0, max_favorable - entry_price)
                mae_points = max(0.0, entry_price - max_adverse)
                giveback_points = max(0.0, max_favorable - exit_price)
                gross_move_points = exit_price - entry_price
            else:
                mfe_points = max(0.0, entry_price - max_favorable)
                mae_points = max(0.0, max_adverse - entry_price)
                giveback_points = max(0.0, exit_price - max_favorable)
                gross_move_points = entry_price - exit_price
            # Price-only capture avoids mixing raw peaks with financing or spread.
            capture_pct = (100.0 * gross_move_points / mfe_points
                           if mfe_points > 0 else np.nan)
            # Note: giveback is diagnostic, NOT a realizable profit estimate.
            trades.append(
                {
                    "Side": side,
                    "Contracts": round(contracts, 2),
                    "Entry Time": entry_time,
                    "Exit Time": exit_time,
                    "Entry": round(entry_price, 2),
                    "Exit": round(exit_price, 2),
                    "PnL": round(pnl, 2),
                    "Gross PnL": round(gross_pnl, 2),
                    "Overnight Cost": round(overnight_cost, 2),
                    "Financing Days": financing_days,
                    "Financing Uncertain": financing_uncertain,
                    "Hours": round(duration, 1),
                    "Score": (
                        long_score
                        if side == "LONG"
                        else short_score
                    ),
                    "ADX": round(row["ADX"], 1),
                    "RSI": round(row["RSI"], 1),
                    "EMA20 Distance %": round(
                        (row["Close"] - row["EMA20"])
                        / row["EMA20"] * 100, 2
                    ),
                    "EMA50 Distance %": round(
                        (row["Close"] - row["EMA50"])
                        / row["EMA50"] * 100, 2
                    ),
                    "EMA20-EMA50 Gap %": round(
                        (row["EMA20"] - row["EMA50"])
                        / row["EMA50"] * 100, 2
                    ),
                    "ATR_Ratio": round(
                        row["ATR14"] / row["ATR50"],
                        2
                    ),
                    "Reason": exit_reason,
                    "Initial SL": round(initial_stop, 2),
                    "Initial TP": round(initial_target, 2),
                    "Initial Risk EUR": round(initial_risk_eur, 2),
                    "Realized R": round(pnl / initial_risk_eur, 3) if initial_risk_eur > 0 else np.nan,
                    "MFE Points": round(mfe_points, 2),
                    "MAE Points": round(mae_points, 2),
                    "MFE Gross EUR": round(mfe_points * contracts * point_value_eur, 2),
                    "MAE Gross EUR": round(mae_points * contracts * point_value_eur, 2),
                    "Giveback Points": round(giveback_points, 2),
                    "Giveback Gross EUR": round(giveback_points * contracts * point_value_eur, 2),
                    "Capture Gross %": round(capture_pct, 1) if np.isfinite(capture_pct) else np.nan,
                    "Positive MFE Net Loss": bool(mfe_points > 0 and pnl < 0),
                    "Ambiguous Bars": ambiguous_bars,
                    "Exit Bar Ambiguous": exit_bar_ambiguous,
                    "Gap Beyond Stop Points": round(worst_gap_points, 2),
                    "Trail Updates": trail_updates,
                    "Active Stop at Exit": round(active_stop_at_exit, 2),
                    "Excursion Method": excursion_method,
                    "Model Spread Points": effective_spread,
                    "Model Slippage Points": effective_slippage,
                    "BE Trigger ATR": be_trigger_atr if be_trigger_atr is not None else "OFF",
                    "BE Activated": be_activation_time is not None,
                    "BE Activation Time": be_activation_time,
                    "BE Stop Price": round(be_stop_price, 2) if be_activation_time is not None else np.nan,
                }
            )


            i = j

        i += 1

    return (
        pd.DataFrame(trades),
        pd.Series(equity_curve)
    )

# =====================================================
# WALK FORWARD - CONTINUOUS EQUITY
# =====================================================

all_trades, all_equity = run_backtest(df)

if walk_forward:
    split = int(len(df) * 0.7)
    split_time = df.index[split]

    # A kotest a zarasi ideje alapjan soroljuk be.
    train_trades = all_trades[
        all_trades["Exit Time"] < split_time
    ].copy()

    test_trades = all_trades[
        all_trades["Exit Time"] >= split_time
    ].copy()

    # TRAIN equity
    train_pnl = train_trades["PnL"].to_numpy()

    train_equity = pd.Series(
        np.r_[start_equity,
              start_equity + np.cumsum(train_pnl)]
    )

    # TEST a TRAIN zarotokejebol indul
    test_start_equity = float(train_equity.iloc[-1])

    test_pnl = test_trades["PnL"].to_numpy()

    test_equity = pd.Series(
        np.r_[test_start_equity,
              test_start_equity + np.cumsum(test_pnl)]
    )

    trades_df = test_trades
    equity_curve = test_equity

else:
    trades_df = all_trades
    equity_curve = all_equity
    
# RISK MANAGEMENT 1.0
# Maximum Drawdown EUR and %

running_max = equity_curve.cummax()

drawdown_series = (
    equity_curve - running_max
)

max_drawdown = abs(
    drawdown_series.min()
)

drawdown_percent_series = (
    drawdown_series
    / running_max.replace(0, np.nan)
) * 100

max_drawdown_percent = abs(
    drawdown_percent_series.min()
)

if pd.isna(max_drawdown_percent):
    max_drawdown_percent = 0.0

if walk_forward:

    st.divider()

    st.subheader("Walk Forward Results")

    col1, col2 = st.columns(2)

# ==========================
# TRAIN Block
# ==========================

    with col1:
        st.markdown("### TRAIN")

        st.metric(
            "Trades",
            len(train_trades)
        )

        train_net = (
            train_trades["PnL"].sum()
            if len(train_trades) > 0
            else 0
        )

        st.metric(
            "Net Profit",
            round(train_net, 2)
        )
        train_wins = (
            train_trades[train_trades["PnL"] > 0]
            if len(train_trades) > 0
            else pd.DataFrame()
        )

        train_losses = (
            train_trades[train_trades["PnL"] <= 0]
            if len(train_trades) > 0
            else pd.DataFrame()
        )

        if (
            len(train_losses) > 0
            and "PnL" in train_losses.columns
            and "PnL" in train_wins.columns
            and abs(train_losses["PnL"].sum()) > 0
        ):
            train_pf = (
                train_wins["PnL"].sum()
                / abs(train_losses["PnL"].sum())
            )
        else:
            train_pf = 0

        train_wr = (
            len(train_wins)
            / len(train_trades)
            * 100
            if len(train_trades) > 0
            else 0
        )

        st.metric(
            "Win Rate %",
            round(train_wr, 2)
        )

        st.metric(
            "Profit Factor",
            round(train_pf, 2)
        )

        if len(train_trades) > 0 and "PnL" in train_trades.columns:

            train_returns = train_trades["PnL"]

            if len(train_returns) > 1 and train_returns.std() > 0:
                train_sharpe = (
                    train_returns.mean()
                    / train_returns.std()
                ) * np.sqrt(len(train_returns))
            else:
                train_sharpe = 0

        else:
            train_sharpe = 0

        st.metric(
            "Sharpe",
            round(train_sharpe, 2)
        )
        train_equity_series = pd.Series(train_equity)

        train_running_max = train_equity_series.cummax()

        train_dd = abs(
            (train_equity_series - train_running_max).min()
        )

        # TRAIN Maximum Drawdown %

        train_dd_percent = (
            (train_running_max - train_equity_series)
            / train_running_max.replace(0, np.nan)
            * 100
        ).max()

        if pd.isna(train_dd_percent):
            train_dd_percent = 0.0

        st.metric(
            "Max Drawdown (EUR)",
            f"{train_dd:.2f} €"
        )

        st.metric(
            "Max Drawdown (%)",
            f"{train_dd_percent:.2f}%"
        )
        train_recovery = (
            train_net / train_dd
            if train_dd > 0
            else 0
        )

        st.metric(
            "Recovery",
            round(train_recovery, 2)
        )
# ==========================
# TEST Block
# ==========================

    with col2:
        st.markdown("### TEST")

        st.metric(
            "Trades",
            len(test_trades)
        )

        test_net = (
            test_trades["PnL"].sum()
            if len(test_trades) > 0
            else 0
        )

        st.metric(
            "Net Profit",
            round(test_net, 2)
        )
        test_wins = (
        test_trades[test_trades["PnL"] > 0]
        if len(test_trades) > 0
        else pd.DataFrame()
        )

        test_losses = (
            test_trades[test_trades["PnL"] <= 0]
            if len(test_trades) > 0
            else pd.DataFrame()
        )

        if (
            len(test_losses) > 0
            and "PnL" in test_losses.columns
            and "PnL" in test_wins.columns
            and abs(test_losses["PnL"].sum()) > 0
        ):
            test_pf = (
                test_wins["PnL"].sum()
                / abs(test_losses["PnL"].sum())
            )
        else:
            test_pf = 0

        test_wr = (
            len(test_wins)
            / len(test_trades)
            * 100
            if len(test_trades) > 0
            else 0
        )

        st.metric(
            "Win Rate %",
            round(test_wr, 2)
        )

        st.metric(
            "Profit Factor",
            round(test_pf, 2)
        )

        if len(test_trades) > 0 and "PnL" in test_trades.columns:

            test_returns = test_trades["PnL"]

            if len(test_returns) > 1 and test_returns.std() > 0:
                test_sharpe = (
                    test_returns.mean()
                    / test_returns.std()
                ) * np.sqrt(len(test_returns))
            else:
                test_sharpe = 0

        else:
            test_sharpe = 0

        st.metric(
            "Sharpe",
            round(test_sharpe, 2)
        )
        test_equity_series = pd.Series(test_equity)

        test_running_max = test_equity_series.cummax()

        test_dd = abs(
            (test_equity_series - test_running_max).min()
        )

        # TEST Maximum Drawdown %

        test_dd_percent = (
            (test_running_max - test_equity_series)
            / test_running_max.replace(0, np.nan)
            * 100
        ).max()

        if pd.isna(test_dd_percent):
            test_dd_percent = 0.0

        st.metric(
            "Max Drawdown (EUR)",
            f"{test_dd:.2f} €"
        )

        st.metric(
            "Max Drawdown (%)",
            f"{test_dd_percent:.2f}%"
        )
        test_recovery = (
            test_net / test_dd
            if test_dd > 0
            else 0
        )

        st.metric(
            "Recovery",
            round(test_recovery, 2)
        )
        st.divider()

        st.subheader("Walk Forward Equity Curve")

        fig_wf = go.Figure()

        fig_wf.add_trace(
            go.Scatter(
                x=list(range(len(train_equity))),
                y=train_equity,
                mode="lines",
                name="TRAIN",
                line=dict(
                    color="dodgerblue",
                    width=3
                )
            )
        )

        fig_wf.add_trace(
            go.Scatter(
                x=list(
                    range(
                        len(train_equity),
                        len(train_equity) + len(test_equity)
                    )
                ),
                y=test_equity,
                mode="lines",
                name="TEST",
                line=dict(
                    color="lime",
                    width=3
                )
            )
        )

        fig_wf.update_layout(
            height=500,
            title="Walk Forward Equity Curve",
            xaxis_title="Trade Number",
            yaxis_title="Equity",
            hovermode="x unified"
        )

        st.plotly_chart(
            fig_wf,
            use_container_width=True
        )

# ==========================================
# RISK MANAGEMENT 1.0
# SL / TRAIL / TP EXIT ANALYSIS
# ==========================================

st.divider()
# =====================================================
# V15.4 ROBUSTNESS: frozen configuration, stress and time slices
# =====================================================
st.divider()
st.header("🔬 V15.4 Robustness & Validation Audit")
st.warning("FROZEN research baseline. Ez a teljes korábbi adatsor feltárt/adaptált minta, "
           "nem független holdout. Új OOS adatot külön kell gyűjteni, a paraméterek átállítása nélkül.")
st.caption("Minden stresszteszt a teljes backtest-motort újrafuttatja ugyanazokkal a belépési, "
           "SL/TP/TRAIL feltételekkel, de eltérő modellezett spread/slippage mellett. "
           "A pozícióméret is újraszámolódik; a slippage egyszeri round-trip levonás, "
           "nem konkrét bid/ask fill vagy intrabar modell. Overnight rate nem változik.")

# Do not silently substitute the best configuration; show the actual UI selections.
config_info = {
    "ticker": symbol, "signal_threshold": int(signal_threshold),
    "adx_min": float(ADX_MIN), "adx_max_exclusive": float(ADX_MAX),
    "ema_filter": bool(enable_ema20_filter),
    "ema_distance_max_pct": float(ema20_distance_max),
    "rsi_min": float(long_rsi_min), "rsi_max": float(long_rsi_max),
    "tp_atr": float(tp_atr_mult), "trail_atr": float(trail_atr_mult),
    "short_enabled": bool(enable_short), "overnight_enabled": bool(overnight_enabled),
    "spread_points": float(spread), "point_value_eur": float(point_value_eur),
    "bars": len(df), "first_bar": str(df.index.min()),
    "last_bar": str(df.index.max())
}
import hashlib
config_fingerprint = hashlib.sha256(json.dumps(config_info, sort_keys=True).encode()).hexdigest()[:16]
st.caption("Konfigurációs ujjlenyomat: " + config_fingerprint)
expected_config_ok = (
    signal_threshold == 4 and enable_ema20_filter
    and abs(ema20_distance_max - 0.25) < 1e-9
    and long_rsi_min == 40 and long_rsi_max == 70
    and abs(tp_atr_mult - 5.0) < 1e-9
    and abs(trail_atr_mult - 2.5) < 1e-9
    and not enable_short and overnight_enabled
)
if expected_config_ok:
    st.success("A korábban kiválasztott stratégiai paraméterek aktívak.")
else:
    st.error("FIGYELEM: Nem a korábbi kutatási alapkonfiguráció aktív. "
             "A számokat ne hasonlítsd közvetlenül a +807,87 EUR eredményhez.")
with st.expander("Paraméterek és adatablak", expanded=False):
    st.json(config_info)

# The user explicitly chooses a stress menu to avoid combinatorial parameter mining.
# All examples are diagnostic scenarios, never recommended broker estimates.
stress_scenarios = [
    ("Baseline", 1.0, 0.0),
    ("Spread 1.5x", 1.5, 0.0),
    ("Spread 2.0x", 2.0, 0.0),
    ("Spread 1.5x + slippage 2 pt", 1.5, 2.0),
    ("Spread 2.0x + slippage 5 pt", 2.0, 5.0),
]

def segment_metrics(trades, start_capital):
    if trades.empty or "PnL" not in trades:
        return {"Trades": 0, "Net EUR": 0.0, "Win Rate %": 0.0,
                "PF": "n/a", "Max DD EUR": 0.0, "Max DD %": 0.0,
                "Worst EUR": 0.0, "Max Loss Streak": 0}
    seq = trades.sort_values("Exit Time", kind="stable")
    pnl = seq["PnL"].to_numpy(dtype=float)
    cap = np.r_[start_capital, start_capital + np.cumsum(pnl)]
    peak = np.maximum.accumulate(cap)
    dd = peak - cap
    dd_pct = np.divide(dd * 100.0, peak, out=np.zeros_like(dd), where=peak > 0)
    wins = pnl[pnl > 0]; losses = pnl[pnl < 0]
    loss_chain = 0; longest = 0
    for val in pnl:
        loss_chain = loss_chain + 1 if val < 0 else 0
        longest = max(longest, loss_chain)
    return {"Trades": len(pnl), "Net EUR": round(float(pnl.sum()),2),
            "Win Rate %": round(100.0 * len(wins)/len(pnl),1),
            "PF": round(float(wins.sum()/abs(losses.sum())),2) if len(losses) else "n/a",
            "Max DD EUR": round(float(dd.max()),2),
            "Max DD %": round(float(dd_pct.max()),2),
            "Worst EUR": round(float(pnl.min()),2),
            "Max Loss Streak": longest}

stress_rows = []
stress_trades = {}
for scenario_name, spread_factor, slip_points in stress_scenarios:
    if scenario_name == "Baseline":
        scenario_t = all_trades
    else:
        scenario_t, _ = run_backtest(df, be_trigger_atr=None,
                                    spread_override=float(spread * spread_factor),
                                    slippage_points=float(slip_points))
    stress_trades[scenario_name] = scenario_t
    metrics = segment_metrics(scenario_t, float(start_equity))
    stress_rows.append({"Scenario": scenario_name,
                        "Spread points": round(float(spread * spread_factor),3),
                        "Slippage points": slip_points, **metrics})
stress_table = pd.DataFrame(stress_rows)
st.subheader("Végrehajtási költségek stressztesztje")
st.dataframe(stress_table, use_container_width=True, hide_index=True)
st.download_button("📥 Stresszteszt összefoglaló CSV",
                   stress_table.to_csv(index=False).encode("utf-8-sig"),
                   "v154_stress_summary.csv", mime="text/csv")

st.subheader("Időbeli stabilitás: egymást követő, közel azonos gyertyaszámú időablakok")
st.caption("Egyetlen, folyamatosan futtatott baseline szimuláció lezárt ügyleteit "
           "soroljuk időablakokba. Ez rezsim-diagnosztika; NEM újraoptimalizált "
           "walk-forward és NEM független teljesítményteszt. "
           "A nyitott kötéseket a kilépésük időszaka kapja meg.")
if not all_trades.empty:
    time_index = pd.to_datetime(df.index, utc=True)
    n_windows = 4
    # Equal count of bars per chronology, not shuffled.
    cut_positions = np.linspace(0,len(time_index), n_windows+1,dtype=int)
    time_rows = []
    time_groups = []
    traded = all_trades.copy()
    exit_utc = pd.to_datetime(traded["Exit Time"], utc=True)
    running_capital = float(start_equity)
    for k in range(n_windows):
        lo = time_index[cut_positions[k]]
        hi = (time_index[cut_positions[k+1]] if cut_positions[k+1] < len(time_index)
              else time_index[-1] + pd.Timedelta(days=1))
        subset = traded.loc[(exit_utc >= lo) & (exit_utc < hi)]
        met = segment_metrics(subset, running_capital)
        time_groups.append(subset)
        time_rows.append({"Period": k+1, "Start UTC": str(lo), "End UTC (exclusive)": str(hi), **met})
        running_capital += sum(subset["PnL"]) if not subset.empty else 0.0
    time_table = pd.DataFrame(time_rows)
    st.dataframe(time_table, hide_index=True, use_container_width=True)
    st.download_button("📥 Időablakok CSV",time_table.to_csv(index=False).encode("utf-8-sig"),
                       "v154_time_windows.csv",mime="text/csv")
    if (time_table["Trades"] < 10).any():
        st.warning("Legalább egy periódusban 10-nél kevesebb kötés van; "
                   "az időbeli eredmények ezért különösen bizonytalanok.")
else:
    st.info("Nincs kötés az időbeli vizsgálathoz.")

st.subheader("Érintetlen OOS-adat: előkészítés")
st.info("A dashboard a jelenleg betöltött, korábban többször elemzett Yahoo-adatokat "
        "nem tekintheti új, független OOS-mintának. Rögzítsd az aktuális konfigurációt "
        "és a történeti időablak végét. Később új, dátum szerint későbbi 1H OHLC "
        "adatokon, változatlan paraméterekkel kell ellenőrizni az eredményt.")
manifest = pd.DataFrame([config_info | {"configuration_hash": config_fingerprint,
                                          "research_validation": "NOT INDEPENDENT OOS"}])
st.download_button("📥 Befagyasztott paraméter-manifeszt CSV",
                   manifest.to_csv(index=False).encode("utf-8-sig"),
                   "v154_frozen_manifest.csv", mime="text/csv")

# =====================================================
# V15.3 BREAK-EVEN: 3 FULL, SEQUENTIAL BACKTESTS
# =====================================================
st.divider()
st.header("🧪 V15.3 Break-even Simulation")
st.warning("Kutatási kísérlet, NEM éles ajánlás. A TEST időszakot korábban "
           "már használtuk beállítások kiválasztásához; az itt látható TEST sem független.")
st.caption("OFF: eredeti V15.2. BE 1.0 / 1.5 ATR: ha egy teljes 1 órás gyertya a jelzéskori ATR "
           "ennyiszeresével az entry felett zár, a következő gyertyától a stop entry + "
           "modellezett spread szinten él (LONG). A teljes trade sequence újrafut, "
           "nincs utólagos kötésszűrés. Gapnél ténykedés helyett nyitóáras szimuláció. "
           "Az overnight díjak miatt a BE-kilépés nettó veszteséges is lehet.")

scenario_runs = [("Eredeti / OFF", None), ("BE 1.0 ATR", 1.0), ("BE 1.5 ATR", 1.5)]
comparison = []
scenario_trades = {}
for label, trigger in scenario_runs:
    if trigger is None:
        scen, eq_scen = all_trades, all_equity
    else:
        scen, eq_scen = run_backtest(df, be_trigger_atr=trigger)
    scenario_trades[label] = scen
    if walk_forward and len(scen) and "Exit Time" in scen.columns:
        boundary = df.index[int(len(df) * 0.7)]
        slices = [("TRAIN", scen[scen["Exit Time"] < boundary]),
                  ("TEST", scen[scen["Exit Time"] >= boundary])]
    else:
        slices = [("FULL", scen)]
    for part, trades_part in slices:
        vals = trades_part["PnL"].to_numpy() if "PnL" in trades_part else np.array([])
        # Segment equity rolls from the previous segment's realized endpoint
        if part == "TEST":
            prior = scen[scen["Exit Time"] < boundary]["PnL"].sum()
            initial_capital = float(start_equity + prior)
        else:
            initial_capital = float(start_equity)
        eq_path = pd.Series(np.r_[initial_capital, initial_capital + np.cumsum(vals)])
        drawdown = (eq_path.cummax() - eq_path) / eq_path.cummax().replace(0, np.nan) * 100
        wins_s = vals[vals > 0]
        losses_s = vals[vals < 0]
        comparison.append({"Változat": label, "Minta": part, "Kötések": len(vals),
                           "Nettó €": round(float(vals.sum()), 2),
                           "Win Rate %": round(100 * len(wins_s)/len(vals), 1) if len(vals) else 0,
                           "Profit Factor": round(float(wins_s.sum()/abs(losses_s.sum())),2)
                             if len(losses_s) else "n/a",
                           "Max DD % (lezárt)": round(float(drawdown.max()), 2)
                             if drawdown.notna().any() else 0,
                           "BE kilépések": int((trades_part["Reason"] == "BE").sum())
                               if "Reason" in trades_part else 0})
comparison_df = pd.DataFrame(comparison)
st.dataframe(comparison_df, use_container_width=True, hide_index=True)
st.download_button("📥 BE összehasonlítás CSV", comparison_df.to_csv(index=False).encode("utf-8-sig"),
                   "v153_be_comparison.csv", mime="text/csv")
with st.expander("BE szimulációs kötéslisták", expanded=False):
    choice = st.selectbox("Változat", list(scenario_trades), key="v153_scenario")
    st.dataframe(scenario_trades[choice], use_container_width=True, hide_index=True)
    st.download_button("📥 Választott kötések CSV",
                       scenario_trades[choice].to_csv(index=False).encode("utf-8-sig"),
                       "v153_" + choice.replace(" ", "_").replace("/", "_") + ".csv",
                       mime="text/csv")
st.info("Egyelőre nem választunk győztest a TEST eredmény alapján. "
        "A robusztusságot új, érintetlen piaci perióduson kell ellenőrizni.")

st.header("🛡 V15.3 Exit Risk + MFE/MAE Audit")
st.caption("Csak diagnosztika. A backtest belépési, kilépési, méretezési és költséglogikája változatlan. "
           "MFE/MAE: teljesen lezárt gyertyák + kilépő gyertya nyitóára és végrehajtási ára. "
           "A kilépő gyertya ismeretlen időrendű maximumát/minimumát nem számoljuk bele.")

def exit_risk_analysis(trades, period_name, opening_equity):
    st.subheader(period_name)
    if trades.empty:
        st.info("Nincs kötés ebben az időszakban.")
        return
    t = trades.sort_values("Exit Time", kind="stable").copy()
    t["PnL"] = pd.to_numeric(t["PnL"], errors="coerce")
    # Reconstruction uses the rounded CSV PnL values, so ~cent differences possible.
    eq = pd.Series(np.r_[opening_equity, opening_equity + t["PnL"].cumsum().to_numpy()])
    peaks = eq.cummax()
    dd_eur = peaks - eq
    dd_pct = 100 * dd_eur / peaks.replace(0, np.nan)
    losses = t["PnL"] < 0
    loss_run = losses.astype(int).groupby((~losses).cumsum()).cumsum()
    cols = st.columns(4)
    cols[0].metric("Max DD €", f"{dd_eur.max():.2f}")
    cols[1].metric("Max DD %", f"{dd_pct.max():.2f}%" if pd.notna(dd_pct.max()) else "n/a")
    cols[2].metric("Legrosszabb kötés €", f"{t['PnL'].min():.2f}")
    cols[3].metric("Max veszteségsorozat", str(int(loss_run.max())))
    summary = []
    for reason in ("SL", "TRAIL", "TP"):
        g = t.loc[t["Reason"] == reason]
        summary.append({
            "Kilépés": reason, "Kötések": len(g),
            "Nyerők": int((g["PnL"] > 0).sum()),
            "Vesztesek": int((g["PnL"] < 0).sum()),
            "Nettó PnL €": round(g["PnL"].sum(),2),
            "Átlag PnL €": round(g["PnL"].mean(),2) if len(g) else 0,
            "Legrosszabb €": round(g["PnL"].min(),2) if len(g) else 0
        })
    st.dataframe(pd.DataFrame(summary), use_container_width=True, hide_index=True)
    a,b,c=st.columns(3)
    a.metric("SL+TP ugyanazon gyertyán", int(t["Exit Bar Ambiguous"].sum()))
    b.metric("Legalább 1 bizonytalan gyertya", int((t["Ambiguous Bars"] > 0).sum()))
    c.metric("Trail frissítések", int(t["Trail Updates"].sum()))

    st.markdown("#### MFE / MAE: mennyi mozgást realizáltunk?")
    trail = t[t["Reason"] == "TRAIL"]
    x,y,z,w=st.columns(4)
    x.metric("TRAIL kötések", len(trail))
    y.metric("TRAIL: pozitív MFE, nettó veszteség",
             int(trail["Positive MFE Net Loss"].sum()))
    z.metric("TRAIL átlag MFE (pont)", f"{trail['MFE Points'].mean():.2f}" if len(trail) else "n/a")
    w.metric("TRAIL átlag visszaadás (pont)",
             f"{trail['Giveback Points'].mean():.2f}" if len(trail) else "n/a")
    if len(trail):
        st.caption("Giveback: a legmagasabb, a fenti szabállyal megfigyelt kedvező ár és a kilépési ár különbsége. "
                   "Nem elérhető, garantált nyereség.")
        st.dataframe(trail[["Entry Time", "Exit Time", "PnL", "MFE Points", "MAE Points",
                            "Giveback Points", "Capture Gross %", "Positive MFE Net Loss", "Trail Updates"]]
                     .sort_values("Giveback Points", ascending=False),
                     hide_index=True, use_container_width=True)
        chart = trail[["MFE Points", "Giveback Points"]].reset_index(drop=True)
        chart.index.name = "TRAIL kötés sorszáma"
        st.bar_chart(chart)
    st.line_chart(pd.DataFrame({"Lezárt ügyletek DD %": dd_pct.fillna(0).to_numpy()}))
    with st.expander("Teljes audittábla és CSV", expanded=False):
        st.dataframe(t, use_container_width=True, hide_index=True)
        st.download_button("📥 V15.2 audit CSV", t.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"v152_audit_{period_name.lower().split()[0]}.csv",
                           mime="text/csv", key=f"v152_{period_name}")

if walk_forward:
    col_a, col_b = st.columns(2)
    with col_a:
        exit_risk_analysis(train_trades, "TRAIN Audit", float(start_equity))
    with col_b:
        exit_risk_analysis(test_trades, "TEST Audit", float(test_start_equity))
else:
    exit_risk_analysis(all_trades, "FULL Audit", float(start_equity))

# ==========================
# KPI CALCULATIONS
# ==========================
if len(trades_df) == 0:

    st.warning("No trades generated.")

    st.stop()

wins = trades_df[trades_df["PnL"] > 0]
losses = trades_df[trades_df["PnL"] <= 0]

with st.expander("📈 Analytics", expanded=False):
    st.subheader("Exit Reasons")

    st.write(
        trades_df["Reason"].value_counts()
    )
    st.metric(
        "TP %",
        round(
            len(
                trades_df[
                    trades_df["Reason"]=="TP"
                ]
            )
            /
            len(trades_df)
            * 100,
            2
        )
    )
    st.metric(
        "SL %",
        round(
            len(
                trades_df[
                    trades_df["Reason"]=="SL"
                ]
            )
            /
            len(trades_df)
            * 100,
            2
        )
    )
    st.metric(
        "TRAIL %",
        round(
            len(
                trades_df[
                    trades_df["Reason"]=="TRAIL"
                ]
            )
            /
            len(trades_df)
            * 100,
            2
        )
    )
    st.subheader("Score Analysis")

    score_analysis = []

    for score in sorted(trades_df["Score"].unique()):

        score_df = trades_df[
            trades_df["Score"] == score
        ]

        score_wins = score_df[
            score_df["PnL"] > 0
        ]

        score_losses = score_df[
            score_df["PnL"] <= 0
        ]

        win_rate = (
            len(score_wins)
            / len(score_df)
            * 100
            if len(score_df) > 0
            else 0
        )

        pf = (
            score_wins["PnL"].sum()
            / abs(score_losses["PnL"].sum())
            if len(score_losses) > 0
            and abs(score_losses["PnL"].sum()) > 0
            else 0
        )
        score_returns = score_df["PnL"]

        if len(score_returns) > 1 and score_returns.std() > 0:
            score_sharpe = (
                score_returns.mean()
                / score_returns.std()
            ) * np.sqrt(len(score_returns))
        else:
            score_sharpe = 0
        score_analysis.append(
            {
                "Score": score,
                "Trades": len(score_df),
                "Net Profit": round(
                    score_df["PnL"].sum(), 2
                ),
                "Avg Trade": round(
                    score_df["PnL"].mean(), 2
                ),
                "Median": round(
                    score_df["PnL"].median(), 2
                ),
                "WinRate %": round(
                    win_rate, 2
                ),
                "ProfitFactor": round(
                    pf, 2
                ),
                "Sharpe": round(score_sharpe, 2),
            }
        )

    score_analysis = pd.DataFrame(
        score_analysis
    )

    st.dataframe(
        score_analysis,
        use_container_width=True
    )

    st.subheader("ADX Bucket Analysis")

    adx_analysis = []

    adx_ranges = [
        (25, 30),
        (30, 35),
        (35, 40),
        (40, 50),
        (50, 999)
    ]

    for low, high in adx_ranges:

        bucket_df = trades_df[
            (trades_df["ADX"] >= low)
            &
            (trades_df["ADX"] < high)
        ]

        if len(bucket_df) == 0:
            continue

        wins_bucket = bucket_df[
            bucket_df["PnL"] > 0
        ]

        losses_bucket = bucket_df[
            bucket_df["PnL"] <= 0
        ]

        gross_profit = wins_bucket["PnL"].sum()
        gross_loss = abs(
            losses_bucket["PnL"].sum()
        )

        pf = (
            gross_profit / gross_loss
            if gross_loss > 0
            else 0
        )

        expectancy = bucket_df["PnL"].mean()

        adx_analysis.append(
            {
                "ADX Range": f"{low}-{high}",
                "Trades": len(bucket_df),
                "Win %": round(
                    len(wins_bucket)
                    / len(bucket_df)
                    * 100,
                    1
                ),
                "PF": round(pf, 2),
                "Expectancy": round(
                    expectancy,
                    2
                )
            }
        )

    adx_analysis = pd.DataFrame(
        adx_analysis
    )

    st.dataframe(
        adx_analysis,
        use_container_width=True
    )
if False:
    st.subheader("RSI Bucket Analysis")

    rsi_analysis = []

    rsi_ranges = [
        (40,45),
        (45,50),
        (50,55),
        (55,60),
        (60,65),
        (65,70)
    ]

    for low, high in rsi_ranges:

        bucket_df = trades_df[
            (trades_df["RSI"] >= low)
            &
            (trades_df["RSI"] < high)
        ]

        if len(bucket_df) == 0:
            continue

        wins_bucket = bucket_df[
            bucket_df["PnL"] > 0
        ]

        losses_bucket = bucket_df[
            bucket_df["PnL"] <= 0
        ]

        gross_profit = wins_bucket["PnL"].sum()

        gross_loss = abs(
            losses_bucket["PnL"].sum()
        )

        pf = (
            gross_profit / gross_loss
            if gross_loss > 0
            else 0
        )

        expectancy = bucket_df["PnL"].mean()

        rsi_analysis.append(
            {
                "RSI Range": f"{low}-{high}",
                "Trades": len(bucket_df),
                "Win %": round(
                    len(wins_bucket)
                    / len(bucket_df)
                    * 100,
                    1
                ),
                "PF": round(pf, 2),
                "Expectancy": round(
                    expectancy,
                    2
                )
            }
        )

    rsi_analysis = pd.DataFrame(
        rsi_analysis
    )

    st.dataframe(
        rsi_analysis,
        use_container_width=True
    )
# ==========================
# LONG / SHORT ANALYSIS
# ==========================

long_trades = trades_df[
    trades_df["Side"] == "LONG"
]

short_trades = trades_df[
    trades_df["Side"] == "SHORT"
]

long_pnl = (
    long_trades["PnL"].sum()
    if len(long_trades) > 0
    else 0
)

short_pnl = (
    short_trades["PnL"].sum()
    if len(short_trades) > 0
    else 0
)

gross_profit = wins["PnL"].sum()
gross_loss = abs(losses["PnL"].sum())
win_rate = (
    len(wins) / len(trades_df) * 100
    if len(trades_df) > 0
    else 0
)

profit_factor = (
    gross_profit / gross_loss
    if gross_loss > 0
    else 0
)

net_profit = trades_df["PnL"].sum()
profit_per_trade = (
    net_profit / len(trades_df)
    if len(trades_df) > 0
    else 0
)

if max_drawdown > 0:
    recovery_factor = (
        net_profit / max_drawdown
    )
else:
    recovery_factor = 0

avg_win = (
    wins["PnL"].mean()
    if len(wins) > 0
    else 0
)

avg_loss = (
    abs(losses["PnL"].mean())
    if len(losses) > 0
    else 0
)

expectancy = (
    (win_rate / 100) * avg_win
    -
    (1 - win_rate / 100) * avg_loss
)

reward_risk = (
    avg_win / avg_loss
    if avg_loss > 0
    else 0
)

p = win_rate / 100

kelly = (
    ((p * (reward_risk + 1) - 1)
     / reward_risk)
    * 100
    if reward_risk > 0
    else 0
)

returns = trades_df["PnL"]

if len(returns) > 1 and returns.std() > 0:
    sharpe = (
        returns.mean()
        / returns.std()
    ) * np.sqrt(len(returns))
else:
    sharpe = 0


long_wins = long_trades[
    long_trades["PnL"] > 0
]

long_losses = long_trades[
    long_trades["PnL"] <= 0
]

long_pf = (
    long_wins["PnL"].sum()
    /
    abs(long_losses["PnL"].sum())
    if len(long_losses) > 0
    and abs(long_losses["PnL"].sum()) > 0
    else 0
)

st.subheader("LONG Statistics")

st.metric(
    "LONG Profit Factor",
    round(long_pf, 2)
)

st.header("⚔ LONG vs SHORT")

c1, c2 = st.columns(2)

with c1:

    st.metric(
        "LONG Trades",
        len(long_trades)
    )

    st.metric(
        "LONG Net Profit",
        round(long_pnl, 2)
    )

with c2:

    st.metric(
        "SHORT Trades",
        len(short_trades)
    )

    st.metric(
        "SHORT Net Profit",
        round(short_pnl, 2)
    )

st.divider()
if walk_forward:
    st.header("📊 TEST Performance")
else:
    st.header("📊 Performance")

c1, c2, c3 = st.columns(3)

with c1:
    st.metric("Trades", len(trades_df))
    st.metric("Win Rate %", round(win_rate, 2))
    st.metric("Profit Factor", round(profit_factor, 2))

with c2:
    st.metric("Net Profit", round(net_profit, 2))
    st.metric("Average Win", round(avg_win, 2))
    st.metric("Average Loss", round(avg_loss, 2))
    st.metric("Profit/Trade",round(profit_per_trade, 2))

with c3:
    st.metric(
        "Expectancy",
        round(expectancy, 2)
    )

    st.metric(
        "Max Drawdown (EUR)",
        f"{max_drawdown:.2f} €"
    )

    st.metric(
        "Max Drawdown (%)",
        f"{max_drawdown_percent:.2f}%"
    )

    st.metric(
        "Recovery",
        round(recovery_factor, 2)
    )

    st.metric(
        "Sharpe",
        round(sharpe, 2)
    )
# ==========================
# LIVE DASHBOARD
# ==========================

# ==========================
# DATA STATUS
# ==========================

last_candle = pd.Timestamp(df.index[-1])

# ugyanabban az időzónában számolunk
now = pd.Timestamp.now(tz=last_candle.tz)

# eltelt idő az aktuális gyertya kezdete óta
current_bar_age = (
    now - last_candle
).total_seconds() / 60

# következő gyertya ideje
next_candle = last_candle + pd.Timedelta(hours=1)

minutes_to_next = (
    next_candle - now
).total_seconds() / 60

mobile_mode = False


st.header("📈 Market Status")

st.subheader("Data Status")

c1, c2, c3 = st.columns(3)

c1.metric(
    "Last Candle",
    last_candle.strftime("%Y-%m-%d %H:%M")
)

c2.metric(
    "Current Bar Age (min)",
    round(current_bar_age, 1)
)

c3.metric(
    "Next Candle In (min)",
    max(round(minutes_to_next, 1), 0)
)

if current_bar_age < 90:

    st.success(
        f"🟢 Market Active ({current_bar_age:.1f} min old)"
    )

elif current_bar_age < 300:

    st.warning(
        f"🟡 Delayed Data ({current_bar_age:.1f} min old)"
    )

else:

    st.error(
        f"🔴 Market Closed ({current_bar_age:.1f} min old)"
    )

st.info(
    f"""
Last Candle:
{last_candle.strftime('%Y-%m-%d %H:%M %Z')}
"""
)

if current_bar_age > 300:

    st.info(
        "Market appears closed or data feed inactive."
    )

st.divider()

st.header("🎯 Live Signal")

latest = df.iloc[-1]

long_score_live = signal_score(
    latest,
    "LONG"
)

short_score_live = signal_score(
    latest,
    "SHORT"
)

trend_live = (
    latest["Close"] > latest["EMA20"]
    and latest["EMA20"] > latest["EMA50"]
    and latest["EMA50"] > latest["EMA200"]
)

volatility_live = (
    latest["ATR14"]
    >
    latest["ATR50"] * atr_factor
)

rsi_live = (
    long_rsi_min <= latest["RSI"] <= long_rsi_max
)

pullback_score_live = 0

if latest["Low"] <= latest["EMA20"]:
    pullback_score_live += 1

if latest["Close"] > latest["Open"]:
    pullback_score_live += 1

if latest["RSI"] > 50:
    pullback_score_live += 1

if latest["ATR14"] > latest["ATR50"]:
    pullback_score_live += 1

long_pullback_live = (
    pullback_score_live >= pullback_threshold
)

ema20_distance_live = (
    (latest["Close"] - latest["EMA20"])
    / latest["EMA20"] * 100
)

ema20_distance_live_ok = (
    not enable_ema20_filter
    or ema20_distance_live <= ema20_distance_max
)

long_signal = (
    long_score_live >= signal_threshold
    and trend_live
    and long_pullback_live
    and volatility_live
    and rsi_live
    and ADX_MIN <= latest["ADX"] < ADX_MAX
    and ema20_distance_live_ok
    and session_filter(df.index[-1])
)

short_trend_live = (
    latest["Close"] < latest["EMA20"]
    and latest["EMA20"] < latest["EMA50"]
    and latest["EMA50"] < latest["EMA200"]
)

short_rsi_live = (
    latest["RSI"] <= short_rsi_max
)

short_signal = (
    enable_short
    and short_score_live >= signal_threshold
    and short_trend_live
    and volatility_live
    and short_rsi_live
)

if long_signal:
    st.success(
        "🟢 LONG SIGNAL ACTIVE"
    )

elif short_signal:
    st.warning(
        "🔴 SHORT SIGNAL ACTIVE"
    )

else:
    st.error(
        "⚪ NO SIGNAL"
    )
 
    
confidence = (
    max(
        long_score_live,
        short_score_live
    ) / 5
) * 100

setup_rating = 0

if trend_live:
    setup_rating += 30

if long_pullback_live:
    setup_rating += 25

if volatility_live:
    setup_rating += 20

if rsi_live:
    setup_rating += 15

adx = latest["ADX"]

if adx >= 50:
    setup_rating += 10
elif adx >= 40:
    setup_rating += 8
elif adx >= 30:
    setup_rating += 6
elif adx >= 25:
    setup_rating += 3

best_score_live = max(
    long_score_live,
    short_score_live
)

trend_ok_live = (
    trend_live
    or short_trend_live
)

if setup_rating >= 85:
    grade = "A"

elif setup_rating >= 75:
    grade = "B"

elif setup_rating >= 65:
    grade = "C"

else:
    grade = "D"


st.divider()
st.header("📋 Trade Plan")

entry_price = latest["Close"]
atr = latest["ATR14"]

if short_signal:
    stop_price = (
        entry_price + atr * 2
    )
    target_price = (
        entry_price - atr * tp_atr_mult
    )
else:
    stop_price = (
        entry_price - atr * 2
    )
    target_price = (
        entry_price + atr * tp_atr_mult
    )

c1, c2, c3, c4= st.columns(4)

c1.metric(
    "Entry",
    round(entry_price, 2)
)

c2.metric(
    "Stop",
    round(stop_price, 2)
)

c3.metric(
    "Target",
    round(target_price, 2)
)
c4.metric(
    "ATR(14)",
    round(latest["ATR14"], 2)
)    
c1, c2, c3 = st.columns(3)

c1.metric(
    "RSI",
    round(latest["RSI"], 1)
)

c2.metric(
    "ADX",
    round(latest["ADX"], 1)
)

c3.metric(
    "ATR14",
    round(latest["ATR14"], 2)
)

# ==========================================
# PRICE ALIGNMENT 1.1
# TIME VALIDATION
# ==========================================

st.divider()
st.header("🔄 Price Alignment 1.1")

yahoo_price = float(latest["Close"])

yahoo_candle = pd.Timestamp(df.index[-1])

if yahoo_candle.tzinfo is None:
    st.error("Yahoo candle timezone is missing.")
    st.stop()

yahoo_candle_utc = yahoo_candle.tz_convert("UTC")

st.metric(
    "Yahoo NQ=F Price",
    f"{yahoo_price:.2f}"
)

st.write(
    "Yahoo Candle Start (UTC):",
    yahoo_candle_utc.strftime("%Y-%m-%d %H:%M")
)

with st.form("price_alignment_form"):

    iforex_bid = st.number_input(
        "iFOREX SELL Price (Bid)",
        min_value=0.0,
        value=0.0,
        format="%.2f",
        step=0.1
    )

    iforex_ask = st.number_input(
        "iFOREX BUY Price (Ask)",
        min_value=0.0,
        value=0.0,
        format="%.2f",
        step=0.1
    )

    quote_time = st.text_input(
        "iFOREX Quote Time (GMT)",
        placeholder="2026-12-17 21:32"
    )

    compare_prices = st.form_submit_button(
        "Compare Prices"
    )

if compare_prices:

    try:
        parsed_time = datetime.strptime(
            quote_time.strip(),
            "%Y-%m-%d %H:%M"
        )

        iforex_time = pd.Timestamp(
            parsed_time,
            tz="UTC"
        )

        if (
            iforex_bid <= 0
            or iforex_ask <= iforex_bid
        ):
            st.error("Invalid Bid or Ask price.")

        else:
            # Freeze the values used in this comparison
            now_utc = pd.Timestamp.now(tz="UTC")

            quote_age = (
                now_utc - iforex_time
            ).total_seconds() / 60

            candle_position = (
                iforex_time - yahoo_candle_utc
            ).total_seconds() / 60

            price_difference = (
                iforex_bid - yahoo_price
            )

            actual_spread = (
                iforex_ask - iforex_bid
            )

            st.session_state["alignment_result"] = {
                "yahoo": yahoo_price,
                "bid": iforex_bid,
                "ask": iforex_ask,
                "difference": price_difference,
                "spread": actual_spread,
                "quote_age": quote_age,
                "candle_position": candle_position,
                "quote_time": quote_time.strip(),
                "candle_time": yahoo_candle_utc.strftime(
                    "%Y-%m-%d %H:%M"
                )
            }
            # PRICE ALIGNMENT 1.2
            # Measurement History

            if "alignment_history" not in st.session_state:
                st.session_state["alignment_history"] = []

            new_measurement = {
                "Quote Time UTC": quote_time.strip(),
                "Yahoo Candle UTC": yahoo_candle_utc.strftime(
                    "%Y-%m-%d %H:%M"
                ),
                "Yahoo Price": round(yahoo_price, 2),
                "iFOREX Bid": round(iforex_bid, 2),
                "iFOREX Ask": round(iforex_ask, 2),
                "Difference": round(price_difference, 2),
                "Spread": round(actual_spread, 2),
                "Quote Age (min)": round(quote_age, 2),
                "Candle Position (min)": round(
                    candle_position, 2
                )
            }

            history = st.session_state["alignment_history"]

            if new_measurement not in history:
                history.append(new_measurement)
                st.success("Measurement saved.")
            else:
                st.info("This measurement is already saved.")

    except ValueError:
        st.error(
            "Use GMT time format: YYYY-MM-DD HH:MM"
        )

if "alignment_result" in st.session_state:

    result = st.session_state["alignment_result"]

    st.metric(
        "Price Difference (Bid - Yahoo)",
        f"{result['difference']:+.2f} points"
    )

    st.metric(
        "iFOREX Actual Spread",
        f"{result['spread']:.2f} points"
    )

    st.metric(
        "Quote Age at Comparison",
        f"{result['quote_age']:.1f} min"
    )

    st.metric(
        "Minutes from Yahoo Candle Start",
        f"{result['candle_position']:.1f}"
    )

    within_candle = (
        0 <= result["candle_position"] < 60
    )

    fresh_quote = (
        0 <= result["quote_age"] <= 5
    )

    if not within_candle:
        st.error(
            "TIME MISMATCH: iFOREX quote is outside "
            "the selected Yahoo candle."
        )

    elif not fresh_quote:
        st.warning(
            "STALE QUOTE: iFOREX quote was not fresh "
            "when the comparison was submitted."
        )

    else:
        st.success(
            "TIME CHECK OK: Quote is recent and falls "
            "within the selected Yahoo candle."
        )

    st.info(
        "Diagnostic comparison only. Yahoo Close is "
        "not a synchronized live quote. No automatic "
        "Entry, SL or TP adjustment is permitted."
    )

# ==========================================
# PRICE ALIGNMENT 1.2
# MEASUREMENT HISTORY
# ==========================================

st.divider()
st.subheader("📊 Measurement History")
# PRICE ALIGNMENT 1.3
# CSV RESTORE

uploaded_history = st.file_uploader(
    "Restore Measurement History CSV",
    type=["csv"],
    key="alignment_csv_restore"
)

if uploaded_history is not None:

    if st.button("Restore Measurements"):

        try:
            restored_df = pd.read_csv(
                uploaded_history
            )

            required_columns = [
                "Quote Time UTC",
                "Yahoo Candle UTC",
                "Yahoo Price",
                "iFOREX Bid",
                "iFOREX Ask",
                "Difference",
                "Spread"
            ]

            if not all(
                col in restored_df.columns
                for col in required_columns
            ):
                st.error(
                    "Invalid Measurement History CSV."
                )

            else:
                restored_rows = (
                    restored_df.to_dict("records")
                )

                current_rows = st.session_state.get(
                    "alignment_history", []
                )

                combined = pd.DataFrame(
                    current_rows + restored_rows
                )

                combined = combined.drop_duplicates(
                    subset=[
                        "Quote Time UTC",
                        "iFOREX Bid",
                        "iFOREX Ask"
                    ],
                    keep="last"
                )

                st.session_state[
                    "alignment_history"
                ] = combined.to_dict("records")

                st.success(
                    f"{len(combined)} measurements restored."
                )

        except Exception as e:
            st.error(
                f"CSV restore failed: {e}"
            )
            
alignment_history = st.session_state.get(
    "alignment_history", []
)

if alignment_history:

    history_df = pd.DataFrame(alignment_history)

    st.metric(
        "Measurements Collected",
        len(history_df)
    )

    st.dataframe(
        history_df.iloc[::-1],
        use_container_width=True,
        hide_index=True
    )

    csv_history = history_df.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        label="📥 Download Measurement History CSV",
        data=csv_history,
        file_name="price_alignment_history.csv",
        mime="text/csv"
    )

else:
    st.info("No measurements saved yet.")

st.header("🛡 Risk Management")

# Backtest equity: information only
backtest_equity = float(equity_curve.iloc[-1])

# LIVE risk uses manually entered account equity
current_equity = float(actual_account_equity)

st.metric(
    "Backtest Equity (EUR)",
    f"{backtest_equity:.2f} €"
)

st.metric(
    "Actual Account Equity (EUR)",
    f"{current_equity:.2f} €"
)

risk_amount = max(
    0.0,
    current_equity * risk_percent / 100
)

# Risk per 1 CFD, including estimated spread
stop_distance = abs(
    float(entry_price) - float(stop_price)
)

risk_per_contract = (
    stop_distance + spread
) * point_value_eur

if risk_per_contract > 0 and current_equity > 0:
    raw_contracts = risk_amount / risk_per_contract
    contracts = round(
        np.floor(raw_contracts / contract_step + 1e-9)
        * contract_step,
        2
    )
else:
    contracts = 0.0

# Minimum deal size
if contracts < min_contracts:
    contracts = 0.0

# Estimated margin requirement
required_margin = (
    float(entry_price)
    * contracts
    * point_value_eur
    * margin_rate
)

if required_margin > current_equity:
    contracts = 0.0
    required_margin = 0.0

# Estimated risk of the selected position
actual_risk = contracts * risk_per_contract
# LIVE RISK STATUS

risk_ok = (
    current_equity > 0
    and broker_values_confirmed
    and contracts >= min_contracts
    and actual_risk > 0
    and actual_risk <= risk_amount
    and required_margin > 0
    and required_margin <= current_equity
)

if risk_ok:
    st.success("RISK OK - Position size within limits")
else:
    st.error("RISK BLOCKED - Check account and risk settings")
c1, c2, c3 = st.columns(3)

c1.metric(
    "Risk Amount (EUR)",
    round(risk_amount, 2)
)

c2.metric(
    "Risk / 1 CFD (EUR)",
    round(risk_per_contract, 2)
)

c3.metric(
    "Suggested CFD Size",
    round(contracts, 2)
)

c4, c5 = st.columns(2)

c4.metric(
    "Estimated Margin (EUR)",
    round(required_margin, 2)
)

c5.metric(
    "Estimated SL Risk (EUR)",
    round(actual_risk, 2)
)

if contracts == 0:
    st.warning(
        "No valid position size under the current "
        "risk and margin limits."
    )
else:
    st.info(
        "Position size is an estimate for simulation only."
    )

st.header("✅ Trade Quality")

reward = abs(
    target_price
    - entry_price
)

risk = abs(
    entry_price
    - stop_price
)

rr_ratio = (
    reward / risk
    if risk > 0
    else 0
)

c1, c2, c3 = st.columns(3)

c1.metric(
    "Reward",
    round(reward, 2)
)

c2.metric(
    "Risk",
    round(risk, 2)
)

c3.metric(
    "Reward/Risk",
    round(rr_ratio, 2)
)

st.divider()

trade_ready = (
    grade in ["A", "B"]
    and setup_rating >= 80
    and long_signal
    and risk_ok
)


signal_id = (
    f"{symbol}_"
    f"{grade}_"
    f"{round(entry_price,2)}_"
    f"{last_candle.strftime('%Y%m%d%H')}"
)

signal_file = "live_signals.csv"

new_signal = pd.DataFrame([{
    "Timestamp": datetime.now(),
    "Symbol": symbol,
    "Grade": grade,
    "Entry": round(entry_price, 2),
    "SL": round(stop_price, 2),
    "TP": round(target_price, 2),
    "RR": round(rr_ratio, 2),
    "ADX": round(latest["ADX"], 1),
    "RSI": round(latest["RSI"], 1),
    "SignalID": signal_id
}])

already_sent = False

if os.path.exists(signal_file):
    old_signals = pd.read_csv(signal_file)

    if (
        "SignalID" in old_signals.columns
        and signal_id in old_signals["SignalID"].values
    ):
        already_sent = True

if (
    trade_ready
    and not already_sent
):

    send_push(
        f"NQ Grade {grade} Signal",
            f"""
Grade: {grade}
Score: {best_score_live}/5
Setup Rating: {setup_rating}%
Entry: {round(entry_price,2)}
Stop: {round(stop_price,2)}
Target: {round(target_price,2)}
ADX: {round(latest['ADX'],1)}
RSI: {round(latest['RSI'],1)}
"""
    )
    
    if os.path.exists(signal_file):
        old_signals = pd.read_csv(signal_file)
        old_signals = pd.concat(
            [old_signals, new_signal],
            ignore_index=True
        )
        old_signals.to_csv(
            signal_file,
            index=False
        )
    else:
        new_signal.to_csv(
            signal_file,
            index=False
        )

if trade_ready:
    st.success("✅ TRADE READY")
else:
    st.warning("⛔ SKIP TRADE")

if mobile_mode and not trade_ready:
    st.info("Waiting for Grade A setup")
    st.stop()

if mobile_mode:

    st.success("✅ TRADE READY")
    st.title("📱 NQ Signal")

    st.metric("Grade", grade)

    st.metric(
        "Score",
        f"{best_score_live}/5"
    )

    st.metric(
        "ADX",
        round(latest["ADX"],1)
    )

    st.metric(
        "RSI",
        round(latest["RSI"],1)
    )

    st.metric(
        "Entry",
        round(entry_price,2)
    )

    st.metric(
        "Stop",
        round(stop_price,2)
    )

    st.metric(
        "Target",
        round(target_price,2)
    )

    st.stop()

st.divider()

st.divider()
st.subheader("🔍 Live Debug")

st.write("Long Score:", long_score_live)
st.write("Trend:", trend_live)
st.write("Pullback:", long_pullback_live)
st.write("Volatility:", volatility_live)
st.write("RSI OK:", rsi_live)
st.write("ADX:", round(latest["ADX"],1))
st.write(
    "EMA20 Distance (%):",
    round(ema20_distance_live, 3)
)

st.write(
    "EMA20 Filter OK:",
    ema20_distance_live_ok
)
st.write("ATR Ratio:", round(latest["ATR14"]/latest["ATR50"],2))
st.write("Trade Ready:", trade_ready)

st.subheader("📋 Setup Status")

missing = []

if not trend_live:
    missing.append("Trend")

if not volatility_live:
    missing.append("Volatility")

if not rsi_live:
    missing.append("RSI")

if not long_pullback_live:
    missing.append("Pullback")
adx_live = ADX_MIN <= latest["ADX"] < ADX_MAX

if not adx_live:
    missing.append("ADX")
c1, c2 = st.columns(2)

with c1:
    st.metric(
        "Score",
        f"{long_score_live}/5"
    )

    st.metric(
        "Confidence",
        f"{round(confidence,1)} %"
    )
    st.metric(
        "Setup Rating",
        f"{setup_rating}%"
    )
    
    st.metric(
        "Grade",
        grade
    )

with c2:

    st.write(
        f"Trend: {'✅' if trend_live else '❌'}"
    )

    st.write(
        f"Pullback: {'✅' if long_pullback_live else '❌'}"
    )

    st.write(
        f"Volatility: {'✅' if volatility_live else '❌'}"
    )

    st.write(
        f"RSI: {'✅' if rsi_live else '❌'}"
    )
    st.write(
        f"ADX: {'✅' if adx_live else '❌'}"
    )
    if len(missing) == 0:
        st.success("✅ Setup Complete")
    else:
        st.warning(
            "Missing: " +
            ", ".join(missing)
        )

st.divider()

with st.expander(
    "📚 Setup History",
    expanded=False
):

    history = []
    last_added = None
    for i in range(
        200,
        len(df)
    ):

        row = df.iloc[i]

        score = signal_score(
            row,
            "LONG"
        )

        trend_hist = (
            row["Close"] > row["EMA20"]
            and row["EMA20"] > row["EMA50"]
            and row["EMA50"] > row["EMA200"]
        )
            
        volatility_hist = (
            row["ATR14"] >
            row["ATR50"] * atr_factor
        )

        rsi_hist = (
            long_rsi_min <= row["RSI"] <= long_rsi_max
        )

        pullback_score_hist = 0

        if row["Low"] <= row["EMA20"]:
            pullback_score_hist += 1

        if row["Close"] > row["Open"]:
            pullback_score_hist += 1

        if row["RSI"] > 50:
            pullback_score_hist += 1

        if row["ATR14"] > row["ATR50"]:
            pullback_score_hist += 1

        long_pullback_hist = (
            pullback_score_hist >= pullback_threshold
        )

        session_hist = session_filter(df.index[i])

        ema20_distance_hist = (
            (row["Close"] - row["EMA20"])
            / row["EMA20"] * 100
        )

        ema20_distance_hist_ok = (
            not enable_ema20_filter
            or ema20_distance_hist <= ema20_distance_max
        )
        if (
            score >= signal_threshold
            and trend_hist
            and long_pullback_hist
            and volatility_hist
            and rsi_hist
            and session_hist
            and ADX_MIN <= row["ADX"] < ADX_MAX
            and ema20_distance_hist_ok
        ):
            setup_rating_hist = 0

            if trend_hist:
                setup_rating_hist += 30

            if long_pullback_hist:
                setup_rating_hist += 25

            if volatility_hist:
                setup_rating_hist += 20

            if rsi_hist:
                setup_rating_hist += 15

            if row["ADX"] >= 50:
                setup_rating_hist += 10
            elif row["ADX"] >= 40:
                setup_rating_hist += 8
            elif row["ADX"] >= 30:
                setup_rating_hist += 6
            elif row["ADX"] >= 25:
                setup_rating_hist += 3
            if len(history) > 0:

                last_time = pd.to_datetime(
                    history[-1]["Time"]
                ).tz_localize(None)

                current_time = df.index[i].tz_localize(None)

                if (
                    current_time - last_time
                ).total_seconds() < 24 * 3600:
                    continue

            future_bars = 24

            if i + future_bars < len(df):
                future_return = (
                    (
                        df["Close"].iloc[i + future_bars]
                        - row["Close"]
                    )
                    / row["Close"]
                ) * 100
            else:
                future_return = np.nan
            
            history.append(
                {
                    "Time": df.index[i].strftime(
                        "%Y-%m-%d %H:%M"
                    ),
                    "Score": score,
                    "Setup Rating": setup_rating_hist,
                    "Grade": (
                        "A" if setup_rating_hist >= 85
                        else "B" if setup_rating_hist >= 75
                        else "C" if setup_rating_hist >= 65
                        else "D"
                    ),
                    "RSI": round(
                        row["RSI"],
                        1
                    ),
                    "ADX": round(
                        row["ADX"],
                        1
                    ),
                    "Close": round(
                        row["Close"],
                        2
                    ),
                    "ATR Ratio": round(
                        row["ATR14"] / row["ATR50"],
                        2
                    ),
                }
            )
    st.metric(
        "Setups Found",
        len(history)
    )
    if len(history):

        history_df = pd.DataFrame(
            history
        )
        st.write("Total historical setups:", len(history_df))

        history_df = history_df.iloc[::-1]
        history_df = history_df.head(30)

        st.dataframe(
            history_df,
            use_container_width=True
        )

        csv_history = (
            history_df
            .to_csv(index=False)
            .encode("utf-8")
        )

        st.download_button(
            label="📥 Download Setup History",
            data=csv_history,
            file_name="setup_history.csv",
            mime="text/csv"
        )

    else:

        st.info(
            "No setups found."
        )


# ==========================
# LIVE MARKET CHART
# ==========================


st.divider()

st.subheader("Live Market Chart")

# Utolsó 168 gyertya (~1 hét 1H charton)
chart_df = df.tail(168)

fig_price = go.Figure()

# ---------- Candlestick ----------
fig_price.add_trace(
    go.Candlestick(
    x=chart_df.index,
    open=chart_df["Open"],
    high=chart_df["High"],
    low=chart_df["Low"],
    close=chart_df["Close"],
    name="Price"
    )
)
# ---------- EMA20 ----------
fig_price.add_trace(
    go.Scatter(
        x=chart_df.index,
        y=chart_df["EMA20"],
        name="EMA20",
        line=dict(color="cyan", width=2)
    )
)
# ---------- EMA50 ----------
fig_price.add_trace(
    go.Scatter(
        x=chart_df.index,
        y=chart_df["EMA50"],
        name="EMA50",
        line=dict(color="orange", width=2)
    )
)
# ---------- EMA200 ----------
fig_price.add_trace(
    go.Scatter(
        x=chart_df.index,
        y=chart_df["EMA200"],
        name="EMA200",
        line=dict(color="red", width=3)
    )
)
# ---------- Csak aktív long setup esetén ----------
if long_signal:

    fig_price.add_hline(
        y=entry_price,
        line_color="yellow",
        line_width=3,
        annotation_text="🟡 ENTRY",
    )

    fig_price.add_hline(
        y=stop_price,
        line_color="red",
        line_width=3,
        annotation_text="🔴 STOP",
    )

    fig_price.add_hline(
        y=target_price,
        line_color="lime",
        line_width=3,
        annotation_text="🟢 TARGET",
    )

    fig_price.add_hrect(
        y0=stop_price,
        y1=entry_price,
        fillcolor="red",
        opacity=0.12,
        line_width=0
    )

    fig_price.add_hrect(
        y0=entry_price,
        y1=target_price,
        fillcolor="green",
        opacity=0.12,
        line_width=0
    )

elif short_signal:

    fig_price.add_hline(
        y=entry_price,
        line_color="yellow",
        line_width=3,
        annotation_text="🟡 SHORT ENTRY",
    )

    fig_price.add_hline(
        y=stop_price,
        line_color="red",
        line_width=3,
        annotation_text="🔴 SHORT STOP",
    )

    fig_price.add_hline(
        y=target_price,
        line_color="lime",
        line_width=3,
        annotation_text="🟢 SHORT TARGET",
    )

    fig_price.add_hrect(
        y0=entry_price,
        y1=stop_price,
        fillcolor="red",
        opacity=0.12,
        line_width=0
    )

    fig_price.add_hrect(
        y0=target_price,
        y1=entry_price,
        fillcolor="green",
        opacity=0.12,
        line_width=0
    )


fig_price.update_layout(
    height=750,
    title=f"{symbol} Live Market Chart",
    xaxis_title="Time",
    yaxis_title="Price",
    xaxis_rangeslider_visible=False,
    showlegend=True
)

# hétvégi lyukak elrejtése
fig_price.update_xaxes(
    rangebreaks=[
        dict(bounds=["sat", "mon"])
    ]
)

st.plotly_chart(
    fig_price,
    use_container_width=True
)

# ==========================
# EQUITY CURVE
# ==========================

st.divider()

st.subheader("Equity Curve")

fig = go.Figure()

fig.add_trace(
    go.Scatter(
        y=equity_curve,
        mode="lines",
        name="Equity"
    )
)

fig.update_layout(
    height=500,
    xaxis_title="Trade Number",
    yaxis_title="Equity (EUR)"
)

st.plotly_chart(
    fig,
    use_container_width=True
)

if len(trades_df):

    with st.expander("📑 Trade List", expanded=False):
        st.dataframe(trades_df)
    with st.expander("🔴 Worst Trades", expanded=False):

        losers = trades_df[
            trades_df["PnL"] < 0
        ]

        losers = losers.sort_values(
            "PnL"
        )

        st.dataframe(
            losers[
                [
                    "PnL",
                    "ADX",
                    "RSI",
                    "ATR_Ratio",
                    "Hours",
                    "Reason"
                ]
            ],
            use_container_width=True
        )    

    st.subheader("Trade Sides")

    st.write(
        trades_df["Side"].value_counts()
    )

else:

    st.warning("No trades generated.")


csv = trades_df.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="Download Trades CSV",
    data=csv,
    file_name="trades.csv",
    mime="text/csv"
)
if os.path.exists("live_signals.csv"):

    with open(
        "live_signals.csv",
        "rb"
    ) as f:

        st.download_button(
            label="📥 Download Signal Log",
            data=f,
            file_name="live_signals.csv",
            mime="text/csv"
        )
if len(trades_df) == 0:
    st.warning("No trades generated.")
    st.stop()
    
# ==========================
# MONTE CARLO 
# ==========================

monte_runs = 10

final_equities = []
max_dd_list = []

trade_returns = trades_df["PnL"].values

for _ in range(monte_runs):

    shuffled = np.random.choice(
        trade_returns,
        size=len(trade_returns),
        replace=True
    )

    equity = start_equity

    peak_equity = equity

    max_dd = 0

    for pnl in shuffled:

        equity += pnl

        peak_equity = max(
            peak_equity,
            equity
        )

        drawdown = (
            peak_equity - equity
        )

        max_dd = max(
            max_dd,
            drawdown
        )

    final_equities.append(
        equity
    )

    max_dd_list.append(
        max_dd
    )

mc_min = np.min(final_equities)
mc_avg = np.mean(final_equities)
mc_max = np.max(final_equities)

mc_dd_min = np.min(max_dd_list)
mc_dd_avg = np.mean(max_dd_list)
mc_dd_max = np.max(max_dd_list)

st.divider()
with st.expander("🎲 Monte Carlo", expanded=False):
    st.subheader("Monte Carlo")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Worst Equity",
        round(mc_min, 2)
    )

    c2.metric(
        "Average Equity",
        round(mc_avg, 2)
    )

    c3.metric(
        "Best Equity",
        round(mc_max, 2)
    )

    fig_mc = go.Figure()

    fig_mc.add_histogram(
        x=max_dd_list,
        nbinsx=30
    )

    fig_mc.update_layout(
        title="Monte Carlo Drawdown Distribution",
        xaxis_title="Drawdown",
        yaxis_title="Frequency"
    )

    st.plotly_chart(
        fig_mc,
        use_container_width=True
    )

    # ==========================
    # MONTE CARLO DRAWDOWN 
    # ==========================

    st.subheader(
        "Monte Carlo Drawdown"
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Best DD",
        round(mc_dd_min, 2)
    )

    c2.metric(
        "Average DD",
        round(mc_dd_avg, 2)
    )

    c3.metric(
        "Worst DD",
        round(mc_dd_max, 2)
    )

    fig_eq = go.Figure()

    fig_eq.add_histogram(
        x=final_equities,
        nbinsx=30
    )

    fig_eq.update_layout(
        title="Monte Carlo Final Equity Distribution",
        xaxis_title="Final Equity",
        yaxis_title="Frequency"
    )

    st.plotly_chart(
        fig_eq,
        use_container_width=True
    )
