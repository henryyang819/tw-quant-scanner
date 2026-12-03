with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

old_grid = "const gridCols7 = '215px 76px 96px 150px 105px minmax(295px, 1fr) 72px';"
new_grid = "const gridCols7 = '235px 80px 96px 148px 105px minmax(215px, 1fr) 72px';"
assert old_grid in code, "找不到舊欄寬設定"
code = code.replace(old_grid, new_grid, 1)

# 讓第 6 欄（索引 5：Tick 對齊當沖限價參考）的三個膠囊自動換成上下兩排（上排突破、下排停利+停損），縮減橫向佔寬
stack_pills_snippet = """                            if (!isHeader) {
                                cell.style.display = 'flex';
                                cell.style.flexDirection = 'column';
                                cell.style.alignItems = 'center';
                                if (idx === 5) {
                                    const innerBox = cell.firstElementChild || cell;
                                    innerBox.style.display = 'flex';
                                    innerBox.style.flexWrap = 'wrap';
                                    innerBox.style.justifyContent = 'center';
                                    innerBox.style.gap = '5px';
                                    innerBox.style.maxWidth = '230px';
                                }
                            }"""

old_cell_block = """                            if (!isHeader) {
                                cell.style.display = 'flex';
                                cell.style.flexDirection = 'column';
                                cell.style.alignItems = 'center';
                            }"""

assert old_cell_block in code, "找不到舊 cell 樣式區塊"
code = code.replace(old_cell_block, stack_pills_snippet, 1)

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已將紅利綠損三膠囊改為上下兩列，並放寬第 1 欄徹底消除重疊！")
