with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

# 1. 在 clean-3tabs-css 中區分「前兩頁 (7欄)」與「當沖頁 #daytrade-tab-panel (6欄)」的原生 table 欄寬
old_table_widths = """            table th:nth-child(1), table td:nth-child(1) { width: 23% !important; }
            table th:nth-child(2), table td:nth-child(2) { width: 8% !important; }
            table th:nth-child(3), table td:nth-child(3) { width: 9% !important; }
            table th:nth-child(4), table td:nth-child(4) { width: 11% !important; }
            table th:nth-child(5), table td:nth-child(5) { width: 14% !important; }
            table th:nth-child(6), table td:nth-child(6) { width: 26% !important; }
            table th:nth-child(7), table td:nth-child(7) { width: 9% !important; }"""

new_table_widths = """            /* 前兩頁（7欄）固定等寬比例 */
            table:not(#daytrade-tab-panel table) th:nth-child(1), table:not(#daytrade-tab-panel table) td:nth-child(1) { width: 23% !important; }
            table:not(#daytrade-tab-panel table) th:nth-child(2), table:not(#daytrade-tab-panel table) td:nth-child(2) { width: 8% !important; }
            table:not(#daytrade-tab-panel table) th:nth-child(3), table:not(#daytrade-tab-panel table) td:nth-child(3) { width: 9% !important; }
            table:not(#daytrade-tab-panel table) th:nth-child(4), table:not(#daytrade-tab-panel table) td:nth-child(4) { width: 11% !important; }
            table:not(#daytrade-tab-panel table) th:nth-child(5), table:not(#daytrade-tab-panel table) td:nth-child(5) { width: 14% !important; }
            table:not(#daytrade-tab-panel table) th:nth-child(6), table:not(#daytrade-tab-panel table) td:nth-child(6) { width: 26% !important; }
            table:not(#daytrade-tab-panel table) th:nth-child(7), table:not(#daytrade-tab-panel table) td:nth-child(7) { width: 9% !important; }

            /* 盤前當沖（6欄）固定等寬比例，與前兩頁完全一致 */
            #daytrade-tab-panel table th:nth-child(1), #daytrade-tab-panel table td:nth-child(1) { width: 24% !important; text-align: left !important; }
            #daytrade-tab-panel table th:nth-child(2), #daytrade-tab-panel table td:nth-child(2) { width: 9% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(3), #daytrade-tab-panel table td:nth-child(3) { width: 16% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(4), #daytrade-tab-panel table td:nth-child(4) { width: 12% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(5), #daytrade-tab-panel table td:nth-child(5) { width: 29% !important; text-align: center !important; }
            #daytrade-tab-panel table th:nth-child(6), #daytrade-tab-panel table td:nth-child(6) { width: 10% !important; text-align: center !important; }"""

assert old_table_widths in code, "找不到舊 table_widths"
code = code.replace(old_table_widths, new_table_widths, 1)

# 2. 讓 formatGridRow 遇到原生 <tr> / <th> / <td> 時維持 table-row / table-cell（絕不設成 display: grid 把整列擠進第1欄！）
old_fmt = """        const formatGridRow = (rowEl, isHeader) => {
            if (!rowEl) return;
            rowEl.style.setProperty('display', 'grid', 'important');"""

new_fmt = """        const formatGridRow = (rowEl, isHeader) => {
            if (!rowEl) return;
            const isNativeTableRow = rowEl.tagName === 'TR';
            if (isNativeTableRow) {
                rowEl.style.setProperty('display', 'table-row', 'important');
                rowEl.style.setProperty('width', '100%', 'important');
                Array.from(rowEl.children).forEach((cell, idx) => {
                    cell.style.setProperty('display', 'table-cell', 'important');
                    cell.style.setProperty('position', 'static', 'important');
                    cell.style.setProperty('transform', 'none', 'important');
                    cell.style.setProperty('vertical-align', 'middle', 'important');
                    cell.style.setProperty('white-space', 'nowrap', 'important');
                    cell.style.setProperty('text-align', idx === 0 ? 'left' : 'center', 'important');
                    if (isHeader) {
                        cell.style.setProperty('font-size', '13px', 'important');
                        cell.style.setProperty('font-weight', '600', 'important');
                    } else if (idx > 0 && idx !== rowEl.children.length - 2) {
                        cell.style.setProperty('font-size', '14px', 'important');
                        cell.style.setProperty('font-weight', '700', 'important');
                    }
                });
                return;
            }
            rowEl.style.setProperty('display', 'grid', 'important');"""

assert old_fmt in code, "找不到 formatGridRow"
code = code.replace(old_fmt, new_fmt, 1)

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已修復當沖原生 <table> 表頭被 grid 壓縮進第 1 欄的問題！")
