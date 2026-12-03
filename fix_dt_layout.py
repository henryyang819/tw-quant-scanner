with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

# 1. 修正按鈕樣式不折行，並將 dtPanel 插入到外層橫向 Flex 容器的「正後方」（與波段表格同層級）
old_insert = """        const dtBtn = sprintBtn.cloneNode(true);
        dtBtn.id = 'daytrade-nav-btn';
        dtBtn.textContent = '⚡ 盤前當沖';
        dtBtn.removeAttribute('onclick');
        dtBtn.className = siblingBtns[siblingBtns.length - 1].className.replace(/active|selected|bg-sky-500|bg-blue-500/gi, '').trim();
        dtBtn.style.backgroundColor = 'transparent';
        dtBtn.style.color = '#cbd5e1';
        tabGroup.appendChild(dtBtn);

        let container = tabGroup.parentElement;
        let contentSiblings = [];
        while (container && container !== document.body) {
            const blocks = Array.from(container.children).filter(el => el !== tabGroup && !el.contains(tabGroup) && el.offsetHeight > 40);
            if (blocks.length >= 1) {
                contentSiblings = blocks;
                break;
            }
            container = container.parentElement;
        }

        const dtPanel = document.createElement('div');
        dtPanel.id = 'daytrade-tab-panel';
        dtPanel.style.display = 'none';
        dtPanel.style.marginTop = '18px';
        dtPanel.innerHTML = DT_PANEL_HTML;

        if (contentSiblings.length > 0) {
            const lastBlock = contentSiblings[contentSiblings.length - 1];
            lastBlock.parentElement.insertBefore(dtPanel, lastBlock.nextSibling);
        } else {
            tabGroup.parentElement.appendChild(dtPanel);
        }"""

new_insert = """        siblingBtns.forEach(b => { b.style.whiteSpace = 'nowrap'; });
        const dtBtn = sprintBtn.cloneNode(true);
        dtBtn.id = 'daytrade-nav-btn';
        dtBtn.textContent = '⚡ 盤前當沖';
        dtBtn.removeAttribute('onclick');
        dtBtn.className = siblingBtns[siblingBtns.length - 1].className.replace(/active|selected|bg-sky-500|bg-blue-500/gi, '').trim();
        dtBtn.style.backgroundColor = 'transparent';
        dtBtn.style.color = '#cbd5e1';
        dtBtn.style.whiteSpace = 'nowrap';
        tabGroup.appendChild(dtBtn);

        // 尋找波段主表格的外層容器，將 dtPanel 放在它的正旁邊（同層級滿版寬度），徹底脫離頂部水平 Flex 列
        const swingTable = Array.from(document.querySelectorAll('table')).find(t => !t.closest('#daytrade-tab-panel'));
        let targetMountParent = null;
        let targetRefNode = null;
        let contentSiblings = [];

        if (swingTable) {
            let block = swingTable;
            while (block.parentElement && block.parentElement !== document.body && !block.parentElement.contains(tabGroup)) {
                block = block.parentElement;
            }
            targetMountParent = block.parentElement;
            targetRefNode = block;
            contentSiblings = [block];
        } else {
            let headerRow = tabGroup;
            while (headerRow.parentElement && headerRow.parentElement !== document.body) {
                const st = window.getComputedStyle(headerRow.parentElement);
                if (st.display.includes('flex') && st.flexDirection !== 'column') {
                    headerRow = headerRow.parentElement;
                } else {
                    break;
                }
            }
            targetMountParent = headerRow.parentElement || document.body;
            targetRefNode = headerRow;
        }

        const dtPanel = document.createElement('div');
        dtPanel.id = 'daytrade-tab-panel';
        dtPanel.style.display = 'none';
        dtPanel.style.width = '100%';
        dtPanel.style.marginTop = '18px';
        dtPanel.innerHTML = DT_PANEL_HTML;

        if (targetMountParent && targetRefNode && targetRefNode.nextSibling) {
            targetMountParent.insertBefore(dtPanel, targetRefNode.nextSibling);
        } else if (targetMountParent) {
            targetMountParent.appendChild(dtPanel);
        } else {
            document.body.appendChild(dtPanel);
        }"""

assert old_insert in code, "未找到插入區塊"
code = code.replace(old_insert, new_insert)

# 2. 確保膠囊列在桌面版保持水平並排不折行
code = code.replace(
    'display:flex;align-items:center;gap:6px;flex-wrap:wrap;',
    'display:flex;align-items:center;gap:6px;flex-wrap:nowrap;'
)

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)
print("✅ 已將當沖面板移至滿版主區塊同層級，並修正按鈕與膠囊水平排列！")
