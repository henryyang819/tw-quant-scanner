with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

target = "function enhanceSwingTables() {"
parity_css_inject = """function enhanceSwingTables() {
        if (!document.getElementById('swing-parity-style')) {
            const st = document.createElement('style');
            st.id = 'swing-parity-style';
            st.textContent = `
                table:not(#daytrade-tab-panel table) {
                    table-layout: auto !important;
                    width: 100% !important;
                }
                table:not(#daytrade-tab-panel table) th {
                    white-space: nowrap !important;
                }
                table:not(#daytrade-tab-panel table) td {
                    vertical-align: middle !important;
                }
                /* 第1欄（排名/標的）：確保底部兩個策略標籤永遠並排不折行 */
                table:not(#daytrade-tab-panel table) td:nth-child(1) {
                    min-width: 225px !important;
                    white-space: nowrap !important;
                }
                /* 第3欄（信心總分）、第4欄（雙RSI）、第7欄（檢核圖表）：強制單行不折行 */
                table:not(#daytrade-tab-panel table) td:nth-child(3),
                table:not(#daytrade-tab-panel table) td:nth-child(4),
                table:not(#daytrade-tab-panel table) td:last-child {
                    white-space: nowrap !important;
                }
                /* 第6欄（Tick 對齊限價參考）：固定足夠容納 4 顆膠囊的統一寬度，避免影響其他欄位 */
                table:not(#daytrade-tab-panel table) th:nth-child(6),
                table:not(#daytrade-tab-panel table) td:nth-child(6) {
                    min-width: 345px !important;
                    white-space: nowrap !important;
                }
            `;
            document.head.appendChild(st);
        }"""

assert target in code, "找不到 enhanceSwingTables()"
code = code.replace(target, parity_css_inject, 1)

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已注入前兩頁統一單行防折行與等寬 CSS 規則！")
