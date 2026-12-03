import os

def inject_mobile_rwd():
    if not os.path.exists("index.html"):
        return
    with open("index.html", "r", encoding="utf-8") as f:
        html = f.read()

    if "mobile-rwd-enhancer" in html:
        start = html.find('<!-- mobile-rwd-enhancer -->')
        end = html.find('<!-- end-mobile-rwd-enhancer -->') + len('<!-- end-mobile-rwd-enhancer -->')
        if start != -1 and end > start:
            html = html[:start] + html[end:]

    rwd_block = """<!-- mobile-rwd-enhancer -->
    <style>
    @media (max-width: 768px) {
        body {
            padding: 10px !important;
            overflow-x: hidden !important;
        }
        #data-sync-banner {
            margin-top: 8px !important;
            gap: 8px !important;
        }
        #data-sync-banner > div {
            padding: 10px 12px !important;
            font-size: 0.82rem !important;
            line-height: 1.5 !important;
        }
        #daytrade-tab-panel {
            padding: 0 !important;
        }
        #daytrade-tab-panel h2 {
            font-size: 1.12rem !important;
        }
        .dt-desktop-table-wrap {
            display: none !important;
        }
        .dt-mobile-cards {
            display: flex !important;
            flex-direction: column !important;
            gap: 12px !important;
        }
        table {
            font-size: 0.82rem !important;
        }
        th, td {
            padding: 8px 6px !important;
            white-space: nowrap !important;
        }
    }
    @media (min-width: 769px) {
        .dt-mobile-cards {
            display: none !important;
        }
    }
    </style>
    <script>
    (function() {
        function enhanceMobileExperience() {
            const dtBtn = document.getElementById('daytrade-nav-btn');
            if (dtBtn && dtBtn.parentElement) {
                const tabGroup = dtBtn.parentElement;
                if (window.innerWidth <= 768) {
                    tabGroup.style.display = 'flex';
                    tabGroup.style.width = '100%';
                    tabGroup.style.gap = '6px';
                    Array.from(tabGroup.children).forEach(btn => {
                        btn.style.flex = '1';
                        btn.style.textAlign = 'center';
                        btn.style.padding = '10px 4px';
                        btn.style.fontSize = '0.86rem';
                        btn.style.whiteSpace = 'nowrap';
                    });
                }
            }

            const panel = document.getElementById('daytrade-tab-panel');
            if (!panel) return;
            const table = panel.querySelector('table');
            if (!table) return;

            const tableWrap = table.parentElement;
            tableWrap.classList.add('dt-desktop-table-wrap');

            if (panel.querySelector('.dt-mobile-cards')) return;

            const cardsContainer = document.createElement('div');
            cardsContainer.className = 'dt-mobile-cards';

            const rows = Array.from(table.querySelectorAll('tbody tr'));
            rows.forEach(tr => {
                const cells = tr.querySelectorAll('td');
                if (cells.length < 11) {
                    const emptyCard = document.createElement('div');
                    emptyCard.style.cssText = 'background:rgba(15,23,42,0.9);border:1px solid #334155;border-radius:10px;padding:18px;text-align:center;color:#94a3b8;font-size:0.88rem;';
                    emptyCard.textContent = tr.textContent.trim();
                    cardsContainer.appendChild(emptyCard);
                    return;
                }

                const rank = cells[0].textContent.trim();
                const name = cells[1].textContent.trim();
                const close = cells[2].textContent.trim();
                const amp = cells[3].textContent.trim();
                const volRatio = cells[4].textContent.trim();
                const kdj = cells[5].textContent.trim();
                const biasPos = cells[6].textContent.trim();
                const breakout = cells[7].textContent.trim();
                const support = cells[8].textContent.trim();
                const sl = cells[9].textContent.trim();
                const tp = cells[10].textContent.trim();

                const card = document.createElement('div');
                card.style.cssText = 'background:rgba(15,23,42,0.92);border:1px solid #334155;border-radius:12px;padding:14px;color:#f8fafc;box-shadow:0 4px 12px rgba(0,0,0,0.25);';
                card.innerHTML = `
                    <div style="display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:10px;margin-bottom:10px;">
                        <div>
                            <span style="background:rgba(56,189,248,0.18);color:#38bdf8;font-weight:bold;padding:2px 8px;border-radius:6px;font-size:0.82rem;margin-right:6px;">${rank}</span>
                            <span style="font-weight:bold;font-size:1.05rem;">${name}</span>
                        </div>
                        <div style="text-align:right;">
                            <span style="font-size:0.78rem;color:#94a3b8;">昨收</span>
                            <div style="font-weight:bold;font-size:1rem;">${close}</div>
                        </div>
                    </div>
                    <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px 8px;font-size:0.79rem;color:#cbd5e1;background:rgba(30,41,59,0.6);padding:8px 10px;border-radius:8px;margin-bottom:10px;">
                        <span>5日振幅: <strong style="color:#f59e0b;">${amp}</strong></span>
                        <span>量比: <strong style="color:#34d399;">${volRatio}</strong></span>
                        <span>K/D/J: <strong style="color:#c084fc;">${kdj}</strong></span>
                        <span>乖離/收高: <strong>${biasPos}</strong></span>
                    </div>
                    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;font-size:0.85rem;">
                        <div style="background:rgba(251,191,36,0.12);border:1px solid rgba(251,191,36,0.35);padding:8px 10px;border-radius:8px;">
                            <div style="color:#fde68a;font-size:0.75rem;">🚀 昨高突破點</div>
                            <div style="color:#fbbf24;font-weight:bold;font-size:1.05rem;margin-top:2px;">${breakout}</div>
                        </div>
                        <div style="background:rgba(148,163,184,0.1);border:1px solid rgba(148,163,184,0.25);padding:8px 10px;border-radius:8px;">
                            <div style="color:#94a3b8;font-size:0.75rem;">🛡️ 昨低防守點</div>
                            <div style="color:#e2e8f0;font-weight:bold;font-size:1.05rem;margin-top:2px;">${support}</div>
                        </div>
                        <div style="background:rgba(248,113,113,0.12);border:1px solid rgba(248,113,113,0.35);padding:8px 10px;border-radius:8px;">
                            <div style="color:#fecaca;font-size:0.75rem;">🛑 停損 (-1.5%)</div>
                            <div style="color:#f87171;font-weight:bold;font-size:1.05rem;margin-top:2px;">${sl}</div>
                        </div>
                        <div style="background:rgba(74,222,128,0.12);border:1px solid rgba(74,222,128,0.35);padding:8px 10px;border-radius:8px;">
                            <div style="color:#bbf7d0;font-size:0.75rem;">🎯 停利 (+2.5%)</div>
                            <div style="color:#4ade80;font-weight:bold;font-size:1.05rem;margin-top:2px;">${tp}</div>
                        </div>
                    </div>
                `;
                cardsContainer.appendChild(card);
            });

            tableWrap.parentElement.insertBefore(cardsContainer, tableWrap.nextSibling);

            document.querySelectorAll('table').forEach(tb => {
                if (tb.closest('#daytrade-tab-panel')) return;
                const p = tb.parentElement;
                if (p) {
                    p.style.overflowX = 'auto';
                    p.style.webkitOverflowScrolling = 'touch';
                }
            });
        }

        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', () => setTimeout(enhanceMobileExperience, 50));
        } else {
            setTimeout(enhanceMobileExperience, 50);
        }
    })();
    </script><!-- end-mobile-rwd-enhancer -->"""

    if "</body>" in html:
        html = html.replace("</body>", rwd_block + "\n</body>")
    else:
        html += rwd_block

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("📱 已更新手機版行動交易卡片（含 K/D/J 欄位）！")

if __name__ == "__main__":
    inject_mobile_rwd()
