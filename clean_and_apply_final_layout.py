with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

# 1. 移除先前注入的 swing-parity-style（避免舊規則干擾）
s_old = code.find("if (!document.getElementById('swing-parity-style')) {")
if s_old != -1:
    e_old = code.find("document.head.appendChild(st);\n        }", s_old)
    if e_old != -1:
        code = code[:s_old] + code[e_old + len("document.head.appendChild(st);\n        }"):]

# 2. 在 apply_all_ui.py 最尾端（</body> 之前）注入獨立、最高優先級的最終排版修正腳本
final_clean_script = """
<script id="final-three-tabs-layout-fix">
(function() {
    // 注入最高優先級 CSS：統一三頁表頭置中、防止前兩頁折行
    if (!document.getElementById('clean-3tabs-css')) {
        const st = document.createElement('style');
        st.id = 'clean-3tabs-css';
        st.textContent = `
            table th {
                text-align: center !important;
                white-space: nowrap !important;
                vertical-align: middle !important;
            }
            table th:first-child {
                text-align: left !important;
            }
            table td {
                vertical-align: middle !important;
            }
            table td:nth-child(1) {
                min-width: 225px !important;
                white-space: nowrap !important;
            }
            table td:nth-child(3),
            table td:nth-child(4),
            table td:last-child {
                white-space: nowrap !important;
            }
            table th:nth-child(6),
            table td:nth-child(6) {
                min-width: 250px !important;
                text-align: center !important;
            }
        `;
        document.head.appendChild(st);
    }

    function applyCleanLayout() {
        // (A) 前兩頁（<table>）：將第 6 欄「限價參考」拆成兩列（第1列買限、第2列所有停利停損）並置中
        document.querySelectorAll('table').forEach(tbl => {
            const theadThs = tbl.querySelectorAll('thead th');
            theadThs.forEach((th, idx) => {
                th.style.setProperty('text-align', idx === 0 ? 'left' : 'center', 'important');
            });

            tbl.querySelectorAll('tbody tr').forEach(tr => {
                const limitTd = tr.children[5];
                if (!limitTd || limitTd.dataset.splitTwoRows === '1') return;

                // 找出所有最內層包含「買限」或「+/-百分比」的膠囊元素
                const leafPills = Array.from(limitTd.querySelectorAll('span, div')).filter(el => {
                    if (el.children.length > 0) return false;
                    const t = (el.textContent || '').trim();
                    return t.includes('買限') || /^[+-]\\d+(?:\\.\\d+)?%/.test(t);
                });

                if (leafPills.length >= 2) {
                    const buyPill = leafPills.find(p => p.textContent.includes('買限'));
                    const otherPills = leafPills.filter(p => p !== buyPill);

                    const box = document.createElement('div');
                    box.style.cssText = 'display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;width:100%;';

                    if (buyPill) {
                        const r1 = document.createElement('div');
                        r1.style.cssText = 'display:flex;justify-content:center;align-items:center;';
                        r1.appendChild(buyPill);
                        box.appendChild(r1);
                    }
                    if (otherPills.length > 0) {
                        const r2 = document.createElement('div');
                        r2.style.cssText = 'display:flex;justify-content:center;align-items:center;gap:6px;flex-wrap:nowrap;';
                        otherPills.forEach(p => r2.appendChild(p));
                        box.appendChild(r2);
                    }

                    limitTd.innerHTML = '';
                    limitTd.appendChild(box);
                    limitTd.style.textAlign = 'center';
                    limitTd.dataset.splitTwoRows = '1';
                }
            });
        });

        // (B) 第三頁（「⚡ 盤前當沖」DIV Grid）：徹底修正表頭全部疊在左上角的問題，並與資料列 7 欄置中對齊
        const allDivs = Array.from(document.querySelectorAll('div, header'));
        const dtHeader = allDivs.find(el =>
            el.children.length >= 6 &&
            el.children.length <= 7 &&
            el.textContent.includes('昨收價') &&
            el.textContent.includes('昨低防守') &&
            !el.textContent.includes('突破')
        );

        const dtRows = allDivs.filter(el =>
            (el.children.length === 6 || el.children.length === 7) &&
            el.textContent.includes('量比') &&
            el.textContent.includes('突破') &&
            !el.textContent.includes('昨收價')
        );

        // 若表頭有 7 欄（含當沖信心值）用 7 欄比例，若為 6 欄則用 6 欄比例，確保表頭與資料列欄數完全一致
        const colCount = dtRows.length > 0 ? dtRows[0].children.length : (dtHeader ? dtHeader.children.length : 7);
        const gridTemplate = colCount === 7
            ? '225px 80px 96px 145px 110px 1fr 80px'
            : '235px 85px 155px 115px 1fr 85px';

        const formatGridRow = (rowEl, isHeader) => {
            if (!rowEl) return;
            rowEl.style.setProperty('display', 'grid', 'important');
            rowEl.style.setProperty('grid-template-columns', gridTemplate, 'important');
            rowEl.style.setProperty('column-gap', '10px', 'important');
            rowEl.style.setProperty('align-items', 'center', 'important');
            rowEl.style.setProperty('width', '100%', 'important');
            rowEl.style.setProperty('padding-left', '20px', 'important');
            rowEl.style.setProperty('padding-right', '20px', 'important');
            rowEl.style.setProperty('box-sizing', 'border-box', 'important');
            rowEl.style.setProperty('position', 'relative', 'important');

            Array.from(rowEl.children).forEach((cell, idx) => {
                cell.style.setProperty('position', 'static', 'important');
                cell.style.setProperty('transform', 'none', 'important');
                cell.style.setProperty('min-width', '0', 'important');
                cell.style.setProperty('white-space', 'nowrap', 'important');
                if (idx === 0) {
                    cell.style.setProperty('text-align', 'left', 'important');
                    cell.style.setProperty('justify-content', 'flex-start', 'important');
                } else {
                    cell.style.setProperty('text-align', 'center', 'important');
                    cell.style.setProperty('justify-content', 'center', 'important');
                    if (!isHeader) {
                        cell.style.setProperty('display', 'flex', 'important');
                        cell.style.setProperty('flex-direction', 'column', 'important');
                        cell.style.setProperty('align-items', 'center', 'important');
                    }
                }
            });
        };

        if (dtHeader) formatGridRow(dtHeader, true);
        dtRows.forEach(r => formatGridRow(r, false));
    }

    // 載入後立即執行，並在切換頁籤點擊時延遲 80ms 自動補跑
    applyCleanLayout();
    setTimeout(applyCleanLayout, 150);
    setTimeout(applyCleanLayout, 500);
    document.addEventListener('click', () => {
        setTimeout(applyCleanLayout, 50);
        setTimeout(applyCleanLayout, 200);
    });
})();
</script>
"""

if "final-three-tabs-layout-fix" not in code:
    # 插入在 apply_all_ui.py 寫入 html 的位置之前
    target_replace = 'html = html.replace("</body>", JS_INJECT + "\\n</body>")'
    if target_replace in code:
        code = code.replace(target_replace, 'html = html.replace("</body>", JS_INJECT + """' + final_clean_script + '""" + "\\n</body>")', 1)
    else:
        # 若格式不同則直接附加在 JS_INJECT 結尾
        end_script = "</script>"
        last_idx = code.rfind(end_script)
        assert last_idx != -1, "找不到 </script>"
        code = code[:last_idx + len(end_script)] + final_clean_script + code[last_idx + len(end_script):]

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已成功寫入最高優先級三頁統一排版腳本！")
