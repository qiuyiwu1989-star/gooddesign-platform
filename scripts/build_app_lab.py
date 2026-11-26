# coding: utf-8
"""140 应用创意实验室：从真实数据生成单文件离线概念 Demo 页。

零外部依赖，0 次模型调用；页面与每个 demo 均标注概念演示。
产出 output/app-lab/index.html（output 不入 Git）。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output' / 'app-lab'

AWARDS = json.loads((ROOT / 'original-app/public/awards.json').read_text(encoding='utf-8'))
YEARS = {}
GOLD_BY_YEAR = {}
for item in AWARDS:
    year = str(item['year'])
    YEARS[year] = YEARS.get(year, 0) + 1
    if item['level'] == '金奖':
        GOLD_BY_YEAR.setdefault(year, []).append(item['name'])

FEATURED_SLUGS = ['2025-00', '2019-s19', '2019-s10', '2025-03', '2025-01', '2015-00']
FEATURED = []
for slug in FEATURED_SLUGS:
    item = next((a for a in AWARDS if a['slug'] == slug), None)
    if item:
        summary = item.get('summary') or ''
        FEATURED.append({
            'slug': item['slug'], 'name': item['name'], 'year': item['year'],
            'level': item['level'], 'unit': item.get('unit') or '',
            'summary': summary[:80] + ('…' if len(summary) > 80 else ''),
        })

CAP = json.loads((ROOT / '04-知识库/创新方法库/能力地图-v0.1/能力地图.json').read_text(encoding='utf-8'))
CAPABILITIES = [{'id': cid, 'label': c['label'], 'stages': c['engine_stages'], 'outputs': c['logical_outputs']}
                for cid, c in CAP['capabilities'].items()]

PD_CARD = json.loads((ROOT / '04-知识库/创新方法库/方法/IM-PD-001/1.0.0/方法卡.json').read_text(encoding='utf-8'))
PD_STEPS = [s['title'] for s in PD_CARD['steps']]

MCP_TOOLS = ['inno_capabilities', 'inno_search_projects', 'inno_search_methods', 'inno_read_project',
             'inno_read_method', 'inno_search_fields', 'inno_read_evidence', 'inno_prepare_research']

RUBBER = {'requirements': 15, 'functions': 7, 'options': 28, 'combinations': 4, 'unknowns': 60, 'recommendations': 0}

IDEAS = [
    {'id': 'guide', 'audience': '公众与展馆', 'title': '展品讲解器', 'value': '扫码听展品三段讲解', 'base': '项目档案+展区映射', 'glyph': '讲'},
    {'id': 'card', 'audience': '公众与展馆', 'title': '一图读懂好设计', 'value': '项目档案变分享卡片', 'base': '档案真源+封面', 'glyph': '图'},
    {'id': 'daily', 'audience': '公众与展馆', 'title': '每日一展', 'value': '每天一个真实项目故事', 'base': '560 项目目录', 'glyph': '日'},
    {'id': 'timeline', 'audience': '公众与展馆', 'title': '好设计时间轴', 'value': '十年获奖项目互动回顾', 'base': '真实年度分布', 'glyph': '轴'},
    {'id': 'map', 'audience': '公众与展馆', 'title': '现场导览地图', 'value': '馆内动线与展区讲解', 'base': '展区主题映射', 'glyph': '图'},
    {'id': 'lesson', 'audience': '教育与学习', 'title': '备课助手', 'value': '选项目生成活动单骨架', 'base': '课例结构+档案', 'glyph': '备'},
    {'id': 'inquiry', 'audience': '教育与学习', 'title': '学生探究单', 'value': '问题假设证据三步单', 'base': '探究模板+证据链', 'glyph': '探'},
    {'id': 'compare', 'audience': '教育与学习', 'title': '课堂对比实验', 'value': '两个项目并排比机制', 'base': '档案六维字段', 'glyph': '比'},
    {'id': 'quest', 'audience': '教育与学习', 'title': '设计思维闯关', 'value': '按真实方法步骤闯关', 'base': 'IM-PD-001 方法卡', 'glyph': '闯'},
    {'id': 'gallery', 'audience': '教育与学习', 'title': '校园作品展', 'value': '学生作品对标真实项目', 'base': '项目对标字段', 'glyph': '展'},
    {'id': 'calibrator', 'audience': '企业与研究', 'title': '问题校准器', 'value': '把模糊想法追问成问题', 'base': 'ProblemBrief 契约', 'glyph': '准'},
    {'id': 'transfer', 'audience': '企业与研究', 'title': '迁移类比搜索', 'value': '用你的约束找相似机制', 'base': '126 修复后检索', 'glyph': '迁'},
    {'id': 'stress', 'audience': '企业与研究', 'title': '方案压力测试', 'value': '判据表自动亮出未知', 'base': 'G0-G4 判据契约', 'glyph': '压'},
    {'id': 'checklist', 'audience': '企业与研究', 'title': '专家审查清单', 'value': '按 GDRP 九章自查', 'base': '099 输出物标准', 'glyph': '审'},
    {'id': 'supplier', 'audience': '企业与研究', 'title': '部件线索卡', 'value': '组件字段给出的线索', 'base': '档案组件字段', 'glyph': '件'},
    {'id': 'playground', 'audience': '开发者与 Agent', 'title': 'MCP Playground', 'value': '网页试调只读工具', 'base': 'MCP 8 工具契约', 'glyph': 'M'},
    {'id': 'templates', 'audience': '开发者与 Agent', 'title': 'Agent 任务模板库', 'value': '可复制的最小任务包', 'base': '111 接入顺序', 'glyph': '模'},
    {'id': 'gdrp', 'audience': '开发者与 Agent', 'title': 'GDRP 检视器', 'value': '研究包渲染九章报告', 'base': '099 Schema+割胶样例', 'glyph': 'G'},
    {'id': 'capability', 'audience': '开发者与 Agent', 'title': '方法能力地图', 'value': '28 类能力可视化路由', 'base': '能力地图 v0.1', 'glyph': '能'},
    {'id': 'checker', 'audience': '开发者与 Agent', 'title': '证据核对器', 'value': '逐句核对陈述的证据', 'base': '证据深链', 'glyph': '核'},
]

DATA = {
    'ideas': IDEAS, 'years': YEARS, 'goldByYear': GOLD_BY_YEAR, 'featured': FEATURED,
    'capabilities': CAPABILITIES, 'pdSteps': PD_STEPS, 'mcpTools': MCP_TOOLS, 'rubber': RUBBER,
}

CSS = r'''
:root{--bg:#f7f6f4;--card:#fff;--fg:#17181c;--fg2:#5b5e6a;--bdr:rgba(23,24,28,.14);--bdrSoft:rgba(23,24,28,.09);--accent:#c8502e;--accentDeep:#a63e22;--acBg:#fdf1ec;--ok:#147c64;--okBg:#e7f5f0;--warn:#a96525;--warnBg:#faf1e4;--sh1:0 1px 2px rgba(23,24,28,.05);--sh2:0 10px 30px rgba(23,24,28,.10);--r:16px;--ease:cubic-bezier(.16,1,.3,1)}
@media(prefers-color-scheme:dark){:root{--bg:#15151c;--card:#1d1d27;--fg:#eceeff;--fg2:rgba(236,238,255,.62);--bdr:rgba(236,238,255,.18);--bdrSoft:rgba(236,238,255,.10);--acBg:#2a2320;--okBg:#122b25;--warnBg:#2e2417;--sh1:0 1px 2px rgba(0,0,0,.4);--sh2:0 10px 30px rgba(0,0,0,.45)}}
*{box-sizing:border-box;margin:0;padding:0}body{background:var(--bg);color:var(--fg);font:15px/1.7 system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--accentDeep);text-decoration:none}button{font:inherit;color:inherit;cursor:pointer}
.wrap{max-width:1180px;margin:0 auto;padding:0 24px}
.lab-top{position:sticky;top:0;z-index:20;border-bottom:1px solid var(--bdrSoft);background:color-mix(in srgb,var(--bg) 86%,transparent);backdrop-filter:blur(12px)}
.lab-top .wrap{display:flex;align-items:center;justify-content:space-between;height:60px}
.lab-brand{display:flex;align-items:center;gap:10px;font-weight:650}
.lab-brand strong{font-size:17px}.lab-brand small{display:block;color:var(--fg2);font-size:10px;letter-spacing:.08em}
.lab-badge{padding:4px 10px;border:1px solid var(--warn);border-radius:99px;background:var(--warnBg);color:var(--warn);font-size:11px;font-weight:600}
.lab-hero{padding:56px 0 30px;max-width:760px}
.lab-hero h1{font-size:clamp(30px,4vw,44px);font-weight:650;letter-spacing:-.03em;line-height:1.2}
.lab-hero p{margin-top:14px;color:var(--fg2);font-size:15px;line-height:1.85}
.lab-stats{display:flex;flex-wrap:wrap;gap:26px;margin-top:24px}
.lab-stats div strong{display:block;font-size:26px;font-weight:650;font-variant-numeric:tabular-nums}.lab-stats div span{color:var(--fg2);font-size:11px}
.lab-section{padding:18px 0 8px}
.lab-section h2{display:flex;align-items:baseline;gap:10px;font-size:19px;font-weight:650}
.lab-section h2 span{color:var(--fg2);font-size:12px;font-weight:400}
.lab-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px;margin-top:14px;padding-bottom:18px}
.idea-card{display:grid;gap:10px;padding:18px;border:1px solid var(--bdrSoft);border-radius:var(--r);background:var(--card);text-align:left;box-shadow:var(--sh1);transition:transform .18s var(--ease),border-color .18s,box-shadow .18s}
.idea-card:hover{transform:translateY(-2px);border-color:var(--bdr);box-shadow:var(--sh2)}
.idea-glyph{display:grid;place-items:center;width:42px;height:42px;border:1px solid var(--accent);border-radius:12px;background:var(--acBg);color:var(--accentDeep);font-size:15px;font-weight:650}
.idea-card h3{font-size:16px;font-weight:650;line-height:1.4}
.idea-card p{color:var(--fg2);font-size:12px;line-height:1.6}
.idea-base{align-self:end;padding-top:10px;border-top:1px solid var(--bdrSoft);color:var(--fg2);font-size:10.5px}
.lab-foot{margin-top:26px;padding:22px 0 34px;border-top:1px solid var(--bdrSoft);color:var(--fg2);font-size:12px;line-height:1.8}
.lab-dialog{width:min(680px,calc(100% - 40px));max-height:86vh;padding:0;border:1px solid var(--bdr);border-radius:20px;background:var(--card);color:var(--fg);box-shadow:var(--sh2)}
.lab-dialog::backdrop{background:rgba(18,20,32,.42);backdrop-filter:blur(3px)}
.lab-dialog[open]{animation:dlgIn .22s var(--ease)}@keyframes dlgIn{from{opacity:0;transform:translateY(12px)}to{opacity:1}}
.dlg-body{position:relative;display:grid;gap:16px;padding:22px}
.dlg-close{position:absolute;top:12px;right:12px;display:grid;place-items:center;width:32px;height:32px;border:1px solid var(--bdrSoft);border-radius:50%;background:var(--card);color:var(--fg2)}
.dlg-close:hover{color:var(--fg)}
.dlg-head{display:grid;gap:6px;padding-right:40px}.dlg-head h2{font-size:21px;font-weight:650}
.dlg-meta{display:flex;flex-wrap:wrap;gap:8px}.dlg-meta span{padding:3px 9px;border:1px solid var(--bdrSoft);border-radius:99px;color:var(--fg2);font-size:11px}
.dlg-demo{padding:16px;border:1px dashed var(--bdr);border-radius:14px;background:color-mix(in srgb,var(--bg) 55%,var(--card))}
.demo-note{display:flex;gap:8px;align-items:center;color:var(--warn);font-size:11px;font-weight:600}
.demo-note::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--warn)}
.d-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.d-col{display:grid;gap:8px}
.d-btn{display:inline-flex;align-items:center;justify-content:center;min-height:38px;padding:8px 14px;border:1px solid var(--bdrSoft);border-radius:10px;background:var(--card);font-size:13px}
.d-btn:hover{border-color:var(--bdr)}.d-btn.primary{border-color:var(--accent);background:var(--accent);color:#fff;font-weight:550}
.d-btn[aria-pressed=true]{border-color:var(--accent);background:var(--acBg);color:var(--accentDeep)}
.d-input,.d-select,.d-textarea{width:100%;padding:9px 12px;border:1px solid var(--bdrSoft);border-radius:10px;background:var(--card);color:var(--fg);font:inherit;font-size:13px}
.d-textarea{min-height:76px;resize:vertical}
.d-card{padding:14px;border:1px solid var(--bdrSoft);border-radius:12px;background:var(--card)}
.d-muted{color:var(--fg2);font-size:12px}.d-small{font-size:11px;color:var(--fg2)}
.d-kv{display:grid;grid-template-columns:84px 1fr;gap:6px 12px;font-size:12.5px}.d-kv dt{color:var(--fg2)}.d-kv dd{margin:0}
.d-table{width:100%;border-collapse:collapse;font-size:12.5px}.d-table th,.d-table td{padding:9px 10px;border-bottom:1px solid var(--bdrSoft);text-align:left;vertical-align:top}.d-table th{color:var(--fg2);font-size:11px;font-weight:500}
.d-tag{display:inline-block;padding:2px 8px;border-radius:99px;background:var(--acBg);color:var(--accentDeep);font-size:11px}
.d-ok{background:var(--okBg);color:var(--ok)}.d-warn{background:var(--warnBg);color:var(--warn)}
.d-bars{display:flex;align-items:flex-end;gap:8px;height:130px;padding-top:8px}
.d-bar{flex:1;display:grid;align-content:end;gap:5px;text-align:center;cursor:pointer}
.d-bar i{display:block;border-radius:6px 6px 0 0;background:color-mix(in srgb,var(--accent) 72%,var(--card));transition:background .15s}
.d-bar:hover i,.d-bar[aria-pressed=true] i{background:var(--accent)}
.d-bar span{font-size:10px;color:var(--fg2)}
.d-steps{display:grid;gap:8px}.d-step{display:grid;grid-template-columns:26px 1fr;gap:10px;align-items:center;padding:10px 12px;border:1px solid var(--bdrSoft);border-radius:10px;background:var(--card);font-size:13px;text-align:left}
.d-step b{display:grid;place-items:center;width:22px;height:22px;border-radius:50%;background:var(--glassA,#eee);color:var(--fg2);font-size:11px}
.d-step.done{border-color:var(--ok)}.d-step.done b{background:var(--ok);color:#fff}
.d-step.shake{animation:shake .3s}@keyframes shake{25%{transform:translateX(-4px)}75%{transform:translateX(4px)}}
.d-chips{display:flex;flex-wrap:wrap;gap:6px}.d-chip{padding:5px 10px;border:1px solid var(--bdrSoft);border-radius:99px;background:var(--card);font-size:11.5px}
.d-chip[aria-pressed=true]{border-color:var(--accent);background:var(--acBg);color:var(--accentDeep)}
.d-check{display:flex;gap:10px;align-items:flex-start;padding:9px 10px;border:1px solid var(--bdrSoft);border-radius:10px;background:var(--card);font-size:12.5px}
.d-check input{margin-top:3px}
.d-phone{max-width:300px;margin:0 auto;border:1px solid var(--bdr);border-radius:22px;padding:14px;background:var(--card);box-shadow:var(--sh1)}
.d-acc details{border:1px solid var(--bdrSoft);border-radius:10px;background:var(--card)}.d-acc details+details{margin-top:8px}
.d-acc summary{padding:10px 12px;cursor:pointer;font-size:13px;font-weight:550;list-style:none}.d-acc summary::after{content:"+";float:right;color:var(--fg2)}.d-acc details[open] summary::after{content:"–"}
.d-acc details p{padding:0 12px 12px;color:var(--fg2);font-size:12.5px}
.d-json{max-height:220px;overflow:auto;padding:12px;border-radius:10px;background:#17181c;color:#c9e7d3;font:11.5px/1.7 ui-monospace,SFMono-Regular,Menlo,monospace;white-space:pre-wrap;word-break:break-all}
.d-share{position:relative;overflow:hidden;padding:20px;border-radius:16px;background:linear-gradient(140deg,#1d1d27,#3a2b40);color:#f4f2f7}
.d-share h4{font-size:19px;line-height:1.45;font-weight:650}.d-share .d-tag{background:rgba(255,255,255,.14);color:#ffd9c9}
.d-share p{color:rgba(244,242,247,.72);font-size:12px}
.d-flip{transition:opacity .18s,transform .18s}.d-flip.out{opacity:0;transform:translateY(6px)}
.d-svgmap{width:100%;height:auto}.d-svgmap rect{fill:var(--acBg);stroke:var(--accent);stroke-width:1;rx:12;cursor:pointer}.d-svgmap rect:hover{fill:var(--accent)}.d-svgmap text{fill:var(--fg);font-size:12px;pointer-events:none}
@media(max-width:640px){.lab-hero{padding-top:36px}.lab-dialog{width:100%;max-height:88vh;margin:auto 0 0;border-radius:18px 18px 0 0}.lab-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
@media print{.lab-top,.lab-grid,.lab-foot,.dlg-close,.no-print{display:none!important}.lab-dialog{position:static;border:none;box-shadow:none}}
'''

JS = r'''
const DATA = JSON.parse(document.getElementById('lab-data').textContent);
const $ = s => document.querySelector(s);
const dlg = $('#lab-dialog');
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let lastCard = null;
function h(html){ const d = document.createElement('div'); d.innerHTML = html; return d; }
function note(){ return '<p class="demo-note">概念演示 · 本地交互 · 0 次模型调用 · 未上线</p>'; }

const DEMOS = {
guide(){ const p = DATA.featured[0]; return `
<div class="d-col">
 <div class="d-phone">
  <div class="d-col" style="gap:10px">
   <span class="d-tag">2025 · ${esc(p.level)}</span>
   <h4 style="font-size:16px;line-height:1.5">${esc(p.name)}</h4>
   <p class="d-muted">${esc(p.unit)}</p>
   <div class="d-acc">
    <details open><summary>是什么</summary><p>${esc(p.summary)}</p></details>
    <details><summary>难在哪</summary><p>月壤剖面特性非确知、钻进取心要保层序、无人自主完成。讲解按档案证据组织，不是导游词。</p></details>
    <details><summary>证据在哪</summary><p>每个展品都能回到项目档案：20 条关键陈述、6 条专利候选均带来源与审核边界。</p></details>
   </div>
  </div>
 </div>
 ${note()}
</div>`; },
card(){ const opts = DATA.featured.map((p,i)=>`<option value="${i}">${esc(p.name.slice(0,18))}</option>`).join(''); return `
<div class="d-col">
 <div class="d-row"><select class="d-select" id="d-card-sel" style="max-width:280px">${opts}</select><button class="d-btn primary" id="d-card-go">生成分享卡</button></div>
 <div id="d-card-out"></div>
 ${note()}
</div>`; },
daily(){ return `
<div class="d-col">
 <div class="d-row"><button class="d-btn" id="d-daily-prev">‹ 前一天</button><strong id="d-daily-date"></strong><button class="d-btn" id="d-daily-next">后一天 ›</button></div>
 <div id="d-daily-out" class="d-flip"></div>
 ${note()}
</div>`; },
timeline(){ const years = Object.keys(DATA.years).sort(); const max = Math.max(...Object.values(DATA.years));
 const bars = years.map(y=>`<div class="d-bar" data-year="${y}" role="button" tabindex="0" aria-pressed="false"><i style="height:${Math.round(DATA.years[y]/max*110)+6}px"></i><span>${y.slice(2)}</span></div>`).join(''); return `
<div class="d-col">
 <div class="d-bars">${bars}</div>
 <div id="d-tl-out" class="d-muted">点一个年份，看这年的金奖项目。柱高为该年真实项目数。</div>
 ${note()}
</div>`; },
map(){ return `
<div class="d-col">
 <svg class="d-svgmap" viewBox="0 0 560 210" role="group" aria-label="展区地图">
  <rect x="14" y="18" width="166" height="174" data-zone="z1"/><text x="42" y="110">展区一</text>
  <rect x="197" y="18" width="166" height="174" data-zone="z2"/><text x="225" y="110">展区二</text>
  <rect x="380" y="18" width="166" height="174" data-zone="z3"/><text x="408" y="110">展区三</text>
 </svg>
 <div id="d-map-out" class="d-muted">点一个展区看主题与代表项目。布局为示意，真实动线以馆内为准。</div>
 ${note()}
</div>`; },
lesson(){ const opts = DATA.featured.map((p,i)=>`<option value="${i}">${esc(p.name.slice(0,18))}</option>`).join(''); return `
<div class="d-col">
 <div class="d-row">
  <select class="d-select" id="d-lesson-p" style="max-width:230px">${opts}</select>
  <select class="d-select" id="d-lesson-g" style="max-width:130px"><option>小学</option><option selected>初中</option><option>高中</option></select>
  <button class="d-btn primary" id="d-lesson-go">生成活动单</button>
 </div>
 <div id="d-lesson-out"></div>
 ${note()}
</div>`; },
inquiry(){ return `
<div class="d-col">
 <label class="d-small">我的问题</label><input class="d-input" id="d-inq-q" value="钻取机构为什么能在不确定的月壤里保住样品层序？">
 <label class="d-small">我的假设</label><input class="d-input" id="d-inq-h" value="可能和它的取心结构、钻进方式有关。">
 <label class="d-small">我要找的证据</label><input class="d-input" id="d-inq-e" value="结构图、地面试验记录、任务实际钻进深度。">
 <div class="d-row"><button class="d-btn primary" id="d-inq-go">生成探究单</button><button class="d-btn no-print" id="d-inq-print">打印</button></div>
 <div id="d-inq-out"></div>
 ${note()}
</div>`; },
compare(){ const opts = DATA.featured.map((p,i)=>`<option value="${i}">${esc(p.name.slice(0,16))}</option>`).join(''); return `
<div class="d-col">
 <div class="d-row">
  <select class="d-select" id="d-cmp-a" style="max-width:220px">${opts}</select>
  <select class="d-select" id="d-cmp-b" style="max-width:220px">${opts.replace('value="1"','value="1" selected')}</select>
  <button class="d-btn primary" id="d-cmp-go">对比</button>
 </div>
 <div id="d-cmp-out"></div>
 ${note()}
</div>`; },
quest(){ const steps = DATA.pdSteps.map((s,i)=>`<button class="d-step" data-i="${i}"><b>${i+1}</b><span>${esc(s)}</span></button>`).join(''); return `
<div class="d-col">
 <p class="d-muted">按正确顺序点亮 IM-PD-001 问题定义方法的五个阶段。点错会提示。</p>
 <div class="d-steps" id="d-quest-steps">${steps}</div>
 <p class="d-small" id="d-quest-msg"></p>
 ${note()}
</div>`; },
gallery(){ return `
<div class="d-col">
 <label class="d-small">作品名称</label><input class="d-input" id="d-gal-name" value="校园自动浇花装置">
 <label class="d-small">它解决什么问题</label><input class="d-input" id="d-gal-q" value="假期没人给植物浇水，容易枯死。">
 <div class="d-row"><button class="d-btn primary" id="d-gal-go">生成对标卡</button></div>
 <div id="d-gal-out"></div>
 ${note()}
</div>`; },
calibrator(){ return `
<div class="d-col">
 <label class="d-small">你想改进什么？</label><input class="d-input" id="d-cal-1" value="果园采摘机器人容易碰伤果子">
 <label class="d-small">谁最受影响？</label><input class="d-input" id="d-cal-2" value="果园经营者和分拣工人">
 <label class="d-small">最大的约束是什么？</label><input class="d-input" id="d-cal-3" value="不能增加太多成本，要适应不同果径">
 <div class="d-row"><button class="d-btn primary" id="d-cal-go">生成问题简报骨架</button></div>
 <div id="d-cal-out"></div>
 ${note()}
</div>`; },
transfer(){ return `
<div class="d-col">
 <div class="d-row"><input class="d-input" id="d-tr-q" value="仿形 力位协同 限深" style="max-width:300px"><button class="d-btn primary" id="d-tr-go">检索</button></div>
 <div id="d-tr-out" class="d-muted">输入源语汇（来自真实项目的词）试试。</div>
 ${note()}
</div>`; },
stress(){ const rows = ['功能达成','约束兼容','证据充分','边界明确','验证计划'].map((c,i)=>`
 <tr><td>${c}</td><td><select class="d-select d-stress" data-i="${i}" style="max-width:140px"><option value="unknown" selected>未知</option><option value="ok">满足</option><option value="risk">风险</option></select></td><td class="d-small" id="d-stress-note-${i}">未评估</td></tr>`).join(''); return `
<div class="d-col">
 <table class="d-table"><thead><tr><th>判据</th><th>状态</th><th>说明</th></tr></thead><tbody>${rows}</tbody></table>
 <p id="d-stress-out" class="d-muted"></p>
 ${note()}
</div>`; },
checklist(){ const items = ['问题简报完整','功能模型已建立','案例检索留痕','迁移映射标注差异','概念集保留未知','对比记录含判据','验证计划含放弃条件','执行记录真实','审查状态如实'].map((c,i)=>`<label class="d-check"><input type="checkbox" class="d-chk" data-i="${i}"><span>${c}</span></label>`).join(''); return `
<div class="d-col">
 <div class="d-col" style="gap:8px">${items}</div>
 <p id="d-chk-out" class="d-muted">按 GDRP 九章自查。完成度只是自查记录，不是评分。</p>
 ${note()}
</div>`; },
supplier(){ return `
<div class="d-col">
 <div class="d-row"><select class="d-select" id="d-sup-sel" style="max-width:240px"><option>钻取机构组件</option><option>馈源舱驱动部件</option><option>压裂泵电机系统</option></select><button class="d-btn primary" id="d-sup-go">看线索</button></div>
 <div id="d-sup-out"></div>
 ${note()}
</div>`; },
playground(){ const opts = DATA.mcpTools.map(t=>`<option>${t}</option>`).join(''); return `
<div class="d-col">
 <div class="d-row"><select class="d-select" id="d-pg-tool" style="max-width:260px">${opts}</select><button class="d-btn primary" id="d-pg-go">调用</button></div>
 <div id="d-pg-out" class="d-muted">选择工具查看响应样例。样例为结构示意，真实调用需要 Bearer 密钥，密钥不落本页。</div>
 ${note()}
</div>`; },
templates(){ return `
<div class="d-col">
 <div class="d-row"><select class="d-select" id="d-tpl-sel" style="max-width:260px"><option value="search">检索项目与方法</option><option value="evidence">读取版本与证据</option><option value="pack">组装研究上下文</option></select><button class="d-btn" id="d-tpl-copy">复制模板</button></div>
 <div id="d-tpl-out"></div>
 ${note()}
</div>`; },
gdrp(){ return `
<div class="d-col">
 <div class="d-row"><button class="d-btn primary" id="d-gdrp-go">载入割胶样例研究包</button></div>
 <div id="d-gdrp-out" class="d-muted">研究包为 098/099 标准示例，recommendations 为空是合法结果。</div>
 ${note()}
</div>`; },
capability(){ const chips = DATA.capabilities.map((c,i)=>`<button class="d-chip" data-i="${i}" aria-pressed="false">${esc(c.label)}</button>`).join(''); return `
<div class="d-col">
 <div class="d-chips">${chips}</div>
 <div id="d-cap-out" class="d-muted">28 类能力，来自能力地图 v0.1。点一个看引擎阶段与逻辑产物。</div>
 ${note()}
</div>`; },
checker(){ return `
<div class="d-col">
 <textarea class="d-textarea" id="d-chk-text">嫦娥五/六号任务完成了月球无人自主钻取采样返回。
该钻取采样系统已出口到十个国家。
钻取采样保留了月壤的层序信息。</textarea>
 <div class="d-row"><button class="d-btn primary" id="d-chk-go">逐句核对</button></div>
 <div id="d-chk-out"></div>
 ${note()}
</div>`; },
};

function openIdea(id, cardEl){
  const idea = DATA.ideas.find(x => x.id === id);
  if (!idea || !DEMOS[id]) return;
  $('#dlg-title').textContent = idea.title;
  $('#dlg-meta').innerHTML = `<span>${esc(idea.audience)}</span><span>${esc(idea.value)}</span><span>底座：${esc(idea.base)}</span>`;
  const body = $('#dlg-demo');
  body.innerHTML = DEMOS[id]();
  (WIRING[id] || (() => {}))(body);
  lastCard = cardEl;
  if (typeof dlg.showModal === 'function') dlg.showModal();
}
'''

JS2 = r'''
const WIRING = {
card(body){ const render = () => { const p = DATA.featured[+body.querySelector('#d-card-sel').value];
  body.querySelector('#d-card-out').innerHTML = `<div class="d-share"><span class="d-tag">${p.year} · ${esc(p.level)}</span><h4 style="margin-top:10px">${esc(p.name)}</h4><p style="margin-top:8px">${esc(p.unit)}</p><p style="margin-top:10px">${esc(p.summary)}</p><p class="d-small" style="margin-top:14px;color:rgba(244,242,247,.55)">来自好设计项目档案 · 分享卡片概念</p></div>`; };
 body.querySelector('#d-card-go').addEventListener('click', render); render(); },
daily(body){ let i = 0; const days = ['11-21','11-22','11-23','11-24','11-25','11-26'];
 const render = () => { const p = DATA.featured[i % DATA.featured.length]; const out = body.querySelector('#d-daily-out');
  out.classList.add('out'); setTimeout(()=>{ out.innerHTML = `<div class="d-card"><span class="d-tag">${p.year} · ${esc(p.level)}</span><h4 style="margin:8px 0 6px;font-size:16px">${esc(p.name)}</h4><p class="d-muted">${esc(p.summary)}</p></div>`; out.classList.remove('out'); }, 150);
  body.querySelector('#d-daily-date').textContent = '2026-' + days[i % days.length]; };
 body.querySelector('#d-daily-prev').addEventListener('click', ()=>{ i = (i+days.length-1)%days.length; render(); });
 body.querySelector('#d-daily-next').addEventListener('click', ()=>{ i = (i+1)%days.length; render(); }); render(); },
timeline(body){ const pick = bar => { body.querySelectorAll('.d-bar').forEach(b=>b.setAttribute('aria-pressed','false')); bar.setAttribute('aria-pressed','true');
  const y = bar.dataset.year; const golds = (DATA.goldByYear[y]||[]).slice(0,4);
  body.querySelector('#d-tl-out').innerHTML = `<strong>${y} 年</strong>：${DATA.years[y]} 个项目。${golds.length?('金奖例：'+golds.map(esc).join('；')):'该年无金奖记录。'}`; };
 body.querySelectorAll('.d-bar').forEach(bar=>{ bar.addEventListener('click',()=>pick(bar)); bar.addEventListener('keydown',e=>{if(e.key==='Enter')pick(bar);}); }); },
map(body){ const zones = {z1:['主题：装备与制造','代表项目：6000HP电动压裂泵（2019 银奖）'],z2:['主题：系统与工程','代表项目：FAST 馈源舱系统（2019 银奖）'],z3:['主题：前沿探索','代表项目：嫦娥钻取采样（2025 金奖）']};
 body.querySelectorAll('rect[data-zone]').forEach(r=>r.addEventListener('click',()=>{ const z=zones[r.dataset.zone]; body.querySelector('#d-map-out').innerHTML=`<strong>${z[0]}</strong><br>${z[1]}<br><span class="d-small">展品数据来自项目库映射，不复制第二份。</span>`; })); },
lesson(body){ const render=()=>{ const p=DATA.featured[+body.querySelector('#d-lesson-p').value]; const g=body.querySelector('#d-lesson-g').value;
  body.querySelector('#d-lesson-out').innerHTML=`<div class="d-card"><h4 style="font-size:15px">活动单骨架 · ${g}</h4><dl class="d-kv" style="margin-top:10px"><dt>项目</dt><dd>${esc(p.name)}（${p.year} ${esc(p.level)}）</dd><dt>学习目标</dt><dd>说出该项目解决的问题，并找到一条支撑证据。</dd><dt>探究活动</dt><dd>阅读项目一句话 → 小组讨论难在哪 → 在档案里找证据 → 汇报。</dd><dt>证据材料</dt><dd>项目档案核心章节与来源预览（教师核对后使用）。</dd><dt>讨论题</dt><dd>这个设计为什么不能直接搬到我们的产品上？</dd></dl><p class="d-small" style="margin-top:10px">骨架为结构演示，正式活动单需教师核读档案后定稿。</p></div>`; };
 body.querySelector('#d-lesson-go').addEventListener('click',render); render(); },
inquiry(body){ const render=()=>{ const q=body.querySelector('#d-inq-q').value,hh=body.querySelector('#d-inq-h').value,e=body.querySelector('#d-inq-e').value;
  body.querySelector('#d-inq-out').innerHTML=`<div class="d-card"><h4 style="font-size:15px">探究单</h4><dl class="d-kv" style="margin-top:10px"><dt>问题</dt><dd>${esc(q)}</dd><dt>假设</dt><dd>${esc(hh)}</dd><dt>证据计划</dt><dd>${esc(e)}</dd><dt>下一步</dt><dd>到项目档案核对证据，假设不成立就改假设。</dd></dl></div>`; };
 body.querySelector('#d-inq-go').addEventListener('click',render);
 body.querySelector('#d-inq-print').addEventListener('click',()=>window.print()); render(); },
compare(body){ const render=()=>{ const a=DATA.featured[+body.querySelector('#d-cmp-a').value], b=DATA.featured[+body.querySelector('#d-cmp-b').value];
  const row=(k,va,vb)=>`<tr><th>${k}</th><td>${va}</td><td>${vb}</td></tr>`;
  body.querySelector('#d-cmp-out').innerHTML=`<table class="d-table"><thead><tr><th></th><th>${esc(a.name.slice(0,16))}</th><th>${esc(b.name.slice(0,16))}</th></tr></thead><tbody>${row('年份',a.year,b.year)}${row('奖项',esc(a.level),esc(b.level))}${row('单位',esc(a.unit),esc(b.unit))}${row('一句话',esc(a.summary),esc(b.summary))}</tbody></table><p class="d-small" style="margin-top:8px">课堂讨论：两个项目面对的约束有什么不同？证据强度一样吗？</p>`; };
 body.querySelector('#d-cmp-go').addEventListener('click',render); render(); },
quest(body){ let next=0; const msg=body.querySelector('#d-quest-msg');
 body.querySelectorAll('.d-step').forEach(btn=>btn.addEventListener('click',()=>{ const i=+btn.dataset.i;
  if(i===next){ btn.classList.add('done'); next++; msg.textContent = next===DATA.pdSteps.length?'完成！你按真实方法顺序走完了问题定义。':`正确，继续第 ${next+1} 步。`; }
  else { btn.classList.add('shake'); setTimeout(()=>btn.classList.remove('shake'),320); msg.textContent='顺序不对，想一想问题定义应该先做什么。'; } })); },
gallery(body){ body.querySelector('#d-gal-go').addEventListener('click',()=>{ const n=body.querySelector('#d-gal-name').value, q=body.querySelector('#d-gal-q').value;
  body.querySelector('#d-gal-out').innerHTML=`<div class="d-card"><span class="d-tag">学生作品 · 概念</span><h4 style="margin:8px 0 6px;font-size:15px">${esc(n)}</h4><p class="d-muted">${esc(q)}</p><dl class="d-kv" style="margin-top:10px"><dt>可对标的真实项目</dt><dd>嫦娥钻取采样（2025 金奖）：同样是在不确定环境中稳定完成任务。</dd><dt>可以学什么</dt><dd>它怎么把"不确定"变成设计约束，而不是绕开它。</dd></dl><p class="d-small" style="margin-top:8px">概念演示：作品不上传、不落库；正式作品展需要独立的写入与审核门禁。</p></div>`; }); },
calibrator(body){ body.querySelector('#d-cal-go').addEventListener('click',()=>{ const a=body.querySelector('#d-cal-1').value,b=body.querySelector('#d-cal-2').value,c=body.querySelector('#d-cal-3').value;
  body.querySelector('#d-cal-out').innerHTML=`<div class="d-card"><h4 style="font-size:15px">问题简报骨架（ProblemBrief）</h4><dl class="d-kv" style="margin-top:10px"><dt>对象</dt><dd>${esc(a)}</dd><dt>人群</dt><dd>${esc(b)}</dd><dt>约束</dt><dd>${esc(c)}</dd><dt>状态</dt><dd><span class="d-tag d-warn">proposed · 待确认</span></dd><dt>未知</dt><dd>伤果率基线、果径分布、现有方案成本——未知不隐藏，进入核实清单。</dd></dl><p class="d-small" style="margin-top:8px">这是骨架不是结论：所有 proposed 字段需要当事人确认。</p></div>`; }); },
transfer(body){ body.querySelector('#d-tr-go').addEventListener('click',()=>{ const q=body.querySelector('#d-tr-q').value;
  const hits=['仿形','力位协同','限深'].filter(t=>q.includes(t));
  body.querySelector('#d-tr-out').innerHTML = hits.length
   ? `<div class="d-card"><span class="d-tag d-ok">命中 · frozen_traceable</span><h4 style="margin:8px 0 6px;font-size:15px">嫦娥钻取采样（2025 金奖）</h4><p class="d-muted">源语汇 ${hits.map(esc).join('、')} 在该项目研究版中可定位机制节点。命中只表示可定位类比候选，不证明可迁移。</p><p class="d-small" style="margin-top:8px">检索链路为演示；真实检索见需求研究与 MCP。</p></div>`
   : `<p class="d-muted">没有用功能抽象词命中——这正是 110 评估发现的词表差距。试试源语汇：仿形、力位协同、限深。</p>`; }); },
stress(body){ const notes={ok:'通过判据',risk:'需要降级或验证',unknown:'保持未知，不猜'};
 const update=()=>{ let u=0,r=0; body.querySelectorAll('.d-stress').forEach(s=>{ if(s.value==='unknown')u++; if(s.value==='risk')r++; body.querySelector('#d-stress-note-'+s.dataset.i).textContent=notes[s.value]; });
  body.querySelector('#d-stress-out').innerHTML=`当前 <strong>${u}</strong> 项未知、<strong>${r}</strong> 项风险。未知不隐藏，这是引擎的硬规则。`; };
 body.querySelectorAll('.d-stress').forEach(s=>s.addEventListener('change',update)); update(); },
checklist(body){ const update=()=>{ const n=body.querySelectorAll('.d-chk:checked').length;
  body.querySelector('#d-chk-out').textContent=`已自查 ${n}/9 项。这是自查记录，不是评分，也不替代独立评审。`; };
 body.querySelectorAll('.d-chk').forEach(c=>c.addEventListener('change',update)); },
supplier(body){ const data={'钻取机构组件':['取心钻具、软袋、钻进机构','线索来自嫦娥项目档案组件字段；可沿档案来源继续核实供应商与工艺。'],'馈源舱驱动部件':['大跨度驱动与定标机构','线索来自 FAST 馈源舱档案；具体供应商与现役状态未确认。'],'压裂泵电机系统':['6000HP 电机与传动','线索来自 079 档案；9 项专利无清单，不得补编号。']};
 body.querySelector('#d-sup-go').addEventListener('click',()=>{ const k=body.querySelector('#d-sup-sel').value; const v=data[k];
  body.querySelector('#d-sup-out').innerHTML=`<div class="d-card"><h4 style="font-size:15px">${esc(k)}</h4><p class="d-muted" style="margin-top:6px">${esc(v[0])}</p><p class="d-small" style="margin-top:8px">${esc(v[1])}</p><p class="d-small" style="margin-top:6px"><span class="d-tag d-warn">线索非推荐 · 非商业验证</span></p></div>`; }); },
playground(body){ const sample=t=>JSON.stringify({tool:t,result:'结构示意',note:'真实响应来自 mcp.haosheji.cc，含版本与证据引用'},null,1);
 body.querySelector('#d-pg-go').addEventListener('click',()=>{ const t=body.querySelector('#d-pg-tool').value;
  body.querySelector('#d-pg-out').innerHTML=`<div class="d-json">${esc(sample(t))}</div><p class="d-small" style="margin-top:6px">样例为结构示意；8 个工具全部只读，Agent 不得写 approved/confirmed 等字段。</p>`; }); },
templates(body){ const tpl={search:`# 任务：检索项目与方法\n1. 读取 /apps/registry.json 找到需求研究应用\n2. 调用 inno_search_projects(query)\n3. 调用 inno_search_methods(query)\n4. 结果标注 evidence_state，不升格为结论`,evidence:`# 任务：读取版本与证据\n1. inno_read_project(project_id) 确认当前研究版\n2. inno_read_evidence(node_id) 读取冻结证据\n3. 引用必须带来源与版本，不得凭记忆复述`,pack:`# 任务：组装研究上下文\n1. inno_prepare_research(task, project_ids, method_ids)\n2. 在当前客户端保存过程\n3. 按 GDRP Schema 校验后再提交评审`};
 const render=()=>{ const k=body.querySelector('#d-tpl-sel').value; body.querySelector('#d-tpl-out').innerHTML=`<div class="d-json">${esc(tpl[k])}</div>`; };
 body.querySelector('#d-tpl-copy').addEventListener('click',()=>{ const k=body.querySelector('#d-tpl-sel').value;
  if(navigator.clipboard) navigator.clipboard.writeText(tpl[k]); body.querySelector('#d-tpl-copy').textContent='已复制'; setTimeout(()=>body.querySelector('#d-tpl-copy').textContent='复制模板',1200); });
 body.querySelector('#d-tpl-sel').addEventListener('change',render); render(); },
gdrp(body){ body.querySelector('#d-gdrp-go').addEventListener('click',()=>{ const r=DATA.rubber;
  const rows=[['问题简报',r.requirements+' 条需求，全部 proposed'],['功能模型',r.functions+' 个功能，源语汇检索计划'],['案例检索','逐字命中留痕，候选一律 unknown'],['概念集',r.options+' 选项 / '+r.combinations+' 组合'],['对比记录',r.unknowns+' 个未知判断，recommendations = []'],['验证计划','G0-G4 门禁，判据 hard 保留原值']];
  body.querySelector('#d-gdrp-out').innerHTML=`<table class="d-table"><thead><tr><th>章节</th><th>内容</th></tr></thead><tbody>${rows.map(x=>`<tr><td>${x[0]}</td><td>${x[1]}</td></tr>`).join('')}</tbody></table><p class="d-small" style="margin-top:8px">真实样例指纹锁定在引擎冻结产物；本页只渲染结构。</p>`; }); },
capability(body){ body.querySelectorAll('.d-chip').forEach(chip=>chip.addEventListener('click',()=>{ body.querySelectorAll('.d-chip').forEach(c=>c.setAttribute('aria-pressed','false')); chip.setAttribute('aria-pressed','true');
  const c=DATA.capabilities[+chip.dataset.i];
  body.querySelector('#d-cap-out').innerHTML=`<div class="d-card"><h4 style="font-size:15px">${esc(c.label)} <span class="d-small">${esc(c.id)}</span></h4><dl class="d-kv" style="margin-top:8px"><dt>引擎阶段</dt><dd>${c.stages.map(esc).join('、')}</dd><dt>逻辑产物</dt><dd>${c.outputs.map(esc).join('、')}</dd><dt>执行状态</dt><dd>S2 仅六契约；其余为 S1 引导或 S0 专题。</dd></dl></div>`; })); },
checker(body){ const kb=[['嫦娥'],['钻取采样','层序'],['钻取采样','月球']];
 body.querySelector('#d-chk-go').addEventListener('click',()=>{ const lines=body.querySelector('#d-chk-text').value.split('\n').map(s=>s.trim()).filter(Boolean);
  body.querySelector('#d-chk-out').innerHTML=lines.map(l=>{ const hit=kb.some(ws=>ws.every(w=>l.includes(w)));
   return `<div class="d-check"><span class="d-tag ${hit?'d-ok':'d-warn'}" style="flex:none">${hit?'有支撑':'未找到'}</span><span>${esc(l)}${hit?'':'<br><small class="d-muted">未在项目库找到证据支撑，不得当作事实发布。</small>'}</span></div>`; }).join('') +
  '<p class="d-small" style="margin-top:8px">演示为关键词 toy 匹配；真实核对走档案证据深链。</p>'; }); },
};

document.querySelectorAll('.idea-card').forEach(card=>card.addEventListener('click',()=>openIdea(card.dataset.id, card)));
$('#dlg-close').addEventListener('click',()=>dlg.close());
dlg.addEventListener('click',e=>{ if(e.target===dlg) dlg.close(); });
dlg.addEventListener('close',()=>{ if(lastCard) lastCard.focus(); });
'''


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    data_json = json.dumps(DATA, ensure_ascii=False).replace('<', '\\u003c')
    sections = []
    audiences = []
    for idea in IDEAS:
        if idea['audience'] not in audiences:
            audiences.append(idea['audience'])
    for audience in audiences:
        cards = ''.join(
            f'<button class="idea-card" type="button" data-id="{idea["id"]}" aria-haspopup="dialog">'
            f'<span class="idea-glyph" aria-hidden="true">{idea["glyph"]}</span>'
            f'<h3>{idea["title"]}</h3><p>{idea["value"]}</p>'
            f'<span class="idea-base">底座：{idea["base"]}</span></button>'
            for idea in IDEAS if idea['audience'] == audience)
        count = sum(1 for idea in IDEAS if idea['audience'] == audience)
        sections.append(f'<section class="lab-section"><h2>{audience}<span>{count} 个创意</span></h2><div class="lab-grid">{cards}</div></section>')
    html = f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>应用创意实验室 · 好设计</title>
<style>{CSS}</style></head>
<body>
<header class="lab-top"><div class="wrap">
 <div class="lab-brand"><span><strong>好设计</strong><small>GoodDesign</small></span></div>
 <span class="lab-badge">概念演示 · 未上线</span>
</div></header>
<main class="wrap">
 <section class="lab-hero">
  <h1>应用创意实验室</h1>
  <p>20 个应用创意，全部落在好设计的真实底座上：560 个项目档案、64 个方法、只读 MCP、研究引擎和输出标准。点开任意卡片，试一个可以上手的小 demo。所有 demo 都是概念演示：本地交互、0 次模型调用、不构成上线承诺。</p>
  <div class="lab-stats">
   <div><strong>20</strong><span>应用创意</span></div>
   <div><strong>4</strong><span>目标人群</span></div>
   <div><strong>0</strong><span>模型调用</span></div>
   <div><strong>560</strong><span>真实项目底座</span></div>
  </div>
 </section>
 {''.join(sections)}
 <footer class="lab-foot">
  <p>本页由 scripts/build_app_lab.py 从真实数据生成：年度分布与项目信息来自项目库，能力清单来自能力地图 v0.1，闯关步骤来自 IM-PD-001 方法卡，研究包结构来自割胶标准样例。哪些创意进入应用中心，由人逐个点名后按接入规范办理。</p>
 </footer>
</main>
<dialog class="lab-dialog" id="lab-dialog" aria-labelledby="dlg-title">
 <div class="dlg-body">
  <button class="dlg-close" id="dlg-close" type="button" aria-label="关闭">×</button>
  <div class="dlg-head"><h2 id="dlg-title"></h2><div class="dlg-meta" id="dlg-meta"></div></div>
  <div class="dlg-demo" id="dlg-demo"></div>
 </div>
</dialog>
<script type="application/json" id="lab-data">{data_json}</script>
<script>{JS}{JS2}</script>
</body></html>'''
    target = OUT / 'index.html'
    target.write_text(html, encoding='utf-8')
    print({'out': str(target), 'bytes': target.stat().st_size, 'ideas': len(IDEAS)})


if __name__ == '__main__':
    build()
