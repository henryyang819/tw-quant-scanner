with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

start_idx = code.find("// (B) 第三頁（「⚡ 盤前當沖」DIV Grid）")
end_idx = code.find("// 載入後立即執行", start_idx)
assert start_idx != -1 and end_idx != -1, "找不到目標區塊"

clean_dt_block = """// (B) 第三頁（「⚡ 盤前當沖」DIV Grid）：精準抓取表頭與資料列，套用完全一致的 6 欄 Grid 並將限價參考拆為上下兩列
        const allNodes = Array.from(document.querySelectorAll('div, header, tr'));

        // 找出每一列資料（包含「量比」與「突破」且不包含「昨收價」表頭字樣）
        const dtRows = allNodes.filter(el =>
            (el.children.length === 6 || el.children.length === 7) &&
            el.textContent.includes('量比') &&
            el.textContent.includes('突破') &&
            !el.textContent.includes('昨收價')
        );

        // 直接從第一列資料的上方兄弟節點或同區容器找出真正的表頭列
        let dtHeader = null;
        if (dtRows.length > 0) {
            const listParent = dtRows[0].parentElement;
            if (listParent) {
                dtHeader = Array.from(listParent.children).find(
                    el => el !== dtRows[0] && el.textContent.includes('昨收價') && el.textContent.includes('昨低防守')
                ) || (listParent.previousElementSibling && listParent.previousElementSibling.textContent.includes('昨收價')
                    ? listParent.previousElementSibling : null);
            }
        }
        if (!dtHeader) {
            dtHeader = allNodes.find(el =>
                el.children.length >= 6 &&
                el.children.length <= 7 &&
                el.textContent.includes('昨收價') &&
                el.textContent.includes('昨低防守') &&
                !el.textContent.includes('突破')
            );
        }

        const colCount = dtRows.length > 0 ? dtRows[0].children.length : (dtHeader ? dtHeader.children.length : 6);
        const gridTemplate = colCount === 7
            ? '23% 8% 9% 14% 11% 26% 9%'
            : '24% 9% 16% 12% 29% 10%';

        const formatGridRow = (rowEl, isHeader) => {
            if (!rowEl) return;
            rowEl.style.setProperty('display', 'grid', 'important');
            rowEl.style.setProperty('grid-template-columns', gridTemplate, 'important');
            rowEl.style.setProperty('column-gap', '0px', 'important');
            rowEl.style.setProperty('align-items', 'center', 'important');
            rowEl.style.setProperty('width', '100%', 'important');
            rowEl.style.setProperty('min-width', '100%', 'important');
            rowEl.style.setProperty('padding-left', '20px', 'important');
            rowEl.style.setProperty('padding-right', '20px', 'important');
            rowEl.style.setProperty('box-sizing', 'border-box', 'important');
            rowEl.style.setProperty('position', 'relative', 'important');

            Array.from(rowEl.children).forEach((cell, idx) => {
                cell.style.setProperty('position', 'static', 'important');
                cell.style.setProperty('transform', 'none', 'important');
                cell.style.setProperty('left', 'auto', 'important');
                cell.style.setProperty('top', 'auto', 'important');
                cell.style.setProperty('width', 'auto', 'important');
                cell.style.setProperty('min-width', '0', 'important');
                cell.style.setProperty('overflow', 'hidden', 'important');
                cell.style.setProperty('white-space', 'nowrap', 'important');

                if (isHeader) {
                    cell.style.setProperty('display', 'block', 'important');
                    cell.style.setProperty('font-size', '13px', 'important');
                    cell.style.setProperty('font-weight', '600', 'important');
                    cell.style.setProperty('text-align', idx === 0 ? 'left' : 'center', 'important');
                } else {
                    if (idx === 0) {
                        cell.style.setProperty('text-align', 'left', 'important');
                        cell.style.setProperty('justify-content', 'flex-start', 'important');
                    } else {
                        cell.style.setProperty('display', 'flex', 'important');
                        cell.style.setProperty('flex-direction', 'column', 'important');
                        cell.style.setProperty('align-items', 'center', 'important');
                        cell.style.setProperty('justify-content', 'center', 'important');
                        cell.style.setProperty('text-align', 'center', 'important');
                    }
                    if (idx > 0 && idx !== rowEl.children.length - 2) {
                        cell.style.setProperty('font-size', '14px', 'important');
                        cell.style.setProperty('font-weight', '700', 'important');
                    }
                }
            });
        };

        if (dtHeader) formatGridRow(dtHeader, true);

        dtRows.forEach(r => {
            // 將倒數第 2 欄（Tick 對齊當沖限價參考）精簡文字並拆成上下兩列，徹底防止溢出撞到最右欄「昨低防守」
            const pillCol = r.children[r.children.length - 2];
            if (pillCol && pillCol.dataset.dtTwoRows !== '1') {
                const leafPills = Array.from(pillCol.querySelectorAll('span, div')).filter(el => {
                    if (el.children.length > 0) return false;
                    const t = (el.textContent || '').trim();
                    return t.includes('突破') || t.includes('停利') || t.includes('停損') || /^[+-]\\d/.test(t);
                });

                if (leafPills.length >= 2) {
                    leafPills.forEach(p => {
                        let txt = (p.textContent || '').trim();
                        txt = txt.replace('停利 +3.0%(含稅費)', '+3%');
                        txt = txt.replace('停損 -1.5%', '-1.5%');
                        p.textContent = txt;
                        p.style.setProperty('font-size', '12px', 'important');
                        p.style.setProperty('font-weight', '700', 'important');
                        p.style.setProperty('white-space', 'nowrap', 'important');
                    });

                    const entryPill = leafPills.find(p => p.textContent.includes('突破'));
                    const exitPills = leafPills.filter(p => p !== entryPill);

                    const wrap = document.createElement('div');
                    wrap.style.cssText = 'display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;width:100%;';

                    if (entryPill) {
                        const topRow = document.createElement('div');
                        topRow.style.cssText = 'display:flex;justify-content:center;align-items:center;';
                        topRow.appendChild(entryPill);
                        wrap.appendChild(topRow);
                    }
                    if (exitPills.length > 0) {
                        const botRow = document.createElement('div');
                        botRow.style.cssText = 'display:flex;justify-content:center;align-items:center;gap:6px;flex-wrap:nowrap;';
                        exitPills.forEach(p => botRow.appendChild(p));
                        wrap.appendChild(botRow);
                    }

                    pillCol.innerHTML = '';
                    pillCol.appendChild(wrap);
                    pillCol.dataset.dtTwoRows = '1';
                }
            }
            formatGridRow(r, false);
        });
    }

    """

code = code[:start_idx] + clean_dt_block + code[end_idx:]
with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已修復當沖表頭左上角重疊，並將限價參考拆為上下兩列消除最右欄重疊！")
