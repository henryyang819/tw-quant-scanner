with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

old_css_start = "if (!document.getElementById('clean-3tabs-css')) {"
old_css_end = "document.head.appendChild(st);\n    }"
s = code.find(old_css_start)
e = code.find(old_css_end) + len(old_css_end)
assert s != -1 and e > s, "找不到 clean-3tabs-css 區塊"

responsive_css = """if (!document.getElementById('clean-3tabs-css')) {
        const st = document.createElement('style');
        st.id = 'clean-3tabs-css';
        st.textContent = `
            /* 全螢幕通用：表頭置中與垂直置中 */
            table {
                border-collapse: collapse !important;
            }
            table thead {
                display: table-header-group !important;
            }
            table thead tr,
            table tbody tr {
                display: table-row !important;
            }
            table th, table td {
                display: table-cell !important;
                vertical-align: middle !important;
                white-space: nowrap !important;
            }
            table th {
                text-align: center !important;
                font-size: 13px !important;
                font-weight: 600 !important;
                color: #94a3b8 !important;
                padding: 14px 10px !important;
            }
            table th:first-child, table td:first-child {
                text-align: left !important;
                padding-left: 16px !important;
            }
            table th:last-child, table td:last-child {
                padding-right: 16px !important;
            }

            /* 桌機版（>= 960px）：鎖定三頁 100% 滿版與固定等寬比例 */
            @media (min-width: 960px) {
                table {
                    table-layout: fixed !important;
                    width: 100% !important;
                }
                table:not(#daytrade-tab-panel table) th:nth-child(1), table:not(#daytrade-tab-panel table) td:nth-child(1) { width: 23% !important; }
                table:not(#daytrade-tab-panel table) th:nth-child(2), table:not(#daytrade-tab-panel table) td:nth-child(2) { width: 8% !important; text-align: center !important; }
                table:not(#daytrade-tab-panel table) th:nth-child(3), table:not(#daytrade-tab-panel table) td:nth-child(3) { width: 9% !important; text-align: center !important; }
                table:not(#daytrade-tab-panel table) th:nth-child(4), table:not(#daytrade-tab-panel table) td:nth-child(4) { width: 11% !important; text-align: center !important; }
                table:not(#daytrade-tab-panel table) th:nth-child(5), table:not(#daytrade-tab-panel table) td:nth-child(5) { width: 14% !important; text-align: center !important; }
                table:not(#daytrade-tab-panel table) th:nth-child(6), table:not(#daytrade-tab-panel table) td:nth-child(6) { width: 26% !important; text-align: center !important; }
                table:not(#daytrade-tab-panel table) th:nth-child(7), table:not(#daytrade-tab-panel table) td:nth-child(7) { width: 9% !important; text-align: center !important; }

                #daytrade-tab-panel table th:nth-child(1), #daytrade-tab-panel table td:nth-child(1) { width: 23% !important; }
                #daytrade-tab-panel table th:nth-child(2), #daytrade-tab-panel table td:nth-child(2) { width: 8% !important; text-align: center !important; }
                #daytrade-tab-panel table th:nth-child(3), #daytrade-tab-panel table td:nth-child(3) { width: 9% !important; text-align: center !important; }
                #daytrade-tab-panel table th:nth-child(4), #daytrade-tab-panel table td:nth-child(4) { width: 14% !important; text-align: center !important; }
                #daytrade-tab-panel table th:nth-child(5), #daytrade-tab-panel table td:nth-child(5) { width: 11% !important; text-align: center !important; }
                #daytrade-tab-panel table th:nth-child(6), #daytrade-tab-panel table td:nth-child(6) { width: 26% !important; text-align: center !important; }
                #daytrade-tab-panel table th:nth-child(7), #daytrade-tab-panel table td:nth-child(7) { width: 9% !important; text-align: center !important; }
            }

            /* 手機與窄螢幕版（< 960px）：解除 fixed 擠壓，維持完整欄位寬度並開啟流暢橫向滑動 */
            @media (max-width: 959px) {
                table {
                    table-layout: auto !important;
                    width: max-content !important;
                    min-width: 920px !important;
                }
                table th, table td {
                    padding: 12px 12px !important;
                }
                table td:nth-child(1) {
                    min-width: 215px !important;
                }
                table td:nth-child(6) {
                    min-width: 230px !important;
                }
            }

            /* 統一三頁數值與膠囊字體大小 */
            table td:nth-child(2),
            table td:nth-child(4),
            table td:nth-child(5),
            #daytrade-tab-panel table td:nth-child(7) {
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

code = code[:s] + responsive_css + code[e:]

# 同步確保在手機寬度下，所有 table 的父層容器都開啟 overflow-x: auto，讓手指可以左右平滑滑動表格
old_enforce = "function enforceUnifiedTables() {"
new_enforce = """function enforceUnifiedTables() {
        document.querySelectorAll('table').forEach(tbl => {
            if (tbl.parentElement) {
                tbl.parentElement.style.setProperty('overflow-x', 'auto', 'important');
                tbl.parentElement.style.setProperty('-webkit-overflow-scrolling', 'touch', 'important');
            }
        });"""

assert old_enforce in code, "找不到 enforceUnifiedTables"
code = code.replace(old_enforce, new_enforce, 1)

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已將 fixed 等寬限制在桌機版，並為手機版設定流暢橫向滑動與防擠壓寬度！")
