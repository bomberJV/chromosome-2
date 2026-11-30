"""Check every rendered base/coordinate and exercise the retained JS callbacks.

This is a source-integrity and DOM-model check, not a rendered-browser test.
Run: python3 tools/check.py index.html
"""
import base64
import hashlib
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from build import DATA, render

class Node:
    def __init__(self, tag='', attrs=None, parent=None):
        self.tag, self.attrs, self.parent = tag, dict(attrs or []), parent
        self.children = []
        self.text = ''
    def all(self):
        yield self
        for child in self.children:
            yield from child.all()

class Document(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.root = Node()
        self.current = self.root
        self.feed(html)
        self.nodes = list(self.root.all())
        self.ids = {n.attrs['id']:n for n in self.nodes if 'id' in n.attrs}
    def handle_starttag(self, tag, attrs):
        n = Node(tag,attrs,self.current)
        self.current.children.append(n)
        if tag not in ('meta','link','input','br','img','hr'):
            self.current = n
    def handle_endtag(self, tag):
        n = self.current
        while n.parent and n.tag != tag:
            n = n.parent
        if n.tag == tag:
            self.current = n.parent
    def handle_data(self, data):
        n = self.current
        while n:
            n.text += data
            n = n.parent

def check(path):
    raw = DATA.read_bytes()
    data = json.loads(raw)
    html = path.read_text(encoding='utf-8')
    assert html == render(), 'Preview differs from reproducible build'
    doc = Document(html)
    assert json.loads(doc.ids['snapshot'].text) == data
    windows = {'tip-grid':(data['terminal'],0,180),
               'full-left':(data['junction'],0,120),
               'full-right':(data['junction'],120,240),
               'zoom-left':(data['junction'],96,120),
               'zoom-right':(data['junction'],120,144)}
    for ident,(segment,start,end) in windows.items():
        nodes = [n for n in doc.ids[ident].all() if 'base' in n.attrs.get('class','').split()]
        assert ''.join(n.text for n in nodes) == segment['bases'][start:end], ident
        assert [n.attrs['title'] for n in nodes] == [f'{segment["start"]+i+1:,} · {segment["bases"][i]}' for i in range(start,end)], ident
    for part, ident in (('terminal','tip-raw'),('junction','junction-raw')):
        s = doc.ids[ident].text
        assert s == data[part]['bases']
        assert hashlib.sha256(s.encode()).hexdigest() == data[part]['sequenceSha256']
    a = next(n for n in doc.nodes if n.attrs.get('download') == 'chromosome-2-reference.json')
    assert base64.b64decode(a.attrs['href'].split(',',1)[1]) == raw
    assert len(re.findall(r'class="source-line"',html)) == 1
    assert not any(name in doc.ids for name in ('verify','import-tip','tip-warning'))
    print('PASS: every rendered base and position, both hashes, plain text, exact download, reproducible build')
    scripts = [n.text for n in doc.nodes if n.tag == 'script' and n.attrs.get('type') != 'application/json']
    assert len(scripts) == 1 and 'fetch(' not in scripts[0]
    nodes = {k:{'text':v.text,'attrs':v.attrs} for k,v in doc.ids.items()}
    filters = [n.attrs for n in doc.nodes if 'data-mode' in n.attrs]
    positions = [n.text for n in doc.nodes if n.attrs.get('class') == 'position']
    harness = r'''
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const p=JSON.parse(fs.readFileSync(0,'utf8'));
function element(text='',attrs={}) {
 const e={textContent:text,attrs:{...attrs},dataset:{mode:attrs['data-mode']},hidden:'hidden' in attrs,events:{},
 setAttribute(k,v){this.attrs[k]=v;},getAttribute(k){return this.attrs[k];},
 addEventListener(k,f){this.events[k]=f;},offsetWidth:100};
 e.classList={add(...x){const a=new Set((e.className||'').split(' '));x.forEach(s=>a.add(s));e.className=[...a].join(' ');},remove(...x){e.className=(e.className||'').split(' ').filter(s=>!x.includes(s)).join(' ');}};
 Object.defineProperty(e,'innerHTML',{set(v){this.textContent=v.replace(/<br>/g,'\n').replace(/<[^>]*>/g,'');},get(){return this.textContent;}});
 return e;
}
const ids=Object.fromEntries(Object.entries(p.nodes).map(([id,n])=>[id,element(n.text,n.attrs)])),filters=p.filters.map(a=>element(a['data-mode'],a)),positions=p.positions.map(s=>element(s)),filterGroup=element();
const document={getElementById:id=>{assert.ok(ids[id],`Missing element ${id}`);return ids[id];},querySelectorAll:selector=>{
 if(selector==='.filters button[data-mode]')return filters;
 if(selector==='.motif-box .position')return positions;
 if(selector==='.primary,.filters')return [ids.flip,filterGroup];
 throw Error(`Unexpected selector ${selector}`);
}};
vm.runInNewContext(p.script,{document});
assert.equal(ids['right-motif'].textContent,'CCCTAA');
assert.equal(ids.flip.hidden,false);
ids.flip.events.click();
assert.equal(ids['right-motif'].textContent,'TTAGGG');assert.equal(ids['compare-symbol'].textContent,'=');
assert.equal(ids.flip.attrs['aria-pressed'],'true');
ids.flip.events.click();assert.equal(ids['right-motif'].textContent,'CCCTAA');
for(const f of filters){f.events.click();assert.equal(f.attrs['aria-pressed'],'true');assert.ok(ids['evidence-grid'].className.includes('mode-'+f.dataset.mode));assert.equal(filters.filter(b=>b.attrs['aria-pressed']==='true').length,1);}
assert.equal(ids['tip-raw'].textContent,JSON.parse(ids.snapshot.textContent).terminal.bases);
assert.equal(ids['junction-raw'].textContent,JSON.parse(ids.snapshot.textContent).junction.bases);
console.log('PASS: JS syntax, DOM references, strand toggle, motif filters; reference bytes unchanged');
'''
    subprocess.run(['node','-e',harness],input=json.dumps({'nodes':nodes,'filters':filters,'positions':positions,'script':scripts[0]}),text=True,check=True)

if __name__ == '__main__':
    check(Path(sys.argv[1]))
