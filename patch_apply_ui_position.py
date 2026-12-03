with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

start_fn = code.find("    function setupDaytradeTab() {")
end_fn = code.find("    function enhanceSwingTables() {")
assert start_fn != -1 and end_fn != -1, "未找到 setupDaytradeTab"

new_setup_fn = """    function setupDaytradeTab() {
        if (document.getElementById('daytrade-nav-btn')) return;
        const btns = Array.from(document.querySelectorAll('button, a, div[role="tab"], li, div'));
        const sprintBtn = btns.find(el => {
            const txt = (el.textContent || "").trim();
            return txt.includes('強勢衝刺') && txt.length <= 20 && el.parentElement && el.parentElement.children.length >= 2;
        });
        if (!sprintBtn) return;

        const tabGroup = sprintBtn.parentElement;
        tabGroup.style.display = 'inline-flex';
        tabGroup.style.flexWrap = 'nowrap';
        tabGroup.style.alignItems = 'center';
        tabGroup.style.flexShrink = '0';

        const siblingBtns = Array.from(tabGroup.children).filter(el => (el.textContent || "").trim().length > 0);
        if (siblingBtns.length < 2) return;
        siblingBtns.forEach(b => {
            b.style.whiteSpace = 'nowrap';
            b.style.flexShrink = '0';
        });

        const dtBtn = sprintBtn.cloneNode(true);
        dtBtn.id = 'daytrade-nav-btn';
        dtBtn.textContent = '⚡ 盤前當沖';
        dtBtn.removeAttribute('onclick');
        dtBtn.className = siblingBtns[siblingBtns.length - 1].className.replace(/active|selected|bg-sky-500|bg-blue-500/gi, '').trim();
        dtBtn.style.backgroundColor = 'transparent';
        dtBtn.style.color = '#cbd5e1';
        dtBtn.style.whiteSpace = 'nowrap';
        dtBtn.style.flexShrink = '0';
        tabGroup.appendChild(dtBtn);

        // 找到包含 tabGroup 的最外層橫向控制列，將 dtPanel 插入在該橫向列「外面正下方」，與波段主表格完全同層級
        let headerBar = tabGroup;
        while (headerBar.parentElement && headerBar.parentElement !== document.body) {
            const parent = headerBar.parentElement;
            const hasTableInside = parent.querySelector('table') !== null;
            if (hasTableInside) {
                break;
            }
            headerBar = parent;
        }

        const dtPanel = document.createElement('div');
        dtPanel.id = 'daytrade-tab-panel';
        dtPanel.style.display = 'none';
        dtPanel.style.width = '100%';
        dtPanel.style.clear = 'both';
        dtPanel.style.marginTop = '18px';
        dtPanel.innerHTML = DT_PANEL_HTML;

        if (headerBar.parentElement) {
            headerBar.parentElement.insertBefore(dtPanel, headerBar.nextSibling);
        } else {
            document.body.appendChild(dtPanel);
        }

        const activeBg = window.getComputedStyle(siblingBtns[0]).backgroundColor;
        const activeColor = window.getComputedStyle(siblingBtns[0]).color;

        dtBtn.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            siblingBtns.forEach(b => {
                b.style.backgroundColor = 'transparent';
                b.style.color = '#cbd5e1';
            });
            dtBtn.style.backgroundColor = activeBg && activeBg !== 'rgba(0, 0, 0, 0)' ? activeBg : '#0284c7';
            dtBtn.style.color = activeColor || '#ffffff';

            // 隱藏波段主表格及其外層卡片容器
            document.querySelectorAll('table').forEach(tbl => {
                if (!tbl.closest('#daytrade-tab-panel')) {
                    let card = tbl;
                    while (card.parentElement && card.parentElement !== dtPanel.parentElement && !card.parentElement.contains(tabGroup)) {
                        card = card.parentElement;
                    }
                    card.dataset.prevDisplay = card.style.display || '';
                    card.style.display = 'none';
                }
            });
            dtPanel.style.display = 'block';
        });

        siblingBtns.forEach(b => {
            b.addEventListener('click', function() {
                dtPanel.style.display = 'none';
                dtBtn.style.backgroundColor = 'transparent';
                dtBtn.style.color = '#cbd5e1';
                b.style.backgroundColor = '';
                b.style.color = '';
                document.querySelectorAll('table').forEach(tbl => {
                    if (!tbl.closest('#daytrade-tab-panel')) {
                        let card = tbl;
                        while (card.parentElement && card.parentElement !== dtPanel.parentElement && !card.parentElement.contains(tabGroup)) {
                            card = card.parentElement;
                        }
                        card.style.display = card.dataset.prevDisplay || '';
                    }
                });
            }, true);
        });
    }

"""

code = code[:start_fn] + new_setup_fn + code[end_fn:]
code = code.replace('flex-wrap:wrap;', 'flex-wrap:nowrap;')

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)
print("✅ 已修正 apply_all_ui.py 面板掛載層級與按鈕不換行樣式！")
