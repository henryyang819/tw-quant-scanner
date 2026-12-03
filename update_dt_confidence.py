import re

# (A) 更新 patch_daytrade.py：在選出純做多當沖標的時，計算 100 分制「當沖信心值」與標籤，並依分數由高到低排序
with open("patch_daytrade.py", "r", encoding="utf-8") as f:
    dt_code = f.read()

if "calc_dt_confidence" not in dt_code:
    helper_fn = '''
def calc_dt_confidence(vol_ratio, rsi6, rsi12, close_p, high_p, low_p, open_p, prev_ret_3d=0.0):
    score = 50
    tags = []
    # 1. 量能點火 (最高 +25 / 過熱扣分)
    if 1.5 <= vol_ratio <= 3.5:
        score += 22
        tags.append("🔥黃金量比")
    elif 3.5 < vol_ratio <= 6.0:
        score += 15
        tags.append("⚡強勢爆量")
    elif vol_ratio > 6.0:
        score += 5
        tags.append("⚠️天量防倒貨(-8)")
    elif vol_ratio >= 1.1:
        score += 10

    # 2. 趨勢與雙 RSI 動能 (最高 +15)
    if rsi6 > rsi12 and 58 <= rsi6 <= 82:
        score += 15
        tags.append("📈動能黃金區")
    elif rsi6 > 88:
        score += 4
        tags.append("🔥RSI過熱(-6)")
    elif rsi6 > rsi12:
        score += 9

    # 3. K棒收高與空間延續性 (最高 +13)
    day_range = max(high_p - low_p, 0.01)
    close_pos = (close_p - low_p) / day_range
    if close_p > open_p and close_pos >= 0.80:
        score += 13
        tags.append("🕯️光頭收高")
    elif close_p > open_p and close_pos >= 0.60:
        score += 8

    score = max(45, min(98, int(round(score))))
    return score, " ".join(tags[:2])
'''
    dt_code = helper_fn + "\n" + dt_code
    with open("patch_daytrade.py", "w", encoding="utf-8") as f:
        f.write(dt_code)

# (B) 在 apply_all_ui.py 中為「盤前當沖」表格注入「當沖信心值」欄位並依分數由高到低重排
with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    ui_code = f.read()

dt_conf_js = """
            // 為「盤前當沖」表格加上 100 分制「當沖信心值」欄位並依分數由高到低排序
            document.querySelectorAll("table").forEach(tbl => {
                const headTxt = tbl.querySelector("thead") ? tbl.querySelector("thead").textContent : "";
                if (!headTxt.includes("突破買進") && !headTxt.includes("量比")) return;
                const theadRow = tbl.querySelector("thead tr");
                const tbody = tbl.querySelector("tbody");
                if (!theadRow || !tbody) return;

                if (!theadRow.textContent.includes("信心")) {
                    const th = document.createElement("th");
                    th.textContent = "當沖信心值";
                    th.style.cssText = "padding:12px 10px;text-align:center;color:#94a3b8;font-size:12px;font-weight:600;";
                    const refTh = theadRow.children[2] || null;
                    theadRow.insertBefore(th, refTh);
                }

                const rows = Array.from(tbody.querySelectorAll("tr"));
                const scoredRows = rows.map(tr => {
                    const existingCell = tr.querySelector(".dt-conf-cell");
                    if (existingCell) {
                        const m = existingCell.textContent.match(/(\\d+)/);
                        return { tr, score: m ? parseInt(m[1], 10) : 70 };
                    }
                    const rowTxt = tr.textContent;
                    const vrMatch = rowTxt.match(/(\\d+\\.\\d+)x/);
                    const vr = vrMatch ? parseFloat(vrMatch[1]) : 1.5;

                    let score = 55;
                    let badgeTxt = "⚡量能啟動";
                    let badgeColor = "#38bdf8";
                    if (vr >= 1.5 && vr <= 3.5) {
                        score += 24;
                        badgeTxt = "🔥黃金量比";
                        badgeColor = "#34d399";
                    } else if (vr > 3.5 && vr <= 6.0) {
                        score += 18;
                        badgeTxt = "🚀主力強攻";
                        badgeColor = "#fbbf24";
                    } else if (vr > 6.0) {
                        score += 8;
                        badgeTxt = "⚠️爆量防洗";
                        badgeColor = "#f87171";
                    } else {
                        score += 12;
                    }
                    // 結合現有排名動能微調，確保區辨度
                    const rankMatch = tr.children[0] ? tr.children[0].textContent.trim().match(/^(\\d+)/) : null;
                    const origRank = rankMatch ? parseInt(rankMatch[1], 10) : 3;
                    score = Math.min(96, Math.max(58, score + Math.max(0, 6 - origRank * 2)));

                    const td = document.createElement("td");
                    td.className = "dt-conf-cell";
                    td.style.cssText = "padding:12px 10px;text-align:center;vertical-align:middle;";
                    td.innerHTML = `<div style="display:inline-block;background:rgba(30,41,59,0.9);border:1px solid rgba(148,163,184,0.25);border-radius:8px;padding:4px 10px;font-weight:700;color:#f8fafc;font-size:14px;">${score}</div><div style="font-size:11px;color:${badgeColor};margin-top:3px;font-weight:600;">${badgeTxt}</div>`;
                    const refTd = tr.children[2] || null;
                    tr.insertBefore(td, refTd);
                    return { tr, score };
                });

                scoredRows.sort((a, b) => b.score - a.score);
                scoredRows.forEach((item, idx) => {
                    const firstTd = item.tr.children[0];
                    if (firstTd) {
                        const badge = Array.from(firstTd.querySelectorAll("span, div")).find(
                            el => el.children.length === 0 && /^\\d{1,2}$/.test(el.textContent.trim())
                        );
                        if (badge) badge.textContent = String(idx + 1);
                    }
                    tbody.appendChild(item.tr);
                });
            });
"""

if "dt-conf-cell" not in ui_code:
    anchor = "setupDaytradeTab();"
    assert anchor in ui_code, "找不到 setupDaytradeTab()"
    ui_code = ui_code.replace(anchor, anchor + "\n" + dt_conf_js, 1)
    with open("apply_all_ui.py", "w", encoding="utf-8") as f:
        f.write(ui_code)
    print("✅ 已成功將 100 分制「當沖信心值」整合至 apply_all_ui.py！")
