# Executive Summary  
TA-Lib’s candlestick pattern functions are a set of C-implemented algorithms that scan OHLC (Open/High/Low/Close) price series to flag classic Japanese candlestick formations. Each function (e.g. `CDLHAMMER`, `CDLENGULFING`, etc.) takes arrays of open, high, low, close (and sometimes optional parameters) and returns an array of integers of the same length. A positive value (typically **+100**) denotes a bullish pattern, a negative value (**–100**) a bearish pattern, and **0** means no pattern detected. (Some patterns can emit both +100 and –100 depending on candle color, or intermediate values like ±80 for partial engulfment.) These signals assume no context (they do *not* verify that the market was in an uptrend or downtrend). In practice one should treat these TA-Lib signals as alerts: for example, a `CDLHAMMER` output of +100 means “a hammer-shaped candle was found here (bullish reversal candidate)”, while a `CDLSHOOTINGSTAR` output of –100 means “a shooting‐star (bearish reversal) was found”.  

Use of the patterns requires handling of initial lookback (the first several outputs may be NA/0 due to insufficient data context), aligning the output array with the DataFrame, and interpreting +100/–100 according to the specific pattern’s meaning. In some cases (e.g. Engulfing or Harami) the function can emit **+100 or +80** (bullish engulf) or **–100 or –80** (bearish engulf) depending on how fully the bodies overlap. By default TA-Lib returns 100× larger values, but many interfaces normalize them to ±1. For clarity, we use 100/–100 here.

# TA-Lib Pattern Functions Overview  
TA-Lib provides *61* built-in candlestick pattern functions (all named with a `CDL` prefix) that detect everything from single-candle patterns to complex 5-candle formations. These can be grouped by how many candles they involve and by their typical signal direction:

- **Single-candle patterns (1 bar)** – e.g. Hammer, Inverted Hammer (bullish signals), Hanging Man, Shooting Star (bearish), plus indecision candles like Doji, Spinning Top, High-Wave, etc. These usually signal potential reversals or indecision by shape alone, without regard to color.  
- **Two-candle patterns (2 bars)** – e.g. Bullish/Bearish Engulfing, Harami, Piercing, Dark Cloud Cover, Kicking, Tasuki Gap, etc. These compare two bars: often the second candle inverts or continues the first. Engulfing and Harami are reversal patterns; others like Counterattack or Separating Lines have specific interpretations.  
- **Three-candle patterns (3 bars)** – e.g. Morning Star (bullish reversal), Evening Star (bearish), Three Inside/Outside, Three White Soldiers (bullish), Three Black Crows (bearish), Stalled Pattern, and more. These require a small “star” candle or sequence and tend to be stronger signals than 1–2 bar patterns.  
- **Multi-candle patterns (4+ bars)** – e.g. Abandoned Baby, Mat Hold, Ladder Bottom, Unique 3 River, Rising/Falling Three Methods, etc. These usually identify complex reversal or continuation sequences over 4–5 bars and are rarer.

Each function’s summary (from TA-Lib docs) gives the pattern’s definition and signal. For example, *Hammer* (“a small body at the top with long lower shadow, bullish reversal”) returns +100 at a bullish hammer. *Shooting Star* (“small body at bottom with long upper shadow, bearish reversal”) returns –100. *Marubozu* (long body, no wicks) returns +100 for a white (bullish) marubozu and –100 for a black (bearish) one.

Below is a summary table of all TA-Lib candlestick pattern functions. They are grouped by candle count. “Signal” indicates the typical direction of the pattern (Bullish, Bearish, or Neutral), “Candles” is the number of bars involved, “Interpretation” is the usual market context or meaning, and “Output” shows how to read the TA-Lib value. (All patterns output ±100 when detected, with sign indicating bullish (+) or bearish (–) pattern, except noted. Some patterns like *Doji* or *Spinning Top* are neutral in meaning: they output +100 to flag indecision but do not imply bullish/bearish.)

| Function          | Pattern Name                   | Candles | Signal (Bull/Bear/Neutral) | Typical Interpretation                 | Output Example (±100 means pattern)                               |
|-------------------|--------------------------------|---------|---------------------------|----------------------------------------|------------------------------------------------------------------|
| **Single-candle** |                                |         |                           |                                        |                                                                  |
| `CDLHAMMER`       | Hammer                         | 1       | Bullish                  | Bullish reversal (long lower wick) | +100 = Hammer (bullish signal); 0 = none                         |
| `CDLHANGINGMAN`   | Hanging Man                    | 1       | Bearish                  | Bearish reversal (identical shape to Hammer but at uptrend top) | –100 = Hanging Man (bearish); 0 = none                            |
| `CDLINVERTEDHAMMER` | Inverted Hammer               | 1       | Bullish                  | Bullish reversal (long upper wick at downtrend bottom) | +100 = Inverted Hammer; 0 = none                                  |
| `CDLSHOOTINGSTAR` | Shooting Star                  | 1       | Bearish                  | Bearish reversal (long upper wick at uptrend top) | –100 = Shooting Star; 0 = none                                    |
| `CDLDOJI`         | Doji                           | 1       | Neutral                  | Indecision (open≈close); needs trend context | +100 = Doji; 0 = none (sign is just colour-neutral marker)      |
| `CDLGRAVESTONEDOJI` | Gravestone Doji               | 1       | Neutral                  | Potential bearish flip (long upper wick, open/close at low) | +100 = Gravestone Doji; 0 = none                                  |
| `CDLDRAGONFLYDOJI` | Dragonfly Doji                 | 1       | Neutral                  | Potential bullish flip (long lower wick, open/close at high) | +100 = Dragonfly Doji; 0 = none                                  |
| `CDLLONGLEGGEDDOJI` | Long-Legged Doji              | 1       | Neutral                  | Extreme indecision (long shadows both sides) | +100 = Long-Legged Doji; 0 = none                                |
| `CDLRICKSHAWMAN`  | Rickshaw Man                   | 1       | Neutral                  | Strong indecision (tiny body mid-range, long both shadows) | +100 = Rickshaw Man; 0 = none                                    |
| `CDLSPINNINGTOP`  | Spinning Top                   | 1       | Neutral                  | Indecision (small body, long shadows) | +100 (white) or –100 (black) = Spinning Top; sign = candle colour (no bias) |
| `CDLLONGLINE`     | Long Line Candle               | 1       | Both                     | Strong move (long body, short shadows) | +100 = long white bar (bullish momentum); –100 = long black bar (bearish) |
| `CDLMARUBOZU`     | Marubozu                       | 1       | Both                     | Strong move (body, no wicks) | +100 = white marubozu; –100 = black marubozu (strength signal)   |
| `CDLCLOSINGMARUBOZU` | Closing Marubozu           | 1       | Both                     | Strong move (close at high/low end) | +100 white, –100 black (similarly strong bar)                   |
| `CDLHIGHWAVE`     | High-Wave Candle               | 1       | Neutral                  | Indecision (very long shadows, tiny body) | +100 (white) or –100 (black) = High-Wave; sign = colour (no bias) |
| `CDLSHORTLINE`    | Short Line Candle              | 1       | Neutral                  | Small-range candle (weak/no trend) | +100 (white) or –100 (black) = short candle; sign = colour     |
| **Two-candle**    |                                |         |                           |                                        |                                                                  |
| `CDLENGULFING`    | Engulfing Pattern              | 2       | Both                     | Bullish if a small down candle followed by larger up (white engulfing); Bearish opposite | +100/+80 = Bull Engulf; –100/–80 = Bear Engulf (±80 for partial engulfing) |
| `CDLHARAMI`       | Harami                         | 2       | Both                     | Bullish if large black then small white; Bearish opposite | +100/+80 = Bull Harami; –100/–80 = Bear Harami                      |
| `CDLHARAMICROSS`  | Harami Cross                   | 2       | Both                     | Like Harami but second is Doji (still reversal) | +100/+80 or –100/–80 similar to Harami (doji body)               |
| `CDLPIERCING`     | Piercing Pattern               | 2       | Bullish                  | Two-candle bullish reversal (second gaps down but closes >50% into first) | +100 = Piercing; 0 otherwise (no bearish output)                 |
| `CDLDARKCLOUDCOVER` | Dark Cloud Cover             | 2       | Bearish                  | Two-candle bearish reversal (second gaps up and closes >50% into first) | –100 = Dark Cloud Cover; 0 otherwise (no bullish output)         |
| `CDLCOUNTERATTACK` | Counterattack                | 2       | Both                     | Opposite-color candles closing at (nearly) same price; second white = bullish, black = bearish | +100 (second white) = bullish reversal; –100 (second black) = bearish |
| `CDLGAPSIDESIDEWHITE` | Up/Down-gap side-by-side white | 3 (counts as 3)  | Both                     | Three-candle continuation: two white candles gap up/down from first | +100 = up-gap continuation; –100 = down-gap continuation         |
| `CDLTAKURI`       | Takuri (Dragonfly w/long lower) | 1       | Neutral                  | Dragonfly doji with extremely long lower shadow – often bullish bottom, but context needed | +100 = Takuri; 0 otherwise (never emits –100)                     |
| `CDLONNECK`       | On-Neck Pattern               | 2       | Bearish                  | Continuation: black then white that closes at prior low | –100 = On-Neck (bear continuation); 0 otherwise                   |
| `CDLINNECK`       | In-Neck Pattern               | 2       | Bearish                  | Bullish candle followed by small bearish closing slightly above prior close – continuation   | –100 = In-Neck (bear continuation); 0 otherwise                   |
| `CDLUPSIDEGAP2CROWS` | Upside Gap Two Crows        | 3       | Bearish                  | Bull continuation pattern (black-white-black) – bearish reversal of gap-up in uptrend  | –100 = pattern; 0 otherwise                                      |
| `CDLTASUKIGAP`    | Upside/Downside Tasuki Gap     | 3       | Both                     | Continuation: two candles in one direction, gap, then opposite candle filling gap partially  | +100 = bullish Tasuki (gap up); –100 = bearish Tasuki (gap down)   |
| **Three-candle**  |                                |         |                           |                                        |                                                                  |
| `CDL3INSIDE`      | Three Inside Up/Down         | 3       | Both                     | Bullish if a three-bar up reversal (like harami plus third confirms); Bearish opposite | +100 = 3-inside-up; –100 = 3-inside-down                           |
| `CDL3OUTSIDE`     | Three Outside Up/Down       | 3       | Both                     | Bullish if first two bearish then a larger bullish engulfs; Bearish opposite | +100 = 3-outside-up; –100 = 3-outside-down                         |
| `CDL3STARSINSOUTH` | Three Stars In The South   | 3       | Bullish                  | Three small black candles at a downtrend bottom (bullish reversal) | +100 = pattern; 0 otherwise                                       |
| `CDL3WHITESOLDIERS` | Three Advancing White Soldiers | 3     | Bullish                  | Three long white candles uptrend (strong bullish reversal) | +100 = pattern; 0 otherwise                                       |
| `CDL3BLACKCROWS`  | Three Black Crows            | 4       | Bearish                  | Three long black candles after an uptrend (bearish reversal) | –100 = pattern; 0 otherwise                                       |
| `CDLIDENTICAL3CROWS` | Identical Three Crows     | 3       | Bearish                  | Three successive black candles with small/short shadows (bearish reversal) | –100 = pattern; 0 otherwise                                      |
| `CDLSTALLEDPATTERN` | Stalled Pattern            | 3       | Bearish                  | Three advancing white candles where the third has a very small body (stall) | –100 = pattern (bearish stall); 0 otherwise                      |
| `CDLADVANCEBLOCK` | Advance Block               | 3       | Bearish                  | Three advancing white with weakening bodies (bearish stall) | –100 = pattern; 0 otherwise                                      |
| `CDLBREAKAWAY`    | Breakaway                    | 5       | Both                     | Five-bar reversal pattern (direction based on initial bias) – +100 or –100 depending | +100 = bullish breakaway; –100 = bearish breakaway (see docs)     |
| `CDLMATHOLD`      | Mat Hold                     | 5       | Bullish                  | Five-bar bullish continuation after a gap-down start (requires penetration parameter) | +100 = pattern; 0 otherwise                                      |
| `CDLUNIQUE3RIVER` | Unique 3 River              | 3       | Bullish                  | Long black, smaller black (lower), then small white – bullish reversal | +100 = pattern; 0 otherwise                                    |
| **Four+ candles** |                                |         |                           |                                        |                                                                  |
| `CDLABANDONEDBABY` | Abandoned Baby (with/without Doji) | 3 | Both                    | Reversal: down-up-down (top) or up-down-up (bottom); +100=buying, –100=selling | +100 bullish or –100 bearish depending on colors                  |
| `CDLCONCEALBABYSWALL` | Concealing Baby Swallow | 4       | Bullish                  | Three black marubozu with gap, then larger black engulfing – bullish reversal | +100 = pattern (bullish); 0 otherwise                              |
| `CDLCOUNTERATTACK` (see above)                                                                                         
| `CDLXSIDEGAP3METHODS` | Upside/Downside Gap 3 Methods (3 small opposite candles in gap) | 5 (effectively 5) | Both                     | Continuation (bullish if first candle white, bearish if first black) | +100 if white continuation; –100 if black continuation            |
| `CDLRISEFALL3METHODS` | Rising/Falling Three Methods | 5 | Both            | Continuation of trend after small counter-trend candles | +100 = bullish continuation; –100 = bearish continuation          |
| `CDLTRISTAR`     | Tristar Pattern              | 3       | Neutral                  | Three consecutive dojis – very rare; possible reversal     | +100 = pattern detected (neutral)                                 |
| `CDLXSIDEGAP3METHODS` (see above)                                                                                            |

*Notes:* Pattern definitions and signals are taken from TA-Lib’s documentation. “Bullish” means the pattern suggests a possible upside reversal or continuation of up-move; “Bearish” suggests downside. “Neutral” patterns (doji, spinning top, etc.) output a signal (+100) but require additional context to know direction. Many patterns have optional parameters – e.g. `penetration` (eps) for Star or Dark Cloud patterns that control threshold – but defaults are used here.

# Implementation in Python with TA-Lib  
Below is sample Python code (using **yfinance** for data and **TA-Lib**) to detect patterns and mark them on a price chart. We demonstrate with Apple (AAPL) daily data. Adjust as needed for your ticker and timeframe.

```python
import yfinance as yf
import talib
import pandas as pd
import matplotlib.pyplot as plt
from mplfinance.original_flavor import candlestick_ohlc
import matplotlib.dates as mdates

# 1. Download data (e.g., daily AAPL)
data = yf.download("AAPL", start="2020-01-01", end="2020-06-01")
data = data[['Open','High','Low','Close','Volume']]

# 2. Compute some pattern functions
data['Hammer']  = talib.CDLHAMMER(data['Open'], data['High'], data['Low'], data['Close'])
data['Engulf'] = talib.CDLENGULFING(data['Open'], data['High'], data['Low'], data['Close'])
data['Doji']    = talib.CDLDOJI(data['Open'], data['High'], data['Low'], data['Close'])
data['MorningStar'] = talib.CDLMORNINGSTAR(data['Open'], data['High'], data['Low'], data['Close'])
data['ShootingStar'] = talib.CDLSHOOTINGSTAR(data['Open'], data['High'], data['Low'], data['Close'])

# 3. Filter signals (non-zero entries)
hammer_signals = data[data['Hammer'] != 0]
engulf_signals = data[data['Engulf'] != 0]
doji_signals   = data[data['Doji']    != 0]
morning_signals= data[data['MorningStar'] != 0]
star_signals   = data[data['ShootingStar'] != 0]

print("Hammer signals:\n", hammer_signals['Close'])
print("Bullish Engulfings:\n", engulf_signals['Engulf'])
```

This code adds columns with +100/–100 at bars where each pattern is found. We then filter `data[pattern != 0]` to list dates of detected patterns. Each pattern array is aligned with the DataFrame’s index (dates). 

**Plotting example:** To visualize on a candlestick chart, use `mplfinance` or Matplotlib. For example, using Matplotlib’s `candlestick_ohlc`:

```python
# Prepare data for candlestick_ohlc
ohlc = data.reset_index()
ohlc['Date'] = ohlc['Date'].map(mdates.date2num)
quotes = ohlc[['Date','Open','High','Low','Close']].values

fig, ax = plt.subplots(figsize=(10,6))
candlestick_ohlc(ax, quotes, width=0.6, colorup='green', colordown='red')

# Mark bullish hammers
for idx, row in hammer_signals.iterrows():
    ax.annotate('Hammer', xy=(mdates.date2num(idx), row['Low']*0.98), 
                xytext=(0, -15), textcoords='offset points', 
                arrowprops=dict(arrowstyle='->', color='green'), color='green')

# Mark other patterns similarly...
plt.title("AAPL with TA-Lib Pattern Signals")
plt.xlabel("Date")
plt.ylabel("Price")
plt.show()
```

This code plots the price bars and annotates detected patterns. (Alternatively, one can use Plotly’s `go.Candlestick` and scatter markers.) In practice, you would detect **multiple** patterns (e.g. mark all Bullish Engulfing, Doji, etc. on the same chart). A sample detection pipeline flowchart is shown below:

```mermaid
flowchart LR
    A[Download OHLC data\n(e.g. yfinance)] --> B[Compute pattern signals\n(talib.CDLHAMMER, CDLENGULFING, etc.)]
    B --> C[Filter non-zero signals\n(e.g. df[pattern != 0])]
    C --> D[Annotate signals in DataFrame or lists]
    D --> E[Plot candlestick chart\nand overlay markers for patterns]
    E --> F[Use signals for strategy/backtest]
```

# Practical Interpretation & Trading Signals  
Candlestick patterns are *contextual* trading tools. By themselves they are **not guaranteed buy/sell signals** – they indicate shifts in buyer/seller dynamics and should be used with confirmation. Common practice includes:  

- **Trend context:** Only consider reversal patterns (e.g. Hammer, Shooting Star) at relevant prior trends (e.g. Hammer in a downtrend). Likewise, continuation patterns should align with the existing trend. TA-Lib does **not** check prior trend, so users must ensure the pattern appears at an appropriate support/resistance or after a clear move.  
- **Confirmation:** Wait for the *next candle’s* move. For example, a bullish Hammer is typically confirmed if the following candle closes higher than the Hammer’s close. Many analysts wait for a full entry only when a pattern is “confirmed” (e.g. **Morning Star** – require the third candle to penetrate the first by 50% or more).  
- **Volume:** Increased trading volume adds weight. A bullish engulfing on higher volume is stronger than on low volume. For instance, IG notes that a high-volume bearish engulfing is a much stronger signal. Similarly, for 3-bar patterns like Morning/Evening Star, a heavy-volume third candle is convincing.  
- **Indicators:** Many traders combine candlesticks with indicators. For example, spotting a Hammer when the RSI is oversold (<30) or price is at a long-term support gives higher probability. The RSI itself can confirm momentum shifts (e.g. a reversal candle occurring as RSI moves out of overbought/oversold). Moving averages or trendlines at pattern points can also act as filters (only trade patterns that touch/support MA).  
- **Entry/Exit Rules:** A typical rule might be: *“Enter long if a Bullish Engulfing forms at support and the next bar closes above it; stop-loss below the engulfing bar’s low; target at next resistance.”* IG suggests placing stops just beyond the pattern’s extreme (e.g. below a Hammer’s low or above a Shooting Star’s high). For a bearish signal (e.g. Evening Star), stop above the signal’s high, with profit targets set by risk–reward or at prior support levels. Position size should reflect volatility and pattern reliability – often risking a small % of capital on each trade to manage false signals.  

In summary, **candlestick patterns are one piece of the puzzle**. They can trigger entries or exits but almost always require corroboration. As IG notes, “single-candle patterns should *not* be traded in isolation. A hammer or shooting star gains conviction when at a clear support/resistance, on high volume, and confirmed by the following candle”. Likewise, a “cluster” of indecision candles (Spinning Tops, Dojis) indicates exhaustion and typically precedes reversals when backed by volume spikes.

# Limitations & Best Practices  
**No trend verification:** TA-Lib flags shapes but ignores trend. Many functions explicitly note “the prior trend is not verified”. Users must manually check market context.  

**Parameter sensitivity:** The pattern logic depends on “average” body/shadow lengths (e.g. BodyLong, ShadowShort, etc.) which use a default lookback (often 10 bars) and thresholds. These can be tweaked if desired, but defaults generally work. (For fine-tuning, see TA-Lib setting options in e.g. Python’s `talib.set_options` or R’s `options(talib.*)`.)  

**Lookback and NaNs:** Most patterns require a few prior bars, so the first *N* rows of output may be zero or NA. TA-Lib’s “lookback” is usually small (often ≤10). Drop or ignore any initial NA values before interpreting signals.  

**Timeframe dependence:** Candlestick patterns tend to be **more reliable on longer timeframes**. Intraday noise can generate false patterns; for example, QuantVPS notes that 5–30 minute charts give much clearer, meaningful candles than 1-minute charts. Daily or weekly charts often yield the most significance.  

**False positives:** Many patterns occur frequently by chance. Backtests often find low single-pattern win-rates unless filtered. Always use risk management: a single Bearish Engulfing by itself may fail half the time; consider pairing it with RSI divergence or a clear resistance zone.  

**Performance:** TA-Lib functions are vectorized (written in C), so computing dozens of patterns on thousands of bars is fast. However, converting all 61 patterns on a large tick dataset could be heavy. Best practice is to compute only the patterns you will use (e.g. 5–10 key ones) and filter early.  

**Backtesting caveats:** When backtesting, ensure you place your entry *after* the pattern bar closes, to avoid lookahead bias. Patterns should be signaled only on completed bars. Also account for slippage: patterns often fill gaps. Avoid “curve-fitting” by not optimizing parameters on future data.  

**Data quality:** Ensure OHLC data is correctly timestamped and adjusted (especially for dividends/splits if using daily data). Missing or duplicated bars can cause errors. TA-Lib ignores NaNs, so remove or interpolate any gaps before analysis.

# Sources  
Information above is drawn from TA-Lib’s official documentation and code (talib.org), authoritative trading literature (IG, Investopedia) and reputable blogs. Key references include: the **TA-Lib function docs** (pattern summaries and outputs); an R/TA-Lib summary vignette for normalization and lookback; IG’s candlestick pattern guide; and Investopedia/technical analysis resources for interpretation and confirmation (e.g. RSI usage). All URLs referenced above are listed below.  

