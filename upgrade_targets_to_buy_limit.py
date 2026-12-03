# 1. 將當沖停利從 +2.5% 調整為 +3.0%（以突破買進價為基準）
with open("patch_daytrade.py", "r", encoding="utf-8") as f:
    dt = f.read()

dt = dt.replace("align_tw_tick(align_tw_tick(h) * 1.025)", "align_tw_tick(align_tw_tick(h) * 1.03)")
with open("patch_daytrade.py", "w", encoding="utf-8") as f:
    f.write(dt)

# 2. 更新 apply_all_ui.py：當沖標籤改 +3.0%，並為前兩頁加入「以買限價為基準重算所有停利/停損膠囊」
with open("apply_all_ui.py", "r", encoding="utf-8") as f:
    ui = f.read()

ui = ui.replace("停利 +2.5%", "停利 +3.0%")

recalc_js = """
                // 3. 以「買限價」為基準重新計算前兩頁的 +5%、+8%、+10%、-3.5%、-4.5% 並對齊台股 Tick
                if (!tr.dataset.limitRecalculated) {
                    const limitSpan = Array.from(tr.querySelectorAll('span, div')).find(el =>
                        el.children.length === 0 && /買限\\s*[≤<=]\\s*([\\d.]+)/.test(el.textContent || "")
                    );
                    if (limitSpan) {
                        const mLim = (limitSpan.textContent || "").match(/買限\\s*[≤<=]\\s*([\\d.]+)/);
                        if (mLim) {
                            const buyLimit = parseFloat(mLim[1]);
                            const alignTwTick = (p) => {
                                let step = 0.01;
                                if (p >= 1000) step = 5.0;
                                else if (p >= 500) step = 1.0;
                                else if (p >= 100) step = 0.5;
                                else if (p >= 50) step = 0.1;
                                else if (p >= 10) step = 0.05;
                                return Number((Math.round(p / step) * step).toFixed(2));
                            };
                            Array.from(tr.querySelectorAll('span, div')).forEach(pill => {
                                if (pill === limitSpan || pill.children.length > 0) return;
                                const txt = (pill.textContent || "").trim();
                                const mPct = txt.match(/^([+-]\\d+(?:\\.\\d+)?)%\\s+[\\d.]+$/);
                                if (mPct) {
                                    const pct = parseFloat(mPct[1]);
                                    const newPrice = alignTwTick(buyLimit * (1 + pct / 100));
                                    pill.textContent = `${mPct[1]}% ${newPrice}`;
                                    pill.title = `已改以買限價 ${buyLimit} 為基準計算 (${mPct[1]}%)`;
                                }
                            });
                            tr.dataset.limitRecalculated = "1";
                        }
                    }
                }
"""

target_marker = "                if (!info) {"
assert target_marker in ui, "未找到插入點"
ui = ui.replace(target_marker, recalc_js + "\n" + target_marker, 1)

with open("apply_all_ui.py", "w", encoding="utf-8") as f:
    f.write(ui)

print("✅ 已將當沖停利調升為 +3.0%，並將前兩頁所有停利/停損改為以「買限價」為基準計算！")
