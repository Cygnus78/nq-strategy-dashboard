"""Build appv15_5_1.py from the unmodified appv15_4.py.

Run: python build_v1551.py appv15_4.py
The script only writes appv15_5_1.py and does not change the source.
"""
from pathlib import Path
import argparse
import ast
import re

FROZEN = '''# =====================================================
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
'''

STATUS = '''# =====================================================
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
'''

def unique_replace(text, old, new, label):
    n = text.count(old)
    if n != 1:
        raise ValueError(f"{label}: expected exactly one anchor, got {n}; source untouched")
    return text.replace(old, new, 1)

def build(src: str) -> str:
    text = src
    title_old = 'CFD NQ Strategy Dashboard V15.4 Robustness Audit'
    if text.count(title_old) != 2:
        raise ValueError('Expected exactly 2 page titles; source untouched')
    text = text.replace(title_old, 'CFD NQ Strategy Dashboard V15.5.1 OOS')
    text = unique_replace(text, '"signal_threshold": 5,', '"signal_threshold": 4,', 'default score')
    text = unique_replace(text, '"enable_ema20_filter": False,',
                          '"enable_ema20_filter": True,', 'default EMA')
    anchor = '# =====================================================\n# DATA DOWNLOAD\n# ====================================================='
    text = unique_replace(text, anchor, FROZEN + '\n' + anchor, 'frozen insert')
    # Build indicators return may occur elsewhere; anchor on the top-level data-loading block.
    pattern = re.compile(r'(df\s*=\s*load_data\(\s*symbol,\s*period\s*\)\s*\n\s*df\s*=\s*build_indicators\(df\)\s*\n)')
    found = list(pattern.finditer(text))
    if len(found) != 1:
        raise ValueError(f"data loading: expected exactly one anchor, got {len(found)}")
    match = found[0]
    text = text[:match.end()] + STATUS + '\n' + text[match.end():]
    ast.parse(text)
    return text

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('source', nargs='?', default='appv15_4.py')
    args = ap.parse_args()
    src = Path(args.source)
    target = src.with_name('appv15_5_1.py')
    if not src.is_file():
        ap.error(f"Nincs meg a forrás: {src}. Töltsd le mellé az eredeti appv15_4.py fájlt.")
    if target.exists():
        ap.error(f"A célfájl már létezik, nem írjuk felül: {target}")
    out = build(src.read_text(encoding='utf-8-sig'))
    target.write_text(out, encoding='utf-8')
    print(f"Elkészült: {target} ({len(out.splitlines())} sor), szintaxis ellenőrizve")

if __name__ == '__main__':
    main()
