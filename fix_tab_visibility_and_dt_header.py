with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

# 1. 移除誤把外層容器改為 display: block !important 的迴圈，恢復三個分頁獨立切換
bad_loop = """            // 2. 解除表頭外層容器的寬度限制（截圖中底線只畫到一半的原因），強制撐滿 100% 寬度
            let p = dtHeader.parentElement;
            for (let i = 0; i < 3 && p && p !== document.body; i++) {
                p.style.setProperty('width', '100%', 'important');
                p.style.setProperty('max-width', '100%', 'important');
                p.style.setProperty('display', 'block', 'important');
                p = p.parentElement;
            }"""

assert bad_loop in code, "找不到目標迴圈"
code = code.replace(bad_loop, "", 1)

# 2. 精準將搜尋範圍鎖定在 #daytrade-tab-panel 內部，絕不影響前兩頁
code = code.replace(
    "const allNodes = Array.from(document.querySelectorAll('div, header, tr'));",
    "const dtPanel = document.getElementById('daytrade-tab-panel') || document;\n        const allNodes = Array.from(dtPanel.querySelectorAll('div, header, tr'));",
    1
)

# 3. 修復當沖表頭只顯示一半的原因：表頭本身可能是 <table> 的 <thead> 或特定 flex 容器，直接解除表頭自身及其直接包裹層的 max-width
old_dt_hdr_call = "            formatGridRow(dtHeader, true);"
new_dt_hdr_call = """            if (dtHeader.parentElement && dtHeader.parentElement !== dtPanel && dtHeader.parentElement.children.length <= 2) {
                dtHeader.parentElement.style.setProperty('width', '100%', 'important');
                dtHeader.parentElement.style.setProperty('max-width', '100%', 'important');
            }
            formatGridRow(dtHeader, true);"""

assert old_dt_hdr_call in code, "找不到 formatGridRow(dtHeader, true);"
code = code.replace(old_dt_hdr_call, new_dt_hdr_call, 1)

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已修復三頁內容重複問題，並將當沖邏輯嚴格限制在 #daytrade-tab-panel 內！")
