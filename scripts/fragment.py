"""清理正文标记并解析链接、目录和搜索文本。"""
import re
from html import escape
from html.parser import HTMLParser


class Fragment(HTMLParser):
    allowed = set('a abbr aside b blockquote br code del details div em figcaption figure h2 h3 h4 h5 h6 hr i img kbd li ol p pre s samp section small span strong summary sup sub table thead tbody tfoot th td tr ul'.split())
    empty = {'br','hr','img'}

    def __init__(self, rewrite=lambda url: url):
        super().__init__(convert_charrefs=True)
        self.rewrite = rewrite
        self.out = []
        self.headings = []
        self.ids = set()
        self.text = []
        self.heading = None
        self.depth_code = 0

    def handle_starttag(self, tag, items):
        if tag not in self.allowed:
            return
        attrs = dict(items)
        permitted = {}
        for key in ('class','id','scope','colspan','rowspan','alt','start','loading','open'):
            if key in attrs:
                permitted[key] = attrs[key] or ''
        if tag in ('a','img'):
            key = 'href' if tag=='a' else 'src'
            if attrs.get(key):
                href = self.rewrite(attrs[key])
                if href:
                    permitted[key] = href
        if 'id' in permitted:
            self.ids.add(permitted['id'])
            if tag in ('h2','h3'):
                self.heading = [tag, permitted['id'], '']
        if tag == 'pre':
            self.depth_code += 1
        rendered = ''.join(f' {key}="{escape(val,quote=True)}"' for key,val in permitted.items())
        self.out.append('<'+tag+rendered+'>')

    def handle_startendtag(self, tag, items):
        self.handle_starttag(tag,items)
        if tag not in self.empty:
            self.handle_endtag(tag)

    def handle_endtag(self,tag):
        if self.heading and self.heading[0] == tag:
            self.headings.append(tuple(self.heading))
            self.heading = None
        if tag=='pre':
            self.depth_code -= 1
        if tag in self.allowed and tag not in self.empty:
            self.out.append('</'+tag+'>')

    def handle_data(self,data):
        self.out.append(escape(data, quote=False))
        if self.heading:
            self.heading[2] += data
        if not self.depth_code and data.strip():
            self.text.append(re.sub(r'\s+',' ',data.strip()))
