#!/usr/bin/env python3
"""从仓库内的中文内容生成 GitHub Pages 站点，构建过程只使用 Python 标准库。"""
import argparse
import json
import posixpath
import re
import shutil
from collections import defaultdict
from html import escape
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit, urlunsplit

from fragment import Fragment
from home import introduction
from reference import constraints, endpoint_page, model_path, structure

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'data'
ORIGIN = 'https://developers.fireblocks.com'
HOME = '/docs/introduction'
CHANGES = '/changelog'


def read(name):
    return json.loads((DATA/name).read_text(encoding='utf-8'))


def leaves(node, parents=()):
    if 'path' in node:
        yield node['path'], node['title'], parents
    else:
        for child in node['items']:
            yield from leaves(child, parents+(node['title'],))


def group_tree(node, current, link, top=False):
    if 'path' in node:
        active = ' aria-current="page"' if current==node['path'] else ''
        return f'<a class="nav-link"{active} href="{link(node["path"])}">{escape(node["title"])}</a>'
    title = escape(node['title'])
    items = ''.join(group_tree(n,current,link) for n in node['items'])
    if top:
        return f'<section class="nav-group"><h2>{title}</h2>{items}</section>'
    opened = ' open' if 'aria-current="page"' in items else ''
    return f'<details{opened}><summary>{title}</summary>{items}</details>'


def local_path(current, target):
    path = posixpath.relpath(target or '/', current)
    return quote(path,safe='/.~_-') + '/'


def make_link(current, catalog, anchors, aliases):
    def rewrite(value):
        if value.startswith('/assets/'):
            return quote(posixpath.relpath(value,current),safe='/._-')
        parsed = urlsplit(urljoin(ORIGIN + current, value))
        if parsed.scheme not in ('https','http','mailto'):
            return ''
        if parsed.hostname not in ('developers.fireblocks.com','fireblocks.readme.io'):
            return parsed.geturl()
        path = unquote(parsed.path.rstrip('/'))
        if path.endswith('.md'):
            path = path[:-3]
        path = aliases.get(path, path or HOME)
        if path.startswith('/assets/'):
            return quote(posixpath.relpath(path,current),safe='/._-')
        if path not in catalog:
            return parsed.geturl()
        fragment = unquote(parsed.fragment)
        if fragment and anchors is not None and fragment not in anchors[path]:
            # 已迁移、拼写不同或英文原站已失效的章锚，仍定位到对应中文文档。
            normalize = lambda text: re.sub(r'[^a-z0-9\u3400-\u9fff]','',text.lower())
            fragment = next((a for a in sorted(anchors[path]) if normalize(a)==normalize(fragment)),'')
        route = '' if fragment and path==current else local_path(current,path)
        return urlunsplit(('','',route,parsed.query,quote(fragment,safe='-._~')))
    return rewrite


def source_body(path, title, apis, schemas):
    if path==HOME:
        return None
    if path==CHANGES:
        return (DATA/'edited/changelog.html').read_text(encoding='utf-8')
    if path.startswith('/models/'):
        parts=[]
        for k, model in schemas.items():
            if model_path(k)==path:
                parts.append(f'<h2 id="{escape(k)}">{escape(k)}</h2>'+structure(model,schemas))
                if constraints(model):
                    parts.append('<p>'+constraints(model)+'</p>')
        return ''.join(parts)
    if path in apis:
        return endpoint_page(apis[path],schemas)
    for folder in ('edited','articles'):
        file = DATA/folder/(path.lstrip('/')+'.html')
        if file.exists():
            return file.read_text(encoding='utf-8')
    raise ValueError(f'缺少中文正文 {path}（{title}）')


def build(out):
    groups=[read('guides-nav.json'),read('sdk-nav.json'),read('api-nav.json'),
            {'title':'更新日志','items':[{'title':'更新日志','items':[{'title':'更新日志','path':CHANGES}]}]}]
    apis,schemas=read('api.json'),read('schemas.json')
    aliases=read('aliases.json')
    notes={**read('guide-notes.json'),**read('reference-notes.json')}
    catalog={}; sequences=[]; tabs=[]
    for i,group in enumerate(groups):
        pages=list(leaves(group))
        tabs.append((group['title'],pages[0][0]))
        sequences.append(list(dict.fromkeys(x[0] for x in pages)))
        for path,title,parents in pages:
            catalog.setdefault(path,(i,title,parents))
    catalog['/reference/webhook-v2-migration-guide']=(0,'Webhooks v2 迁移指南',('开发指南','Webhook'))
    models=sorted(set(model_path(k) for k in schemas))
    for path in models:
        catalog[path]=(2,'数据模型 · '+path.split('/')[-1].upper(),('API','数据对象'))
    bodies={}; anchors=defaultdict(set)
    for path,(_,title,_) in catalog.items():
        body=source_body(path,title,apis,schemas)
        if body is not None:
            info=Fragment();info.feed(body);info.close()
            anchors[path]=info.ids
        bodies[path]=body
    anchors[HOME]={'explore-by-use-case','platform-overview','key-capabilities','start-building'}
    out.mkdir(parents=True,exist_ok=True)
    shutil.copytree(ROOT/'static',out/'assets',dirs_exist_ok=True)
    search=[]
    for path,(idx,title,parents) in catalog.items():
        link=make_link(path,catalog,anchors,aliases)
        rel='../' * len(path.strip('/').split('/'))
        def icon(name):
            return f'<svg aria-hidden="true" class="icon"><use href="{rel}assets/icons.svg#{name}"></use></svg>'
        body=bodies[path]
        if body is None:
            content=introduction(link,icon)
            info=Fragment();info.feed(content)
        else:
            info=Fragment(link);info.feed(body);info.close()
            content=''.join(info.out)
        text=' '.join(info.text)
        note=notes.get(path,{}).get('lead','')
        desc=note or text[:120] or title
        search.append({'p':path[1:]+'/','t':title,'g':' / '.join(parents),'d':desc[:140],
                       'x':((apis[path]['method']+' '+apis[path]['endpoint']+' '+apis[path]['operationId']+' ') if path in apis else '')
                            +' '.join(h[2] for h in info.headings)+' '+text[:3000]})
        nav=''.join(group_tree(g,path,link,True) for g in groups[idx]['items'])
        tab_bar=''.join(f'<a href="{link(p)}"'+(' aria-current="page"' if i==idx else '')+'>'+escape(t)+'</a>'
                        for i,(t,p) in enumerate(tabs))
        sequence=sequences[idx]
        previous_next=''
        if path in sequence:
            n=sequence.index(path)
            for step,role,caption in [(-1,'prev','上一篇'),(1,'next','下一篇')]:
                if 0<=n+step<len(sequence):
                    dest=sequence[n+step]
                    previous_next+=f'<a rel="{role}" href="{link(dest)}"><small>{caption}</small>{escape(catalog[dest][1])}</a>'
        page_headings=[(level,anchor,t) for level,anchor,t in info.headings if level=='h2']
        if not page_headings:
            page_headings=info.headings
        toc=''.join('<li><a href="#'+quote(anchor)+'">'+escape(t)+'</a></li>' for _,anchor,t in page_headings)
        original=ORIGIN+quote(path,safe='/&-') if not path.startswith('/models/') else 'https://swagger.fireblocks.com/openapi.docs.yaml'
        brand=f'<a class="brand" href="{link(HOME)}" aria-label="Fireblocks 中文文档首页"><img src="{rel}assets/brand.svg" width="207" height="24" alt="Fireblocks 开发者文档"></a>'
        banner = ''
        if path == HOME:
            banner = f'''<section class="agent-banner" aria-label="接入 Fireblocks 开发工具">
<button class="dismiss-banner" aria-label="关闭接入提示">{icon('close')}</button><strong>将 AI 编程助手连接到 Fireblocks</strong>
<p>让助手查阅 Fireblocks 文档，并使用 Fireblocks CLI。</p>
<div><button id="copy-prompt">复制接入提示词</button><small>适用于 Cursor、Claude Code、Codex 等工具</small></div></section>'''
        machine = (DATA/'articles'/(path.lstrip('/')+'.html')).is_file() and not (DATA/'edited'/(path.lstrip('/')+'.html')).is_file()
        translated_by = ' · 机器初译' if machine else ''
        quality = '<span class="quality">机器初译</span>' if machine else ''
        if machine and path in notes:
            points = [notes[path]['lead'], *notes[path].get('points',[])]
            content += '<details class="reading-notes"><summary>本篇要点</summary><ul>'+''.join('<li>'+escape(x)+'</li>' for x in points)+'</ul></details>'
        layout=f'''<!doctype html>
<html lang="zh-CN" data-root="{rel}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · Fireblocks 中文开发文档</title><meta name="description" content="{escape(desc,quote=True)}">
<link rel="icon" href="{rel}assets/favicon.svg" type="image/svg+xml"><script src="{rel}assets/theme.js"></script>
<link rel="stylesheet" href="{rel}assets/site.css"><script src="{rel}assets/app.js" defer></script></head><body>
<a class="skip" href="#main">跳到正文</a>
<header class="mobile-head"><button class="menu" aria-label="打开目录" aria-controls="sidebar" aria-expanded="false">{icon('menu')}</button>{brand}<button class="open-search" aria-label="搜索文档">{icon('search')}</button></header>
<aside class="sidebar" id="sidebar"><div class="brand-row">{brand}<div class="modes" role="group" aria-label="主题偏好"><button data-mode="system" aria-label="跟随系统主题">◐</button><button data-mode="light" aria-label="浅色主题">{icon('sun')}</button><button data-mode="dark" aria-label="深色主题">{icon('moon')}</button></div></div><button class="search open-search">{icon('search')} 搜索文档…<kbd>⌘ K</kbd></button>
<nav class="tree" aria-label="文档目录">{nav}</nav><div class="side-foot"><a href="{link('/docs/building-with-ai')}">连接 AI 助手 {icon('chevron-right')}</a><a href="https://www.fireblocks.com/developer-sandbox-sign-up">试用开发者沙盒 {icon('external-link')}</a></div></aside>
<div class="workspace"><header class="topline"><nav class="tabs" aria-label="文档栏目">{tab_bar}</nav>
<div class="actions"><a href="{original}" lang="en" hreflang="en">English</a><button class="theme" aria-label="切换明暗主题">{icon('sun')}{icon('moon')}</button></div></header>
<div class="columns"><main class="article" id="main">{banner}<p class="crumb">{escape(' / '.join(parents[1:] or parents))}</p>
<div class="title-row"><h1>{escape(title)}</h1><div class="tools">{quality}<button id="copy">{icon('copy')}<span>复制本页</span></button><a href="{original}" hreflang="en" title="英文原文" aria-label="英文原文">{icon('external-link')}</a></div></div>
<article class="prose">{content}</article><nav class="pager" aria-label="相邻文档">{previous_next}</nav>
<footer class="attribution">Fireblocks 文档 · 社区维护的简体中文版{translated_by} · <a href="https://github.com/rongweihe/fireblocks_docs_zh_CN">GitHub</a></footer><button class="bottom-search open-search">在文档中查找…<span>⌘ K</span>{icon('search')}</button></main>
<aside class="toc" aria-label="本页目录">{('<strong>'+icon('list')+'本页内容</strong><ul>'+toc+'</ul>') if toc else ''}</aside></div></div>
<dialog class="search-dialog" aria-labelledby="search-title"><div class="search-line"><label id="search-title" for="query">搜索文档</label><button class="close-search" aria-label="关闭搜索">{icon('close')}</button></div><input id="query" type="search" placeholder="搜索标题、接口路径或关键词…" autocomplete="off"><div class="results"></div><small class="search-status" role="status"></small></dialog></body></html>'''
        dest=out/path.strip('/')/'index.html'
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text(layout,encoding='utf-8')
    (out/'assets/search.json').write_text(json.dumps(search,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    (out/'.nojekyll').touch()
    (out/'index.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=docs/introduction/"><title>Fireblocks 中文开发文档</title><a href="docs/introduction/">进入 Fireblocks 中文开发文档</a></html>',encoding='utf-8')
    print(f'已构建 {len(catalog)-len(models)} 个文档页面和 {len(models)} 个模型索引，共 {len(apis)} 个 HTTP 端点。目录 {out}')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=ROOT/'dist')
    opts=parser.parse_args()
    build(opts.out)
