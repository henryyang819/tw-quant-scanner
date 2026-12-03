import os
import json
import math
import time
import numpy as np
import pandas as pd
import yfinance as yf
from datetime import datetime

os.makedirs("data/history", exist_ok=True)

def align_tick(price, mode="nearest"):
    """台股法定升降單位 (Tick Size) 自動對齊"""
    if price < 10:
        tick = 0.01
    elif price < 50:
        tick = 0.05
    elif price < 100:
        tick = 0.1
    elif price < 500:
        tick = 0.5
    elif price < 1000:
        tick = 1.0
    else:
        tick = 5.0
    
    if mode == "ceil":
        val = math.ceil(price / tick) * tick
    elif mode == "floor":
        val = math.floor(price / tick) * tick
    else:
        val = round(price / tick) * tick
    return round(val, 2)

def calc_rsi(series, period=6):
    """Wilder 標準平滑 RSI 計算"""
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(50)

def compute_weather():
    """計算四維盤前天氣分數與狀態"""
    with open("data/weather_raw.json", "r", encoding="utf-8") as f:
        raw = json.load(f)
    
    sox = raw.get("SOX", {}).get("pct_change", 0)
    tsm = raw.get("TSM_ADR", {}).get("pct_change", 0)
    twd = raw.get("USD_TWD", {}).get("pct_change", 0)
    
    # 綜合美股半導體與匯率動能計算天氣基準分 (-10 ~ +10)
    score_delta = 0
    if sox > 1.0: score_delta += 3
    elif sox < -1.0: score_delta -= 4
    
    if tsm > 1.0: score_delta += 3
    elif tsm < -1.0: score_delta -= 4
    
    if twd < -0.1: score_delta += 2   # 台幣升值有利資金
    elif twd > 0.2: score_delta -= 2  # 台幣貶值外資提款風險
    
    if score_delta >= 2:
        status, label, adj = "sunny", "☀️ 晴天（偏多順風）", 3
    elif score_delta <= -3:
        status, label, adj = "rainy", "⛈️ 雨天（防禦減碼）", -12
    else:
        status, label, adj = "cloudy", "⛅ 多雲（中性震盪）", -3
        
    return {
        "status": status,
        "label": label,
        "score_adj": adj,
        "indicators": raw
    }

def load_initial_candidates():
    """第一層：全市場初篩（剔除處置股、低流動性、避雷針）"""
    punish_codes = set()
    if os.path.exists("data/twse_punish.csv"):
        df_p = pd.read_csv("data/twse_punish.csv")
        if "Code" in df_p.columns:
            punish_codes.update(df_p["Code"].astype(str).str.strip())

    candidates = []
    
    # 讀取上市資料
    if os.path.exists("data/twse_daily.csv"):
        df_twse = pd.read_csv("data/twse_daily.csv")
        for _, row in df_twse.iterrows():
            code = str(row.get("Code", "")).strip()
            name = str(row.get("Name", "")).strip()
            if len(code) != 4 or not code.isdigit() or code.startswith("00"):
                continue
            if code in punish_codes:
                continue
            try:
                vol_shares = float(str(row.get("TradeVolume", 0)).replace(",", ""))
                open_p = float(str(row.get("OpeningPrice", 0)).replace(",", ""))
                high_p = float(str(row.get("HighestPrice", 0)).replace(",", ""))
                low_p = float(str(row.get("LowestPrice", 0)).replace(",", ""))
                close_p = float(str(row.get("ClosingPrice", 0)).replace(",", ""))
            except ValueError:
                continue
            
            vol_lots = vol_shares / 1000.0
            if vol_lots < 1500 or close_p < 15 or high_p <= low_p:
                continue
            
            # 避雷針檢查：上影線 > 整根振幅 50% 且未守穩高點 97%
            upper_shadow = high_p - max(open_p, close_p)
            total_range = high_p - low_p
            if (upper_shadow / total_range) > 0.5 and close_p < (high_p * 0.97):
                continue
            
            # 只保留昨日收紅或站穩平盤以上的強勢初選股，控制查詢量
            if close_p >= open_p:
                candidates.append({
                    "code": code, "name": name, "market": "TWSE",
                    "yf_symbol": f"{code}.TW", "close": close_p, "vol_lots": int(vol_lots)
                })

    # 讀取上櫃資料
    if os.path.exists("data/tpex_daily.csv"):
        df_tpex = pd.read_csv("data/tpex_daily.csv")
        for _, row in df_tpex.iterrows():
            code = str(row.get("SecuritiesCompanyCode", "")).strip()
            name = str(row.get("CompanyName", "")).strip()
            if len(code) != 4 or not code.isdigit() or code.startswith("00"):
                continue
            if code in punish_codes:
                continue
            try:
                vol_shares = float(str(row.get("TradingShares", 0)).replace(",", ""))
                open_p = float(str(row.get("Open", 0)).replace(",", ""))
                high_p = float(str(row.get("High", 0)).replace(",", ""))
                low_p = float(str(row.get("Low", 0)).replace(",", ""))
                close_p = float(str(row.get("Close", 0)).replace(",", ""))
            except ValueError:
                continue
            
            vol_lots = vol_shares / 1000.0
            if vol_lots < 1500 or close_p < 15 or high_p <= low_p:
                continue
            
            upper_shadow = high_p - max(open_p, close_p)
            total_range = high_p - low_p
            if (upper_shadow / total_range) > 0.5 and close_p < (high_p * 0.97):
                continue
            
            if close_p >= open_p:
                candidates.append({
                    "code": code, "name": name, "market": "TPEx",
                    "yf_symbol": f"{code}.TWO", "close": close_p, "vol_lots": int(vol_lots)
                })

    # 依成交量排序，取前 120 檔最活躍強勢股進入 2 年歷史回測（確保極速與低流量）
    candidates.sort(key=lambda x: x["vol_lots"], reverse=True)
    return candidates[:120]

def analyze_stock(item, weather_adj):
    """第二與第三層：下載 2 年 K 線，計算均線、雙 RSI、K 線型態與 2 年同位歷史勝率"""
    hist_file = f"data/history/{item['code']}.csv"
    df = None
    
    # 若本地已有今日更新過的快取直接讀取，否則抓取 2 年資料
    if os.path.exists(hist_file):
        mtime = datetime.fromtimestamp(os.path.getmtime(hist_file)).date()
        if mtime == datetime.now().date():
            df = pd.read_csv(hist_file)
            
    if df is None or len(df) < 60:
        hist = yf.Ticker(item["yf_symbol"]).history(period="2y")
        if hist is None or len(hist) < 60:
            return None
        hist = hist.reset_index()
        hist.to_csv(hist_file, index=False)
        df = hist

    close = df["Close"]
    open_p = df["Open"]
    high = df["High"]
    low = df["Low"]
    
    df["MA20"] = close.rolling(20).mean()
    df["MA60"] = close.rolling(60).mean()
    df["RSI6"] = calc_rsi(close, 6)
    df["RSI12"] = calc_rsi(close, 12)
    
    last = df.iloc[-1]
    prev = df.iloc[-2]
    
    # 第二層趨勢定調：站穩 20MA 多頭排列 且 RSI(6) > RSI(12) > 52
    if not (last["Close"] > last["MA20"] > last["MA60"]):
        return None
    if not (last["RSI6"] > last["RSI12"] > 52):
        return None

    # K 線形態辨識
    body_pct = (last["Close"] - last["Open"]) / last["Open"] * 100
    upper_ratio = (last["High"] - max(last["Open"], last["Close"])) / max(0.01, (last["High"] - last["Low"]))
    lower_shadow = min(last["Open"], last["Close"]) - last["Low"]
    body_size = abs(last["Close"] - last["Open"])
    
    k_pattern = None
    k_bonus = 0
    if body_pct >= 3.5 and upper_ratio <= 0.12:
        k_pattern = "🕯️ 光頭長紅"
        k_bonus = 5
    elif lower_shadow >= body_size * 1.5 and last["Close"] >= last["Open"]:
        k_pattern = "🕯️ 均線下影釘"
        k_bonus = 5
    elif last["Close"] > prev["Open"] and last["Open"] <= prev["Close"] and prev["Close"] < prev["Open"]:
        k_pattern = "🕯️ 紅K吞噬"
        k_bonus = 5

    # 2 年（500 交易日）同位 RSI 歷史勝率回測
    curr_rsi6 = last["RSI6"]
    similar_idx = df.index[
        (df.index < len(df) - 10) &
        (df["Close"] > df["MA20"]) &
        (df["RSI6"].between(curr_rsi6 - 3.5, curr_rsi6 + 3.5)) &
        (df["RSI6"] > df["RSI12"])
    ]
    
    sample_count = len(similar_idx)
    win_5_count = 0
    win_10_count = 0
    
    for idx in similar_idx:
        entry_p = df.loc[idx, "Close"]
        future_high = df.loc[idx+1 : idx+10, "High"].max()
        max_gain = (future_high - entry_p) / entry_p * 100
        if max_gain >= 5.0:
            win_5_count += 1
        if max_gain >= 10.0:
            win_10_count += 1
            
    win_rate_5 = round((win_5_count / sample_count * 100), 1) if sample_count > 0 else 60.0
    win_rate_10 = round((win_10_count / sample_count * 100), 1) if sample_count > 0 else 45.0
    
    # 負向避雷：樣本 >= 5 且勝率 < 40%（過熱易拉回股性）直接淘汰
    if sample_count >= 5 and win_rate_5 < 40.0:
        return None

    # 計算 100 分制信心分數
    base_score = 72
    rsi_spread_bonus = min(10, int((last["RSI6"] - last["RSI12"]) * 1.2))
    hist_bonus = 8 if (sample_count >= 6 and win_rate_5 >= 70.0) else (3 if win_rate_5 >= 60.0 else 0)
    final_score = min(99, max(50, base_score + rsi_spread_bonus + k_bonus + hist_bonus + weather_adj))
    
    c_price = round(float(last["Close"]), 2)
    
    # 整理近 30 日 K 線與雙 RSI 給前端繪圖
    recent_30 = df.tail(30)
    chart_data = []
    for _, r in recent_30.iterrows():
        chart_data.append({
            "date": str(r["Date"])[:35],
            "o": round(float(r["Open"]), 2),
            "h": round(float(r["High"]), 2),
            "l": round(float(r["Low"]), 2),
            "c": round(float(r["Close"]), 2),
            "rsi6": round(float(r["RSI6"]), 1),
            "rsi12": round(float(r["RSI12"]), 1)
        })

    return {
        "code": item["code"],
        "name": item["name"],
        "market": item["market"],
        "close": c_price,
        "vol_lots": item["vol_lots"],
        "score": final_score,
        "rsi6": round(float(last["RSI6"]), 1),
        "rsi12": round(float(last["RSI12"]), 1),
        "k_pattern": k_pattern,
        "hist_samples": sample_count,
        "win_rate_5": win_rate_5,
        "win_rate_10": win_rate_10,
        "steady_plan": {
            "buy_limit": align_tick(c_price * 1.015, "ceil"),
            "tp_5": align_tick(c_price * 1.05, "nearest"),
            "sl_35": align_tick(c_price * 0.965, "floor")
        },
        "sprint_plan": {
            "buy_limit": align_tick(c_price * 1.02, "ceil"),
            "be_5": align_tick(c_price * 1.05, "nearest"),
            "tp_8": align_tick(c_price * 1.08, "nearest"),
            "tp_10": align_tick(c_price * 1.10, "nearest"),
            "sl_45": align_tick(c_price * 0.955, "floor")
        },
        "chart_30d": chart_data
    }

if __name__ == "__main__":
    print("=== 啟動盤前量化選股引擎 (楊書成博士設計) ===")
    weather = compute_weather()
    print(f"🌤️ 盤前四維天氣判定：{weather['label']} (分數調整: {weather['score_adj']:+d} 分)")
    
    candidates = load_initial_candidates()
    print(f"🔍 第一層初篩完成：從全市場挑出 {len(candidates)} 檔高流動性強勢候選股，開始進行 2 年歷史回測...")
    
    results = []
    for idx, c in enumerate(candidates, 1):
        try:
            res = analyze_stock(c, weather["score_adj"])
        except Exception as e:
            print(f"⚠️ 跳過異常標的 {c}: {e}")
            continue
        if res:
            results.append(res)
        if idx % 30 == 0:
            print(f"   ...已掃描 {idx}/{len(candidates)} 檔 (目前入選 {len(results)} 檔)")
            
    # 依信心分數由高到低排序
    steady_list = sorted(results, key=lambda x: x["score"], reverse=True)[:35]
    sprint_list = sorted(results, key=lambda x: (x["score"] + (5 if x["k_pattern"] else 0)), reverse=True)[:35]
    
    output = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "designer": "楊書成博士設計",
        "weather": weather,
        "steady_picks": steady_list,
        "sprint_picks": sprint_list
    }
    
    with open("data/dashboard_data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
        
    print(f"\n🎯 運算完成！共精選出 {len(steady_list)} 檔優質波段標的，已輸出至 data/dashboard_data.json")
    for s in steady_list[:5]:
        tag = f" | {s['k_pattern']}" if s['k_pattern'] else ""
        print(f"   ★ [{s['code']} {s['name']}] 收盤 {s['close']} | 信心分 {s['score']} | RSI(6/12): {s['rsi6']}/{s['rsi12']} | 2年同位勝率: {s['win_rate_5']}% ({s['hist_samples']}次){tag}")


import patch_daytrade
patch_daytrade.run_daytrade_radar()
