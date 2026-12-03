with open("swing_guard.py", "r", encoding="utf-8") as f:
    code = f.read()

penalty_js = """
                    const info = match ? SWING_METRICS[match[1]] : null;
                    if (info && !tr.dataset.kdjPenalized) {
                        tr.dataset.kdjPenalized = "1";
                        let penalty = 0;
                        let tag = "";
                        if (info.j > 105) { penalty = 10; tag = "🔥J極熱"; }
                        else if (info.j > 95) { penalty = 6; tag = "⚠️J偏熱"; }
                        else if (info.j > 85) { penalty = 3; }

                        if (penalty > 0) {
                            const tds = tr.querySelectorAll('td');
                            if (tds.length >= 3) {
                                const scoreEl = tds[2].querySelector('div, span, strong, b') || tds[2];
                                const rawScore = parseInt(scoreEl.textContent.trim(), 10);
                                if (!isNaN(rawScore)) {
                                    const adjScore = Math.max(1, rawScore - penalty);
                                    scoreEl.textContent = String(adjScore);
                                    scoreEl.title = `原始信心分 ${rawScore}，因 J=${info.j} 過熱扣減 ${penalty} 分`;
                                    if (tag) {
                                        const badge = document.createElement('div');
                                        badge.textContent = `${tag} (-${penalty})`;
                                        badge.style.cssText = 'font-size:0.7rem;color:#fbbf24;margin-top:3px;white-space:nowrap;';
                                        tds[2].appendChild(badge);
                                    }
                                }
                            }
                        }
                    }
"""

target = "const info = match ? SWING_METRICS[match[1]] : null;"
if target in code and "kdjPenalized" not in code:
    code = code.replace(target, penalty_js.strip())
    with open("swing_guard.py", "w", encoding="utf-8") as f:
        f.write(code)
    print("✅ 已在 swing_guard.py 寫入 J 值過熱動態扣分機制！")
