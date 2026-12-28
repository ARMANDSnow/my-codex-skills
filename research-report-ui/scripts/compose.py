"""将本地 JSON 排成一份独立的静态 HTML 报告。"""
import argparse
from decimal import Decimal
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

BASE = Path(__file__).resolve().parents[1]
MARK = ('<svg aria-hidden="true" viewBox="0 0 32 32" fill="none" '
        'stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M3 5q7 0 13 4 6-4 13-4v19q-7 0-13 4-6-4-13-4zM16 9v19M7 11l5 1.6M7 16l5 1.6M20 16l5-1.7M20 21l5-1.7"/>'
        '</svg>')


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def text(obj, key, default=None):
    value = obj.get(key, default)
    need(isinstance(value, str) and value.strip(), f'{key} 需要非空文本')
    return escape(value.strip())


def validate(d, view):
    need(isinstance(d, dict), '输入需要是 JSON 对象')
    for k in ('label', 'title', 'summary'):
        text(d, k)
    need(isinstance(d.get('sample', False), bool), 'sample 需要布尔值')
    ids = set()
    sources = d.get('sources', [])
    need(isinstance(sources, list), 'sources 需要数组')
    for s in sources:
        need(isinstance(s, dict), '来源需要对象')
        key = s.get('id')
        need(isinstance(key, str) and re.fullmatch(r'[A-Za-z0-9_-]{1,20}', key)
             and key not in ids, '来源编号无效或重复')
        ids.add(key)
        text(s, 'title')
        if 'url' in s:
            url = s['url']
            need(isinstance(url, str) and not re.search(r'[\s\\\x00-\x1f]', url), '来源链接格式无效')
            u = urlsplit(url)
            need(u.scheme in ('https', 'http') and u.hostname and u.username is None,
                 '来源必须是无登录信息的 HTTP(S) 链接')
    sections = d.get('sections')
    need(isinstance(sections, list) and sections, '至少提供一个章节')
    quotes = []
    for section in sections:
        need(isinstance(section, dict), '章节需要对象')
        if 'quote' in section:
            q = section['quote']
            need(isinstance(q, dict) and q.get('refs'), '引语需附可定位的来源')
            text(q, 'text')
            text(q, 'by')
            quotes.append(q)
    items = []
    c = d.get('comparison')
    need(view != 'compare' or c is not None, '方案页需要 comparison')
    if c is not None:
        need(isinstance(c, dict), 'comparison 需要对象')
        for k in ('title', 'metric', 'unit'):
            text(c, k)
        if view == 'report':
            pos = c.get('after', 0)
            need(type(pos) is int and 0 <= pos <= len(sections), 'after 必须在 0 到章节数之间')
        items = c.get('items')
        need(isinstance(items, list) and len(items) >= 2, '比较至少需要两个方案，首项为基线')
        names = set()
        for item in items:
            need(isinstance(item, dict), '方案需要对象')
            for k in ('name', 'cost', 'reason'):
                text(item, k)
            name = text(item, 'name')
            need(name not in names, '方案名重复')
            names.add(name)
            v = item.get('value')
            need(type(v) in (int, Decimal) and Decimal(v).is_finite(), '指标需要有限数值')
            need(c['unit'].strip() != '%' or 0 <= v <= 100, '百分率应在 0 到 100 之间')
    cited = set()
    for elem in sections + quotes + items + [dict(refs=d.get('summary_refs', []))]:
        need(isinstance(elem, dict), '内容需要对象')
        keys = elem.get('refs', [])
        need(isinstance(keys, list) and all(isinstance(k, str) and k in ids for k in keys),
             'refs 中存在无法定位的来源')
        cited.update(keys)
    return [s for s in sources if s['id'] in cited]


def cite(item):
    return ''.join(f'<a class="cite" href="#src-{k}" aria-label="来源 {k}">[{k}]</a>'
                   for k in dict.fromkeys(item.get('refs', [])))


def bibliography(sources):
    body = []
    for s in sources:
        key = s['id']
        title = text(s, 'title')
        if s.get('url'):
            title = f'<a href="{text(s,"url")}" target="_blank" rel="noopener noreferrer">{title}</a>'
        loc = f'<span>{text(s,"locator")}</span>' if s.get('locator') else ''
        body.append(f'<li id="src-{key}"><span class="index">[{key}]</span>'
                    f'<div><b>{title}</b>{loc}</div></li>')
    group = '<ol>' + ''.join(body) + '</ol>' if body else '<p>材料未提供可定位的来源。</p>'
    return f'<footer class="sources" id="sources"><h2>来源与定位</h2>{group}</footer>'


def chapters(d, as_details=False, table=''):
    pos = d['comparison'].get('after', 0) if table else None
    out = [table] if pos == 0 else []
    for i, s in enumerate(d['sections'], 1):
        title = text(s, 'title')
        body = ''
        if s.get('quote'):
            q = s['quote']
            body = (f'<blockquote><p>{text(q,"text")}</p>'
                    f'<footer>{text(q,"by")} {cite(q)}</footer></blockquote>')
        lines = [p for p in text(s, 'body').splitlines() if p.strip()]
        lines[-1] += cite(s)
        body += ''.join(f'<p>{p}</p>' for p in lines)
        if s.get('note'):
            body += f'<p class="callout">{text(s,"note")}</p>'
        if as_details:
            state = ' open' if i == 1 else ''
            out.append(f'<details{state}><summary><span class="index">{i:02}</span>　{title}</summary>'
                       f'{body}</details>')
        else:
            out.append(f'<section class="chapter" id="part-{i}"><span class="index">{i:02}</span>'
                       f'<h2>{title}</h2><div>{body}</div></section>')
        if pos == i:
            out.append(table)
    return ''.join(out)


def number(n):
    return format(Decimal(n).quantize(Decimal('.01')), ',.2f').rstrip('0').rstrip('.')


def comparison(c, interactive, *, article=False):
    if not c:
        return ''
    title, metric, unit = (text(c, k) for k in ('title', 'metric', 'unit'))
    change_unit = ' 个百分点' if unit == '%' else ' ' + unit
    baseline = c['items'][0]['value']
    rows, controls, details = [], [], []
    bar_color = '#ae5a38' if article else '#39675c'
    for i, item in enumerate(c['items']):
        name, cost, reason = (text(item, k) for k in ('name', 'cost', 'reason'))
        val = item['value']
        score = number(val) + ('' if unit == '%' else ' ') + unit
        delta = val - baseline
        diff = ('+' if delta > 0 else '') + number(delta) + change_unit if i else '基线'
        refs = cite(item)
        bar = ''
        if unit == '%':
            bar = (f'<svg class="gauge" aria-hidden="true" viewBox="0 0 100 4" preserveAspectRatio="none">'
                   f'<rect width="100" height="4" fill="#eae8df"/><rect width="{float(val):.5f}" height="4" '
                   f'fill="{bar_color if i else "#8e9589"}"/></svg>')
        if article:
            cost += f'<span class="reason">{reason}</span>'
        rows.append(f'<tr><th scope="row">{name}{refs}</th><td class="qty" data-label="{metric}">{score}{bar}</td>'
                    f'<td class="qty" data-label="相对基线">{diff}</td><td data-label="条件与代价">{cost}</td></tr>')
        if not interactive:
            continue
        controls.append(f'<button type="button" aria-pressed="{str(i==0).lower()}" aria-controls="choice-{i}">'
                        f'<span>{name}</span><strong>{score}</strong><small>{cost}</small>'
                        f'<span class="picked">{"当前预览" if not i else "查看影响"}</span></button>')
        details.append(f'<section id="choice-{i}" class="preview"><h3>{name} · {diff}</h3>'
                       f'<p>{reason} {refs}</p></section>')
    table = (f'<div class="viewport" tabindex="0" role="region" aria-label="{metric}对照表">'
             f'<table class="comparison"><thead><tr><th scope="col">方案</th>'
             f'<th scope="col" class="qty">{metric}</th><th scope="col" class="qty">相对基线</th>'
             f'<th scope="col">条件与代价</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')
    caption = '首项为基线。' + ('条长按 0 至 100% 绘制。' if unit == '%' else '')
    if interactive:
        return (f'<section><h2>{title}</h2><p class="hint">{metric} · 本地预览，不写入业务系统</p>'
                f'<div class="options" role="group" aria-label="选择预览方案">{"".join(controls)}</div>'
                f'<div aria-live="polite">{"".join(details)}</div></section>'
                f'<figure class="evidence"><h2>方案差异</h2>{table}<figcaption>{caption}</figcaption></figure>')
    if article and c.get('caption'):
        caption = text(c, 'caption') + ' ' + caption
    return f'<figure class="evidence"><h2>{title}</h2>{table}<figcaption>{caption}</figcaption></figure>'


def heading(value):
    # Keep short clauses together without forcing a line break on wide screens.
    phrases = re.split(r'(?<=[，。？！、])', value)
    return ''.join(f'<span class="phrase">{part}</span>' if len(part) <= 13 else part
                   for part in phrases if part)


def build(d, view='report'):
    need(view in ('report', 'explore', 'compare'), '未知的页面类型')
    sources = validate(d, view)
    title, label, summary = (text(d, k) for k in ('title', 'label', 'summary'))
    status = ('虚构示例 · 仅演示版式' if d.get('sample') else
              text(d, 'status', '本地资料快照' if view != 'report' else '研究报告'))
    brand = f'<div class="brand">{MARK}{label}</div>'
    top = ''
    summary += ' ' + cite(dict(refs=d.get('summary_refs', [])))
    intro = f'<div><h1>{heading(title)}</h1><p class="lead">{summary}</p></div>'
    table = comparison(d.get('comparison'), view == 'compare', article=view == 'report')
    if view == 'report':
        content = (f'<article><header class="intro"><p class="meta">{label} · {status}</p>'
                   f'{intro}</header>{chapters(d, table=table)}</article>')
    elif view == 'explore':
        links = ''.join(f'<a href="#part-{i}"><span class="index">{i:02}</span>{text(s,"title")}</a>'
                        for i,s in enumerate(d['sections'], 1))
        top = (f'<nav aria-label="资料目录">{brand}<a href="#overview">概览</a>{links}'
               f'<a href="#sources">来源与定位</a><p class="hint">{status}</p></nav>')
        focus = d['sections'][0]
        teaser = text(focus, 'note') if focus.get('note') else text(focus, 'title')
        content = (f'<header class="intro">{intro}<aside><span class="meta">材料摘录</span>'
                   f'<p>{teaser}</p>{cite(focus)}</aside></header>'
                   '<div class="search lineup"><label for="find">查找段落</label>'
                   '<input id="find" type="search" placeholder="输入主题、条件或来源编号">'
                   '<button type="button" id="clear">清除</button><span role="status" id="result"></span></div>'
                   f'<div id="overview-table">{table}</div>{chapters(d)}')
    else:
        top = f'<header class="top">{brand}<span class="meta">{status}</span></header>'
        content = (f'<header class="intro">{intro}</header><div class="panels"><div>{table}</div>'
                   f'<aside><h2>判断依据</h2>{chapters(d, True)}</aside></div>')
    style = 'report.css' if view == 'report' else 'paper.css'
    css = (BASE / 'assets' / style).read_text(encoding='utf-8')
    js = '' if view=='report' else '<script>'+ (BASE/'assets/controls.js').read_text(encoding='utf-8')+'</script>'
    return ('<!doctype html>\n<html lang="zh-CN"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<link rel="icon" href="data:,"><title>{title} · {label}</title><style>{css}</style></head>\n'
            f'<body class="{view}">{top}<main class="wrap" id="overview">{content}'
            f'{bibliography(sources)}</main>{js}</body></html>\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    parser.add_argument('--view', choices=['report', 'explore', 'compare'], default='report',
                        help='默认输出报告。explore 和 compare 仅兼容旧的显式调用。')
    parser.add_argument('--out',type=Path,required=True)
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding='utf-8-sig'), parse_float=Decimal)
        output = build(data,args.view)
        with args.out.open('x',encoding='utf-8') as file:
            file.write(output)
        print(args.out)
    except (ValueError, OSError, ArithmeticError) as e:
        parser.error(str(e))
