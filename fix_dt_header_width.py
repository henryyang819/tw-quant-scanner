with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

old_block = """        if (dtHeader) formatGridRow(dtHeader, true);"""

new_block = """        if (dtHeader) {
            // 1. 移除表頭裡多餘且無對應資料欄的「當沖信心值」，確保表頭與資料列同為 6 欄
            if (colCount === 6 && dtHeader.children.length === 7) {
                const extraTh = Array.from(dtHeader.children).find(el => el.textContent.includes('當沖信心值'));
                if (extraTh) extraTh.remove();
            }
            // 2. 解除表頭外層容器的寬度限制（截圖中底線只畫到一半的原因），強制撐滿 100% 寬度
            let p = dtHeader.parentElement;
            for (let i = 0; i < 3 && p && p !== document.body; i++) {
                p.style.setProperty('width', '100%', 'important');
                p.style.setProperty('max-width', '100%', 'important');
                p.style.setProperty('display', 'block', 'important');
                p = p.parentElement;
            }
            formatGridRow(dtHeader, true);
        }"""

assert old_block in code, "找不到 if (dtHeader) formatGridRow(dtHeader, true);"
code = code.replace(old_block, new_block, 1)

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已解除表頭外層寬度限制並同步為 6 欄垂直對齊！")
