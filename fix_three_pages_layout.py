with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

# 1. 更新前兩頁 CSS 規則：所有欄位標題（除了第1欄排名/標的）全部置中、限價參考（第6欄）內容與標題全面置中
old_css_marker = "if (!document.getElementById('swing-parity-style')) {"
end_css_marker = "document.head.appendChild(st);\n        }"
s_css = code.find(old_css_marker)
e_css = code.find(end_css_marker) + len(end_css_marker)
assert s_css != -1 and e_css > s_css, "找不到 swing-parity-style 區塊"

new_css_block = """if (!document.getElementById('swing-parity-style')) {
            const st = document.createElement('style');
            st.id = 'swing-parity-style';
            st.textContent = `
                /* 全站三頁表格統一滿版與表頭置中規則 */
                table {
                    width: 100% !important;
                    border-collapse: collapse !important;
                }
                table thead {
                    display: table-header-group !important;
                    width: 100% !important;
                }
                table thead tr {
                    display: table-row !important;
                    width: 100% !important;
                }
                table th {
                    display: table-cell !important;
                    white-space: nowrap !important;
                    text-align: center !important;
                    vertical-align: middle !important;
                }
                table th:first-child {
                    text-align: left !important;
                }
                table td {
                    vertical-align: middle !important;
                }
                /* 前兩頁：第1欄（排名/標的）確保底部兩個標籤永遠並排不折行 */
                table:not(#daytrade-tab-panel table) td:nth-child(1) {
                    min-width: 225px !important;
                    white-space: nowrap !important;
                }
                /* 前兩頁：第3欄（信心總分）、第4欄（雙RSI）、第7欄（檢核圖表）單行不折行 */
                table:not(#daytrade-tab-panel table) td:nth-child(3),
                table:not(#daytrade-tab-panel table) td:nth-child(4),
                table:not(#daytrade-tab-panel table) td:last-child {
                    white-space: nowrap !important;
                }
                /* 前兩頁：第6欄（Tick 對齊限價參考）標題與內容全面置中、固定等寬 */
                table:not(#daytrade-tab-panel table) th:nth-child(6),
                table:not(#daytrade-tab-panel table) td:nth-child(6) {
                    min-width: 265px !important;
                    text-align: center !important;
                }
                /* 盤前當沖表格：強制 thead 與 tbody 同步寬度，消除標題左側重疊 */
                #daytrade-tab-panel table th,
                #daytrade-tab-panel table td {
                    display: table-cell !important;
                    position: static !important;
                    transform: none !important;
                }
            `;
            document.head.appendChild(st);
        }"""

code = code[:s_css] + new_css_block + code[e_css:]

# 2. 在前兩頁的限價參考（第6欄）中，自動把「買限」排在第一列，把「+5% / -3.5% / +8% / +10% / -4.5%」排在第二列並置中對齊
old_limit_end = 'tr.dataset.limitRecalculated = "1";'
two_row_pills_js = """tr.dataset.limitRecalculated = "1";
                            const limitTd = tr.children[5];
                            if (limitTd && !limitTd.dataset.twoRowFormatted) {
                                const pills = Array.from(limitTd.querySelectorAll('span, div')).filter(
                                    el => el.children.length === 0 && (el.textContent.includes('買限') || /^[+-]\\d+(?:\\.\\d+)?%/.test((el.textContent || '').trim()))
                                );
                                if (pills.length >= 2) {
                                    const buyPill = pills.find(p => p.textContent.includes('買限'));
                                    const targetPills = pills.filter(p => p !== buyPill);
                                    const wrapper = document.createElement('div');
                                    wrapper.style.cssText = 'display:flex;flex-direction:column;align-items:center;justify-content:center;gap:5px;';
                                    if (buyPill) {
                                        const row1 = document.createElement('div');
                                        row1.style.cssText = 'display:flex;justify-content:center;';
                                        row1.appendChild(buyPill);
                                        wrapper.appendChild(row1);
                                    }
                                    if (targetPills.length > 0) {
                                        const row2 = document.createElement('div');
                                        row2.style.cssText = 'display:flex;justify-content:center;align-items:center;gap:6px;flex-wrap:nowrap;';
                                        targetPills.forEach(p => row2.appendChild(p));
                                        wrapper.appendChild(row2);
                                    }
                                    limitTd.innerHTML = '';
                                    limitTd.appendChild(wrapper);
                                    limitTd.dataset.twoRowFormatted = "1";
                                }
                            }"""

assert old_limit_end in code, "找不到 limitRecalculated 標記"
code = code.replace(old_limit_end, two_row_pills_js, 1)

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已更新：1) 前兩頁限價參考改為上下兩列置中；2) 三頁所有欄位標題全面置中；3) 修復當沖標題重疊！")
