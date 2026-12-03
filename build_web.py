import json
import os

def build():
    json_path = "data/dashboard_data.json"
    if not os.path.exists(json_path):
        print("❌ 找不到 data/dashboard_data.json，請先執行 python run_scanner.py")
        return

    with open(json_path, "r", encoding="utf-8") as f:
        dashboard_data = json.load(f)

    html_template = """<!DOCTYPE html>
<html lang="zh-TW" class="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>盤前量化波段選股決策看板 — 楊書成博士設計</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    body { background-color: #0b1120; color: #f1f5f9; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; }
    .drawer-transition { transition: transform 0.28s cubic-bezier(0.16, 1, 0.3, 1); }
  </style>
</head>
<body class="min-h-screen flex flex-col">
  <!-- 頁首 -->
  <header class="border-b border-slate-800 bg-slate-900/90 backdrop-blur sticky top-0 z-30">
    <div class="max-w-6xl mx-auto px-4 py-3.5 flex flex-wrap items-center justify-between gap-2">
      <div class="flex items-center gap-2.5">
        <span class="text-xl">📈</span>
        <div>
          <div class="flex items-center gap-2 flex-wrap">
            <h1 class="text-lg md:text-xl font-bold tracking-tight text-white">盤前量化波段選股決策看板</h1>
            <span class="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">楊書成博士設計</span>
          </div>
          <p class="text-xs text-slate-400 mt-0.5" id="meta-time">數據更新時間：載入中...</p>
        </div>
      </div>
      <div id="weather-badge" class="px-3 py-1.5 rounded-lg text-xs font-semibold border"></div>
    </div>
  </header>

  <main class="flex-1 max-w-6xl w-full mx-auto px-4 py-6 space-y-6">
    <!-- 四維盤前天氣指標列 -->
    <section class="bg-slate-900/70 border border-slate-800 rounded-xl p-4">
      <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 class="text-xs font-semibold uppercase tracking-wider text-slate-400">四維盤前天氣風向儀（實盤即時運算）</h2>
          <p class="text-sm text-slate-300 mt-1" id="weather-desc"></p>
        </div>
        <div class="grid grid-cols-3 gap-3 text-center" id="weather-cards"></div>
      </div>
    </section>

    <!-- 策略切換與漏斗摘要 -->
    <section class="flex flex-col md:flex-row md:items-center justify-between gap-4">
      <div class="inline-flex rounded-xl bg-slate-900 p-1 border border-slate-800 self-start">
        <button id="tab-steady" onclick="switchMode('steady')" class="px-4 py-2 rounded-lg text-sm font-bold transition">💎 穩健波段 (+5%)</button>
        <button id="tab-sprint" onclick="switchMode('sprint')" class="px-4 py-2 rounded-lg text-sm font-bold transition">🔥 強勢衝刺 (+10%)</button>
      </div>
      <div class="text-xs text-slate-400 bg-slate-900/60 border border-slate-800/80 rounded-lg px-3.5 py-2">
        漏斗規則：<span class="text-slate-200 font-medium">剔除處置股/避雷針/高檔慣性拉回</span> ➔ <span class="text-slate-200 font-medium">20MA多頭 &amp; RSI(6)&gt;RSI(12)&gt;52</span> ➔ <span class="text-amber-300 font-medium">100分制動態排序</span>
      </div>
    </section>

    <!-- 決策總表 -->
    <section class="bg-slate-900/80 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
      <div class="overflow-x-auto">
        <table class="w-full text-left border-collapse">
          <thead>
            <tr class="border-b border-slate-800 bg-slate-950/60 text-xs text-slate-400">
              <th class="py-3.5 px-4">排名 / 標的</th>
              <th class="py-3.5 px-3 text-right">昨收價</th>
              <th class="py-3.5 px-3 text-center">信心總分</th>
              <th class="py-3.5 px-3 text-center">雙RSI (6/12)</th>
              <th class="py-3.5 px-4">Tick 對齊限價參考</th>
              <th class="py-3.5 px-4 text-right">驗證</th>
            </tr>
          </thead>
          <tbody id="stock-tbody" class="divide-y divide-slate-800/70 text-sm"></tbody>
        </table>
      </div>
    </section>
  </main>

  <!-- 頁尾免責聲明 -->
  <footer class="border-t border-slate-800/80 bg-slate-950 py-6 mt-10">
    <div class="max-w-6xl mx-auto px-4 text-center space-y-1.5">
      <p class="text-xs font-semibold text-slate-300">盤前量化波段選股決策看板 ｜ 楊書成博士設計</p>
      <p class="text-[11px] text-slate-500">資料來源：臺灣證券交易所 (TWSE)、櫃買中心 (TPEx) 公開資訊及 Yahoo Finance。本系統為量化模型與歷史數據回測研究之展示，不構成任何投資買賣建議，投資人應獨立判斷並自負盈虧。</p>
    </div>
  </footer>

  <!-- 個股驗證抽屜 -->
  <div id="drawer-backdrop" onclick="closeDrawer()" class="fixed inset-0 bg-black/60 backdrop-blur-xs z-40 hidden"></div>
  <aside id="detail-drawer" class="fixed top-0 right-0 h-full w-full max-w-lg bg-slate-900 border-l border-slate-800 z-50 transform translate-x-full drawer-transition overflow-y-auto p-6 space-y-6">
    <div class="flex items-start justify-between border-b border-slate-800 pb-4">
      <div>
        <div class="flex items-center gap-2">
          <span id="d-code" class="text-xs font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-300"></span>
          <h3 id="d-name" class="text-xl font-bold text-white"></h3>
        </div>
        <p id="d-sub" class="text-xs text-slate-400 mt-1"></p>
      </div>
      <button onclick="closeDrawer()" class="text-slate-400 hover:text-white text-xl px-2">✕</button>
    </div>

    <div id="d-price-box" class="rounded-xl p-4 border"></div>

    <div>
      <h4 class="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">近 30 交易日走勢與雙週期 RSI(6/12)</h4>
      <div class="bg-slate-950 border border-slate-800 rounded-xl p-3">
        <canvas id="kline-canvas" width="440" height="230" class="w-full h-auto"></canvas>
      </div>
    </div>

    <div>
      <h4 class="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">量化演算法入選條件檢核報告</h4>
      <ul id="d-checklist" class="space-y-2 text-xs text-slate-300 bg-slate-950/60 border border-slate-800 rounded-xl p-4"></ul>
    </div>
  </aside>

  <script>
    const RAW_DATA = __DASHBOARD_JSON__;
    let currentMode = 'steady';

    function init() {
      document.getElementById('meta-time').textContent = `資料基準與運算時間：${RAW_DATA.generated_at}（盤前 08:00 前自動更新）`;
      const w = RAW_DATA.weather;
      const badge = document.getElementById('weather-badge');
      badge.textContent = `${w.label} (${w.score_adj >= 0 ? '+' : ''}${w.score_adj}分)`;
      badge.className = `px-3 py-1.5 rounded-lg text-xs font-bold border ${
        w.status === 'sunny' ? 'bg-amber-500/15 text-amber-300 border-amber-500/40' :
        w.status === 'rainy' ? 'bg-rose-500/15 text-rose-300 border-rose-500/40' :
        'bg-sky-500/15 text-sky-300 border-sky-500/40'
      }`;

      const ind = w.indicators || {};
      const items = [
        { name: '費城半導體', val: ind.SOX },
        { name: '台積電 ADR', val: ind.TSM_ADR },
        { name: '美元/台幣', val: ind.USD_TWD }
      ];
      document.getElementById('weather-cards').innerHTML = items.map(it => {
        const pct = it.val ? it.val.pct_change : 0;
        const price = it.val ? it.val.price : '-';
        const color = pct >= 0 ? 'text-rose-400' : 'text-emerald-400';
        return `<div class="bg-slate-950/80 border border-slate-800 rounded-lg px-3 py-2">
          <div class="text-[11px] text-slate-400">${it.name}</div>
          <div class="text-xs font-bold text-slate-200 mt-0.5">${price}</div>
          <div class="text-xs font-mono font-semibold ${color}">${pct >= 0 ? '+' : ''}${pct}%</div>
        </div>`;
      }).join('');

      document.getElementById('weather-desc').textContent =
        w.status === 'sunny' ? '國際半導體與匯率偏多順風，系統自動為所有多頭標的加計 +3 分動能紅利。' :
        w.status === 'rainy' ? '國際盤勢偏弱逆風，系統啟動防禦機制（統一扣 12 分），建議嚴控倉位、僅挑最高分標的。' :
        '國際盤勢中性震盪，系統微幅校正 -3 分，建議依照限價紀律分批承接、切勿開盤追高。';

      switchMode('steady');
    }

    function switchMode(mode) {
      currentMode = mode;
      const btnSteady = document.getElementById('tab-steady');
      const btnSprint = document.getElementById('tab-sprint');
      if (mode === 'steady') {
        btnSteady.className = 'px-4 py-2 rounded-lg text-sm font-bold bg-sky-600 text-white shadow';
        btnSprint.className = 'px-4 py-2 rounded-lg text-sm font-bold text-slate-400 hover:text-white';
      } else {
        btnSprint.className = 'px-4 py-2 rounded-lg text-sm font-bold bg-amber-600 text-white shadow';
        btnSteady.className = 'px-4 py-2 rounded-lg text-sm font-bold text-slate-400 hover:text-white';
      }
      renderTable();
    }

    function renderTable() {
      const list = currentMode === 'steady' ? RAW_DATA.steady_picks : RAW_DATA.sprint_picks;
      const tbody = document.getElementById('stock-tbody');
      if (!list || list.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="py-10 text-center text-slate-400">今日無符合嚴格多頭條件之標的</td></tr>';
        return;
      }

      tbody.innerHTML = list.map((s, idx) => {
        const kTag = s.k_pattern ? `<span class="inline-block text-[11px] px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/30">${s.k_pattern}</span>` : '';
        const winRate = currentMode === 'steady' ? s.win_rate_5 : s.win_rate_10;
        const wTag = s.hist_samples >= 3 ? `<span class="inline-block text-[11px] px-2 py-0.5 rounded bg-teal-500/20 text-teal-300 border border-teal-500/30">📊 2年同位勝率 ${winRate}%</span>` : '';

        let priceHtml = '';
        if (currentMode === 'steady') {
          const p = s.steady_plan;
          priceHtml = `<div class="flex flex-wrap gap-1.5 text-xs font-mono">
            <span class="px-2 py-0.5 rounded bg-slate-800 text-slate-200">買限 ≤ ${p.buy_limit}</span>
            <span class="px-2 py-0.5 rounded bg-rose-500/15 text-rose-300 border border-rose-500/30">+5% ${p.tp_5}</span>
            <span class="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">-3.5% ${p.sl_35}</span>
          </div>`;
        } else {
          const p = s.sprint_plan;
          priceHtml = `<div class="flex flex-wrap gap-1.5 text-xs font-mono">
            <span class="px-2 py-0.5 rounded bg-slate-800 text-slate-200">買限 ≤ ${p.buy_limit}</span>
            <span class="px-2 py-0.5 rounded bg-amber-500/15 text-amber-300 border border-amber-500/30">+8% ${p.tp_8}</span>
            <span class="px-2 py-0.5 rounded bg-rose-500/15 text-rose-300 border border-rose-500/30">+10% ${p.tp_10}</span>
            <span class="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">-4.5% ${p.sl_45}</span>
          </div>`;
        }

        return `<tr onclick="openDrawer(${idx})" class="hover:bg-slate-800/50 cursor-pointer transition">
          <td class="py-3.5 px-4">
            <div class="flex items-center gap-2">
              <span class="w-5 h-5 rounded-full bg-slate-800 text-slate-300 text-xs flex items-center justify-center font-bold">${idx + 1}</span>
              <span class="font-bold text-white">${s.name}</span>
              <span class="text-xs font-mono text-slate-400">${s.code}</span>
            </div>
            <div class="flex flex-wrap gap-1.5 mt-1.5 pl-7">${kTag}${wTag}</div>
          </td>
          <td class="py-3.5 px-3 text-right font-mono font-bold text-slate-200">${s.close.toFixed(2)}</td>
          <td class="py-3.5 px-3 text-center">
            <span class="inline-block px-2.5 py-1 rounded-lg font-mono font-bold text-sm ${s.score >= 85 ? 'bg-indigo-500/25 text-indigo-300 border border-indigo-500/40' : 'bg-slate-800 text-slate-200'}">${s.score}</span>
          </td>
          <td class="py-3.5 px-3 text-center font-mono text-xs">
            <span class="text-amber-300 font-bold">${s.rsi6}</span> <span class="text-slate-500">/</span> <span class="text-sky-300">${s.rsi12}</span>
          </td>
          <td class="py-3.5 px-4">${priceHtml}</td>
          <td class="py-3.5 px-4 text-right">
            <span class="text-xs text-indigo-400 hover:text-indigo-300 font-semibold">檢核圖表 ➔</span>
          </td>
        </tr>`;
      }).join('');
    }

    function openDrawer(idx) {
      const list = currentMode === 'steady' ? RAW_DATA.steady_picks : RAW_DATA.sprint_picks;
      const s = list[idx];
      document.getElementById('d-code').textContent = `${s.market} · ${s.code}`;
      document.getElementById('d-name').textContent = s.name;
      document.getElementById('d-sub').textContent = `昨日收盤 ${s.close} 元 ｜ 成交量 ${s.vol_lots.toLocaleString()} 張 ｜ 綜合信心分 ${s.score} 分`;

      const pBox = document.getElementById('d-price-box');
      if (currentMode === 'steady') {
        const p = s.steady_plan;
        pBox.className = 'rounded-xl p-4 border bg-sky-950/30 border-sky-800/60 space-y-2';
        pBox.innerHTML = `<div class="text-xs font-bold text-sky-300">💎 穩健波段 (+5%) Tick 對齊限價紀律</div>
          <div class="grid grid-cols-3 gap-2 text-center font-mono pt-1">
            <div class="bg-slate-900/90 p-2 rounded-lg"><div class="text-[11px] text-slate-400">最高買進限價</div><div class="text-sm font-bold text-white mt-0.5">${p.buy_limit}</div></div>
            <div class="bg-slate-900/90 p-2 rounded-lg"><div class="text-[11px] text-rose-400">+5% 目標</div><div class="text-sm font-bold text-rose-300 mt-0.5">${p.tp_5}</div></div>
            <div class="bg-slate-900/90 p-2 rounded-lg"><div class="text-[11px] text-emerald-400">-3.5% 防守</div><div class="text-sm font-bold text-emerald-300 mt-0.5">${p.sl_35}</div></div>
          </div>`;
      } else {
        const p = s.sprint_plan;
        pBox.className = 'rounded-xl p-4 border bg-amber-950/30 border-amber-800/60 space-y-2';
        pBox.innerHTML = `<div class="text-xs font-bold text-amber-300">🔥 強勢衝刺 (+10%) 分批移動停利紀律</div>
          <div class="grid grid-cols-2 gap-2 text-center font-mono pt-1">
            <div class="bg-slate-900/90 p-2 rounded-lg"><div class="text-[11px] text-slate-400">買限 / +5%保本</div><div class="text-xs font-bold text-white mt-0.5">${p.buy_limit} / ${p.be_5}</div></div>
            <div class="bg-slate-900/90 p-2 rounded-lg"><div class="text-[11px] text-rose-400">+8%半出 / +10%全出</div><div class="text-xs font-bold text-rose-300 mt-0.5">${p.tp_8} / ${p.tp_10}</div></div>
          </div>
          <div class="text-right text-xs font-mono text-emerald-300">嚴格停損底線：-4.5% (${p.sl_45})</div>`;
      }

      const winRate = currentMode === 'steady' ? s.win_rate_5 : s.win_rate_10;
      const targetTxt = currentMode === 'steady' ? '+5%' : '+10%';
      document.getElementById('d-checklist').innerHTML = `
        <li>✅ <b>交易制度與流動性：</b>非處置股，昨日成交量 ${s.vol_lots.toLocaleString()} 張（高於 1,500 張門檻）。</li>
        <li>✅ <b>均線多頭排列：</b>收盤價 (${s.close}) 站穩 20MA 之上且 20MA &gt; 60MA。</li>
        <li>✅ <b>雙週期 RSI 動能共振：</b>RSI(6) = <span class="text-amber-300 font-bold">${s.rsi6}</span> 大於 RSI(12) = <span class="text-sky-300 font-bold">${s.rsi12}</span>，且雙雙站穩 52 多方分水嶺。</li>
        <li>✅ <b>K 線形態判讀：</b>通過長上影線避雷針過濾${s.k_pattern ? `，並觸發 <span class="text-amber-300 font-bold">${s.k_pattern}</span> 強勢加分` : '，呈現穩健多頭實體結構'}。</li>
        <li>📊 <b>2 年同位歷史勝率回測：</b>過去 2 年相同多頭環境下出現類似 RSI 區間共 <b>${s.hist_samples}</b> 次，未來 10 日內觸及 ${targetTxt} 目標勝率為 <span class="text-teal-300 font-bold">${winRate}%</span>。</li>
      `;

      drawChart(s.chart_30d);
      document.getElementById('drawer-backdrop').classList.remove('hidden');
      document.getElementById('detail-drawer').classList.remove('translate-x-full');
    }

    function closeDrawer() {
      document.getElementById('drawer-backdrop').classList.add('hidden');
      document.getElementById('detail-drawer').classList.add('translate-x-full');
    }

    function drawChart(data) {
      const canvas = document.getElementById('kline-canvas');
      const ctx = canvas.getContext('2d');
      const W = canvas.width, H = canvas.height;
      ctx.clearRect(0, 0, W, H);
      if (!data || data.length === 0) return;

      const kH = 145, rTop = 160, rH = 60;
      const highs = data.map(d => d.h), lows = data.map(d => d.l);
      const maxP = Math.max(...highs), minP = Math.min(...lows);
      const pRange = Math.max(0.01, maxP - minP);
      const stepX = (W - 20) / data.length;

      // 畫 K 線
      data.forEach((d, i) => {
        const x = 10 + i * stepX + stepX / 2;
        const yH = 10 + (maxP - d.h) / pRange * (kH - 20);
        const yL = 10 + (maxP - d.l) / pRange * (kH - 20);
        const yO = 10 + (maxP - d.o) / pRange * (kH - 20);
        const yC = 10 + (maxP - d.c) / pRange * (kH - 20);
        const isUp = d.c >= d.o;
        ctx.strokeStyle = isUp ? '#f43f5e' : '#10b981';
        ctx.fillStyle = isUp ? '#f43f5e' : '#10b981';

        ctx.beginPath();
        ctx.moveTo(x, yH);
        ctx.lineTo(x, yL);
        ctx.stroke();

        const bodyH = Math.max(2, Math.abs(yC - yO));
        ctx.fillRect(x - stepX * 0.3, Math.min(yO, yC), stepX * 0.6, bodyH);
      });

      // 畫分隔線與 RSI 50 基準線
      ctx.strokeStyle = '#1e293b';
      ctx.beginPath(); ctx.moveTo(0, rTop - 5); ctx.lineTo(W, rTop - 5); ctx.stroke();

      // 畫 RSI(6) 亮琥珀色實線
      ctx.strokeStyle = '#fbbf24';
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      data.forEach((d, i) => {
        const x = 10 + i * stepX + stepX / 2;
        const y = rTop + (100 - d.rsi6) / 100 * rH;
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      });
      ctx.stroke();

      // 畫 RSI(12) 天藍色虛線
      ctx.strokeStyle = '#38bdf8';
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      data.forEach((d, i) => {
        const x = 10 + i * stepX + stepX / 2;
        const y = rTop + (100 - d.rsi12) / 100 * rH;
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      });
      ctx.stroke();
      ctx.setLineDash([]);
    }

    init();
  </script>
</body>
</html>"""

    final_html = html_template.replace("__DASHBOARD_JSON__", json.dumps(dashboard_data, ensure_ascii=False))
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(final_html)
    print("✅ 正式版真實數據網頁已生成：index.html")

if __name__ == "__main__":
    build()

# === AUTO_UI_MODULES_START ===
import patch_daytrade
import add_kdj_all_tabs
import swing_guard
import mobile_ui

patch_daytrade.run_daytrade_radar()
patch_daytrade.inject_daytrade_html()
add_kdj_all_tabs.inject_kdj_columns()
swing_guard.inject_swing_guard()
mobile_ui.inject_mobile_rwd()
