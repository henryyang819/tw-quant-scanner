import os
import json
import requests
import pandas as pd
import yfinance as yf
from datetime import datetime
import urllib3

# 忽略台灣官方 OpenAPI 偶發的 SSL 憑證警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

os.makedirs("data", exist_ok=True)
HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}

def fetch_twse_daily():
    print("1️⃣ 正在抓取【證交所 TWSE】上市每日收盤行情...")
    url = "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL"
    res = requests.get(url, headers=HEADERS, verify=False, timeout=15)
    res.raise_for_status()
    data = res.json()
    df = pd.DataFrame(data)
    df.to_csv("data/twse_daily.csv", index=False, encoding="utf-8-sig")
    print(f"   ✅ 成功取得 {len(df)} 檔上市股票資料 (已存至 data/twse_daily.csv)")
    return df

def fetch_twse_punish():
    print("2️⃣ 正在抓取【證交所 TWSE】處置股(關禁閉)名單...")
    url = "https://openapi.twse.com.tw/v1/announcement/punish"
    res = requests.get(url, headers=HEADERS, verify=False, timeout=15)
    res.raise_for_status()
    data = res.json()
    df = pd.DataFrame(data)
    df.to_csv("data/twse_punish.csv", index=False, encoding="utf-8-sig")
    print(f"   ✅ 成功取得 {len(df)} 筆上市處置股公告")
    return df

def fetch_tpex_daily():
    print("3️⃣ 正在抓取【櫃買中心 TPEx】上櫃每日收盤行情...")
    url = "https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes"
    res = requests.get(url, headers=HEADERS, verify=False, timeout=15)
    res.raise_for_status()
    data = res.json()
    df = pd.DataFrame(data)
    df.to_csv("data/tpex_daily.csv", index=False, encoding="utf-8-sig")
    print(f"   ✅ 成功取得 {len(df)} 檔上櫃股票資料 (已存至 data/tpex_daily.csv)")
    return df

def fetch_weather_indicators():
    print("4️⃣ 正在抓取【四維盤前天氣】美股與匯率指標...")
    tickers = {
        "SOX": "^SOX",      # 費城半導體指數
        "TSM_ADR": "TSM",   # 台積電 ADR
        "USD_TWD": "TWD=X"  # 美元兌台幣匯率
    }
    weather_data = {"updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    
    for key, symbol in tickers.items():
        hist = yf.Ticker(symbol).history(period="5d")
        if len(hist) >= 2:
            prev_close = hist["Close"].iloc[-2]
            last_close = hist["Close"].iloc[-1]
            pct_change = ((last_close - prev_close) / prev_close) * 100
            weather_data[key] = {
                "price": round(float(last_close), 2),
                "pct_change": round(float(pct_change), 2)
            }
            print(f"   ✅ {key} ({symbol}): 最新 {last_close:.2f} ({pct_change:+.2f}%)")
    
    with open("data/weather_raw.json", "w", encoding="utf-8") as f:
        json.dump(weather_data, f, ensure_ascii=False, indent=2)
    return weather_data

if __name__ == "__main__":
    print("=== 啟動盤前量化資料抓取引擎 (楊書成博士設計) ===")
    try:
        fetch_twse_daily()
        fetch_twse_punish()
        fetch_tpex_daily()
        fetch_weather_indicators()
        print("\n🎉 全部資料抓取測試完成！所有檔案已儲存於 data/ 資料夾。")
    except Exception as e:
        print(f"\n❌ 發生錯誤：{e}")
