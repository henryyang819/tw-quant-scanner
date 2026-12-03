import os
import sys
import shutil
import subprocess
from datetime import datetime

TW_HOLIDAYS = {
    "2026-01-01", "2026-02-12", "2026-02-13", "2026-02-16", "2026-02-17",
    "2026-02-18", "2026-02-19", "2026-02-20", "2026-02-27", "2026-04-03",
    "2026-04-06", "2026-05-01", "2026-06-19", "2026-09-25", "2026-09-28",
    "2026-10-09", "2026-10-26", "2026-12-25", "2027-01-01"
}

def is_trading_day():
    now = datetime.now()
    if now.weekday() >= 5:
        return False, f"今天是週末 ({now.strftime('%A')})"
    today_str = now.strftime("%Y-%m-%d")
    if today_str in TW_HOLIDAYS:
        return False, f"今天 ({today_str}) 為台灣國定假日/台股休市日"
    return True, f"今天 ({today_str}) 為台股正常開盤日"

def main():
    print(f"=== 盤前自動排程檢查啟動 [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] ===")
    ok, msg = is_trading_day()
    if not ok:
        print(f"⏸️ {msg}，跳過執行。")
        sys.exit(0)

    print(f"✅ {msg}，開始執行盤前量化選股...")
    for script in ["fetch_market.py", "sync_history_csv.py", "run_scanner.py", "build_web.py", "apply_all_ui.py", "fix_swing_sort_order.py"]:
        print(f"▶ 正在執行 {script} ...")
        result = subprocess.run([sys.executable, script])
        if result.returncode != 0:
            print(f"❌ {script} 執行異常，中止後續步驟。")
            sys.exit(1)

    if os.path.isdir("docs") and os.path.exists("index.html"):
        shutil.copy2("index.html", os.path.join("docs", "index.html"))

    cloud_dir = "/Users/shu-chenyang/我的雲端硬碟/9-AI_agent/tw-quant-scanner"
    os.makedirs(cloud_dir, exist_ok=True)
    if os.path.exists("index.html"):
        shutil.copy2("index.html", os.path.join(cloud_dir, "index.html"))
    if os.path.exists("data/dashboard_data.json"):
        shutil.copy2("data/dashboard_data.json", os.path.join(cloud_dir, "dashboard_data.json"))

    print("☁️ 正在將最新看板推送至 GitHub Pages...")
    subprocess.run(["git", "add", "-A"])
    commit_msg = f"Auto update dashboard: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    subprocess.run(["git", "commit", "-m", commit_msg])
    subprocess.run(["git", "push", "origin", "main"])

    html_path = os.path.abspath("index.html")
    subprocess.run(["open", html_path])
    print("🎉 運算完畢！已同步最新股價、雲端硬碟、公開網頁並開啟本機看板。")

if __name__ == "__main__":
    main()
