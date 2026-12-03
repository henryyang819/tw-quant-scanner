with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

old_tail = """            dropped.forEach(x => { x.tr.style.display = 'none'; });
            kept.forEach((tr, idx) => {
                tr.style.display = '';
                renumberFirstCell(tr.querySelector('td'), idx + 1);
            });"""

new_tail = """            dropped.forEach(x => { x.tr.style.display = 'none'; });
            kept.sort((a, b) => {
                const getSc = (rowEl) => {
                    const tds = rowEl.querySelectorAll('td');
                    if (tds.length >= 3) {
                        const m = (tds[2].textContent || '').trim().match(/(\\d+)/);
                        if (m) return parseInt(m[1], 10);
                    }
                    return 0;
                };
                return getSc(b) - getSc(a);
            });
            kept.forEach((tr, idx) => {
                tr.style.display = '';
                tbody.appendChild(tr);
                renumberFirstCell(tr.querySelector('td'), idx + 1);
            });"""

assert old_tail in code, "找不到 enhanceSwingTables 結尾片段"
code = code.replace(old_tail, new_tail, 1)

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已直接修正 enhanceSwingTables() 內部的 kept 排序與 renumberFirstCell 連續編號！")
