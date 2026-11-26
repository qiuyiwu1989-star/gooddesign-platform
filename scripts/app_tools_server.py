# coding: utf-8
"""151 四款应用创意 M1 本机工具服务（迁移类比搜索/问题校准器/证据核对器/备课助手）。

只读、仅 loopback、GET only、不写库、0 次模型调用。检索复用 126 归一化逐字匹配
（innovation_knowledge.search），索引为冻结研究版的只读投影。命中不等于可迁移；
未找到不等于证伪。
"""
import argparse
import json
import re
import socketserver
import sys
from http.server import SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import innovation_knowledge as ik  # noqa: E402
import retrieval_eval_v1 as ev  # noqa: E402

LIBRARY = ROOT / '04-知识库' / '项目库'
DOSSIER = 'https://haoshejiguan.com/dossier/?project='
MAX_QUERY_LEN = 300
MAX_TEXT_LEN = 4000
PER_PROJECT_LIMIT = 4
MAX_PROJECT_RESULTS = 12

_INDEXES = None
_TITLES = None


def project_titles():
    """项目显示名：来自公开获奖目录（awards.json），无对应条目时回退项目 ID。"""
    global _TITLES
    if _TITLES is None:
        awards = json.loads((ROOT / 'original-app/public/awards.json').read_text(encoding='utf-8'))
        _TITLES = {a['slug']: {'name': a['name'], 'year': a['year'], 'level': a['level']} for a in awards}
    return _TITLES


def indexes():
    """启动时一次性构建全部可检索项目的只读索引（103 个冻结研究版）。"""
    global _INDEXES
    if _INDEXES is None:
        ok, errors = ev.indexable_projects(LIBRARY)
        _INDEXES = {}
        for pid, rev in ok:
            try:
                _INDEXES[pid] = ik.build_index(LIBRARY, pid, revision=rev)
            except Exception:
                continue
    return _INDEXES


def split_terms(query):
    return [t for t in re.split(r'[\s，,、；;]+', (query or '').strip()) if t]


def search_all(terms, per_project=PER_PROJECT_LIMIT, max_projects=MAX_PROJECT_RESULTS):
    """跨项目逐字检索。候选一律保持 unknown 语义：只表示可定位类比，不证明可迁移。"""
    titles = project_titles()
    projects = []
    for pid, index in indexes().items():
        hit = ik.search(index, functions=terms, limit=per_project)
        if not hit['matches']:
            continue
        meta = titles.get(pid, {})
        candidates = []
        for m in hit['matches']:
            node = m['node']
            candidates.append({
                'node_id': node['id'], 'title': node.get('title', node['id']),
                'field': node['field'], 'dimensions': node['dimensions'],
                'evidence_state': node['evidence_state'],
                'terms': sorted({h['term'] for h in m['hits']}),
            })
        projects.append({
            'project_id': pid, 'revision': index['revision'],
            'name': meta.get('name', pid), 'year': meta.get('year'), 'level': meta.get('level'),
            'dossier': DOSSIER + pid,
            'candidates': candidates,
        })
    projects.sort(key=lambda p: (-len(p['candidates']), p['project_id']))
    return projects[:max_projects]


SENT_SPLIT = re.compile(r'(?<=[。！？!?；;])\s*|\n+')


def split_sentences(text):
    return [s.strip() for s in SENT_SPLIT.split((text or '').strip()) if s and s.strip()]


def sentence_phrases(sentence):
    """从句子生成检索短语：标点切分子句，长句再取 4 字滑窗（步长 2），上限 20 条。

    确定性规则，不做语义理解；滑窗只是缓解整句必丢的机械问题。
    """
    clauses = [c for c in re.split(r'[，,、；;：:。！？!?\s]+', sentence or '') if len(c) >= 2]
    phrases = [c for c in clauses if len(c) >= 4]
    for clause in clauses:
        if len(clause) >= 6:
            phrases.extend(clause[i:i + 4] for i in range(0, len(clause) - 3, 2))
    seen, result = set(), []
    for phrase in phrases:
        if phrase not in seen:
            seen.add(phrase)
            result.append(phrase)
    return result[:20]


def check_sentence(sentence):
    """逐句三态：有支撑（含冻结可追溯候选）/部分支撑（仅旧引用）/未找到（库内未定位，不等于证伪）。"""
    phrases = sentence_phrases(sentence)
    found_frozen, found_legacy, seen = [], [], set()
    for pid, index in indexes().items():
        hit = ik.search(index, functions=phrases or [sentence], limit=3)
        for m in hit['matches']:
            node = m['node']
            if node['id'] in seen:
                continue
            seen.add(node['id'])
            entry = {'project_id': pid, 'node_id': node['id'], 'title': node.get('title', node['id']),
                     'dossier': DOSSIER + pid}
            if node['evidence_state'] == 'frozen_traceable':
                found_frozen.append(entry)
            else:
                found_legacy.append(entry)
    if found_frozen:
        verdict = 'supported'
    elif found_legacy:
        verdict = 'partial'
    else:
        verdict = 'not_found'
    return {'sentence': sentence, 'verdict': verdict, 'candidates': (found_frozen + found_legacy)[:3]}


def check_text(text):
    sentences = split_sentences(text)
    return {'sentences': [check_sentence(s) for s in sentences],
            'note': '核对为逐字定位辅助：未找到不等于证伪，只表示库内未定位；有支撑也需人工核对原文。'}


# ---------- 页面 ----------

CSS = r'''
:root{--bg:#f7f6f4;--card:#fff;--fg:#17181c;--fg2:#5b5e6a;--bdr:rgba(23,24,28,.14);--bdrSoft:rgba(23,24,28,.09);--accent:#c8502e;--accentDeep:#a63e22;--acBg:#fdf1ec;--ok:#147c64;--okBg:#e7f5f0;--warn:#a96525;--warnBg:#faf1e4;--info:#4c5baa;--sh1:0 1px 2px rgba(23,24,28,.05);--sh2:0 10px 30px rgba(23,24,28,.10)}
@media(prefers-color-scheme:dark){:root{--bg:#15151c;--card:#1d1d27;--fg:#eceeff;--fg2:rgba(236,238,255,.62);--bdr:rgba(236,238,255,.18);--bdrSoft:rgba(236,238,255,.10);--acBg:#2a2320;--okBg:#122b25;--warnBg:#2e2417;--sh1:0 1px 2px rgba(0,0,0,.4);--sh2:0 10px 30px rgba(0,0,0,.45)}}
*{box-sizing:border-box;margin:0;padding:0}body{background:var(--bg);color:var(--fg);font:15px/1.7 system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--accentDeep);text-decoration:none}button,select,input,textarea{font:inherit;color:inherit}
.wrap{max-width:960px;margin:0 auto;padding:0 24px}
.top{position:sticky;top:0;z-index:10;border-bottom:1px solid var(--bdrSoft);background:color-mix(in srgb,var(--bg) 86%,transparent);backdrop-filter:blur(12px)}
.top .wrap{display:flex;align-items:center;justify-content:space-between;height:56px}
.brand{font-weight:650}.brand small{margin-left:8px;color:var(--fg2);font-weight:400;font-size:11px}
.badge{padding:3px 9px;border:1px solid var(--warn);border-radius:99px;background:var(--warnBg);color:var(--warn);font-size:11px;font-weight:600}
main{padding:30px 0 46px}
.head{max-width:680px;margin-bottom:22px}.head h1{font-size:clamp(24px,3vw,32px);font-weight:650;letter-spacing:-.02em;line-height:1.3}
.head p{margin-top:10px;color:var(--fg2);font-size:13.5px;line-height:1.8}
.panel{padding:18px;border:1px solid var(--bdrSoft);border-radius:16px;background:var(--card);box-shadow:var(--sh1)}
.row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.col{display:grid;gap:12px}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:40px;padding:9px 15px;border:1px solid var(--bdrSoft);border-radius:11px;background:var(--card);cursor:pointer;font-size:13px}
.btn:hover{border-color:var(--bdr)}.btn.primary{border-color:var(--accent);background:var(--accent);color:#fff;font-weight:550}
.inp,.sel,.ta{padding:10px 13px;border:1px solid var(--bdrSoft);border-radius:11px;background:var(--card);font-size:13.5px}
.inp{flex:1;min-width:220px}.ta{width:100%;min-height:110px;resize:vertical}
.lab{font-size:12px;color:var(--fg2)}
.res{display:grid;gap:10px;margin-top:16px}
.pcard{padding:15px;border:1px solid var(--bdrSoft);border-radius:14px;background:var(--card)}
.pcard h3{font-size:15px;font-weight:650}.pcard h3 small{margin-left:8px;color:var(--fg2);font-weight:400;font-size:11px}
.node{display:grid;gap:3px;margin-top:10px;padding:10px 12px;border-left:2px solid var(--accent);border-radius:0 10px 10px 0;background:color-mix(in srgb,var(--bg) 55%,var(--card))}
.node strong{font-size:13px}.node .terms{color:var(--fg2);font-size:11px}
.tag{display:inline-block;padding:2px 8px;border-radius:99px;font-size:10.5px;font-weight:600}
.tag.ok{background:var(--okBg);color:var(--ok)}.tag.warn{background:var(--warnBg);color:var(--warn)}.tag.info{background:var(--acBg);color:var(--accentDeep)}
.muted{color:var(--fg2);font-size:12.5px}.small{font-size:11px;color:var(--fg2)}
.skel{padding:16px;border:1px solid var(--bdrSoft);border-radius:14px;background:var(--card)}
.skel h4{font-size:14.5px;margin-bottom:8px}.skel dl{display:grid;grid-template-columns:92px 1fr;gap:6px 12px;font-size:12.5px}.skel dt{color:var(--fg2)}.skel dd{margin:0}
.vrow{display:grid;grid-template-columns:auto 1fr;gap:10px;align-items:start;padding:11px 12px;border:1px solid var(--bdrSoft);border-radius:11px;background:var(--card)}
.vrow p{font-size:13px}.vrow .cands{margin-top:5px;font-size:11.5px;color:var(--fg2)}
.note{display:flex;gap:8px;align-items:center;color:var(--warn);font-size:11px;font-weight:600}
.note::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--warn)}
.foot{margin-top:26px;padding-top:16px;border-top:1px solid var(--bdrSoft)}
@media print{.top,.no-print{display:none!important}body{background:#fff}.panel,.skel{border-color:#bbb;box-shadow:none}}
'''


def page(title, kicker, intro, body, extra_script=''):
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · 好设计工具</title>
<style>{CSS}</style></head><body>
<header class="top"><div class="wrap"><div class="brand">好设计工具<small>App Tools M1</small></div><span class="badge">本机工具 · 未上线</span></div></header>
<main class="wrap"><div class="head"><h1>{title}</h1><p>{intro}</p></div>{body}
<footer class="foot muted">仅本机只读服务 · 0 次模型调用 · 检索基于冻结研究版 · 命中不等于可迁移，未找到不等于证伪 · <a href="/tools/">返回四款工具</a></footer></main>
<script>{extra_script}</script></body></html>'''


def index_page():
    cards = [
        ('迁移类比搜索', '/tools/transfer/', '用你的约束，检索 103 个真实项目研究版的处理机制。候选一律 unknown，命中要回档案核对。'),
        ('问题校准器', '/tools/calibrator/', '三步追问，把模糊想法生成 ProblemBrief 骨架：全部 proposed，未知单列，可带入迁移搜索。'),
        ('证据核对器', '/tools/checker/', '逐句核对陈述在库中的证据支撑：有支撑/部分支撑/未找到，附档案深链。'),
        ('备课助手', '/tools/lesson/', '选项目、选学段，生成活动单骨架。骨架需教师核读档案后使用。'),
    ]
    body = '<div class="col">' + ''.join(
        f'<a class="panel" style="display:block" href="{href}"><h2 style="font-size:17px">{name}</h2><p class="muted" style="margin-top:6px">{desc}</p></a>'
        for name, href, desc in cards) + '</div>'
    return page('四款工具', '', '150 产品定义的 M1 实现。全部只读、本机运行、0 次模型调用；不写入任何库，不生成结论。', body)


def transfer_page():
    body = '''
<div class="panel col">
 <div class="row"><input class="inp" id="q" placeholder="输入源语汇，如：仿形 力位协同 限深" autocomplete="off"><button class="btn primary" id="go">检索</button></div>
 <p class="lab">词来自真实项目的语言。功能抽象词（如"完成受控切削"）预期零命中——那是 110 评估确认的词表差距，不是库里没有。</p>
</div>
<div class="res" id="out"></div>'''
    script = '''
const $=s=>document.querySelector(s);
async function run(){const q=$('#q').value.trim();if(!q)return;$('#out').innerHTML='<p class="muted">检索中…</p>';
 const r=await fetch('/tools/api/search?q='+encodeURIComponent(q));const d=await r.json();
 if(!d.projects.length){$('#out').innerHTML=`<div class="panel"><p><strong>零命中。</strong>${d.warning}</p><p class="muted" style="margin-top:6px">不要解读为库中没有相关知识。试试换源语汇（来自真实项目的词）。</p></div>`;return;}
 $('#out').innerHTML=d.projects.map(p=>`<div class="pcard"><h3>${p.name}<small>${p.year||''} ${p.level||''} · ${p.revision}</small></h3>${p.candidates.map(c=>`<div class="node"><strong>${c.title}</strong><span class="terms">命中：${c.terms.join('、')} · 维度 ${c.dimensions.join('/')} · <span class="tag ${c.evidence_state==='frozen_traceable'?'ok':'warn'}">${c.evidence_state==='frozen_traceable'?'冻结可追溯':'旧引用'}</span></span><span class="small">${c.node_id}</span></div>`).join('')}<p style="margin-top:10px"><a href="${p.dossier}" target="_blank" rel="noopener">去档案核对原文 ↗</a> <span class="small">命中只表示可定位类比候选，不证明可迁移</span></p></div>`).join('');}
$('#go').addEventListener('click',run);$('#q').addEventListener('keydown',e=>{if(e.key==='Enter')run()});
const q0=new URLSearchParams(location.search).get('q');if(q0){$('#q').value=q0;run();}
'''
    return page('迁移类比搜索', '', '用你的约束检索真实项目的处理机制。结果按项目分组，候选一律保持 unknown 语义：点进档案核对原文再决定能不能参考。', body, script)


def calibrator_page():
    body = '''
<div class="panel col">
 <label class="lab">你想改进什么？<input class="inp" id="c1" style="width:100%" value="果园采摘机器人容易碰伤果子"></label>
 <label class="lab">谁最受影响？<input class="inp" id="c2" style="width:100%" value="果园经营者和分拣工人"></label>
 <label class="lab">最大的约束是什么？<input class="inp" id="c3" style="width:100%" value="不能增加太多成本，要适应不同果径"></label>
 <div class="row no-print"><button class="btn primary" id="go">生成问题简报骨架</button><button class="btn" id="dl">下载 Markdown</button><button class="btn" id="toT">带入迁移搜索</button></div>
</div>
<div class="res" id="out"></div>'''
    script = '''
const $=s=>document.querySelector(s);
function terms(){return $('#c3').value.split(/[，,、；;\\s]+/).filter(Boolean).slice(0,4).join(' ')}
function skeleton(){return `# 问题简报骨架（proposed，待确认）
- 对象：${$('#c1').value}
- 人群：${$('#c2').value}
- 约束：${$('#c3').value}
- 状态：proposed（未经当事人确认，不得升级为 confirmed）
- 未知与待澄清：伤果率基线、果径分布、现有方案成本。未知不隐藏，进入核实清单。
- 建议检索词（源语汇候选）：${terms()}
> 由问题校准器生成。骨架不是结论，所有字段需人工确认。`}
function render(){$('#out').innerHTML=`<div class="skel"><h4>问题简报骨架</h4><dl><dt>对象</dt><dd>${$('#c1').value}</dd><dt>人群</dt><dd>${$('#c2').value}</dd><dt>约束</dt><dd>${$('#c3').value}</dd><dt>状态</dt><dd><span class="tag warn">proposed · 待确认</span></dd><dt>未知</dt><dd>伤果率基线、果径分布、现有方案成本——未知不隐藏，进入核实清单。</dd><dt>检索词</dt><dd>${terms()}</dd></dl><p class="small" style="margin-top:10px">骨架不是结论：所有 proposed 字段需要当事人逐项确认。</p></div>`}
$('#go').addEventListener('click',render);
$('#dl').addEventListener('click',()=>{const b=new Blob([skeleton()],{type:'text/markdown'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='problem-brief-draft.md';a.click();});
$('#toT').addEventListener('click',()=>{location.href='/tools/transfer/?q='+encodeURIComponent(terms())});
render();
'''
    return page('问题校准器', '', '三步追问生成 ProblemBrief 骨架。全部字段保持 proposed：追问记录不是客户确认，未知和待澄清必须显式保留。', body, script)


def checker_page():
    body = '''
<div class="panel col">
 <textarea class="ta" id="text">嫦娥五/六号任务完成了月球无人自主钻取采样返回。
该钻取采样系统已出口到十个国家。
钻取采样保留了月壤的层序信息。</textarea>
 <div class="row no-print"><button class="btn primary" id="go">逐句核对</button><button class="btn" id="dl">导出核对记录</button></div>
</div>
<div class="res" id="out"></div>'''
    script = '''
const $=s=>document.querySelector(s);let last=null;
const V={supported:['有支撑','ok'],partial:['部分支撑','warn'],not_found:['未找到','warn']};
async function run(){$('#out').innerHTML='<p class="muted">逐句核对中…</p>';
 const r=await fetch('/tools/api/check?text='+encodeURIComponent($('#text').value));const d=await r.json();last=d;
 $('#out').innerHTML=d.sentences.map(s=>{const v=V[s.verdict];return `<div class="vrow"><span class="tag ${v[1]}">${v[0]}</span><div><p>${s.sentence}</p>${s.candidates.length?`<p class="cands">候选：${s.candidates.map(c=>`<a href="${c.dossier}" target="_blank" rel="noopener">${c.title}（${c.project_id}）↗</a>`).join('；')}</p>`:'<p class="cands">库内未定位，不得当作事实发布；不等于证伪。</p>'}</div></div>`;}).join('')+`<p class="note">${d.note}</p>`;}
$('#go').addEventListener('click',run);
$('#dl').addEventListener('click',()=>{if(!last)return;const md=['# 证据核对记录','',...last.sentences.map(s=>`- [${V[s.verdict][0]}] ${s.sentence}${s.candidates.length?('（候选：'+s.candidates.map(c=>c.project_id+' '+c.node_id).join('；')+'）'):''}`),'','> 核对为逐字定位辅助，未找到不等于证伪。'].join('\\n');
 const b=new Blob([md],{type:'text/markdown'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='evidence-check.md';a.click();});
'''
    return page('证据核对器', '', '粘贴一段陈述，逐句返回三态：有支撑（附档案深链）/部分支撑/未找到。核对是辅助定位，最终判断必须回到档案原文。', body, script)


def lesson_page(projects):
    data = json.dumps(projects, ensure_ascii=False).replace('<', '\\u003c')
    body = '''
<div class="panel col">
 <div class="row">
  <select class="sel" id="proj" style="flex:1;min-width:240px"></select>
  <select class="sel" id="grade"><option>小学</option><option selected>初中</option><option>高中</option></select>
  <button class="btn primary no-print" id="go">生成活动单</button>
  <button class="btn no-print" id="pr">打印</button>
 </div>
 <p class="lab">骨架需教师核读档案后使用；证据材料直接挂档案来源。</p>
</div>
<div class="res" id="out"></div>
<script type="application/json" id="projs">''' + data + '''</script>'''
    script = '''
const $=s=>document.querySelector(s);const P=JSON.parse(document.getElementById('projs').textContent);
$('#proj').innerHTML=P.map((p,i)=>`<option value="${i}">${p.name}（${p.year} ${p.level}）</option>`).join('');
const FOCUS={'小学':['观察并描述项目解决了什么问题','看图找一找：这个设计最巧妙的地方在哪','用自己的话讲给同桌听'],'初中':['对比项目方案与日常方案，说出约束差异','在档案里找一条支撑证据并标注来源','小组讨论：这个设计能搬到校园吗'],'高中':['从机制角度解释设计选择，并评估证据强度','梳理约束清单，提出一个可验证的改进假设','写一段带来源的论证短文']};
function render(){const p=P[+$('#proj').value];const g=$('#grade').value;const f=FOCUS[g];
 $('#out').innerHTML=`<div class="skel"><h4>活动单骨架 · ${g} · 需教师核读后使用</h4><dl><dt>项目</dt><dd>${p.name}（${p.year} ${p.level}）</dd><dt>学习目标</dt><dd>${f[0]}。</dd><dt>探究活动</dt><dd>${f[1]}。</dd><dt>证据材料</dt><dd><a href="${p.dossier}" target="_blank" rel="noopener">项目档案（含来源与版本）↗</a> 教师核对后选用。</dd><dt>讨论题</dt><dd>${f[2]}。</dd></dl><p class="small" style="margin-top:10px">骨架不是成品教案；未宣称试教反馈。</p></div>`;}
$('#go').addEventListener('click',render);$('#proj').addEventListener('change',render);$('#grade').addEventListener('change',render);
$('#pr').addEventListener('click',()=>window.print());render();
'''
    return page('备课助手', '', '选项目、选学段，生成活动单骨架（目标/活动/证据/讨论）。骨架结构来自既有课例规范，证据材料挂档案深链。', body, script)


# ---------- HTTP ----------

class Handler(SimpleHTTPRequestHandler):
    server_version = 'AppToolsM1/1.0'

    def log_message(self, *args):
        pass

    def _json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _html(self, text):
        body = text.encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        self._json({'error': 'read_only'}, 405)

    do_PUT = do_POST
    do_DELETE = do_POST

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip('/')
        args = parse_qs(parsed.query)
        if path in ('', '/tools'):
            return self._html(index_page())
        if path == '/tools/transfer':
            return self._html(transfer_page())
        if path == '/tools/calibrator':
            return self._html(calibrator_page())
        if path == '/tools/checker':
            return self._html(checker_page())
        if path == '/tools/lesson':
            projects = [{'name': meta['name'], 'year': meta['year'], 'level': meta['level'],
                         'dossier': DOSSIER + pid}
                        for pid, meta in project_titles().items() if pid in indexes()]
            projects.sort(key=lambda p: (-(p['level'] == '金奖'), -p['year'], p['name']))
            return self._html(lesson_page(projects[:24]))
        if path == '/tools/api/search':
            query = (args.get('q') or [''])[0][:MAX_QUERY_LEN]
            terms = split_terms(query)
            if not terms:
                return self._json({'error': 'empty_query'}, 400)
            projects = search_all(terms)
            return self._json({
                'query': terms, 'projects': projects,
                'warning': '本次查询未命中任何项目研究版。' if not projects else '',
                'note': '命中只表示可定位类比候选，不证明可迁移；候选一律 unknown。',
            })
        if path == '/tools/api/check':
            text = (args.get('text') or [''])[0][:MAX_TEXT_LEN]
            if not text.strip():
                return self._json({'error': 'empty_text'}, 400)
            return self._json(check_text(text))
        self._json({'error': 'not_found'}, 404)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8893)
    parser.add_argument('--host', default='127.0.0.1')
    args = parser.parse_args()
    if args.host not in ('127.0.0.1', 'localhost', '::1'):
        raise SystemExit('仅允许本机回环地址')
    count = len(indexes())
    print(f'已索引 {count} 个研究版项目；服务 http://{args.host}:{args.port}/tools/')
    with socketserver.ThreadingTCPServer((args.host, args.port), Handler) as server:
        server.allow_reuse_address = True
        server.serve_forever()


if __name__ == '__main__':
    main()
