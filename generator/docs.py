"""Playbook and portal templates on the shared paged-report design system."""

from __future__ import annotations

import base64
import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .paged_report import (
    _MISSING,
    ReportValidationError,
    _boolean,
    _default_css_path,
    _escape,
    _head,
    _is_english,
    _list,
    _mapping,
    _normalize_meta,
    _optional_text,
    _reject_unknown,
    _render_component,
    _required_text,
    _safe_css,
    _safe_href,
    _slug,
    _superseded_banner,
    _validate_component,
)

IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}
DOC_TYPES = ("report", "playbook", "data", "other")
DOC_STATUSES = ("current", "draft", "superseded", "archived")

LABELS = {
    "zh": {
        "contents": "目录", "intent": "这份手册解决什么", "problem": "要解决的问题", "outcome": "完成后的效果",
        "step": "第 {n} 步", "path": "操作路径：", "warning": "高风险提示：", "mistakes": "常见错误：",
        "rollback": "如何撤回：", "search": "搜索", "search_hint": "输入关键词定位章节，例如：退款、改价",
        "no_hit": "没有找到匹配的章节，换个说法试试", "print": "打印 / 保存 PDF",
        "current": "当前有效", "draft": "草稿", "superseded": "已被取代", "archived": "已归档",
        "group_current": "当前有效文档", "group_draft": "草稿与待确认", "group_history": "历史版本（{n}）",
        "updated": "更新于", "report": "报告", "playbook": "操作手册", "data": "数据表", "other": "其他",
        "done": "已完成", "confirm": "待客户确认", "provide": "待客户提供资料", "details": "展开细节",
        "default": "默认答案：", "overview": "总览", "count_done": "已完成", "count_confirm": "待确认",
        "count_provide": "待提供资料", "unit": "条", "pending": "待确认", "answered": "已回：",
        "copy": "复制结果", "copied": "已复制，粘贴回聊天即可。", "copy_failed": "没能自动复制，请长按下面的文字手动复制。",
        "sep": "；", "colon": "：",
    },
    "en": {
        "contents": "Contents", "intent": "What this guide solves", "problem": "Problem", "outcome": "Outcome",
        "step": "Step {n}", "path": "Where: ", "warning": "Warning: ", "mistakes": "Common mistakes: ",
        "rollback": "How to undo: ", "search": "Search", "search_hint": "Type a keyword to jump to a section",
        "no_hit": "No matching section. Try another word.", "print": "Print / Save PDF",
        "current": "Current", "draft": "Draft", "superseded": "Superseded", "archived": "Archived",
        "group_current": "Current documents", "group_draft": "Drafts", "group_history": "History ({n})",
        "updated": "Updated", "report": "Report", "playbook": "Playbook", "data": "Data", "other": "Other",
        "done": "Done", "confirm": "Needs your confirmation", "provide": "Needs your files", "details": "Details",
        "default": "Default: ", "overview": "Overview", "count_done": "Done", "count_confirm": "To confirm",
        "count_provide": "Files to send", "unit": "", "pending": "Not answered", "answered": "Answered: ",
        "copy": "Copy answers", "copied": "Copied. Paste it back into the chat.", "copy_failed": "Could not copy automatically. Select the text below and copy it.",
        "sep": "; ", "colon": ": ",
    },
}
STATUS_CLASS = {"current": "tag green", "draft": "tag blue", "superseded": "tag amber", "archived": "tag"}
ITEM_STATUSES = ("done", "confirm", "provide")
ITEM_CLASS = {"done": "tag green", "confirm": "tag amber", "provide": "tag blue"}

# Opt-in answer form. Static like SEARCH_SCRIPT: labels come from data-* attributes and are written with
# textContent/value only. Answers persist in localStorage under the key the renderer puts on #fb-overview.
FEEDBACK_SCRIPT = """(function(){
var ov=document.getElementById('fb-overview');if(!ov)return;
var L=JSON.parse(ov.getAttribute('data-fb-labels')),key=ov.getAttribute('data-fb-key')+'|'+location.pathname;
var blocks=[].slice.call(document.querySelectorAll('.fb[data-fb]')),saved={};
try{saved=JSON.parse(localStorage.getItem(key)||'{}')||{};}catch(e){}
function read(b){var r=b.querySelector('input[type=radio]:checked'),c=b.querySelector('input[type=checkbox]'),
f=b.querySelector('textarea');return {choice:r?r.value:'',check:!!(c&&c.checked),fill:f?f.value:''};}
function answer(b){var s=read(b),p=[];if(s.choice)p.push(s.choice);
if(s.check)p.push(b.getAttribute('data-check'));
if(s.fill.trim())p.push(b.getAttribute('data-fill')+L.colon+s.fill.trim());return p.join(L.sep);}
blocks.forEach(function(b){var s=saved[b.getAttribute('data-fb')];if(!s)return;
[].forEach.call(b.querySelectorAll('input[type=radio]'),function(r){r.checked=r.value===s.choice;});
var c=b.querySelector('input[type=checkbox]');if(c)c.checked=!!s.check;
var f=b.querySelector('textarea');if(f&&typeof s.fill==='string')f.value=s.fill;});
function update(){var left={confirm:0,provide:0};blocks.forEach(function(b){var a=answer(b),k=b.getAttribute('data-kind');
if(!a&&k in left)left[k]++;var st=document.querySelector('[data-fb-state="'+b.getAttribute('data-fb')+'"]');
if(st){st.textContent=a?L.answered+a:L.pending;st.className='fb-state'+(a?' fb-done':'');}});
for(var k in left){var n=ov.querySelector('[data-fb-count='+k+']');if(n)n.textContent=left[k];}}
function save(){var all={};blocks.forEach(function(b){all[b.getAttribute('data-fb')]=read(b);});
try{localStorage.setItem(key,JSON.stringify(all));}catch(e){}update();}
document.addEventListener('input',function(e){if(e.target.closest&&e.target.closest('.fb'))save();});
document.addEventListener('change',function(e){if(e.target.closest&&e.target.closest('.fb'))save();});
function text(){return [ov.getAttribute('data-fb-title')].concat(blocks.map(function(b){
return b.getAttribute('data-title')+L.colon+(answer(b)||L.pending);})).join('\\n');}
function show(box,t,msg){var out=box.querySelector('.fb-out'),m=box.querySelector('.fb-msg');
out.hidden=false;out.value=t;m.textContent=msg;m.className='fb-msg'+(msg===L.copied?'':' fb-fail');}
document.addEventListener('click',function(e){var btn=e.target.closest&&e.target.closest('.fb-copy');if(!btn)return;
var box=btn.parentNode,t=text();function fallback(){show(box,t,L.copy_failed);var out=box.querySelector('.fb-out');
out.focus();out.select();out.setSelectionRange(0,t.length);try{if(document.execCommand('copy'))show(box,t,L.copied);}catch(x){}}
if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(t).then(function(){show(box,t,L.copied);},fallback);
else fallback();});
update();
})();"""

# Static script: reads only the rendered DOM and writes with textContent, so no data is interpolated here.
SEARCH_SCRIPT = """(function(){
var q=document.getElementById('pb-q'),out=document.getElementById('pb-results');
function norm(t){return String(t||'').normalize('NFKC').toLowerCase();}
var idx=[].map.call(document.querySelectorAll('.pb-section'),function(s){
return {id:s.id,title:s.getAttribute('data-title'),text:norm(s.getAttribute('data-keywords')+' '+s.textContent)};});
function flash(el){el.classList.remove('pb-hit');void el.offsetWidth;el.classList.add('pb-hit');
setTimeout(function(){el.classList.remove('pb-hit');},2200);}
function go(id){var el=document.getElementById(id);if(!el)return;out.hidden=true;
el.scrollIntoView({behavior:'smooth',block:'start'});history.replaceState(null,'','#'+id);flash(el);}
function hits(){var terms=norm(q.value).split(/\\s+/).filter(Boolean);
return terms.length?idx.filter(function(e){return terms.every(function(t){return e.text.indexOf(t)>-1;});}):null;}
q.addEventListener('input',function(){var h=hits();out.textContent='';out.hidden=!h;if(!h)return;
if(!h.length){var li=document.createElement('li');li.textContent=out.getAttribute('data-empty');out.appendChild(li);return;}
h.forEach(function(e){var li=document.createElement('li'),a=document.createElement('a');
a.href='#'+e.id;a.textContent=e.title;li.appendChild(a);out.appendChild(li);});});
q.addEventListener('keydown',function(ev){if(ev.key==='Enter'){var h=hits();if(h&&h.length)go(h[0].id);}
if(ev.key==='Escape'){q.value='';out.hidden=true;}});
document.addEventListener('click',function(ev){var a=ev.target.closest&&ev.target.closest('.pb-results a,.toc a,.pb-rail a');
if(a){ev.preventDefault();go(dec(a.getAttribute('href').slice(1)));}
if(ev.target.closest&&ev.target.closest('.pb-print'))window.print();});
function dec(h){try{return decodeURIComponent(h);}catch(e){return h;}}
function onHash(){var t=location.hash&&document.getElementById(dec(location.hash.slice(1)));if(t)flash(t);}
window.addEventListener('hashchange',onHash);onHash();
var rail=[].slice.call(document.querySelectorAll('.pb-rail a'));
if(rail.length&&'IntersectionObserver' in window){var io=new IntersectionObserver(function(es){es.forEach(function(e){
if(!e.isIntersecting)return;rail.forEach(function(a){if(a.getAttribute('href')==='#'+e.target.id)a.setAttribute('aria-current','true');
else a.removeAttribute('aria-current');});});},{rootMargin:'-15% 0px -70% 0px'});
idx.forEach(function(e){io.observe(document.getElementById(e.id));});}
})();"""


def _labels(meta: Mapping[str, Any]) -> dict[str, str]:
    return LABELS["en" if _is_english(meta) else "zh"]


def _css(feedback: bool = False) -> str:
    templates = _default_css_path().parent
    files = ("base.css", "docs.css", "feedback.css") if feedback else ("base.css", "docs.css")
    return _safe_css("\n".join(templates.joinpath(name).read_text(encoding="utf-8") for name in files))


def _paragraphs(text: str, css_class: str = "") -> str:
    class_attr = f' class="{css_class}"' if css_class else ""
    return "".join(
        f"<p{class_attr}>{_escape(chunk.strip())}</p>"
        for chunk in re.split(r"\n\s*\n", text)
        if chunk.strip()
    )


def _hero(meta: Mapping[str, Any]) -> list[str]:
    eyebrow = " · ".join(part for part in (meta["client"], meta["category"]) if part)
    parts = ['<div class="hero">', f'<p class="eyebrow">{_escape(eyebrow)}</p>', f'<h1>{_escape(meta["title"])}</h1>']
    if meta["subtitle"]:
        parts.append(f'<p class="subtitle">{_escape(meta["subtitle"])}</p>')
    values = [value for value in (meta["date"], meta["version"], meta["project"]) if value]
    if values:
        parts.append('<div class="meta">' + "".join(f"<span>{_escape(v)}</span>" for v in values) + "</div>")
    parts.append("</div>")
    return parts


def _image_src(src: str, field: str, base_dir: Path) -> str:
    if re.fullmatch(r"data:image/(png|jpeg|gif|webp);base64,[A-Za-z0-9+/=\s]+", src):
        return src
    if re.match(r"[A-Za-z][A-Za-z0-9+.-]*:|//", src):
        raise ReportValidationError(f"{field} must be a local image path or data:image base64 URI")
    root = base_dir.resolve()
    path = (root / src).resolve()
    if root not in path.parents:  # resolved path must stay inside the JSON folder (blocks ../ and outside absolute paths)
        raise ReportValidationError(f"{field} must stay inside the folder of the input JSON")
    mime = IMAGE_TYPES.get(path.suffix.lower())
    if not mime:
        raise ReportValidationError(f"{field} must be a .png, .jpg, .gif or .webp file")
    try:
        payload = path.read_bytes()
    except OSError as exc:
        raise ReportValidationError(f"{field} cannot be read: {src}") from exc
    return f"data:{mime};base64,{base64.b64encode(payload).decode('ascii')}"


def _text_list(value: Any, field: str) -> list[str]:
    return [_required_text(item, f"{field}[{i}]") for i, item in enumerate(_list(value, field))]


def _normalize_step(value: Any, field: str, base_dir: Path) -> dict[str, Any]:
    step = _mapping(value, field)
    _reject_unknown(step, {"title", "path", "body", "image", "warning", "mistakes", "rollback"}, field)
    out: dict[str, Any] = {"title": _required_text(step.get("title", _MISSING), f"{field}.title")}
    for key in ("path", "body", "warning", "rollback"):
        out[key] = _optional_text(step.get(key, _MISSING), f"{field}.{key}")
    out["mistakes"] = _text_list(step.get("mistakes", []), f"{field}.mistakes")
    out["image"] = _normalize_image(step["image"], f"{field}.image", base_dir) if "image" in step else None
    return out


def _normalize_image(value: Any, field: str, base_dir: Path) -> dict[str, str]:
    image = _mapping(value, field)
    _reject_unknown(image, {"src", "alt", "caption"}, field)
    return {
        "src": _image_src(_required_text(image.get("src", _MISSING), f"{field}.src"), f"{field}.src", base_dir),
        "alt": _required_text(image.get("alt", _MISSING), f"{field}.alt"),
        "caption": _optional_text(image.get("caption", _MISSING), f"{field}.caption"),
    }


def _normalize_confirm(value: Any, field: str) -> dict[str, Any]:
    confirm = _mapping(value, field)
    _reject_unknown(confirm, {"default", "options", "fill", "check"}, field)
    options = _text_list(confirm.get("options", []), f"{field}.options")
    if len(set(options)) != len(options):
        raise ReportValidationError(f"{field}.options must not repeat")
    out = {
        "default": _optional_text(confirm.get("default", _MISSING), f"{field}.default"),
        "options": options,
        # present means non-blank, as in the schema
        "fill": _required_text(confirm["fill"], f"{field}.fill") if "fill" in confirm else "",
        "check": _required_text(confirm["check"], f"{field}.check") if "check" in confirm else "",
    }
    if not (options or out["fill"] or out["check"]):
        raise ReportValidationError(f"{field} needs options, fill or check")
    return out


def _normalize_playbook(data: Any, base_dir: Path) -> dict[str, Any]:
    data = _mapping(data, "playbook")
    _reject_unknown(data, {"template", "meta", "intent", "toc", "sections"}, "playbook")
    meta = _normalize_meta(data.get("meta"))
    intent = _mapping(data.get("intent"), "intent")
    _reject_unknown(intent, {"problem", "outcome"}, "intent")
    sections = _list(data.get("sections", _MISSING), "sections")
    if not sections:
        raise ReportValidationError("sections must contain at least one section")
    used: set[str] = set()
    normalized = []
    for index, value in enumerate(sections):
        field = f"sections[{index}]"
        section = _mapping(value, field)
        _reject_unknown(
            section,
            {"id", "title", "summary", "keywords", "components", "steps", "status", "image", "details", "confirm"},
            field,
        )
        status = _optional_text(section.get("status", _MISSING), f"{field}.status")
        if status and status not in ITEM_STATUSES:
            raise ReportValidationError(f"{field}.status must be one of {', '.join(ITEM_STATUSES)}")
        title = _required_text(section.get("title", _MISSING), f"{field}.title")
        section_id = _slug(_optional_text(section.get("id", _MISSING), f"{field}.id", title), f"section-{index + 1}")
        if section_id in used:
            raise ReportValidationError(f"duplicate section id: {section_id}")
        used.add(section_id)
        steps = [
            _normalize_step(s, f"{field}.steps[{i}]", base_dir)
            for i, s in enumerate(_list(section.get("steps", []), f"{field}.steps"))
        ]
        step_ids = {f"{section_id}-step-{n}" for n in range(1, len(steps) + 1)}
        if step_ids & used:  # generated step anchors share the page's id namespace
            raise ReportValidationError(f"section id collides with a step anchor: {sorted(step_ids & used)[0]}")
        used |= step_ids
        normalized.append(
            {
                "id": section_id,
                "title": title,
                "summary": _optional_text(section.get("summary", _MISSING), f"{field}.summary"),
                "keywords": _text_list(section.get("keywords", []), f"{field}.keywords"),
                "components": [
                    _validate_component(c, f"{field}.components[{i}]")
                    for i, c in enumerate(_list(section.get("components", []), f"{field}.components"))
                ],
                "steps": steps,
                "status": status,
                "image": _normalize_image(section["image"], f"{field}.image", base_dir) if "image" in section else None,
                "details": [
                    _normalize_step(s, f"{field}.details[{i}]", base_dir)
                    for i, s in enumerate(_list(section.get("details", []), f"{field}.details"))
                ],
                "confirm": _normalize_confirm(section["confirm"], f"{field}.confirm") if "confirm" in section else None,
            }
        )
    return {
        "meta": meta,
        "intent": {
            "problem": _required_text(intent.get("problem", _MISSING), "intent.problem"),
            "outcome": _required_text(intent.get("outcome", _MISSING), "intent.outcome"),
        },
        "toc": _boolean(data.get("toc", _MISSING), "toc", True),
        "sections": normalized,
    }


def _figure(image: Mapping[str, str]) -> str:
    caption = f'<figcaption>{_escape(image["caption"])}</figcaption>' if image["caption"] else ""
    return f'<figure><img src="{_escape(image["src"])}" alt="{_escape(image["alt"])}">{caption}</figure>'


def _render_step(step: Mapping[str, Any], step_id: str, number: int, labels: Mapping[str, str]) -> str:
    """Numbered step card; number 0 renders an unnumbered, anchorless card (used inside section details)."""
    parts = [
        f'<li class="pb-step" id="{_escape(step_id)}">' if number else '<li class="pb-step fb-fact">',
        f'<p class="pb-step-no">{_escape(labels["step"].format(n=number))}</p>' if number else "",
        f'<h3>{_escape(step["title"])}</h3>',
    ]
    if step["path"]:
        parts.append(f'<p class="pb-path"><strong>{labels["path"]}</strong><code>{_escape(step["path"])}</code></p>')
    if step["body"]:
        parts.append(_paragraphs(step["body"]))
    if step["image"]:
        parts.append(_figure(step["image"]))
    if step["warning"]:
        parts.append(f'<div class="callout red pb-warning"><strong>{labels["warning"]}</strong>{_escape(step["warning"])}</div>')
    if step["mistakes"]:
        items = "".join(f"<li>{_escape(m)}</li>" for m in step["mistakes"])
        parts.append(f'<div class="callout amber pb-mistakes"><strong>{labels["mistakes"]}</strong><ul>{items}</ul></div>')
    if step["rollback"]:
        parts.append(f'<div class="callout green pb-rollback"><strong>{labels["rollback"]}</strong>{_escape(step["rollback"])}</div>')
    parts.append("</li>")
    return "".join(parts)


def render_playbook(data: Mapping[str, Any], base_dir: Path | None = None) -> str:
    """Render an operations playbook: intent, anchored sections, step cards and offline search."""
    playbook = _normalize_playbook(data, base_dir or Path.cwd())
    meta = playbook["meta"]
    labels = _labels(meta)
    feedback = [s for s in playbook["sections"] if s["confirm"]]
    parts = [
        *_head(meta, _css(any(s["status"] or s["image"] or s["details"] or s["confirm"] for s in playbook["sections"]))),
        "<body>",
        '<div class="page doc" data-template="playbook">',
        _superseded_banner(meta),
        # search sits before the cover so it is on the first screen and sticks from scrollY=0
        '<div class="pb-search" role="search">',
        f'<label for="pb-q">{labels["search"]}</label>',
        f'<input id="pb-q" type="search" placeholder="{labels["search_hint"]}" autocomplete="off">',
        f'<button type="button" class="pb-print">{labels["print"]}</button>',
        f'<ul id="pb-results" class="pb-results" hidden data-empty="{labels["no_hit"]}"></ul>',
        "</div>",
        '<div class="report-page cover doc-cover">',
        *_hero(meta),
        f'<h2 class="pb-intent-title">{labels["intent"]}</h2>',
        '<div class="grid two pb-intent">',
        f'<div class="card"><h3>{labels["problem"]}</h3>{_paragraphs(playbook["intent"]["problem"])}</div>',
        f'<div class="card"><h3>{labels["outcome"]}</h3>{_paragraphs(playbook["intent"]["outcome"])}</div>',
        "</div>",
    ]
    if playbook["toc"]:
        parts.append(f'<nav class="toc"><h2>{labels["contents"]}</h2><ol>')
        parts.extend(
            f'<li><a href="#{_escape(s["id"])}">{_escape(s["title"])}</a></li>' for s in playbook["sections"]
        )
        parts.append("</ol></nav>")
    parts.append("</div>")
    if playbook["toc"]:  # wide-screen side rail; the cover TOC above stays the printed one
        parts.append(f'<nav class="pb-rail" aria-label="{labels["contents"]}"><p>{labels["contents"]}</p><ol>')
        parts.extend(
            f'<li><a href="#{_escape(s["id"])}">{_escape(s["title"])}</a></li>' for s in playbook["sections"]
        )
        parts.append("</ol></nav>")
    parts.append('<main class="report-page doc-main">')
    if feedback:
        parts.append(_render_overview(playbook, feedback, labels))
    for section in playbook["sections"]:
        parts.append(
            f'<section id="{_escape(section["id"])}" class="pb-section" data-title="{_escape(section["title"])}"'
            f' data-keywords="{_escape(" ".join(section["keywords"]))}">'
        )
        parts.append(f'<h2>{_escape(section["title"])}</h2>')
        if section["status"]:
            status = section["status"]
            parts.append(f'<p class="fb-status"><span class="{ITEM_CLASS[status]}">{labels[status]}</span></p>')
        if section["summary"]:
            parts.append(_paragraphs(section["summary"], "pb-summary"))
        if section["image"]:
            parts.append(_figure(section["image"]))
        parts.extend(_render_component(c) for c in section["components"])
        if section["steps"]:
            parts.append('<ol class="pb-steps">')
            parts.extend(
                _render_step(step, f'{section["id"]}-step-{n}', n, labels)
                for n, step in enumerate(section["steps"], start=1)
            )
            parts.append("</ol>")
        if section["details"]:
            parts.append(f'<details class="fb-details"><summary>{labels["details"]}</summary><ol class="pb-steps">')
            parts.extend(_render_step(step, "", 0, labels) for step in section["details"])
            parts.append("</ol></details>")
        if section["confirm"]:
            parts.append(_render_confirm(section, labels))
        parts.append("</section>")
    if feedback:
        parts.append(_copy_box(labels))
    parts.extend(
        [
            f'<div class="footer"><p>{_escape(meta["footer"])}</p></div>',
            "</main>",
            "</div>",
            f"<script>{SEARCH_SCRIPT}{FEEDBACK_SCRIPT if feedback else ''}</script>",
            "</body>",
            "</html>",
        ]
    )
    return "".join(parts)


def _copy_box(labels: Mapping[str, str]) -> str:
    return (
        f'<div class="fb-copybox"><button type="button" class="fb-copy">{labels["copy"]}</button>'
        '<p class="fb-msg" role="status"></p><textarea class="fb-out" rows="8" readonly hidden></textarea></div>'
    )


def _render_overview(playbook: Mapping[str, Any], feedback: list[Mapping[str, Any]], labels: Mapping[str, str]) -> str:
    meta = playbook["meta"]
    ids = ",".join(s["id"] for s in feedback)
    key = "paged-report-feedback:" + "|".join((meta["client"], meta["project"], meta["title"], meta["date"], meta["version"], ids))
    copy_title = " ".join(v for v in (meta["title"], meta["date"]) if v)
    script_labels = {k: labels[k] for k in ("pending", "answered", "copied", "copy_failed", "sep", "colon")}
    counts = {"done": sum(1 for x in playbook["sections"] if x["status"] == "done")}
    counts.update({s: sum(1 for x in feedback if x["status"] == s) for s in ("confirm", "provide")})
    parts = [
        f'<section class="fb-overview" id="fb-overview" data-fb-key="{_escape(key)}" data-fb-title="{_escape(copy_title)}"'
        f' data-fb-labels="{_escape(json.dumps(script_labels, ensure_ascii=False))}">',
        f'<h2>{labels["overview"]}</h2><div class="fb-counts">',
    ]
    for status, label in (("done", "count_done"), ("confirm", "count_confirm"), ("provide", "count_provide")):
        attr = "" if status == "done" else f' data-fb-count="{status}"'
        parts.append(f'<p class="fb-count {status}"><b{attr}>{counts[status]}</b>{labels["unit"]} {labels[label]}</p>')
    parts.append('</div><ol class="fb-list">')
    parts.extend(
        f'<li><a href="#{_escape(s["id"])}">{_escape(s["title"])}</a>'
        f'<span class="fb-state" data-fb-state="{_escape(s["id"])}">{labels["pending"]}</span></li>'
        for s in feedback
    )
    parts.append("</ol>")
    parts.append(_copy_box(labels))
    parts.append("</section>")
    return "".join(parts)


def _render_confirm(section: Mapping[str, Any], labels: Mapping[str, str]) -> str:
    confirm, sid = section["confirm"], section["id"]
    parts = [
        f'<div class="fb" data-fb="{_escape(sid)}" data-kind="{_escape(section["status"])}"'
        f' data-title="{_escape(section["title"])}" data-fill="{_escape(confirm["fill"])}" data-check="{_escape(confirm["check"])}">'
    ]
    if confirm["default"]:
        parts.append(f'<p class="fb-default"><strong>{labels["default"]}</strong>{_escape(confirm["default"])}</p>')
    if confirm["options"]:
        parts.append(f'<fieldset class="fb-options"><legend>{_escape(section["title"])}</legend>')
        parts.extend(
            f'<label><input type="radio" name="fb-{_escape(sid)}" value="{_escape(o)}"><span>{_escape(o)}</span></label>'
            for o in confirm["options"]
        )
        parts.append("</fieldset>")
    if confirm["fill"]:
        parts.append(f'<label class="fb-fill"><span>{_escape(confirm["fill"])}</span><textarea rows="2"></textarea></label>')
    if confirm["check"]:
        parts.append(f'<label class="fb-check"><input type="checkbox"><span>{_escape(confirm["check"])}</span></label>')
    parts.append("</div>")
    return "".join(parts)


def _normalize_portal(data: Any) -> dict[str, Any]:
    data = _mapping(data, "portal")
    _reject_unknown(data, {"template", "meta", "intro", "archive_open", "docs"}, "portal")
    docs = _list(data.get("docs", _MISSING), "docs")
    if not docs:
        raise ReportValidationError("docs must contain at least one document")
    normalized = []
    for index, value in enumerate(docs):
        field = f"docs[{index}]"
        doc = _mapping(value, field)
        _reject_unknown(doc, {"title", "href", "type", "status", "updated", "summary"}, field)
        doc_type = _optional_text(doc.get("type", _MISSING), f"{field}.type", "report")
        status = _optional_text(doc.get("status", _MISSING), f"{field}.status", "current")
        if doc_type not in DOC_TYPES:
            raise ReportValidationError(f"{field}.type must be one of {', '.join(DOC_TYPES)}")
        if status not in DOC_STATUSES:
            raise ReportValidationError(f"{field}.status must be one of {', '.join(DOC_STATUSES)}")
        normalized.append(
            {
                "title": _required_text(doc.get("title", _MISSING), f"{field}.title"),
                "href": _safe_href(doc.get("href", _MISSING), f"{field}.href"),
                "type": doc_type,
                "status": status,
                "updated": _optional_text(doc.get("updated", _MISSING), f"{field}.updated"),
                "summary": _optional_text(doc.get("summary", _MISSING), f"{field}.summary"),
            }
        )
    return {
        "meta": _normalize_meta(data.get("meta")),
        "intro": _optional_text(data.get("intro", _MISSING), "intro"),
        "archive_open": _boolean(data.get("archive_open", _MISSING), "archive_open"),
        "docs": normalized,
    }


def _doc_card(doc: Mapping[str, Any], labels: Mapping[str, str]) -> str:
    parts = [
        f'<article class="doc-card status-{doc["status"]}">',
        '<p class="doc-badges">',
        f'<span class="{STATUS_CLASS[doc["status"]]}">{labels[doc["status"]]}</span>',
        f'<span class="tag">{labels[doc["type"]]}</span>',
        "</p>",
        f'<h3><a href="{_escape(doc["href"])}">{_escape(doc["title"])}</a></h3>',
    ]
    if doc["summary"]:
        parts.append(f'<p>{_escape(doc["summary"])}</p>')
    if doc["updated"]:
        parts.append(f'<p class="doc-updated">{labels["updated"]} {_escape(doc["updated"])}</p>')
    parts.append("</article>")
    return "".join(parts)


def render_portal(data: Mapping[str, Any]) -> str:
    """Render a per-client document index grouped by status. No script, no client-side gate."""
    portal = _normalize_portal(data)
    meta = portal["meta"]
    labels = _labels(meta)
    by_status = {s: [d for d in portal["docs"] if d["status"] == s] for s in DOC_STATUSES}
    parts = [
        *_head(meta, _css()),
        "<body>",
        '<div class="page doc" data-template="portal">',
        _superseded_banner(meta),
        '<main class="report-page doc-main portal">',
        *_hero(meta),
    ]
    if portal["intro"]:
        parts.append(_paragraphs(portal["intro"], "portal-intro"))
    for status, key in (("current", "group_current"), ("draft", "group_draft")):
        if by_status[status]:
            parts.append(f'<section class="portal-group" id="{status}"><h2>{labels[key]}</h2><div class="portal-grid">')
            parts.extend(_doc_card(d, labels) for d in by_status[status])
            parts.append("</div></section>")
    history = by_status["superseded"] + by_status["archived"]
    if history:
        open_attr = " open" if portal["archive_open"] else ""
        parts.append(
            f'<details class="portal-archive" id="history"{open_attr}><summary>{labels["group_history"].format(n=len(history))}</summary><div class="portal-grid">'
        )
        parts.extend(_doc_card(d, labels) for d in history)
        parts.append("</div></details>")
    parts.extend(
        [f'<div class="footer"><p>{_escape(meta["footer"])}</p></div>', "</main>", "</div>", "</body>", "</html>"]
    )
    return "".join(parts)
