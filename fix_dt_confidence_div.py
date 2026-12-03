with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    code = f.read()

# 移除上一版只抓 <table> 的無效片段
start_idx = code.find('// 為「盤前當沖」表格加上 100 分制「當沖信心值」欄位並依分數由高到低排序')
if start_idx != -1:
    end_marker = 'enhanceSwingTables();'
    end_idx = code.find(end_marker, start_idx)
    if end_idx != -1:
        code = code[:start_idx] + code[end_idx:]

# 精準針對「盤前當沖」的 DIV/Grid 表頭（包含「昨低防守」與「K / D / J」）及每一列卡片插入「當沖信心值」
div_dt_conf_js = """
            // 精準針對「盤前當沖」DIV/Grid 列表插入「當沖信心值」欄位（直接讀取該列真實量比、KDJ、收高%計算）
            (function injectDaytradeConfidenceColumn() {
                // 1. 找到「盤前當沖」的表頭列（同時包含「昨收價」與「昨低防守」）
                const allEls = Array.from(document.querySelectorAll('div, tr, header'));
                const headerRow = allEls.find(el =>
                    el.children.length >= 5 &&
                    el.children.length <= 7 &&
                    el.textContent.includes('昨收價') &&
                    el.textContent.includes('昨低防守') &&
                    !el.textContent.includes('浩鼎')
                );
                if (!headerRow) return;

                // 若為 CSS Grid，同步調整 gridTemplateColumns 讓新增的一欄完美對齊不跑版
                function expandGridCols(el) {
                    const cs = window.getComputedStyle(el);
                    if (cs.display === 'grid' && cs.gridTemplateColumns) {
                        const cols = cs.gridTemplateColumns.split(' ').filter(Boolean);
                        if (cols.length === 6) {
                            el.style.gridTemplateColumns = '1.5fr 0.7fr 0.85fr 1.1fr 0.9fr 2.1fr 0.7fr';
                        }
                    }
                }

                // 在表頭的「昨收價」（第2欄）後面插入「當沖信心值」
                if (!headerRow.textContent.includes('當沖信心值')) {
                    const refHeaderCell = headerRow.children[2] || headerRow.children[1];
                    const newHeaderCell = refHeaderCell.cloneNode(true);
                    newHeaderCell.textContent = '當沖信心值';
                    newHeaderCell.style.textAlign = 'center';
                    headerRow.insertBefore(newHeaderCell, headerRow.children[2]);
                    expandGridCols(headerRow);
                }

                // 2. 找到表頭下方的資料列容器
                let listContainer = headerRow.nextElementSibling;
                if (!listContainer || listContainer.children.length === 0) {
                    if (headerRow.parentElement) {
                        const sibs = Array.from(headerRow.parentElement.children);
                        const hIdx = sibs.indexOf(headerRow);
                        listContainer = sibs.slice(hIdx + 1).find(el => el.children.length > 0);
                    }
                }
                if (!listContainer) return;

                const rows = Array.from(listContainer.children).filter(r => r.children && r.children.length >= 6);
                if (rows.length === 0) return;

                const scoredRows = rows.map(row => {
                    // 若已經插入過則直接讀取分數
                    const existing = row.querySelector('.dt-conf-col');
                    if (existing) {
                        const m = existing.textContent.match(/(\\d+)/);
                        return { row, score: m ? parseInt(m[1], 10) : 75 };
                    }

                    const fullTxt = row.textContent;
                    // 解析真實量比 (例如 量比 1.55x)
                    const vrM = fullTxt.match(/量比\\s*([\\d.]+)x/);
                    const vr = vrM ? parseFloat(vrM[1]) : 1.5;

                    // 解析真實 K / D / J (例如 61.7 / 49.7 / 85.7)
                    const kdjM = fullTxt.match(/([\\d.]+)\\s*\\/\\s*([\\d.]+)\\s*\\/\\s*([\\d.-]+)/);
                    const jVal = kdjM ? parseFloat(kdjM[3]) : 75;

                    // 解析真實收高比例 (例如 +5.0% / 100%)
                    const closeHighM = fullTxt.match(/[+-][\\d.]+%\\s*\\/\\s*(\\d+)%/);
                    const closeHighPct = closeHighM ? parseInt(closeHighM[1], 10) : 90;

                    // 100 分制當沖爆發信心值計算
                    let score = 52;
                    let tag = '⚡動能啟動';
                    let tagColor = '#38bdf8';

                    // (1) 量比給分 (最高 +22)
                    if (vr >= 1.5 && vr <= 3.5) {
                        score += 22;
                        tag = '🔥黃金量比';
                        tagColor = '#34d399';
                    } else if (vr > 3.5 && vr <= 6.0) {
                        score += 16;
                        tag = '🚀主力強攻';
                        tagColor = '#fbbf24';
                    } else if (vr > 6.0) {
                        score += 6;
                        tag = '⚠️爆量防洗';
                        tagColor = '#f87171';
                    } else {
                        score += 12;
                    }

                    // (2) 收高強度給分 (最高 +14)
                    if (closeHighPct >= 95) {
                        score += 14;
                        if (vr >= 1.5 && vr <= 3.5) tag = '🕯️光頭量增';
                    } else if (closeHighPct >= 85) {
                        score += 9;
                    } else {
                        score += 4;
                    }

                    // (3) J值位置加減分 (最高 +10 / 過熱扣分)
                    if (jVal >= 60 && jVal <= 85) {
                        score += 10;
                    } else if (jVal > 85 && jVal <= 95) {
                        score += 4;
                        tag = '⚠️J偏熱(-4)';
                        tagColor = '#fbbf24';
                    } else if (jVal > 95) {
                        score -= 4;
                        tag = '🔥J極熱(-8)';
                        tagColor = '#f87171';
                    } else {
                        score += 6;
                    }

                    score = Math.min(98, Math.max(55, score));

                    // 複製第 3 欄的樣式結構插入「當沖信心值」格子
                    const refCell = row.children[2] || row.children[1];
                    const confCell = refCell.cloneNode(false);
                    confCell.classList.add('dt-conf-col');
                    confCell.style.display = 'flex';
                    confCell.style.flexDirection = 'column';
                    confCell.style.alignItems = 'center';
                    confCell.style.justifyContent = 'center';
                    confCell.innerHTML = `<div style="display:inline-block;background:rgba(30,41,59,0.95);border:1px solid rgba(148,163,184,0.28);border-radius:8px;padding:3px 11px;font-weight:700;color:#f8fafc;font-size:14px;line-height:1.3;">${score}</div><div style="font-size:11px;color:${tagColor};margin-top:4px;font-weight:600;white-space:nowrap;">${tag}</div>`;

                    row.insertBefore(confCell, row.children[2]);
                    expandGridCols(row);
                    return { row, score };
                });

                // 依當沖信心值由高到低重新排列，並更新左側排名圓圈 (1, 2, 3...)
                scoredRows.sort((a, b) => b.score - a.score);
                scoredRows.forEach((item, idx) => {
                    const firstCol = item.row.children[0];
                    if (firstCol) {
                        const badge = Array.from(firstCol.querySelectorAll('span, div')).find(
                            el => el.children.length === 0 && /^\\d{1,2}$/.test(el.textContent.trim())
                        );
                        if (badge) badge.textContent = String(idx + 1);
                    }
                    listContainer.appendChild(item.row);
                });
            })();
"""

anchor = "setupDaytradeTab();"
assert anchor in code, "找不到 setupDaytradeTab()"
code = code.replace(anchor, anchor + "\n" + div_dt_conf_js, 1)

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(code)

print("✅ 已將 DIV/Grid 精準定位的「當沖信心值」寫入 apply_all_ui.py！")
