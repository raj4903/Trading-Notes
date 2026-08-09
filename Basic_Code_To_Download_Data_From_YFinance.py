# First write Our Starter Code to Download Data from YFinance
import yfinance as yf
import pandas as pd
tickers = ["BTC-USD","ETH-USD","DOGE-USD"]
ohclv = {}

for _ in tickers:
    temp = yf.download(_,start="2020-01-01",end="2025-01-01")
    temp.dropna(axis=0,how='any',inplace=True)
    ohclv[_] = temp

