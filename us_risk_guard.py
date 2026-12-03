import yfinance as yf
import json, os

def evaluate_us_risk():
    tickers = {"^SOX": "費城半導體", "^IXIC": "那斯達克", "^GSPC": "標普500", "TSM": "台積電ADR"}
    changes = {}
    for sym, label in tickers.items():
        try:
            df = yf.download(sym, period="5d", progress=False)
            if len(df) >= 2:
                c_last = float(df["Close"].iloc[-1].iloc[0]) if hasattr(df["Close"].iloc[-1], "iloc") else float(df["Close"].iloc[-1])
                c_prev = float(df["Close"].iloc[-2].iloc[0]) if hasattr(df["Close"].iloc[-2], "iloc") else float(df["Close"].iloc[-2])
                pct = round((c_last - c_prev) / c_prev * 100, 2)
                changes[sym] = {"label": label, "pct": pct}
        except Exception:
            continue

    sox = changes.get("^SOX", {}).get("pct", 0.0)
    ixic = changes.get("^IXIC", {}).get("pct", 0.0)
    gspc = changes.get("^GSPC", {}).get("pct", 0.0)
    tsm = changes.get("TSM", {}).get("pct", 0.0)

    if sox <= -2.0 or ixic <= -1.5 or tsm <= -1.5:
        level = "HIGH"
        title = "🔴 美股重挫警戒（系統性風險升高）"
        action = "作多當沖建議全數觀望（或部位降至 3 成以下），早盤嚴禁搶反彈，僅觀察極少數逆勢站穩昨高且內外盤比 > 1.5 之強勢股。"
        color = "#ef4444"
        bg = "rgba(239, 68, 68, 0.16)"
    elif sox <= -1.0 or gspc <= -1.0:
        level = "MEDIUM"
        title = "🟡 美股偏弱警戒（開盤震盪風險）"
        action = "當沖部位減半（5 成上限），務必等 09:15 確認站穩昨高且內外盤比 > 1.2 再進場，觸及 -1.5% 嚴格停損。"
        color = "#f59e0b"
        bg = "rgba(245, 158, 11, 0.16)"
    else:
        level = "NORMAL"
        title = "🟢 美股風險正常（標準紀律巡航）"
        action = "國際盤未見系統性賣壓，依標準紀律執行：09:00–09:15 站穩昨高且內外盤比 > 1.2 進場，停損 -1.5% / 停利 +2.5%。"
        color = "#10b981"
        bg = "rgba(16, 185, 129, 0.16)"

    summary_parts = [f"{v['label']} {v['pct']:+.2f}%" for v in changes.values()]
    metrics_str = " ｜ ".join(summary_parts) if summary_parts else "美股指標讀取中"

    res = {
        "level": level,
        "title": title,
        "action": action,
        "metrics": metrics_str,
        "color": color,
        "bg": bg,
        "details": changes
    }
    os.makedirs("data", exist_ok=True)
    with open("data/us_risk.json", "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(f"🛡️ 美股風險連動評估完成：{title} ({metrics_str})")
    return res

if __name__ == "__main__":
    evaluate_us_risk()
