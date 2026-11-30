# coding: utf-8
"""151/176 四款应用工具本机服务：迁移类比搜索、问题校准器、证据核对器、备课助手。

只读、仅 loopback、GET only、不写库、0 次模型调用。检索复用 126 归一化逐字匹配
（innovation_knowledge.search），索引为冻结研究版的只读投影。命中不等于可迁移；
未找到不等于证伪。流式端点按真实遍历进度逐行输出（NDJSON），动效由真实进度驱动。
"""
import argparse
import json
import re
import socketserver
import sys
import time
from http.server import SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
ASSETS = ROOT / 'extensions' / 'app-tools'

import innovation_knowledge as ik  # noqa: E402
import project_pipeline as pp  # noqa: E402
import research_workflow as rw  # noqa: E402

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


def indexable_projects(library):
    """枚举可建索引的项目：有当前研究版且版本完整；失败项目跳过不中断。"""
    lib = Path(library)
    ok = []
    for d in sorted(lib.iterdir()):
        if not d.is_dir():
            continue
        try:
            p = pp.project(lib, d.name)
            rev = 'research-%06d' % rw.current(p)['revision']
            rw.check_version(p, rev)
            ok.append((d.name, rev))
        except Exception:
            continue
    return ok


def indexes():
    """启动时一次性构建全部可检索项目的只读索引（冻结研究版）。"""
    global _INDEXES
    if _INDEXES is None:
        ok = indexable_projects(LIBRARY)
        _INDEXES = {}
        for pid, rev in ok:
            try:
                _INDEXES[pid] = ik.build_index(LIBRARY, pid, revision=rev)
            except Exception:
                continue
    return _INDEXES


def split_terms(query):
    return [t for t in re.split(r'[\s，,、；;]+', (query or '').strip()) if t][:8]


def project_entry(pid, index, matches):
    meta = project_titles().get(pid, {})
    candidates = []
    for m in matches:
        node = m['node']
        candidates.append({
            'node_id': node['id'], 'title': node.get('title', node['id']),
            'field': node['field'], 'dimensions': node['dimensions'],
            'evidence_state': node['evidence_state'],
            'terms': sorted({h['term'] for h in m['hits']}),
        })
    return {
        'project_id': pid, 'revision': index['revision'],
        'name': meta.get('name', pid), 'year': meta.get('year'), 'level': meta.get('level'),
        'dossier': DOSSIER + pid,
        'candidates': candidates,
    }


def search_project(pid, index, terms, limit=PER_PROJECT_LIMIT):
    hit = ik.search(index, functions=terms, limit=limit)
    return hit['matches']


def search_all(terms, max_projects=MAX_PROJECT_RESULTS):
    """跨项目逐字检索。候选一律保持 unknown 语义：只表示可定位类比，不证明可迁移。"""
    projects = []
    for pid, index in indexes().items():
        matches = search_project(pid, index, terms)
        if matches:
            projects.append(project_entry(pid, index, matches))
    projects.sort(key=lambda p: (-len(p['candidates']), p['project_id']))
    return projects[:max_projects]


def search_stream(terms):
    """逐项目扫描事件流：真实进度。hit 事件带完整候选卡。"""
    for pid, index in indexes().items():
        matches = search_project(pid, index, terms)
        if matches:
            yield {'type': 'hit', 'project': project_entry(pid, index, matches)}
        else:
            yield {'type': 'scan', 'project_id': pid}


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

def page(tool, title, intro, body, script):
    return '''<!doctype html><html lang="zh-CN" data-theme=""><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>''' + title + ''' · 好设计工具</title>
<link rel="stylesheet" href="/tools/assets/theme.css"></head>
<body data-tool="''' + tool + '''">
<canvas class="sky" aria-hidden="true"></canvas>
<header class="stage"><span class="mark">''' + title[0] + '''</span><div class="ttl"><b>''' + title + '''</b><span>好设计工具 · App Tools</span></div>
<div class="mets">''' + body.get('mets', '') + '''<button class="theme-toggle" id="theme-toggle" type="button" aria-label="切换深浅色">深色</button></div></header>
<div class="wrap"><main>
<div class="head"><h1>''' + title + '''</h1><p>''' + intro + '''</p></div>
''' + body['html'] + '''
<div class="disc">''' + body['disc'] + '''</div>
<footer class="foot">本机只读服务 · 0 次模型调用 · 检索基于冻结研究版 · <a href="/tools/">返回四款工具</a> · <a href="https://haoshejiguan.com/apps/" target="_blank" rel="noopener">应用中心 ↗</a></footer>
</main></div>
<script src="/tools/assets/common.js"></script>
<script>''' + script + '''</script></body></html>'''


def index_page():
    tools = [
        ('transfer', '迁移类比搜索', '青', '/tools/transfer/', '用你的约束扫描 103 个真实项目研究版，找到处理过类似机制的项目。'),
        ('calibrator', '问题校准器', '琥', '/tools/calibrator/', '三步追问把模糊想法生成 ProblemBrief 骨架，未知单列，可带入迁移搜索。'),
        ('checker', '证据核对器', '珊', '/tools/checker/', '逐句核对陈述在库中的证据支撑，三态判定带档案深链。'),
        ('lesson', '备课助手', '紫', '/tools/lesson/', '选项目选学段，生成活动单骨架，证据挂档案深链，可打印。'),
    ]
    cards = ''.join(
        '<a class="panel" data-tool="' + t[0] + '" style="display:block;position:relative" href="' + t[3] + '">'
        '<span class="mark" style="margin-bottom:10px">' + t[1][0] + '</span>'
        '<h2 style="font-size:17px">' + t[1] + '</h2>'
        '<p class="muted" style="margin-top:6px">' + t[4] + '</p></a>'
        for t in tools)
    html = ('<div class="col"><div class="head"><h1>好设计工具</h1>'
            '<p>四款应用工具的沉浸版。全部只读、本机运行、0 次模型调用；所有等待动画绑定真实工作进度。</p></div>'
            '<div class="col" style="grid-template-columns:repeat(auto-fill,minmax(240px,1fr));display:grid;gap:12px">'
            + cards + '</div><div class="disc">命中不等于可迁移 · 未找到不等于证伪 · 骨架不等于成品 · proposed 不等于确认</div>'
            '<footer class="foot">本机只读服务 · 检索基于冻结研究版 · <a href="https://haoshejiguan.com/apps/" target="_blank" rel="noopener">应用中心 ↗</a></footer></div>')
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1"><title>好设计工具 · App Tools</title>'
            '<link rel="stylesheet" href="/tools/assets/theme.css"></head><body><canvas class="sky" aria-hidden="true"></canvas>'
            '<div class="wrap" style="padding-top:40px">' + html + '</div>'
            '<script src="/tools/assets/common.js"></script></body></html>')


def transfer_page():
    mets = ('<div class="met"><span>索引项目</span><b id="m-total">-</b></div>'
            '<div class="met"><span>耗时 s</span><b id="m-time">-</b></div>'
            '<div class="met" style="--mc:var(--tool)"><span>命中项目</span><b id="m-hits">-</b></div>')
    body = '''
<div class="panel col">
 <div class="row"><input class="inp" id="q" placeholder="输入源语汇，空格分隔，如：钻取 软袋 层序" autocomplete="off"><button class="btn primary" id="go">开始扫描</button></div>
 <div class="row" id="examples">
  <button class="chip" data-q="钻取 软袋 层序">钻取 软袋 层序</button>
  <button class="chip" data-q="仿形 力位协同 限深">仿形 力位协同 限深</button>
  <button class="chip" data-q="直线度 抛光">直线度 抛光</button>
 </div>
</div>
<div class="col" style="margin-top:14px" id="scanbox" hidden>
 <p class="lab">正在逐项目扫描冻结研究版… <span class="mono" id="scan-progress"></span></p>
 <div class="scanband" id="band"></div>
</div>
<div class="res" id="out"></div>'''
    script = '''
const $=s=>document.querySelector(s);
fetch('/tools/api/stats').then(r=>r.json()).then(d=>GDT.setMet('m-total',d.indexed_projects));
document.querySelectorAll('#examples .chip').forEach(c=>c.addEventListener('click',()=>{$('#q').value=c.dataset.q;run();}));
let running=false;
async function run(){
 if(running)return;const q=$('#q').value.trim();if(!q)return;running=true;
 const t0=GDT.timer();$('#out').innerHTML='';GDT.setMet('m-hits',0);
 $('#scanbox').hidden=false;const band=$('#band');band.innerHTML='';
 const total=+($('#m-total').textContent)||103;
 for(let i=0;i<total;i++){const d=document.createElement('i');d.className='dot';band.appendChild(d);}
 const dots=band.children;let scanned=0,hits=0;
 const res=await fetch('/tools/api/search_stream?q='+encodeURIComponent(q));
 const reader=res.body.getReader();const dec=new TextDecoder();let buf='';
 for(;;){const {done,value}=await reader.read();if(done)break;buf+=dec.decode(value,{stream:true});
  const lines=buf.split('\\n');buf=lines.pop();
  for(const line of lines){if(!line.trim())continue;const ev=JSON.parse(line);
   if(ev.type==='scan'||ev.type==='hit'){if(scanned<dots.length){dots[scanned].className='dot '+(ev.type==='hit'?'hit':'scanned');}scanned++;
    $('#scan-progress').textContent=scanned+' / '+total;GDT.setMet('m-time',t0());
    if(ev.type==='hit'){hits++;GDT.setMet('m-hits',hits);addCard(ev.project,hits);}}}}
 $('#scan-progress').textContent='完成 '+scanned+' / '+total;GDT.setMet('m-time',t0());
 if(!hits){$('#out').innerHTML=`<div class="panel"><p><strong>零命中。</strong>这不是库里没有，是 110 评估确认的词表差距：任务侧语言和项目语言不重合。</p><p class="muted" style="margin-top:6px">换源语汇试试（真实项目里出现的词），或先去档案浏览。</p></div>`;}
 running=false;}
function addCard(p,i){const el=document.createElement('div');el.className='pcard';el.style.animationDelay=(i*0.05)+'s';
 el.innerHTML=`<h3>${p.name}<small>${p.year||''} ${p.level||''} · ${p.revision}</small></h3>${p.candidates.map(c=>`<div class="node"><strong>${c.title}</strong><span class="terms">命中：${c.terms.join('、')} · 维度 ${c.dimensions.join('/')} · <span class="tag ${c.evidence_state==='frozen_traceable'?'ok':'warn'}">${c.evidence_state==='frozen_traceable'?'冻结可追溯':'旧引用'}</span></span><span class="small mono">${c.node_id}</span></div>`).join('')}<p style="margin-top:10px"><a href="${p.dossier}" target="_blank" rel="noopener">去档案核对原文 ↗</a></p>`;
 $('#out').appendChild(el);}
$('#go').addEventListener('click',run);$('#q').addEventListener('keydown',e=>{if(e.key==='Enter')run()});
const q0=new URLSearchParams(location.search).get('q');if(q0){$('#q').value=q0;run();}
'''
    return page('transfer', '迁移类比搜索',
                '用你的约束扫描 103 个真实项目研究版，找到处理过类似机制的项目。扫描带上的每个光点是一个真实项目，点亮的节奏就是真实遍历进度。',
                {'html': body, 'mets': mets, 'disc': '命中只表示可定位类比候选，不证明可迁移；候选一律 unknown。'},
                script)


def calibrator_page():
    mets = ('<div class="met"><span>步骤</span><b id="m-step">1 / 4</b></div>')
    body = '''
<div class="panel col">
 <div class="stepper" id="stepper"><i class="on"></i><i></i><i></i><i></i></div>
 <div class="qcard" id="card"></div>
</div>
<div class="res" id="out"></div>'''
    script = '''
const $=s=>document.querySelector(s);
const STEPS=[
 {key:'object',q:'你想改进什么？',ph:'如：果园采摘机器人容易碰伤果子'},
 {key:'people',q:'谁最受影响？',ph:'如：果园经营者和分拣工人'},
 {key:'constraint',q:'最大的约束是什么？',ph:'如：不能增加太多成本，要适应不同果径'},
 {key:'unknown',q:'还有什么现在不知道？',ph:'如：伤果率基线、果径分布、现有方案成本。未知是资产，写出来后进核实清单。'}];
const ans={};let cur=0;
function renderStep(){const s=STEPS[cur];GDT.setMet('m-step',(cur+1)+' / 4');
 document.querySelectorAll('#stepper i').forEach((el,i)=>el.className=i<=cur?'on':'');
 const c=$('#card');c.innerHTML='';
 const h=document.createElement('h2');h.textContent=s.q;const inp=document.createElement('textarea');
 inp.className='ta big';inp.placeholder=s.ph;inp.value=ans[s.key]||'';
 const row=document.createElement('div');row.className='row';
 if(cur>0){const back=document.createElement('button');back.className='btn';back.textContent='上一步';back.onclick=()=>{ans[s.key]=inp.value;cur--;renderStep();};row.appendChild(back);}
 const next=document.createElement('button');next.className='btn primary';next.textContent=cur<3?'下一步':'生成骨架';
 next.onclick=()=>{ans[s.key]=inp.value;if(cur<3){cur++;renderStep();}else{renderSkeleton();}};row.appendChild(next);
 const hint=document.createElement('p');hint.className='lab';hint.textContent='Enter 下一步，Shift+Enter 换行';
 c.append(h,inp,row,hint);inp.focus();
 inp.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();next.click();}});}
function terms(){return (ans.constraint||'').split(/[，,、；;\\s]+/).filter(Boolean).slice(0,4).join(' ')}
function skeletonMd(){return ['# 问题简报骨架（proposed，待确认）','','- 对象：'+ans.object,'- 人群：'+ans.people,'- 约束：'+ans.constraint,'- 未知与待澄清：'+(ans.unknown||'未填写'),'- 状态：proposed（未经当事人确认，不得升级为 confirmed）','- 建议检索词（源语汇候选）：'+terms(),'','> 由问题校准器生成。骨架不是结论，所有字段需人工逐项确认。'].join('\\n')}
function renderSkeleton(){$('#card').innerHTML='';$('#card').style.display='none';GDT.setMet('m-step','完成');
 const div=document.createElement('div');div.innerHTML=`<div class="skel"><div class="row" style="justify-content:space-between"><h4>问题简报骨架</h4><span class="stamp drop">PROPOSED · 待确认</span></div><dl><dt>对象</dt><dd>${ans.object||'（未填）'}</dd><dt>人群</dt><dd>${ans.people||'（未填）'}</dd><dt>约束</dt><dd>${ans.constraint||'（未填）'}</dd><dt>未知与待澄清</dt><dd>${ans.unknown||'（未填）'}</dd><dt>建议检索词</dt><dd>${terms()||'（无）'}</dd></dl><p class="small" style="margin-top:12px">骨架不是结论：所有 proposed 字段需要当事人逐项确认，未知不隐藏。</p><div class="row no-print" style="margin-top:14px"><button class="btn primary" id="toT">带入迁移搜索</button><button class="btn" id="dl">下载 Markdown</button><button class="btn" id="re">重新校准</button></div></div>`;
 $('#out').innerHTML='';$('#out').appendChild(div);
 div.querySelector('#toT').onclick=()=>{location.href='/tools/transfer/?q='+encodeURIComponent(terms())};
 div.querySelector('#dl').onclick=()=>{const b=new Blob([skeletonMd()],{type:'text/markdown'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='problem-brief-draft.md';a.click();};
 div.querySelector('#re').onclick=()=>{cur=0;$('#out').innerHTML='';$('#card').style.display='';renderStep();};}
renderStep();
'''
    return page('calibrator', '问题校准器',
                '把模糊想法追问成 ProblemBrief 骨架。一步一屏，未知是独立一屏——它不是附录，是资产。',
                {'html': body, 'mets': mets, 'disc': '追问记录不是客户确认；骨架全部字段保持 proposed，未知单列显式保留。'},
                script)


def checker_page():
    mets = ('<div class="met" style="--mc:var(--ok)"><span>有支撑</span><b id="m-ok">-</b></div>'
            '<div class="met" style="--mc:var(--warn)"><span>部分支撑</span><b id="m-partial">-</b></div>'
            '<div class="met" style="--mc:var(--err)"><span>未找到</span><b id="m-no">-</b></div>')
    body = '''
<div class="panel col">
 <textarea class="ta" id="text">嫦娥五/六号任务完成了月球无人自主钻取采样返回。
该钻取采样系统已出口到十个国家。
钻取采样保留了月壤的层序信息。</textarea>
 <div class="row no-print"><button class="btn primary" id="go">逐句核对</button><button class="btn" id="sample">填入演示文本</button><button class="btn" id="dl">导出核对记录</button></div>
</div>
<div class="res" id="out"></div>'''
    script = '''
const $=s=>document.querySelector(s);let last=[],running=false;
const V={supported:['有支撑','ok'],partial:['部分支撑','warn'],not_found:['未找到','err']};
const DEMO='嫦娥五/六号任务完成了月球无人自主钻取采样返回。\\n该钻取采样系统已出口到十个国家。\\n钻取采样保留了月壤的层序信息。';
$('#sample').addEventListener('click',()=>{$('#text').value=DEMO;});
async function run(){if(running)return;const text=$('#text').value.trim();if(!text)return;running=true;last=[];
 ['m-ok','m-partial','m-no'].forEach(id=>GDT.setMet(id,0));$('#out').innerHTML='';
 const res=await fetch('/tools/api/check_stream?text='+encodeURIComponent(text));
 const reader=res.body.getReader();const dec=new TextDecoder();let buf='';
 const rows=new Map();
 for(;;){const {done,value}=await reader.read();if(done)break;buf+=dec.decode(value,{stream:true});
  const lines=buf.split('\\n');buf=lines.pop();
  for(const line of lines){if(!line.trim())continue;const ev=JSON.parse(line);
   if(ev.type==='scanning'){const row=document.createElement('div');row.className='sline scanning';row.innerHTML=`<span class="tag info">核对中</span><div><p>${ev.sentence}</p></div>`;rows.set(ev.i,row);$('#out').appendChild(row);}
   if(ev.type==='verdict'){const row=rows.get(ev.i);const r=ev.result;last.push(r);const v=V[r.verdict];
    row.className='sline reveal';row.innerHTML=`<span class="tag ${v[1]}">${v[0]}</span><div><p>${r.sentence}</p>${r.candidates.length?`<p class="cands">候选：${r.candidates.map(c=>`<a href="${c.dossier}" target="_blank" rel="noopener">${c.title}（${c.project_id}）↗</a>`).join('；')}</p>`:'<p class="cands">库内未定位，不得当作事实发布；不等于证伪。</p>'}</div>`;
    const n=last.filter(x=>x.verdict===r.verdict).length;GDT.setMet(r.verdict==='supported'?'m-ok':r.verdict==='partial'?'m-partial':'m-no',n);}}}
 const note=document.createElement('p');note.className='disc';note.textContent='核对为逐字定位辅助：未找到不等于证伪，只表示库内未定位；有支撑也需人工核对原文。';$('#out').appendChild(note);running=false;}
$('#go').addEventListener('click',run);
$('#dl').addEventListener('click',()=>{if(!last.length)return;const md=['# 证据核对记录','',...last.map(s=>`- [${V[s.verdict][0]}] ${s.sentence}${s.candidates.length?('（候选：'+s.candidates.map(c=>c.project_id+' '+c.node_id).join('；')+'）'):''}`),'','> 核对为逐字定位辅助，未找到不等于证伪。'].join('\\n');
 const b=new Blob([md],{type:'text/markdown'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='evidence-check.md';a.click();});
'''
    return page('checker', '证据核对器',
                '粘贴一段陈述，逐句核对它在项目库中的证据支撑。扫描的节奏就是真实核对的节奏——扫过的句子翻开成三态卡。',
                {'html': body, 'mets': mets, 'disc': '未找到不等于证伪；有支撑也需回到档案原文人工核对；不打可信度总分。'},
                script)


def lesson_page(projects):
    data = json.dumps(projects, ensure_ascii=False).replace('<', '\\u003c')
    mets = ('<div class="met"><span>可选项目</span><b id="m-proj">-</b></div>')
    body = '''
<div class="panel col">
 <div class="row" style="justify-content:space-between"><span class="lab">选择项目（金奖优先）</span>
 <div class="seg" id="grade"><button aria-pressed="false">小学</button><button aria-pressed="true">初中</button><button aria-pressed="false">高中</button></div></div>
 <div class="pgrid" id="projs"></div>
 <div class="row no-print"><button class="btn primary" id="go">生成活动单</button><button class="btn" id="pr">打印</button></div>
</div>
<div class="res" id="out"></div>
<script type="application/json" id="proj-data">''' + data + '''</script>'''
    script = '''
const $=s=>document.querySelector(s);const P=JSON.parse(document.getElementById('proj-data').textContent);
GDT.setMet('m-proj',P.length);let sel=0;
const FOCUS={'小学':['观察并描述项目解决了什么问题','看图找一找：这个设计最巧妙的地方在哪','用自己的话讲给同桌听'],'初中':['对比项目方案与日常方案，说出约束差异','在档案里找一条支撑证据并标注来源','小组讨论：这个设计能搬到校园吗'],'高中':['从机制角度解释设计选择，并评估证据强度','梳理约束清单，提出一个可验证的改进假设','写一段带来源的论证短文']};
const grid=$('#projs');
grid.innerHTML=P.map((p,i)=>`<button class="ppick" data-i="${i}" aria-pressed="${i===0}"><b>${p.name}</b><span>${p.year} · ${p.level}</span></button>`).join('');
grid.querySelectorAll('.ppick').forEach(b=>b.addEventListener('click',()=>{sel=+b.dataset.i;grid.querySelectorAll('.ppick').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));render();}));
let grade='初中';
document.querySelectorAll('#grade button').forEach(b=>b.addEventListener('click',()=>{grade=b.textContent;document.querySelectorAll('#grade button').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));render();}));
function render(){const p=P[sel];const f=FOCUS[grade];
 $('#out').innerHTML=`<div class="skel"><div class="row" style="justify-content:space-between"><h4>活动单骨架 · ${grade}</h4><span class="stamp drop">需教师核读</span></div><dl><dt>项目</dt><dd>${p.name}（${p.year} ${p.level}）</dd><dt>学习目标</dt><dd>${f[0]}。</dd><dt>探究活动</dt><dd>${f[1]}。</dd><dt>证据材料</dt><dd><a href="${p.dossier}" target="_blank" rel="noopener">项目档案（含来源与版本）↗</a> 教师核对后选用。</dd><dt>讨论题</dt><dd>${f[2]}。</dd></dl><p class="small" style="margin-top:12px">骨架不是成品教案；未宣称试教反馈。</p></div>`;}
$('#go').addEventListener('click',render);$('#pr').addEventListener('click',()=>window.print());render();
'''
    return page('lesson', '备课助手',
                '选项目、选学段，活动单骨架逐块落版。证据材料直接挂档案深链，打印自动切换纯净纸张版。',
                {'html': body, 'mets': mets, 'disc': '骨架需教师核读档案后使用；不宣称试教反馈。'},
                script)


# ---------- HTTP ----------

class Handler(SimpleHTTPRequestHandler):
    server_version = 'AppTools/2.0'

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

    def _asset(self, name):
        if '/' in name or '..' in name or not name:
            return self._json({'error': 'not_found'}, 404)
        path = ASSETS / name
        if not path.is_file() or path.suffix not in ('.css', '.js'):
            return self._json({'error': 'not_found'}, 404)
        body = path.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', 'text/css; charset=utf-8' if path.suffix == '.css' else 'text/javascript; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _stream(self, events):
        self.send_response(200)
        self.send_header('Content-Type', 'application/x-ndjson; charset=utf-8')
        self.send_header('Connection', 'close')
        self.end_headers()
        try:
            for event in events:
                self.wfile.write(json.dumps(event, ensure_ascii=False).encode('utf-8') + b'\n')
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass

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
        if path.startswith('/tools/assets/'):
            return self._asset(path[len('/tools/assets/'):])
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
        if path == '/tools/api/stats':
            return self._json({'indexed_projects': len(indexes()), 'read_only': True, 'model_calls': 0})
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
        if path == '/tools/api/search_stream':
            query = (args.get('q') or [''])[0][:MAX_QUERY_LEN]
            terms = split_terms(query)
            if not terms:
                return self._json({'error': 'empty_query'}, 400)
            return self._stream(search_stream(terms))
        if path == '/tools/api/check':
            text = (args.get('text') or [''])[0][:MAX_TEXT_LEN]
            if not text.strip():
                return self._json({'error': 'empty_text'}, 400)
            return self._json(check_text(text))
        if path == '/tools/api/check_stream':
            text = (args.get('text') or [''])[0][:MAX_TEXT_LEN]
            sentences = split_sentences(text)
            if not sentences:
                return self._json({'error': 'empty_text'}, 400)

            def events():
                for i, sentence in enumerate(sentences):
                    yield {'type': 'scanning', 'i': i, 'sentence': sentence}
                    yield {'type': 'verdict', 'i': i, 'result': check_sentence(sentence)}

            return self._stream(events())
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
