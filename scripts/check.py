#!/usr/bin/env python3
"""在项目子目录语义下核对静态文件、跳转和页内锚点。"""
import json
import posixpath
import re
import sys
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids=set()
        self.urls=set()
        self.errors=[]
        self.headings=0
        self.zh=False

    def handle_starttag(self,tag,items):
        attrs=dict(items)
        if tag=='html':
            self.zh=attrs.get('lang')=='zh-CN'
        if tag=='h1':
            self.headings+=1
        if 'id' in attrs:
            if attrs['id'] in self.ids:
                self.errors.append('重复锚点 '+attrs['id'])
            self.ids.add(attrs['id'])
        for k in ('href','src'):
            if attrs.get(k):
                self.urls.add(attrs[k])
        if any(k.startswith('on') for k in attrs) or tag in ('iframe','form'):
            self.errors.append('不应存在的动态标记 '+tag)
        if tag=='img' and not re.fullmatch(r'(?:\.\./)+assets/[a-zA-Z0-9_./-]+',attrs.get('src','')):
            self.errors.append('图片应由站内静态目录提供')
        if tag=='script' and not re.fullmatch(r'(?:\.\./)+assets/(?:app|theme)\.js',attrs.get('src','')):
            self.errors.append('非站内脚本 '+str(attrs.get('src')))


def check(root):
    files={f.relative_to(root).as_posix() for f in root.rglob('*') if f.is_file()}
    htmls=sorted(f for f in files if f.endswith('.html'))
    anchors={}; dests=defaultdict(set); errors=[]; count=0
    for name in htmls:
        raw=(root/name).read_text()
        page=Links();page.feed(raw);page.close();anchors[name]=page.ids
        if not page.zh or name!='index.html' and page.headings!=1:
            errors.append(name+'：语言或主标题错误')
        errors.extend(name+'：'+e for e in page.errors)
        if re.search(r'-----BEGIN (?:RSA |EC )?PRIVATE KEY-----\s*[A-Za-z0-9+/]{48,}',raw):
            errors.append(name+'：包含完整私钥材料')
        for url in page.urls:
            parsed=urlsplit(url)
            if parsed.scheme in ('https','http','mailto'):
                continue
            if parsed.scheme or parsed.netloc or url.startswith('/'):
                errors.append(name+'：无效的站点相对路径 '+url)
                continue
            path=unquote(parsed.path)
            target=posixpath.normpath(posixpath.join(posixpath.dirname(name),path)) if path else name
            if target not in files:
                target=posixpath.join(target,'index.html')
            target=target.removeprefix('./')
            if target not in files:
                errors.append(name+'：找不到 '+url)
            elif parsed.fragment:
                dests[(target,unquote(parsed.fragment))].add(name)
            count+=1
    sprites=ElementTree.parse(root/'assets/icons.svg')
    anchors['assets/icons.svg']={e.get('id') for e in sprites.iter() if e.get('id')}
    for (path,anchor),pages in dests.items():
        if anchor not in anchors.get(path,set()):
            errors.append(next(iter(pages))+'：找不到 '+path+'#'+anchor)
    index=json.loads((root/'assets/search.json').read_text())
    searched=[d['p']+'index.html' for d in index]
    if len(searched)!=len(set(searched)) or set(searched)!=set(htmls)-{'index.html'}:
        errors.append('搜索索引与实际文档页面不一致')
    if errors:
        raise SystemExit('\n'.join(errors[:40])+f'\n共 {len(errors)} 个错误')
    print(f'{len(htmls)} 个 HTML、{len(searched)} 个搜索条目、{count:,} 个站内引用及所有已使用锚点通过检查。')


if __name__=='__main__':
    check(Path(sys.argv[1] if len(sys.argv)>1 else 'dist'))
