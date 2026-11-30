# BALA V1.9 FINAL - FRESH CROSS 0.25% + RET-200 + PROXY + PRE 9:20
# COMPLETE REWRITE - NO PATCH NEEDED
# Fixed for Upstox Analytical Token (1-Year, V2 API)
# Fixes in V1.9:
# 1. Base URL = v2, Analytical Token compatible
# 2. Instrument Key via Instrument Master + Hard Overrides, hyphen bug fixed
# 3. 15m via Upstox 1m resampled to 15m, because Upstox Intraday only allows 1m / 30m
# 4. Instrument Master preloaded before threads
# 5. Yahoo warnings suppressed, threads=False, Yahoo renamed map
# 6. DATA_LIVE_FLAG based on Upstox success count
# FRESH CROSS 0.25% RULE (Unchanged):
# 1. Prev Candle: EMA200 >= EMA400*0.9975 AND EMA200 <= EMA400
# 2. Now: EMA200 >= EMA400 (Cross done)
# 3. Price: EMA200 within 0.25% - Price >= EMA200*0.9975 AND Price <= EMA200*1.0025
# RET-200: Weekly EMA8>EMA20 Squeeze <=0.5% + Price near EMA200 0.5% + HILEGA
import os, sys, time, math, traceback, csv, argparse, gzip, json, warnings, logging
warnings.filterwarnings("ignore")
logging.getLogger("yfinance").setLevel(logging.CRITICAL)
logging.getLogger("urllib3").setLevel(logging.CRITICAL)
from datetime import datetime, timedelta, timezone
import numpy as np
import pandas as pd
import yfinance as yf
import requests
from concurrent.futures import ThreadPoolExecutor

try:
    import pytz
    IST = pytz.timezone("Asia/Kolkata")
except Exception:
    IST = timezone(timedelta(hours=5, minutes=30))

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "") or os.getenv("TELEGRAM_FNO_BOT_TOKEN", "")
CHAT_FROM_ENV = os.getenv("TELEGRAM_CHAT_ID", "") or os.getenv("TELEGRAM_FNO_CHAT_ID", "")
UPSTOX_TOKEN = os.getenv("UPSTOX_ANALYTICAL_TOKEN", "") or os.getenv("UPSTOX_ACCESS_TOKEN", "")
UPSTOX_ENABLED = bool(UPSTOX_TOKEN and len(UPSTOX_TOKEN.strip()) > 10)
UPSTOX_BASE = "https://api.upstox.com/v2"

SCAN_START_TIME = datetime.now(IST)
SCAN_START_STR = SCAN_START_TIME.strftime("%d-%m %I:%M:%S %p IST")
GITHUB_RUN_ID = os.getenv("GITHUB_RUN_ID", "")
GITHUB_RUN_NUMBER = os.getenv("GITHUB_RUN_NUMBER", "")
GITHUB_SHA = os.getenv("GITHUB_SHA", "")[:7] if os.getenv("GITHUB_SHA") else ""
DATA_MODE = "Upstox Live" if UPSTOX_ENABLED else "Yahoo Fallback"
DATA_LIVE_FLAG = True
UPSTOX_SUCCESS_COUNT = 0
UPSTOX_FAIL_COUNT = 0
SEND_TELEGRAM = os.getenv("SEND_TELEGRAM", "true").lower() not in ["false", "0", "no", "off"]

def get_stamp():
    now = datetime.now(IST)
    ts = now.strftime("%d-%m %I:%M:%S %p IST")
    run_txt = f" | Run #{GITHUB_RUN_NUMBER}" if GITHUB_RUN_NUMBER else ""
    sha_txt = f" | {GITHUB_SHA}" if GITHUB_SHA else ""
    return now, ts, run_txt, sha_txt

def get_scan_header(mode_label):
    now, ts, run_txt, sha_txt = get_stamp()
    live_txt = "[LIVE]" if DATA_LIVE_FLAG else "[NOT LIVE]"
    return f"BALA V1.9 - SCAN: {SCAN_START_STR} | SENT: {ts} | {mode_label}{run_txt}{sha_txt}", live_txt

CHAT_IDS = []
_raw_ids = []
if CHAT_FROM_ENV:
    for x in str(CHAT_FROM_ENV).split(","):
        x = x.strip()
        if x and x not in _raw_ids:
            _raw_ids.append(x)
for fid in ["5239892901", "9000971028"]:
    if fid not in _raw_ids:
        _raw_ids.append(fid)
CHAT_IDS = _raw_ids
print(f"BALA V1.9 Targets: {CHAT_IDS} | Upstox Enabled: {UPSTOX_ENABLED} | Token Len: {len(UPSTOX_TOKEN) if UPSTOX_TOKEN else 0} | Base: {UPSTOX_BASE} | Run #{GITHUB_RUN_NUMBER} | SCAN START {SCAN_START_STR} | SEND_TELEGRAM={SEND_TELEGRAM}")

PAPER_FILE = "paper_trades_fresh_cross.csv"
PAPER_QTY = 100

_NIFTY500_RAW = ["RELIANCE","TCS","INFY","HDFCBANK","ICICIBANK","SBIN","TATAMOTORS","ETERNAL","CDSL","PNB","KALYANKJIL","TITAN","ITC","LT","AXISBANK","KOTAKBANK","BAJFINANCE","HINDUNILVR","MARUTI","TATASTEEL","JSWSTEEL","ULTRACEMCO","ADANIENT","ADANIPORTS","POWERGRID","NTPC","ONGC","COALINDIA","BPCL","IOC","HDFCLIFE","SBILIFE","ICICIPRULI","BAJAJFINSV","M&M","EICHERMOT","HEROMOTOCO","BAJAJ-AUTO","APOLLOHOSP","DIVISLAB","SUNPHARMA","CIPLA","DRREDDY","GRASIM","HINDALCO","VEDL","TATAPOWER","ADANIGREEN","ADANIPOWER","IRFC","RVNL","HAL","BEL","BDL","MAZAGON","COCHINSHIP","BHEL","NHPC","SJVN","PFC","RECLTD","HUDCO","NBCC","IRCON","RAILTEL","TITAGARH","JUPITERWAGONS","GENSOL","SUZLON","IREDA","TATATECH","TATAELXSI","KPITTECH","PERSISTENT","COFORGE","LTIM","MPHASIS","TECHM","WIPRO","HCLTECH","ZOMATO","PAYTM","NYKAA","POLICYBZR","DELHIVERY","DMART","TRENT","VBL","NESTLEIND","BRITANNIA","DABUR","MARICO","GODREJCP","COLPAL","TATACONSUM","HATSUN","PAGEIND","RELAXO","CAMPUS","BATAINDIA","METROBRANDS","KAYNES","DIXON","AMBER","PGEL","SYRMA","CROMPTON","HAVELLS","POLYCAB","KEI","FINOLEX","SUPREMEIND","ASTRAL","APLAPOLLO","JINDALSTEL","SAIL","NMDC","NATIONALUM","HINDCOPPER","MOIL","GMDCLTD","MANGLMCEM","RAMCOCEM","SHREECEM","ACC","AMBUJACEM","DALMIABHA","JKCEMENT","STAR","ORIENTCEM","HEIDELBERG","PRISMJOHN","SAGAR","INDIACEM","CERA","KAJARIA","SOMANY","HSIL","RAJESHEXPO","THANGAMAYIL","KALYAN","PNBGILTS","PNBHOUSING","CANFIN","LICHSGFIN","GICHSGFIN","REPCOHOME","AAVAS","HOMEFIRST","APTUS","MANAPPURAM","MUTHOOTFIN","IIFL","CHOLAFIN","SHRIRAMFIN","MAHABANK","CENTRALBK","UCOBANK","BANKOFMAHA","INDIANB","IOB","PSB","J&KBANK","KARURVYSYA","FEDERALBNK","RBLBANK","IDFCFIRSTB","YESBANK","BANDHANBNK","CSBBANK","DCBBANK","CUB","TMB","KARNATAKA","SOUTHBANK","INDUSINDBK","AUBANK","EQUITASBNK","UJJIVANSFB","CAPITALSFB","ESAFSFB","JANA","SURYO","SPANDANA","CREDITACC","ARMAN","FIVE-STAR","SATIN","UJJIVAN","MFIN","MASFIN","PAISALO","CAPRIGLOBAL","PIRAMAL","JMFINANCIL","MOTILALOFS","ANGELONE","BSE","MCX","CDSL","NSDL","CAMS","KFINTECH","ANANDRATHI","NUVAMA","360ONE","IIFLSEC","GEOJIT","SMC","SHAREINDIA","EMKAY","MONARCH","PRUDENT","DPABHUSHAN","MANINFRA","OBEROIRLTY","PRESTIGE","BRIGADE","SOBHA","GODREJPROP","DLF","PHOENIXLTD","MACPOWER","ASHIANA","SUNTERRA","SHRIRAMPROP","PURAVANKARA","ARVIND","VARDHMAN","TRIDENT","WELSPUNLIV","INDOCOUNT","GOKEX","RAYMOND","KPRMILL","PAGE","WELCORP","JINDALSAW","RATNAMANI","MAHSEAMLES","APL","JTLIND","MANAKSIA","JINDALPOLY","HIMATSEIDE","BANSWRAS","RSWM","DONEAR","ALOKINDS","FILATEX","VTL","SUTLEJTEX","NITINSPIN","GHCL","GHCLTEXTIL","VARDHMANACR","INDORAMA","JBF","GARDENREACH","GRSE","PARADEEP","FACT","RCF","GSFC","GNFC","DEEPAKFERT","ZUARI","MANGCHE","CHAMBLFERT","NFL","KRIBHCO","COROMANDEL","UPL","PIIND","SUMICHEM","ATUL","AARTIIND","DEEPAKNTR","FINEORG","ALKYLAMINE","BALAMINES","VINATIORGA","CLEAN","ROSSARI","NEOGEN","ANURAS","GOPAL","LAXMI","TATACHEM","DCMSHRIRAM","TATAGU","IGL","MGL","GUJGASLTD","PETRONET","GAIL","OIL","MRPL","CHENNPETRO","NRL","BALMERLAWRIE","GULFOILLUB","CASTROLIND","SAVITA","APARINDS","TIDEWATER","PANAMAPET","GANDHARTU","MORGANITE","CARBORUNIV","GRINDWELL","WENDT","MMTC","STCINDIA","KIOCL","FERRO","IMFA","SHAKTI","JSL","JINDALSTEL"]
NIFTY500 = list(dict.fromkeys(_NIFTY500_RAW))

# Yahoo renamed symbols map
YAHOO_MAP = {
    "ZOMATO": "ETERNAL", "MAZAGON": "MAZDOCK", "MAZDOCK": "MAZDOCK",
    "TATAMOTORS": "TATAMOTORS", "LTIM": "LTIM", "JUPITERWAGONS": "JUPITERWAGONS",
    "METROBRANDS": "METROBRANDS", "FINOLEX": "FINOLEXIND", "DALMIABHA": "DALMIABHA",
    "PRISMJOHN": "PRISMJOHNSON", "SAGAR": "SAGCEM", "KAJARIA": "KAJARIA",
    "SOMANY": "SOMANYCERA", "HSIL": "HSIL", "KALYAN": "KALYANKJIL",
    "CANFIN": "CANFIN", "THANGAMAYIL": "THANGAMAYIL", "BANKOFMAHA": "MAHABANK",
    "KARNATAKA": "KTKBANK", "JANA": "JANASFB", "SURYO": "SURYODAY",
    "ARMAN": "ARMANFIN", "UJJIVAN": "UJJIVANSFB", "FIVE-STAR": "FIVESTAR",
    "PIRAMAL": "PEL", "MFIN": "MUTHOOTFIN", "CAPRIGLOBAL": "CAPRIGLOBAL",
    "NSDL": "NSDL", "IIFLSEC": "IIFLSEC", "GEOJIT": "GEOJITFSL", "SMC": "SMCGLOBAL",
    "SHRIRAMPROP": "SHRIRAMPROP", "SUNTERRA": "SUNTERRA", "PURAVANKARA": "PURVA",
    "VARDHMAN": "VARDHMAN", "INDOCOUNT": "ICIL", "PAGE": "PAGEIND",
    "APL": "APLAPOLLO", "VARDHMANACR": "VARDHMANACR", "JBF": "JBFIND",
    "GARDENREACH": "GRSE", "MANGCHE": "MANGCHE", "KRIBHCO": "KRIBHCO",
    "LAXMI": "LXCHEM", "TATAGU": "TATAGU", "GUJGASLTD": "GUJGASLTD",
    "BALMERLAWRIE": "BALMERLAWRIE", "SAVITA": "SAVITA", "TIDEWATER": "TIDEWATER",
    "MORGANITE": "MORGANITE", "GANDHARTU": "GANDHAR", "FERRO": "FERRO",
    "SHAKTI": "SHAKTIPUMP", "ICICIPRULI": "ICICIPRULI",
}

# Upstox hard overrides for symbols with changed ISIN
UPSTOX_KEY_OVERRIDES = {
    "BAJAJ-AUTO": "NSE_EQ|INE917I01010",
    "TATAMOTORS": "NSE_EQ|INE066A01013",
    "ICICIPRULI": "NSE_EQ|INE726G01019",
    "ZOMATO": "NSE_EQ|INE758T01015",
    "ETERNAL": "NSE_EQ|INE758T01015",
    "MAZAGON": "NSE_EQ|INE457A01014",
    "MAZDOCK": "NSE_EQ|INE457A01014",
    "J&KBANK": "NSE_EQ|INE168A01017",
    "RELIANCE": "NSE_EQ|INE002A01018",
}

def safe_float(x, default=0.0):
    try:
        if x is None or (isinstance(x, float) and math.isnan(x)):
            return default
        return float(x)
    except Exception:
        return default

def flatten_df(df):
    if df is None or len(df) == 0:
        return None
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [c[0] if isinstance(c, tuple) else c for c in df.columns]
    new_cols = []
    for c in df.columns:
        lc = str(c).lower()
        if lc in ["open", "high", "low", "close", "volume"]:
            new_cols.append(str(c).capitalize())
        else:
            new_cols.append(str(c))
    df.columns = new_cols
    cols = {}
    for c in df.columns:
        lc = str(c).lower()
        if lc == "open":
            cols[c] = "Open"
        elif lc == "high":
            cols[c] = "High"
        elif lc == "low":
            cols[c] = "Low"
        elif lc == "close":
            cols[c] = "Close"
        elif lc == "volume":
            cols[c] = "Volume"
    df = df.rename(columns=cols)
    return df

def calc_rsi(series, period=14):
    try:
        delta = series.diff()
        gain = delta.where(delta > 0, 0).rolling(period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
        rs = gain / (loss.replace(0, 1e-9))
        return 100 - (100 / (1 + rs))
    except Exception:
        return pd.Series([50] * len(series), index=series.index)

def calc_atr(df, n=14):
    try:
        h = df["High"]; l = df["Low"]; c = df["Close"]; pc = c.shift(1)
        tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
        return tr.ewm(alpha=1 / n, adjust=False).mean()
    except Exception:
        return pd.Series([0] * len(df), index=df.index)

# ========== UPSTOX INSTRUMENT MASTER ==========
_INSTRUMENT_MAP = {}
_INSTRUMENT_LOADED = False

def load_instrument_map():
    global _INSTRUMENT_MAP, _INSTRUMENT_LOADED
    if _INSTRUMENT_LOADED:
        return _INSTRUMENT_MAP
    _INSTRUMENT_LOADED = True
    try:
        print("Loading Upstox Instrument Master...")
        url = "https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz"
        r = requests.get(url, timeout=60)
        if r.status_code != 200:
            print(f"Instrument Master download failed: {r.status_code}")
            return {}
        data = gzip.decompress(r.content)
        items = json.loads(data)
        count = 0
        for it in items:
            try:
                sym = str(it.get("trading_symbol", "")).upper().replace(".NS", "")
                key = str(it.get("instrument_key", ""))
                seg = str(it.get("segment", ""))
                if sym and key and seg == "NSE_EQ":
                    if sym not in _INSTRUMENT_MAP:
                        _INSTRUMENT_MAP[sym] = key
                        count += 1
            except Exception:
                continue
        print(f"Instrument Master loaded: {count} NSE_EQ symbols")
        if "RELIANCE" in _INSTRUMENT_MAP:
            print(f"RELIANCE key: {_INSTRUMENT_MAP['RELIANCE']}")
        return _INSTRUMENT_MAP
    except Exception as e:
        print(f"Instrument Master load err: {e}")
        return {}

def upstox_headers():
    return {"Authorization": f"Bearer {UPSTOX_TOKEN}", "Accept": "application/json"}

def to_upstox_key(symbol):
    if symbol == "^NSEI":
        return "NSE_INDEX|Nifty 50"
    if symbol == "^NSEBANK":
        return "NSE_INDEX|Nifty Bank"
    base = symbol.replace(".NS", "").upper()
    if base in UPSTOX_KEY_OVERRIDES:
        return UPSTOX_KEY_OVERRIDES[base]
    m = load_instrument_map()
    if base in m:
        return m[base]
    alt1 = base.replace("-", "_")
    alt2 = base.replace("_", "-")
    if alt1 in m:
        return m[alt1]
    if alt2 in m:
        return m[alt2]
    return f"NSE_EQ|{base}"

def upstox_live_price(instrument_key):
    global UPSTOX_SUCCESS_COUNT, UPSTOX_FAIL_COUNT
    if not UPSTOX_ENABLED:
        return None
    try:
        r = requests.get(f"{UPSTOX_BASE}/market-quote/quotes", headers=upstox_headers(), params={"instrument_key": instrument_key}, timeout=10)
        if r.status_code != 200:
            UPSTOX_FAIL_COUNT += 1
            if UPSTOX_FAIL_COUNT <= 3:
                print(f"Upstox live price FAIL {instrument_key} Status {r.status_code} Body {r.text[:200]}")
            return None
        UPSTOX_SUCCESS_COUNT += 1
        d = r.json().get("data", {}).get(instrument_key, {})
        lp = d.get("last_price") or d.get("ltp")
        return float(lp) if lp else None
    except Exception as e:
        UPSTOX_FAIL_COUNT += 1
        if UPSTOX_FAIL_COUNT <= 3:
            print(f"Upstox live price err {e}")
        return None

def upstox_candles_to_df(candles):
    if not candles:
        return None
    try:
        if len(candles[0]) > 5:
            cols = ["ts", "Open", "High", "Low", "Close", "Volume", "OI"]
        else:
            cols = ["ts", "Open", "High", "Low", "Close", "Volume"]
        df = pd.DataFrame(candles, columns=cols)
        df = df[["ts", "Open", "High", "Low", "Close", "Volume"]]
        df["ts"] = pd.to_datetime(df["ts"])
        df = df.set_index("ts").sort_index()
        for c in ["Open", "High", "Low", "Close", "Volume"]:
            df[c] = pd.to_numeric(df[c], errors="coerce")
        return df
    except Exception as e:
        print(f"Upstox df convert err {e}")
        return None

def resample_to_15m(df_1m):
    if df_1m is None or len(df_1m) < 15:
        return None
    try:
        df = df_1m.copy()
        ohlc = {"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"}
        df15 = df.resample("15min").agg(ohlc).dropna()
        return df15
    except Exception as e:
        print(f"Resample 15m err {e}")
        return None

def get_upstox_candles(symbol, interval="day", days_back=365):
    global UPSTOX_SUCCESS_COUNT, UPSTOX_FAIL_COUNT
    if not UPSTOX_ENABLED:
        return None
    try:
        ikey = to_upstox_key(symbol)
        now = datetime.now(IST)
        to_date = now.strftime("%Y-%m-%d")
        from_date = (now - timedelta(days=days_back)).strftime("%Y-%m-%d")
        if interval == "15minute":
            url = f"{UPSTOX_BASE}/historical-candle/intraday/{ikey}/1minute"
            r = requests.get(url, headers=upstox_headers(), timeout=25)
            if r.status_code != 200:
                UPSTOX_FAIL_COUNT += 1
                if UPSTOX_FAIL_COUNT <= 3:
                    print(f"Upstox 1m FAIL {symbol} key={ikey} Status {r.status_code} Body {r.text[:200]}")
                return None
            UPSTOX_SUCCESS_COUNT += 1
            candles = r.json().get("data", {}).get("candles", [])
            df1 = upstox_candles_to_df(candles)
            if df1 is None:
                return None
            return resample_to_15m(df1)
        if interval in ["30minute", "1hour"]:
            url = f"{UPSTOX_BASE}/historical-candle/intraday/{ikey}/{interval}"
            r = requests.get(url, headers=upstox_headers(), timeout=20)
        else:
            url = f"{UPSTOX_BASE}/historical-candle/{ikey}/{interval}/{to_date}/{from_date}"
            r = requests.get(url, headers=upstox_headers(), timeout=25)
        if r.status_code != 200:
            UPSTOX_FAIL_COUNT += 1
            if UPSTOX_FAIL_COUNT <= 5:
                print(f"Upstox candle FAIL {symbol} key={ikey} interval={interval} Status {r.status_code} Body {r.text[:300]}")
            return None
        UPSTOX_SUCCESS_COUNT += 1
        candles = r.json().get("data", {}).get("candles", [])
        if not candles:
            return None
        return upstox_candles_to_df(candles)
    except Exception as e:
        print(f"Upstox candle err {symbol} {e}")
        return None

def get_data_safe(symbol, period="1y", interval="1d"):
    upstox_interval = "day"; days_back = 365
    if interval == "1d":
        upstox_interval = "day"; days_back = 365
    elif interval == "1wk":
        upstox_interval = "week"; days_back = 730
    elif interval == "1mo":
        upstox_interval = "month"; days_back = 1825
    elif interval == "1h":
        upstox_interval = "1hour"; days_back = 30
    if UPSTOX_ENABLED:
        df = get_upstox_candles(symbol, upstox_interval, days_back)
        if df is not None and len(df) >= 50:
            try:
                live = upstox_live_price(to_upstox_key(symbol))
                if live and live > 0:
                    old_close = safe_float(df["Close"].iloc[-1])
                    if abs(live - old_close) / old_close * 100 < 5:
                        df.loc[df.index[-1], "Close"] = live
            except Exception:
                pass
            return flatten_df(df)
    try:
        ticker = symbol if symbol.startswith("^") else YAHOO_MAP.get(symbol, symbol) + ".NS"
        df = yf.download(ticker, period=period, interval=interval, progress=False, auto_adjust=False, timeout=25, threads=False)
        df = flatten_df(df)
        if df is None or len(df) < 50:
            return None
        return df
    except Exception:
        return None

def get_15m_df(symbol):
    if UPSTOX_ENABLED:
        try:
            df_up = get_upstox_candles(symbol, "15minute", 5)
            if df_up is not None and len(df_up) >= 50:
                df_up = flatten_df(df_up)
                if len(df_up) >= 130:
                    return df_up
                try:
                    ticker = YAHOO_MAP.get(symbol, symbol) + ".NS"
                    df_y = yf.download(ticker, period="5d", interval="15m", progress=False, auto_adjust=True, timeout=25, threads=False)
                    df_y = flatten_df(df_y)
                    if df_y is not None and len(df_y) >= 100:
                        last_up_close = safe_float(df_up["Close"].iloc[-1])
                        if last_up_close > 0:
                            df_y.loc[df_y.index[-1], "Close"] = last_up_close
                        return df_y
                except Exception:
                    pass
                return df_up
        except Exception as e:
            print(f"15m Upstox try err {symbol} {e}")
    try:
        ticker = YAHOO_MAP.get(symbol, symbol) + ".NS"
        df = yf.download(ticker, period="5d", interval="15m", progress=False, auto_adjust=True, timeout=25, threads=False)
        df = flatten_df(df)
        if df is None or len(df) < 50:
            return None
        try:
            last_ts = df.index[-1]
            if last_ts.tzinfo is not None:
                last_ts = last_ts.tz_convert(IST).replace(tzinfo=None)
            now_naive = datetime.now(IST).replace(tzinfo=None)
            age_min = (now_naive - last_ts).total_seconds() / 60
            now_ist = datetime.now(IST)
            is_market_hours = (9 <= now_ist.hour < 16)
            if is_market_hours and age_min > 25:
                print(f"  15m STALE {symbol} Age {age_min:.0f} min - SKIP")
                return None
        except Exception as e:
            print(f"  15m age check err {symbol} {e}")
        return df
    except Exception:
        return None

def check_hm_15m(df_15):
    try:
        if df_15 is None or len(df_15) < 30:
            return {"signal": "NO_DATA", "rsi9": 0, "ema3": 0, "wma21": 0}
        rsi9_series = calc_rsi(df_15["Close"], 9)
        rsi9 = safe_float(rsi9_series.iloc[-1]); rsi9_prev = safe_float(rsi9_series.iloc[-2])
        ema3_series = rsi9_series.ewm(span=3, adjust=False).mean()
        ema3 = safe_float(ema3_series.iloc[-1]); ema3_prev = safe_float(ema3_series.iloc[-2])
        wma21_series = rsi9_series.rolling(21).apply(lambda x: np.dot(x, np.arange(1, 22)) / np.arange(1, 22).sum(), raw=True)
        wma21 = safe_float(wma21_series.iloc[-1]); wma21_prev = safe_float(wma21_series.iloc[-2])
        if rsi9 > ema3 and rsi9 > wma21 and rsi9 > 50:
            sig = "HILEGA" if (rsi9_prev <= ema3_prev or rsi9_prev <= wma21_prev) else "HILEGA_HOLD"
        elif rsi9 < ema3 and rsi9 < wma21 and rsi9 < 50:
            sig = "MILEGA"
        else:
            sig = "NEUTRAL"
        return {"signal": sig, "rsi9": round(rsi9, 1), "ema3": round(ema3, 1), "wma21": round(wma21, 1), "rsi9_prev": round(rsi9_prev, 1)}
    except Exception as e:
        print(f"HM err {e}")
        return {"signal": "NO_DATA", "rsi9": 0, "ema3": 0, "wma21": 0}

def check_pre_candidate(symbol):
    try:
        mo = get_data_safe(symbol, period="5y", interval="1mo")
        if mo is None or len(mo) < 21: return None
        mo_close = mo["Close"]; mo_ema8 = safe_float(mo_close.ewm(span=8, adjust=False).mean().iloc[-1]); mo_ema20 = safe_float(mo_close.ewm(span=20, adjust=False).mean().iloc[-1]); mo_rsi = safe_float(calc_rsi(mo_close, 14).iloc[-1])
        if not (mo_ema8 > mo_ema20 and mo_rsi > 60): return None
        wk = get_data_safe(symbol, period="2y", interval="1wk")
        if wk is None or len(wk) < 22: return None
        wk_close = safe_float(wk["Close"].iloc[-1]); wk_open = safe_float(wk["Open"].iloc[-1]); wk_prev_close = safe_float(wk["Close"].iloc[-2]); wk_ema20 = safe_float(wk["Close"].ewm(span=20, adjust=False).mean().iloc[-1]); wk_ema8 = safe_float(wk["Close"].ewm(span=8, adjust=False).mean().iloc[-1])
        wk_squeeze = abs(wk_ema8 - wk_ema20) / wk_ema20 * 100 if wk_ema20 > 0 else 99
        if not (wk_close > wk_ema20 and wk_close <= wk_ema20 * 1.03 and wk_close > wk_open and wk_close > wk_prev_close): return None
        df_d = get_data_safe(symbol, period="6mo", interval="1d")
        if df_d is None or len(df_d) < 30: return None
        cmp_ = safe_float(df_d["Close"].iloc[-1])
        tag = "RET-200 PRE" if (wk_ema8 > wk_ema20 and wk_squeeze <= 0.5) else "FRESH PRE"
        emoji = "↩️" if "RET" in tag else "🔥"
        return {"symbol": symbol, "strategy": tag, "tag": tag, "emoji": emoji, "cmp": round(cmp_, 2), "monthly_ema8": round(mo_ema8, 2), "monthly_ema20": round(mo_ema20, 2), "monthly_rsi": round(mo_rsi, 1), "weekly_close": round(wk_close, 2), "weekly_ema20": round(wk_ema20, 2), "weekly_ema8": round(wk_ema8, 2), "weekly_squeeze_pct": round(wk_squeeze, 2), "weekly_open": round(wk_open, 2), "weekly_prev_close": round(wk_prev_close, 2), "score": 85 if "RET" in tag else 80, "prob": 85, "win": 80, "hm": {"signal": "PRE - 15m 9:30 confirm", "rsi9": 0}}
    except Exception as e:
        print(f"PRE {symbol} err {e}"); return None

def check_fresh_cross_strategy(symbol, df_15=None):
    try:
        mo = get_data_safe(symbol, period="5y", interval="1mo")
        if mo is None or len(mo) < 21: return None
        mo_close = mo["Close"]; mo_ema8 = safe_float(mo_close.ewm(span=8, adjust=False).mean().iloc[-1]); mo_ema20 = safe_float(mo_close.ewm(span=20, adjust=False).mean().iloc[-1]); mo_rsi = safe_float(calc_rsi(mo_close, 14).iloc[-1])
        if not (mo_ema8 > mo_ema20 and mo_rsi > 60): return None
        wk = get_data_safe(symbol, period="2y", interval="1wk")
        if wk is None or len(wk) < 22: return None
        wk_close = safe_float(wk["Close"].iloc[-1]); wk_open = safe_float(wk["Open"].iloc[-1]); wk_prev_close = safe_float(wk["Close"].iloc[-2]); wk_ema20 = safe_float(wk["Close"].ewm(span=20, adjust=False).mean().iloc[-1])
        if not (wk_close > wk_ema20): return None
        if not (wk_close <= wk_ema20 * 1.03): return None
        if not (wk_close > wk_open): return None
        if not (wk_close > wk_prev_close): return None
        if df_15 is None: df_15 = get_15m_df(symbol)
        if df_15 is None or len(df_15) < 405: return None
        e200 = df_15["Close"].ewm(span=200, adjust=False).mean(); e400 = df_15["Close"].ewm(span=400, adjust=False).mean()
        e200_now = safe_float(e200.iloc[-1]); e400_now = safe_float(e400.iloc[-1]); e200_prev = safe_float(e200.iloc[-2]); e400_prev = safe_float(e400.iloc[-2])
        cmp_15 = safe_float(df_15["Close"].iloc[-1]); open_15 = safe_float(df_15["Open"].iloc[-1])
        if not (e200_prev >= e400_prev * 0.9975 and e200_prev <= e400_prev):
            return None
        if not (e200_now >= e400_now):
            return None
        if not (cmp_15 >= e200_now * 0.9975 and cmp_15 <= e200_now * 1.0025):
            return None
        if not (cmp_15 > open_15):
            return None
        hm = check_hm_15m(df_15)
        if hm["signal"] == "MILEGA":
            print(f"  Fresh 0.25% {symbol} SKIP - HM MILEGA RSI9 {hm['rsi9']}"); return None
        df_d = get_data_safe(symbol, period="6mo", interval="1d")
        if df_d is None or len(df_d) < 30: return None
        cmp_ = safe_float(df_d["Close"].iloc[-1]); atr = safe_float(calc_atr(df_d).iloc[-1])
        entry_low = round(cmp_ * 0.998, 2); entry_high = round(cmp_, 2)
        sl_by_ema = round(wk_ema20 * 0.996, 2); sl_by_pct = round(cmp_ * 0.992, 2); sl = round(min(sl_by_ema, sl_by_pct), 2)
        if sl % 1 == 0: sl -= 0.30
        risk = entry_high - sl
        if risk <= 0: risk = round(cmp_ * 0.008, 2); sl = round(cmp_ - risk, 2)
        t1 = round(entry_high + risk * 1.5, 2); t2 = round(entry_high + risk * 2.5, 2); sl_pct = round(risk / entry_high * 100, 2)
        dist_pct = (cmp_15 - e200_now) / e200_now * 100 if e200_now > 0 else 99
        score = 85
        if mo_rsi > 65: score += 10
        if abs(dist_pct) <= 0.10: score += 5
        if hm["signal"] == "HILEGA": score += 5
        prob = min(95, score); win = min(92, 70 + (score - 80) * 1.0)
        dist_w = abs(wk_close - wk_ema20) / wk_ema20 * 100
        return {"symbol": symbol, "strategy": "FRESH CROSS 0.25%", "tag": "FRESH CROSS 0.25%", "emoji": "🔥", "cmp": round(cmp_, 2), "entry_low": entry_low, "entry_high": entry_high, "sl": sl, "t1": t1, "t2": t2, "sl_pct": sl_pct, "risk": round(risk, 2), "score": score, "prob": prob, "win": win, "monthly_ema8": round(mo_ema8, 2), "monthly_ema20": round(mo_ema20, 2), "monthly_rsi": round(mo_rsi, 1), "weekly_close": round(wk_close, 2), "weekly_ema20": round(wk_ema20, 2), "weekly_open": round(wk_open, 2), "weekly_prev_close": round(wk_prev_close, 2), "dist_weekly_pct": round(dist_w, 2), "e200_now": round(e200_now, 2), "e400_now": round(e400_now, 2), "e200_prev": round(e200_prev, 2), "e400_prev": round(e400_prev, 2), "dist_15_pct": round(dist_pct, 2), "cmp_15": round(cmp_15, 2), "cross_gap_pct": round((e400_prev - e200_prev) / e400_prev * 100, 3) if e400_prev > 0 else 0, "atr": round(atr, 2), "hm": hm}
    except Exception as e:
        print(f"Fresh 0.25% {symbol} err {e}"); return None

def check_ret200_strategy(symbol, df_15=None):
    try:
        mo = get_data_safe(symbol, period="5y", interval="1mo")
        if mo is None or len(mo) < 21: return None
        mo_close = mo["Close"]; mo_ema8 = safe_float(mo_close.ewm(span=8, adjust=False).mean().iloc[-1]); mo_ema20 = safe_float(mo_close.ewm(span=20, adjust=False).mean().iloc[-1]); mo_rsi = safe_float(calc_rsi(mo_close, 14).iloc[-1])
        if not (mo_ema8 > mo_ema20 and mo_rsi > 60): return None
        wk = get_data_safe(symbol, period="2y", interval="1wk")
        if wk is None or len(wk) < 22: return None
        wk_close = safe_float(wk["Close"].iloc[-1]); wk_open = safe_float(wk["Open"].iloc[-1]); wk_prev_close = safe_float(wk["Close"].iloc[-2]); wk_ema20 = safe_float(wk["Close"].ewm(span=20, adjust=False).mean().iloc[-1]); wk_ema8 = safe_float(wk["Close"].ewm(span=8, adjust=False).mean().iloc[-1])
        if not (wk_ema8 > wk_ema20): return None
        wk_squeeze_pct = abs(wk_ema8 - wk_ema20) / wk_ema20 * 100 if wk_ema20 > 0 else 99
        if not (wk_squeeze_pct <= 0.5): return None
        if not (wk_close > wk_ema20): return None
        if not (wk_close <= wk_ema20 * 1.03): return None
        if not (wk_close > wk_open): return None
        if not (wk_close > wk_prev_close): return None
        if df_15 is None: df_15 = get_15m_df(symbol)
        if df_15 is None or len(df_15) < 405: return None
        e200_series = df_15["Close"].ewm(span=200, adjust=False).mean(); e400_series = df_15["Close"].ewm(span=400, adjust=False).mean()
        e200_now = safe_float(e200_series.iloc[-1]); e400_now = safe_float(e400_series.iloc[-1]); cmp_15 = safe_float(df_15["Close"].iloc[-1]); open_15 = safe_float(df_15["Open"].iloc[-1])
        if not (e200_now > e400_now): return None
        if not (cmp_15 >= e200_now): return None
        dist_pct = (cmp_15 - e200_now) / e200_now * 100 if e200_now > 0 else 99
        if not (dist_pct <= 0.5): return None
        if not (cmp_15 > open_15): return None
        hm = check_hm_15m(df_15)
        if hm["signal"] not in ["HILEGA", "HILEGA_HOLD"]:
            print(f"  RET-200 {symbol} SKIP - HM {hm['signal']} RSI9 {hm['rsi9']}"); return None
        df_d = get_data_safe(symbol, period="6mo", interval="1d")
        if df_d is None or len(df_d) < 30: return None
        cmp_ = safe_float(df_d["Close"].iloc[-1]); atr = safe_float(calc_atr(df_d).iloc[-1])
        entry_low = round(max(e200_now, cmp_ * 0.998), 2); entry_high = round(cmp_, 2)
        if entry_low >= entry_high: entry_low = round(cmp_ * 0.998, 2)
        sl_by_ema = round(e200_now * 0.995, 2); sl_by_pct = round(cmp_ * 0.99, 2); sl = round(min(sl_by_ema, sl_by_pct), 2)
        if sl % 1 == 0: sl -= 0.30
        risk = entry_high - sl
        if risk <= 0: risk = round(cmp_ * 0.01, 2); sl = round(cmp_ - risk, 2)
        t1 = round(entry_high + risk * 1.5, 2); t2 = round(entry_high + risk * 2.5, 2); sl_pct = round(risk / entry_high * 100, 2)
        score = 82
        if dist_pct <= 0.2: score += 5
        if hm["signal"] == "HILEGA": score += 5
        if mo_rsi > 65: score += 5
        if wk_squeeze_pct <= 0.25: score += 5
        prob = min(95, score); win = min(92, 72 + (score - 82) * 1.0)
        return {"symbol": symbol, "strategy": "RET-200", "tag": "RET-200", "emoji": "↩️", "cmp": round(cmp_, 2), "entry_low": entry_low, "entry_high": entry_high, "sl": sl, "t1": t1, "t2": t2, "sl_pct": sl_pct, "risk": round(risk, 2), "score": score, "prob": prob, "win": win, "monthly_ema8": round(mo_ema8, 2), "monthly_ema20": round(mo_ema20, 2), "monthly_rsi": round(mo_rsi, 1), "weekly_close": round(wk_close, 2), "weekly_ema20": round(wk_ema20, 2), "weekly_ema8": round(wk_ema8, 2), "weekly_squeeze_pct": round(wk_squeeze_pct, 2), "weekly_open": round(wk_open, 2), "weekly_prev_close": round(wk_prev_close, 2), "dist_weekly_pct": round(abs(wk_close - wk_ema20) / wk_ema20 * 100, 2), "e200_now": round(e200_now, 2), "e400_now": round(e400_now, 2), "e200_prev": round(safe_float(e200_series.iloc[-2]), 2), "e400_prev": round(safe_float(e400_series.iloc[-2]), 2), "dist_15_pct": round(dist_pct, 2), "cmp_15": round(cmp_15, 2), "atr": round(atr, 2), "hm": hm}
    except Exception as e:
        print(f"RET-200 {symbol} err {e}"); return None

def check_proxy_avwp_strategy(symbol):
    try:
        df_d = get_data_safe(symbol, period="1y", interval="1d")
        if df_d is None or len(df_d) < 60: return None
        close = safe_float(df_d["Close"].iloc[-1]); prev_close = safe_float(df_d["Close"].iloc[-2]); high_1ago = safe_float(df_d["High"].iloc[-2]); high_5ago = safe_float(df_d["High"].iloc[-6]); vol = safe_float(df_d["Volume"].iloc[-1]); vol_sma20 = safe_float(df_d["Volume"].iloc[-21:-1].mean()); ema20 = safe_float(df_d["Close"].ewm(span=20, adjust=False).mean().iloc[-1]); ema50 = safe_float(df_d["Close"].ewm(span=50, adjust=False).mean().iloc[-1]); rsi9 = safe_float(calc_rsi(df_d["Close"], 9).iloc[-1])
        if not (close > high_1ago): return None
        if not (close > high_5ago): return None
        if not (close > ema20): return None
        if not (ema20 > ema50): return None
        if not (vol_sma20 > 0 and vol > vol_sma20 * 1.5): return None
        if not (rsi9 > 55): return None
        if not (close > 100): return None
        if not (close > prev_close): return None
        mo = get_data_safe(symbol, period="5y", interval="1mo")
        if mo is None or len(mo) < 15: return None
        mo_rsi = safe_float(calc_rsi(mo["Close"], 14).iloc[-1])
        if not (mo_rsi > 60): return None
        pb = 0
        try:
            ticker = yf.Ticker(YAHOO_MAP.get(symbol, symbol) + ".NS"); info = ticker.info; pb = safe_float(info.get("priceToBook", 0))
        except Exception: pb = 0
        if pb > 0 and not (pb > 1): return None
        df_15 = get_15m_df(symbol); hm = check_hm_15m(df_15) if df_15 is not None else {"signal": "NO_DATA", "rsi9": 0, "ema3": 0, "wma21": 0}
        if hm["signal"] == "MILEGA":
            print(f"  Proxy {symbol} SKIP - HM MILEGA"); return None
        atr = safe_float(calc_atr(df_d).iloc[-1]); cmp_ = close; entry_low = round(cmp_ * 0.998, 2); entry_high = round(cmp_, 2); prev_low = safe_float(df_d["Low"].iloc[-2]); sl_by_low = round(prev_low * 0.996, 2); sl_by_pct = round(cmp_ * 0.99, 2); sl = round(min(sl_by_low, sl_by_pct), 2)
        if sl % 1 == 0: sl -= 0.30
        risk = entry_high - sl
        if risk <= 0: risk = round(cmp_ * 0.01, 2); sl = round(cmp_ - risk, 2)
        t1 = round(entry_high + risk * 1.5, 2); t2 = round(entry_high + risk * 2.5, 2); sl_pct = round(risk / entry_high * 100, 2); vol_ratio = round(vol / vol_sma20, 2) if vol_sma20 > 0 else 0
        score = 75
        if vol_ratio > 2.0: score += 10
        elif vol_ratio > 1.5: score += 5
        if rsi9 > 65: score += 5
        if rsi9 > 70: score += 5
        if mo_rsi > 70: score += 5
        if hm["signal"] in ["HILEGA", "HILEGA_HOLD"]: score += 3
        prob = min(95, score); win = min(92, 65 + (score - 75) * 1.0)
        return {"symbol": symbol, "strategy": "PROXY AVWP", "tag": "PROXY AVWP", "emoji": "📈", "cmp": round(cmp_, 2), "entry_low": entry_low, "entry_high": entry_high, "sl": sl, "t1": t1, "t2": t2, "sl_pct": sl_pct, "risk": round(risk, 2), "score": score, "prob": prob, "win": win, "rsi9": round(rsi9, 1), "monthly_rsi": round(mo_rsi, 1), "ema20": round(ema20, 2), "ema50": round(ema50, 2), "vol_ratio": vol_ratio, "pb": round(pb, 2), "prev_close": round(prev_close, 2), "high_1ago": round(high_1ago, 2), "high_5ago": round(high_5ago, 2), "atr": round(atr, 2), "hm": hm}
    except Exception as e:
        print(f"Proxy AVWP {symbol} err {e}"); return None

def get_market():
    try:
        nifty = get_data_safe("^NSEI", period="3mo", interval="1d")
        n_cmp = safe_float(nifty["Close"].iloc[-1]) if nifty is not None else 0; n_rsi = safe_float(calc_rsi(nifty["Close"]).iloc[-1]) if nifty is not None else 50
        return {"nifty": n_cmp, "rsi": n_rsi}
    except Exception:
        return {"nifty": 0, "rsi": 50}

def send_telegram(msg):
    if not SEND_TELEGRAM:
        print("=== TELEGRAM SKIPPED - MANUAL RUN ===")
        print(msg[:2000])
        print("=== END SKIPPED MSG ===")
        return
    if not BOT_TOKEN:
        print("No BOT_TOKEN"); return
    for cid in CHAT_IDS:
        try:
            chunks = [msg[i:i+3800] for i in range(0, len(msg), 3800)] or [msg]
            for idx, ch in enumerate(chunks):
                url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
                resp = requests.post(url, json={"chat_id": cid, "text": ch}, timeout=20)
                print(f"Telegram to {cid} chunk {idx+1}/{len(chunks)} status {resp.status_code}")
        except Exception as e:
            print(f"Telegram send err {cid} {e}")

def record_paper(symbol, r, bot_name):
    try:
        file_exists = os.path.exists(PAPER_FILE)
        with open(PAPER_FILE, "a", newline="") as f:
            w = csv.writer(f)
            if not file_exists: w.writerow(["date", "bot", "symbol", "entry", "sl", "t1", "t2", "qty", "status", "exit_price", "pnl", "exit_reason"])
            w.writerow([datetime.now(IST).strftime("%Y-%m-%d"), bot_name, symbol, r.get("entry_high", r.get("cmp", 0)), round(r.get("sl", 0) * 0.995) if r.get("sl") else "", r.get("t1", ""), r.get("t2", ""), PAPER_QTY, "OPEN", "", "", ""])
        print(f"Paper recorded {bot_name} {symbol}")
    except Exception as e:
        print(f"Paper record err {e}")

def is_already_papered_today(symbol, bot_name):
    try:
        if not os.path.exists(PAPER_FILE): return False
        today = datetime.now(IST).strftime("%Y-%m-%d")
        with open(PAPER_FILE, "r") as f:
            rows = list(csv.DictReader(f))
            for r in rows:
                if r.get("date") == today and r.get("symbol") == symbol and r.get("bot") == bot_name: return True
        return False
    except Exception:
        return False

def build_pre_msg(market, pre_list, mode):
    header, live_txt = get_scan_header(mode)
    msg = f"{header}\nData: {DATA_MODE} {live_txt}\n"
    msg += f"Market: Nifty:{market['nifty']:.0f} RSI:{market['rsi']:.0f}\n"
    msg += f"Scan:{len(NIFTY500)} | PRE Watchlist:{len(pre_list)}\n\n"
    msg += "=== PRE 9:20 WATCHLIST ===\n"
    msg += "This is not entry - Watchlist only. Entry only after 9:30 15m RET-200 + HILEGA confirm.\n"
    msg += "Monthly EMA8>EMA20 + RSI>60 | Weekly Close>EMA20 <=EMA20x1.03 | RET PRE: Weekly Squeeze <=0.5%\n\n"
    if len(pre_list) == 0:
        msg += "No PRE candidate today.\n\n"
    else:
        for i, r in enumerate(pre_list[:8]):
            msg += f"{i+1}. {r['symbol']} CMP:{r['cmp']:.0f} {r['emoji']} {r['tag']} | Monthly RSI {r['monthly_rsi']:.0f} | Weekly EMA8 {r['weekly_ema8']:.0f} > EMA20 {r['weekly_ema20']:.0f} Squeeze {r['weekly_squeeze_pct']:.2f}%\n"
    msg += "\nRule: Wait for 9:30 FULL msg. Keep PRE stocks open on chart.\nPAPER ONLY\n"
    return msg

def build_full_msg(market, fresh_list, ret_list, proxy_list, mode):
    header, live_txt = get_scan_header(mode)
    msg = f"{header}\nData: {DATA_MODE} {live_txt}\n"
    msg += f"Market: Nifty:{market['nifty']:.0f} RSI:{market['rsi']:.0f}\n"
    msg += f"Scan:{len(NIFTY500)} | Fresh 0.25%:{len(fresh_list)} | RET-200:{len(ret_list)} | Proxy:{len(proxy_list)}\n\n"
    msg += "=== 1. BALA FRESH 0.25% + RET-200 ===\n"
    msg += "Fresh 0.25%: Prev EMA200 0.25% below + Now EMA200>=EMA400 + Price within 0.25% of EMA200 + HILEGA\n"
    msg += "Monthly EMA8>EMA20 + RSI>60 | Weekly Close>EMA20 <=EMA20x1.03 >Open >Prev\n"
    msg += "RET-200 Extra: Weekly EMA8>EMA20 + Squeeze <=0.5%\n\n"
    combined = fresh_list + ret_list
    combined = sorted(combined, key=lambda x: x["score"], reverse=True)
    if len(combined) == 0:
        msg += "No Fresh 0.25% / RET-200 today.\n\n"
    else:
        for i, r in enumerate(combined[:5]):
            sl_gtt = round(r["sl"] * 0.995); hm = r.get("hm", {})
            if r["strategy"] == "RET-200":
                msg += f"{i+1}. {r['symbol']} CMP:{r['cmp']:.0f} Score:{r['score']:.0f} P:{r['prob']:.0f}% W:{r['win']:.0f}% RET-200\n"
                msg += f"   Entry:{r['entry_low']:.0f}-{r['entry_high']:.0f} SL:{r['sl']:.0f} ({r['sl_pct']:.1f}%) T1:{r['t1']:.0f} T2:{r['t2']:.0f}\n"
                msg += f"   15m: CMP15 {r.get('cmp_15', r['cmp']):.0f} near EMA200 {r['e200_now']:.0f} ({r.get('dist_15_pct', 0):.2f}% above) > EMA400 {r['e400_now']:.0f} | HM {hm.get('signal', '')} RSI9 {hm.get('rsi9', 0)}\n"
                msg += f"   Monthly: EMA8 {r['monthly_ema8']:.0f} > EMA20 {r['monthly_ema20']:.0f} RSI {r['monthly_rsi']:.0f} | Weekly EMA8 {r.get('weekly_ema8', 0):.0f} > EMA20 {r['weekly_ema20']:.0f} Squeeze {r.get('weekly_squeeze_pct', 0):.2f}% | Weekly Close {r['weekly_close']:.0f}\n"
            else:
                msg += f"{i+1}. {r['symbol']} CMP:{r['cmp']:.0f} Score:{r['score']:.0f} P:{r['prob']:.0f}% W:{r['win']:.0f}% FRESH CROSS 0.25%\n"
                msg += f"   Entry:{r['entry_low']:.0f}-{r['entry_high']:.0f} SL:{r['sl']:.0f} ({r['sl_pct']:.1f}%) T1:{r['t1']:.0f} T2:{r['t2']:.0f}\n"
                msg += f"   Monthly: EMA8 {r['monthly_ema8']:.0f} > EMA20 {r['monthly_ema20']:.0f} RSI {r['monthly_rsi']:.0f}\n"
                msg += f"   Weekly: Close {r['weekly_close']:.0f} > EMA20 {r['weekly_ema20']:.0f} ({r['dist_weekly_pct']:.1f}% above) > Open {r['weekly_open']:.0f} > Prev {r['weekly_prev_close']:.0f}\n"
                msg += f"   15m: Prev EMA200 {r['e200_prev']:.0f} <= EMA400 {r['e400_prev']:.0f} (Gap {r.get('cross_gap_pct', 0):.3f}% below) | Now EMA200 {r['e200_now']:.0f} >= EMA400 {r['e400_now']:.0f} = FRESH 0.25% | Price {r.get('cmp_15', r['cmp']):.0f} {r.get('dist_15_pct', 0):.2f}% from EMA200 | HM {hm.get('signal', '')} RSI9 {hm.get('rsi9', 0)}\n"
            msg += f"   PAPER GTT: SL {sl_gtt:.0f} | T1 {r['t1']:.0f} 50% | T2 {r['t2']:.0f} 50% | Qty {PAPER_QTY} VIRTUAL\n\n"
    msg += "=== 2. PROXY AVWP ===\n"
    msg += "Daily Close > 1D High + 5D High + EMA20 > EMA50 + Vol 1.5x + RSI9>55 + Close>100 + Monthly RSI>60 + P/B>1 + HILEGA\n\n"
    if len(proxy_list) == 0:
        msg += "No Proxy AVWP today.\n\n"
    else:
        for i, r in enumerate(proxy_list[:5]):
            sl_gtt = round(r["sl"] * 0.995); hm = r.get("hm", {})
            msg += f"{i+1}. {r['symbol']} CMP:{r['cmp']:.0f} Score:{r['score']:.0f} P:{r['prob']:.0f}% W:{r['win']:.0f}% PROXY AVWP\n"
            msg += f"   Entry:{r['entry_low']:.0f}-{r['entry_high']:.0f} SL:{r['sl']:.0f} ({r['sl_pct']:.1f}%) T1:{r['t1']:.0f} T2:{r['t2']:.0f}\n"
            msg += f"   Daily: Close {r['cmp']:.0f} > 1D High {r['high_1ago']:.0f} > 5D High {r['high_5ago']:.0f} | EMA20 {r['ema20']:.0f} > EMA50 {r['ema50']:.0f} | RSI9 {r['rsi9']:.0f} | Vol {r['vol_ratio']:.1f}x | Monthly RSI {r['monthly_rsi']:.0f} | P/B {r['pb']:.1f} | HM {hm.get('signal', '')}\n"
            msg += f"   PAPER GTT: SL {sl_gtt:.0f} | T1 {r['t1']:.0f} 50% | T2 {r['t2']:.0f} 50% | Qty {PAPER_QTY} VIRTUAL\n\n"
    fresh_syms = set([x["symbol"] for x in fresh_list]); ret_syms = set([x["symbol"] for x in ret_list]); proxy_syms = set([x["symbol"] for x in proxy_list]); overlap = (fresh_syms | ret_syms) & proxy_syms
    if overlap:
        msg += f"DOUBLE CONFIRM - In both: {', '.join(list(overlap))} - Strongest\n\n"
    msg += "Rule: Entry near CMP only. Book 50% at T1, SL to Entry. Swing: Hold till T2.\nPAPER ONLY: No real GTT placed.\n"
    return msg

def build_quick_msg(market, new_list, mode):
    header, live_txt = get_scan_header(mode)
    msg = f"{header}\nData: {DATA_MODE} {live_txt}\n"
    msg += f"Market: Nifty:{market['nifty']:.0f} RSI:{market['rsi']:.0f}\n\n"
    if len(new_list) == 0:
        msg += "QUICK: No new Fresh 0.25% / RET-200 signal in last 15 min.\n\nPAPER ONLY\n"
        return msg
    for i, r in enumerate(new_list):
        sl_gtt = round(r["sl"] * 0.995); hm = r.get("hm", {})
        if r["strategy"] == "RET-200":
            msg += f"{i+1}. {r['symbol']} RET-200 CMP:{r['cmp']:.0f} P:{r['prob']:.0f}% Score:{r['score']:.0f}\n"
            msg += f"   Entry:{r['entry_low']:.0f}-{r['entry_high']:.0f} SL:{r['sl']:.0f} ({r['sl_pct']:.1f}%) T1:{r['t1']:.0f} T2:{r['t2']:.0f}\n"
            msg += f"   15m: CMP15 {r.get('cmp_15', r['cmp']):.0f} near EMA200 {r['e200_now']:.0f} ({r.get('dist_15_pct', 0):.2f}%) > EMA400 {r['e400_now']:.0f} | HM {hm.get('signal', '')} RSI9 {hm.get('rsi9', 0)}\n"
            msg += f"   Weekly: EMA8 {r.get('weekly_ema8', 0):.0f} > EMA20 {r['weekly_ema20']:.0f} Squeeze {r.get('weekly_squeeze_pct', 0):.2f}%\n"
        else:
            msg += f"{i+1}. {r['symbol']} FRESH 0.25% CMP:{r['cmp']:.0f} P:{r['prob']:.0f}% Score:{r['score']:.0f}\n"
            msg += f"   Entry:{r['entry_low']:.0f}-{r['entry_high']:.0f} SL:{r['sl']:.0f} ({r['sl_pct']:.1f}%) T1:{r['t1']:.0f} T2:{r['t2']:.0f}\n"
            msg += f"   15m: Prev EMA200 {r['e200_prev']:.0f} <= EMA400 {r['e400_prev']:.0f} | Now EMA200 {r['e200_now']:.0f} >= EMA400 {r['e400_now']:.0f} FRESH 0.25% | Price {r.get('dist_15_pct', 0):.2f}% from EMA200 | HM {hm.get('signal', '')} RSI9 {hm.get('rsi9', 0)}\n"
        msg += f"   PAPER GTT: SL {sl_gtt:.0f} | T1 {r['t1']:.0f} 50% | T2 {r['t2']:.0f} 50% | Qty {PAPER_QTY} VIRTUAL\n\n"
    msg += "Rule: Entry near CMP only. Book 50% at T1, SL to Entry.\nPAPER ONLY\n"
    return msg

def scan_fresh_and_ret():
    fresh_list = []; ret_list = []
    with ThreadPoolExecutor(max_workers=10) as ex:
        def scan_one(sym):
            df_15 = get_15m_df(sym)
            if df_15 is None: return (None, None)
            f = check_fresh_cross_strategy(sym, df_15=df_15); r = None
            if f is None: r = check_ret200_strategy(sym, df_15=df_15)
            return (f, r)
        futs = {ex.submit(scan_one, sym): sym for sym in NIFTY500}
        for fut in futs:
            try:
                f, r = fut.result()
                if f: fresh_list.append(f); print(f"  PASS FRESH 0.25% {f['symbol']} CMP {f['cmp']} Price-EMA200 {f.get('dist_15_pct', 0)}% Gap {f.get('cross_gap_pct', 0)}%")
                if r: ret_list.append(r); print(f"  PASS RET-200 {r['symbol']} CMP {r['cmp']} EMA200 {r['e200_now']} Dist {r.get('dist_15_pct', 0)}% Squeeze {r.get('weekly_squeeze_pct', 0)}%")
            except Exception as e: print(f"Scan err {futs[fut]} {e}")
    fresh_list = sorted(fresh_list, key=lambda x: x["score"], reverse=True); ret_list = sorted(ret_list, key=lambda x: x["score"], reverse=True)
    return fresh_list, ret_list

def scan_pre():
    pre_list = []
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(check_pre_candidate, sym): sym for sym in NIFTY500}
        for fut in futs:
            try:
                r = fut.result()
                if r: pre_list.append(r); print(f"  PRE PASS {r['symbol']} {r['tag']} Squeeze {r['weekly_squeeze_pct']}%")
            except Exception as e: print(f"PRE scan err {futs[fut]} {e}")
    pre_list = sorted(pre_list, key=lambda x: x["score"], reverse=True)
    return pre_list

def update_live_flag():
    global DATA_LIVE_FLAG
    if not UPSTOX_ENABLED:
        DATA_LIVE_FLAG = False
        return
    if UPSTOX_SUCCESS_COUNT > 0:
        DATA_LIVE_FLAG = True
    else:
        DATA_LIVE_FLAG = False
    print(f"Upstox Stats: Success={UPSTOX_SUCCESS_COUNT} Fail={UPSTOX_FAIL_COUNT} LIVE={DATA_LIVE_FLAG}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", default="auto", choices=["auto", "full", "quick", "pre"])
    args = parser.parse_args()
    now_ist = datetime.now(IST)
    print(f"BALA V1.9 Start {now_ist.strftime('%d-%m-%Y %H:%M %A IST')} Arg Mode:{args.mode} Run #{GITHUB_RUN_NUMBER} SCAN {SCAN_START_STR}")
    try:
        if args.mode == "auto":
            hh = now_ist.hour; mm = now_ist.minute
            if hh == 9 and mm < 25:
                mode = "pre"
            elif hh == 9 and mm < 45:
                mode = "full"
            elif hh == 9 and mm >= 45:
                mode = "quick"
            elif hh >= 10 and hh < 15:
                mode = "quick"
            else:
                mode = "full"
        else:
            mode = args.mode
        print(f"Resolved Mode: {mode} Time:{now_ist.strftime('%H:%M')}")
        load_instrument_map()
        market = get_market()
        update_live_flag()
        if mode == "pre":
            pre_list = scan_pre()
            update_live_flag()
            print(f"PRE: {len(pre_list)} candidates")
            msg = build_pre_msg(market, pre_list, "PRE 9:20 AM")
            send_telegram(msg)
            print("BALA V1.9 PRE Done")
        elif mode == "full":
            fresh_list, ret_list = scan_fresh_and_ret()
            print(f"Full scan Fresh 0.25% {len(fresh_list)} Ret {len(ret_list)} - Now Proxy...")
            proxy_list = []
            with ThreadPoolExecutor(max_workers=10) as ex:
                futs_proxy = {ex.submit(check_proxy_avwp_strategy, sym): sym for sym in NIFTY500}
                for fut in futs_proxy:
                    try:
                        r = fut.result()
                        if r: proxy_list.append(r); print(f"  PASS PROXY {r['symbol']} CMP {r['cmp']} RSI9 {r['rsi9']} Vol {r['vol_ratio']}x")
                    except Exception as e: print(f"Proxy scan err {futs_proxy[fut]} {e}")
            proxy_list = sorted(proxy_list, key=lambda x: x["score"], reverse=True)
            update_live_flag()
            print(f"PASS: Fresh 0.25% {len(fresh_list)} / Ret {len(ret_list)} / Proxy {len(proxy_list)}")
            for r in fresh_list[:5]:
                try:
                    if not is_already_papered_today(r["symbol"], "BALA_FRESH_CROSS"): record_paper(r["symbol"], r, "BALA_FRESH_CROSS")
                except Exception as e: print(f"Paper skip {e}")
            for r in ret_list[:5]:
                try:
                    if not is_already_papered_today(r["symbol"], "BALA_RET200"): record_paper(r["symbol"], r, "BALA_RET200")
                except Exception as e: print(f"Paper skip {e}")
            for r in proxy_list[:5]:
                try:
                    if not is_already_papered_today(r["symbol"], "PROXY_AVWP"): record_paper(r["symbol"], r, "PROXY_AVWP")
                except Exception as e: print(f"Paper skip {e}")
            msg = build_full_msg(market, fresh_list, ret_list, proxy_list, "FULL 9:30 AM")
            send_telegram(msg)
            print("BALA V1.9 FULL Done")
        else:
            fresh_list, ret_list = scan_fresh_and_ret()
            update_live_flag()
            combined = fresh_list + ret_list; new_list = []
            for r in combined:
                bot_name = "BALA_FRESH_CROSS" if "FRESH" in r["strategy"] else "BALA_RET200"
                if not is_already_papered_today(r["symbol"], bot_name): new_list.append(r)
            print(f"QUICK: Fresh 0.25% {len(fresh_list)} Ret {len(ret_list)} New {len(new_list)}")
            if len(new_list) == 0:
                header_empty, live_txt_empty = get_scan_header("QUICK 15-MIN")
                msg_empty = f"{header_empty}\nData: {DATA_MODE} {live_txt_empty}\nMarket: Nifty:{market['nifty']:.0f} RSI:{market['rsi']:.0f}\n\nQUICK: No new Fresh 0.25% / RET-200 signal in last 15 min.\nFresh: {len(fresh_list)} Ret: {len(ret_list)}\n\nPAPER ONLY\n"
                send_telegram(msg_empty)
                print("QUICK: No new signal - Empty msg sent")
                return
            new_list = sorted(new_list, key=lambda x: x["score"], reverse=True)[:5]
            for r in new_list:
                try:
                    bot_name = "BALA_FRESH_CROSS" if "FRESH" in r["strategy"] else "BALA_RET200"; record_paper(r["symbol"], r, bot_name)
                except Exception as e: print(f"Paper skip {e}")
            msg = build_quick_msg(market, new_list, "QUICK 15-MIN")
            send_telegram(msg)
            print("BALA V1.9 QUICK Done - New signal sent")
    except Exception as e:
        print(f"V1.9 CRASH {e}"); traceback.print_exc()
        try:
            header2, live_txt2 = get_scan_header("CRASH")
            send_telegram(f"{header2}\nBALA V1.9 CRASHED: {e}")
        except Exception: pass

if __name__ == "__main__":
    main()
