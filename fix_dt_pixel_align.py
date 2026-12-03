with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

old_grid = "const gridCols7 = '1.45fr 0.65fr 0.85fr 1.05fr 0.85fr 2.25fr 0.65fr';"
new_grid = """const gridCols7 = '175px 78px 102px 135px 105px minmax(310px, 1fr) 76px';
                const applyRowAlign = (rEl, isHeader) => {
                    rEl.style.display = 'grid';
                    rEl.style.gridTemplateColumns = gridCols7;
                    rEl.style.columnGap = '8px';
                    rEl.style.alignItems = 'center';
                    rEl.style.paddingLeft = '18px';
                    rEl.style.paddingRight = '18px';
                    rEl.style.boxSizing = 'border-box';
                    Array.from(rEl.children).forEach((cell, idx) => {
                        cell.style.minWidth = '0';
                        if (idx === 0) {
                            cell.style.textAlign = 'left';
                            cell.style.justifyContent = 'flex-start';
                        } else {
                            cell.style.textAlign = 'center';
                            cell.style.justifyContent = 'center';
                            if (!isHeader) {
                                cell.style.display = 'flex';
                                cell.style.flexDirection = 'column';
                                cell.style.alignItems = 'center';
                            }
                        }
                    });
                };"""

assert old_grid in code, "找不到 gridCols7"
code = code.replace(old_grid, new_grid, 1)

# 讓表頭列與每一列資料都呼叫 applyRowAlign 統一樣式
code = code.replace(
    "headerRow.style.display = 'grid';\n                headerRow.style.gridTemplateColumns = gridCols7;\n                headerRow.style.alignItems = 'center';",
    "applyRowAlign(headerRow, true);"
)
code = code.replace(
    "row.style.display = 'grid';\n                    row.style.gridTemplateColumns = gridCols7;\n                    row.style.alignItems = 'center';",
    "applyRowAlign(row, false);"
)
# 插入新格子後也再執行一次 applyRowAlign 確保第 7 欄樣式同步
code = code.replace(
    "row.insertBefore(confCell, row.children[2]);",
    "row.insertBefore(confCell, row.children[2]);\n                    applyRowAlign(row, false);"
)

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已套用表頭與資料列像素級垂直置中對齊！")
