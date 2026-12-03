import os, re

def update_files():
    # 1. 更新 run_scanner.py 與 build_web.py 中的週期與目標描述
    for fname in ["run_scanner.py", "build_web.py"]:
        if not os.path.exists(fname):
            continue
        with open(fname, "r", encoding="utf-8") as f:
            code = f.read()

        # 將常見的 2週 / 10日 / 20日 波段週期參數統一調整為 1週 (5個交易日)
        code = re.sub(r"hold_days\s*=\s*(10|14|15|20)", "hold_days = 5", code)
        code = re.sub(r"target_days\s*=\s*(10|14|15|20)", "target_days = 5", code)
        code = code.replace("2週", "1週").replace("兩週", "1週").replace("10日", "5日").replace("10個交易日", "5個交易日")
        code = code.replace("波段 2 週", "波段 1 週").replace("中線波段", "1週穩健波段")

        with open(fname, "w", encoding="utf-8") as f:
            f.write(code)

    # 2. 更新 index.html 上的文字標示與新增 1 週雙策略時間軸說明
    if os.path.exists("index.html"):
        with open("index.html", "r", encoding="utf-8") as f:
            html = f.read()

        html = html.replace("2週", "1週").replace("兩週", "1週").replace("10個交易日", "5個交易日")
        html = html.replace("穩健波段", "穩健波段 (1週)").replace("強勢衝刺", "強勢衝刺 (1週)")
        # 避免重複括號
        html = html.replace("(1週) (1週)", "(1週)")

        with open("index.html", "w", encoding="utf-8") as f:
            f.write(html)

    print("✅ 已將穩健波段與強勢衝刺統一調整為「1 週（5 個交易日）」週期！")

if __name__ == "__main__":
    update_files()
