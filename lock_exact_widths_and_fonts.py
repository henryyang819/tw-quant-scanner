with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

old_css_start = "if (!document.getElementById('clean-3tabs-css')) {"
old_css_end = "document.head.appendChild(st);\n    }"
s = code.find(old_css_start)
e = code.find(old_css_end) + len(old_css_end)
assert s != -1 and e > s, "找不到 clean-3tabs-css 區塊"

locked_css = """if (!document.getElementById('clean-3tabs-css')) {
        const st = document.createElement('style');
        st.id = 'clean-3tabs-css';
        st.textContent = `
            /* 1. 鎖定前兩頁表格為 fixed 等寬比例，切換 +5% 與 +10% 時欄位位置 0 像素位移 */
            table {
                table-layout: fixed !important;
                width: 100% !important;
            }
            table th:nth-child(1), table td:nth-child(1) { width: 23% !important; }
            table th:nth-child(2), table td:nth-child(2) { width: 8% !important; }
            table th:nth-child(3), table td:nth-child(3) { width: 9% !important; }
            table th:nth-child(4), table td:nth-child(4) { width: 11% !important; }
            table th:nth-child(5), table td:nth-child(5) { width: 14% !important; }
            table th:nth-child(6), table td:nth-child(6) { width: 26% !important; }
            table th:nth-child(7), table td:nth-child(7) { width: 9% !important; }

            /* 2. 全站三頁統一表頭字體與置中對齊 */
            table th {
                text-align: center !important;
                white-space: nowrap !important;
                vertical-align: middle !important;
                font-size: 13px !important;
                font-weight: 600 !important;
            }
            table th:first-child {
                text-align: left !important;
            }
            table td {
                vertical-align: middle !important;
                white-space: nowrap !important;
            }
            table th:nth-child(6),
            table td:nth-child(6) {
                text-align: center !important;
            }

            /* 3. 統一前兩頁數值欄位與膠囊字體大小 */
            table td:nth-child(2),
            table td:nth-child(3),
            table td:nth-child(4),
            table td:nth-child(5) {
                font-size: 14px !important;
                font-weight: 700 !important;
            }
            table td:nth-child(6) span,
            table td:nth-child(6) div {
                font-size: 12px !important;
            }
        `;
        document.head.appendChild(st);
    }"""

code = code[:s] + locked_css + code[e:]

# 同步確保當沖頁的欄位標題、股名、數值、膠囊字體大小與前兩頁完全相同
old_dt_grid = """const gridTemplate = colCount === 7
            ? '225px 80px 96px 145px 110px 1fr 80px'
            : '235px 85px 155px 115px 1fr 85px';"""

new_dt_grid = """const gridTemplate = colCount === 7
            ? '23% 8% 9% 14% 11% 26% 9%'
            : '24% 9% 15% 12% 30% 10%';"""

if old_dt_grid in code:
    code = code.replace(old_dt_grid, new_dt_grid, 1)

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已鎖定三頁完全一致的固定欄寬百分比與全站統一字體大小！")
