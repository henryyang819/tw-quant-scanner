import os, glob, re, json
import pandas as pd
from datetime import datetime
import us_risk_guard

def get_latest_aligned_date():
    for f in glob.glob("data/*.csv"):
        base = os.path.basename(f).lower()
        if any(k in base for k in ["market", "taiex", "index"]):
            continue
        try:
            df = pd.read_csv(f)
            date_col = next((c for c in df.columns if "date" in c.lower()), None)
            if date_col and len(df) > 0:
                return str(df[date_col].iloc[-1])[:10]
        except Exception:
            continue
    return datetime.now().strftime("%Y-%m-%d")

def inject_banner():
    if not os.path.exists("index.html"):
        return
    risk = us_risk_guard.evaluate_us_risk()

    with open("index.html", "r", encoding="utf-8") as f:
        html = f.read()

    if "data-sync-banner" in html:
        start = html.find('<div id="data-sync-banner"')
        end = html.find('<!-- end-data-sync-banner -->') + len('<!-- end-data-sync-banner -->')
        if start != -1 and end > start:
            html = html[:start] + html[end:]

    now = datetime.now()
    aligned_date = get_latest_aligned_date()
    fixed_snapshot_time = f"{now.strftime('%Y-%m-%d')} 07:30"

    html = re.sub(rf"{now.strftime('%Y-%m-%d')}\s+\d{{2}}:\d{{2}}(:\d{{2}})?", fixed_snapshot_time, html)

    banner_html = f"""<div id="data-sync-banner" style="max-width:1200px;margin:14px auto 0 auto;display:flex;flex-direction:column;gap:10px;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
        <div style="padding:10px 18px;background:#0f172a;border:1px solid #10b981;border-left:5px solid #10b981;border-radius:8px;color:#e2e8f0;font-size:0.88rem;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
            <div>
                <span style="background:rgba(16, 185, 129, 0.2);color:#34d399;padding:3px 10px;border-radius:12px;font-weight:bold;margin-right:8px;">✅ 盤前基準快照</span>
                <span>台股日線基準：<strong>{aligned_date} 收盤</strong> ｜ 美股國際盤基準：<strong>{aligned_date} 美東收盤</strong></span>
            </div>
            <div style="color:#94a3b8;font-size:0.84rem;font-weight:500;">盤前基準時間：{fixed_snapshot_time}</div>
        </div>
        <div style="padding:12px 18px;background:#0f172a;border:1px solid {risk['color']};border-left:5px solid {risk['color']};border-radius:8px;color:#f8fafc;font-size:0.9rem;line-height:1.55;">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:4px;">
                <span style="background:{risk['bg']};color:{risk['color']};padding:3px 10px;border-radius:12px;font-weight:bold;">{risk['title']}</span>
                <span style="color:#cbd5e1;font-size:0.84rem;font-weight:500;">{risk['metrics']}</span>
            </div>
            <div style="color:#e2e8f0;margin-top:4px;"><strong>🛡️ 系統連動風控指令：</strong>{risk['action']}</div>
        </div>
    </div><!-- end-data-sync-banner -->"""

    if "<body" in html:
        body_end = html.find(">", html.find("<body")) + 1
        html = html[:body_end] + "\n" + banner_html + html[body_end:]
    else:
        html = banner_html + html

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("🎨 已將美股系統性風險連動規則寫入看板！")

if __name__ == "__main__":
    inject_banner()
