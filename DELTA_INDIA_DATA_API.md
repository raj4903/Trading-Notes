# Delta India se Data Nikalne ka Complete Guide

Yeh doc batata hai ki `price_action_system` mein Delta Exchange India se market data
(historical candles + live feed) kaise fetch hota hai — konsi API, konsa code, aur
kaunse gotchas dhyan mein rakhne hain.

Do tarike hain data lene ke:
1. **REST API** — historical candles (backtest ke liye ya cold-start warmup)
2. **WebSocket** — live/streaming candles (paper trading ke liye)

---

## 1. REST API — Historical Candles

### Base URL & Endpoint

```
Base URL:  https://api.india.delta.exchange
Endpoint:  GET /v2/history/candles
```

Config mein: `price_action_system/config.py:298`
```python
DELTA_API_URL     = 'https://api.india.delta.exchange'
DELTA_TESTNET_API = 'https://cdn-ind.testnet.deltaex.org'
```

### Request Params

| Param        | Example      | Notes                                    |
|--------------|--------------|-------------------------------------------|
| `symbol`     | `BTCUSD`     | Delta ka symbol name, product_id NAHI     |
| `resolution` | `15m`        | `5m`, `15m`, `1h`, `4h` (jo bhi chahiye)   |
| `start`      | unix seconds | window start                              |
| `end`        | unix seconds | window end                                |

**Important:** API `symbol` chahti hai, `product_id` nahi — is codebase mein
`DELTA_PRODUCT_IDS` dict sirf reverse-map karne ke liye use hota hai (WebSocket
subscriptions/tests ke liye), asli REST call mein symbol name jaata hai.

### Response

```json
{
  "success": true,
  "result": [
    {"time": 1704067200, "open": "45000", "high": "45100", "low": "44900", "close": "45050", "volume": "1.5"},
    ...
  ]
}
```
- `time` UNIX **seconds** mein hai (milliseconds nahi).
- Candles **newest-first** order mein aate hain — pagination karte waqt `max(time)`
  use karo agla window nikaalne ke liye, `rows[-1]` nahi (yeh bug pehle warmup.py mein
  tha, ab fixed hai — dono jagah `max()` use hota hai).
- Ek call mein max **500 candles** milte hain (`_BATCH_SIZE = 500` in warmup.py).

### Example curl

```bash
curl "https://api.india.delta.exchange/v2/history/candles?symbol=BTCUSD&resolution=15m&start=1704067200&end=1704074400"
```

### Example Python (raw, without this repo's helpers)

```python
import requests

resp = requests.get(
    "https://api.india.delta.exchange/v2/history/candles",
    params={"symbol": "BTCUSD", "resolution": "15m", "start": 1704067200, "end": 1704074400},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://www.delta.exchange/",
        # Accept-Encoding intentionally NOT set to include 'br' — Delta returns
        # brotli-compressed body that `requests` can't decode by default.
    },
    timeout=10,
)
candles = resp.json()["result"]
```

### Is repo mein ready-made functions

| Function | File | Kaam |
|---|---|---|
| `_fetch_delta_candles(product_id, resolution, start_sec, end_sec, api_base)` | `price_action_system/paper_trade/core/warmup.py:49` | Ek batch (≤500 candles) fetch karta hai, retries + `ip_not_whitelisted` handling ke saath |
| `fetch_symbol_tf(symbol, tf, days, ...)` | `warmup.py:144` | Ek symbol/timeframe ka poora `days`-window fetch karta hai (multiple batches, dedup) |
| `warmup(symbols, timeframes, days, ...)` | `warmup.py:228` | Saare symbols parallel mein cold-start fetch karta hai (paper trading start hone se pehle) |
| `download_symbol_tf_delta(symbol, tf)` | `price_action_system/data/download_delta.py:33` | Poori available history (2024-01-01 se) CSV mein save karta hai |
| `download_all_delta(symbols, timeframes)` | `download_delta.py:121` | Saare 15 symbols × saare timeframes download, 6 parallel workers |

### Poori history download chalane ke liye

```bash
python -m price_action_system.data.download_delta
```
Ya Python se:
```python
from data.download_delta import download_all_delta
download_all_delta()   # sab SYMBOLS x TIMEFRAMES, csv_data/price_action/ mein save
```

Output: `csv_data/price_action/<SYMBOL>_<TF>.csv` (columns: `timestamp_ms, open, high, low, close, volume`)

**Delta India ki history sirf `2024-01-01` se available hai** (verified — usse pehle
saare symbols empty return karte hain). Yeh `DELTA_HISTORY_START` constant hai
`download_delta.py:25` mein — Binance ke `DATA_START_DATE = '2020-01-01'` se alag hai.

---

## 2. WebSocket — Live Candles

### URL

```
Prod:    wss://socket.india.delta.exchange
Testnet: wss://cdn-ind.testnet.deltaex.org/v2/ws
```
Config: `price_action_system/config.py:299-301`

### Connect Headers

```python
headers = {
    'Origin':     'https://www.delta.exchange',       # testnet: 'https://testnet.deltaex.org'
    'User-Agent': 'Mozilla/5.0 (compatible; PaperTrader/1.0)',
}
```

### Subscribe Message (connect hote hi bhejo)

```json
{
  "type": "subscribe",
  "payload": {
    "channels": [
      {"name": "candlestick_15m", "symbols": ["BTCUSD", "ETHUSD", "..."]}
    ]
  }
}
```
Har interval (`5m`, `15m`, `1h`, `4h`) ke liye alag subscribe message bhejni hoti hai
(dekho `live_feed.py:275-289` — `_INTERVALS` list par loop karke).

### Incoming Message Format

```json
{
  "type": "candlestick_15m",
  "symbol": "BTCUSD",
  "candle_start_time": 1704067200000000,
  "open": "45000.0", "high": "45100.0", "low": "44900.0", "close": "45050.0",
  "volume": "1.5"
}
```
Gotchas:
- `candle_start_time` **microseconds** mein aata hai (na ki seconds/ms) — `// 1_000_000` karna padta hai.
- Fields **top-level** par aate hain, `data` key ke andar nahi (docs mein kabhi nested dikhaya jaata hai, lekin socket.india.delta.exchange top-level bhejta hai).
- Delta socket **koi explicit "bar closed" event nahi bhejta** — sirf current forming bar ke tick-by-tick updates aate rehte hain. Bar close **detect karna padta hai**: jab `candle_start_time` change ho jaaye, matlab pichla bar close ho gaya (dekho `live_feed.py:327-335`).

### Is repo ka ready-made client

`price_action_system/paper_trade/data/live_feed.py` mein `LiveFeed` class:
- Auto-reconnect (exponential backoff 1s→...→60s; 403 IP-ban par 5min→...→1h)
- Ping/pong health check (20s interval, 10s pong timeout)
- Stale-feed watchdog (10 min tak candle na aaye to force-reconnect)
- Dedup by `(symbol, timeframe, timestamp)`
- Closed candles ek `queue.Queue` mein push karta hai jo trading engine consume karta hai

Usage:
```python
from paper_trade.data.live_feed import LiveFeed
feed = LiveFeed(symbols=list(DELTA_PRODUCT_IDS), candle_queue=my_queue, alerter=alerter)
feed.start()   # background daemon thread
```

---

## 3. Common Gotchas (dono REST + WS pe apply)

1. **IP Whitelisting** — Agar `ip_not_whitelisted` error/response aaye, to Delta account
   settings mein API key ke saath apna current IP whitelist karna padega. Isके bina
   dono REST aur WS reject ho jaate hain.
2. **403 from CDN** — Bahut zyada simultaneous requests bhejne par Delta ka CloudFront
   CDN IP ko temporarily block/rate-limit kar deta hai. Isliye is repo mein
   `_REQUEST_SEM = threading.Semaphore(3)` hai — max 3 concurrent REST calls.
3. **Brotli encoding trap** — `Accept-Encoding` header mein `br` mat daalo agar tumhara
   HTTP client brotli decode nahi kar sakta — warna binary garbage milega HTTP 200 ke
   saath (silent failure).
4. **Python 3.14 TLS issue** — is repo mein raw `urllib` ki jagah `requests.Session()`
   use kiya gaya hai kyunki Python 3.14 ka `urllib` Delta India ke saath TLS negotiation
   mein fail ho raha tha.
5. **Candles newest-first** — pagination karte waqt `max(candle_times)` se agla window
   nikaalo, list ke last element se nahi.
6. **Product IDs** — `DELTA_PRODUCT_IDS` dict (`config.py:305`) mein 15 symbols ka
   symbol→product_id mapping hai. REST API ko symbol chahiye, WebSocket subscribe bhi
   symbol se hoti hai — product_id sirf internal bookkeeping/tests ke liye hai.

---

## 4. Quick Reference — Config Constants

```python
# price_action_system/config.py
DELTA_API_URL     = 'https://api.india.delta.exchange'
DELTA_WS_URL      = 'wss://socket.india.delta.exchange'
DELTA_TESTNET_API = 'https://cdn-ind.testnet.deltaex.org'
DELTA_TESTNET_WS  = 'wss://cdn-ind.testnet.deltaex.org/v2/ws'

DELTA_PRODUCT_IDS = {
    'BTCUSD': 27, 'ETHUSD': 3136, 'SOLUSD': 14823, 'XRPUSD': 14969,
    'DOGEUSD': 14745, 'DOTUSD': 15304, 'BNBUSD': 15042, 'LINKUSD': 15041,
    'ADAUSD': 16614, 'AVAXUSD': 14830, 'POLUSD': 39943, 'UNIUSD': 15303,
    'NEARUSD': 16615, 'APTUSD': 20196, 'ARBUSD': 17331,
}
```
