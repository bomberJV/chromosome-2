"""Build the standalone chromosome preview from the immutable reference snapshot.

Run: python3 tools/build.py
Python standard library only; no sequence letters are transcribed into this script.
"""
import argparse
import base64
import hashlib
import json
import re
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / 'data/dna.json'
GIT_BLOB = '7513de1eceecfa14a54202832a2511375c2089bc'

def matches(sequence):
    return list(re.finditer('TTAGGG|CCCTAA', sequence))

def cells(sequence, start):
    classes = [''] * len(sequence)
    for hit in matches(sequence):
        for n in range(6):
            classes[hit.start()+n] = (' g' if hit[0] == 'TTAGGG' else ' c') + (' first' if n == 0 else ' last' if n == 5 else '')
    return [f'<span class="base{classes[i]}" title="{start+i+1:,} · {base}">{base}</span>' for i,base in enumerate(sequence)]

def rows(sequence, start, width=24):
    bases = cells(sequence, start)
    return ''.join(f'<div class="seqrow"><span class="coord">{start+i+1:,}</span><div class="basegrid" style="--cols:{width}">' + ''.join(bases[i:i+width]) + '</div></div>' for i in range(0,len(sequence),width))

def count(sequence):
    return f'{sequence.count("TTAGGG")} TTAGGG · {sequence.count("CCCTAA")} CCCTAA'

def render():
    raw = DATA.read_bytes()
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+bytes([0])+raw).hexdigest() == GIT_BLOB, 'Pinned snapshot changed'
    data = json.loads(raw)
    for part in ('terminal','junction'):
        region = data[part]
        sequence = region['bases']
        assert len(sequence) == region['end']-region['start']
        assert not set(sequence)-set('ACGT')
        assert hashlib.sha256(sequence.encode('ascii')).hexdigest() == region['sequenceSha256'], part
    tip, join = data['terminal'], data['junction']
    cut = data['orientationBoundary']-join['start']
    left, right = join['bases'][:cut], join['bases'][cut:]
    a = [m for m in matches(left) if m[0] == 'TTAGGG'][-1]
    b = next(m for m in matches(right) if m[0] == 'CCCTAA')
    span = lambda seq: ''.join('<span>'+base+'</span>' for base in seq)
    fields = {
        'TIP_ROWS': rows(tip['bases'],tip['start']),
        'TIP_RAW': tip['bases'], 'TIP_SR': 'Tip sequence, plus strand: '+tip['bases'],
        'TIP_COUNT': count(tip['bases']),
        'LEFT_ROWS': rows(left,join['start']), 'RIGHT_ROWS': rows(right,join['start']+cut),
        'ZOOM_LEFT': ''.join(cells(left[-24:],join['start']+cut-24)),
        'ZOOM_RIGHT': ''.join(cells(right[:24],join['start']+cut)),
        'ZOOM_TEXT': 'Actual plus-strand sequence: '+left[-24:]+right[:24]+'. The boundary occurs between positions 114,027,658 and 114,027,659.',
        'LEFT_COUNT': count(left), 'RIGHT_COUNT': count(right),
        'JUNCTION_COUNT': str(len(join['bases']))+' bp · '+count(join['bases']),
        'JUNCTION_RAW': join['bases'], 'JUNCTION_SR': 'Internal region, plus strand: '+join['bases'],
        'LEFT_MOTIF': span(a[0]), 'RIGHT_MOTIF': span(b[0]),
        'PAIR_TOP': ' '.join(b[0]), 'PAIR_BOTTOM': ' '.join(b[0].translate(str.maketrans('ACGT','TGCA'))),
        'LEFT_RANGE': f'{join["start"]+a.start()+1:,}–{join["start"]+a.end():,}',
        'RIGHT_RANGE': f'{join["start"]+cut+b.start()+1:,}–{join["start"]+cut+b.end():,}',
        'RETRIEVED_DATE': escape(data['retrievedUtc'].split('T')[0]),
        'TIP_SHA': tip['sequenceSha256'], 'JUNCTION_SHA': join['sequenceSha256'],
        'TIP_API': escape(tip['sourceUrl'],quote=True), 'JUNCTION_API': escape(join['sourceUrl'],quote=True),
        'DOWNLOAD_DATA': 'data:application/json;base64,'+base64.b64encode(raw).decode(),
        'SNAPSHOT': raw.decode().replace('</','<\\/'),
    }
    template = (HERE/'chromosome.template.html').read_text(encoding='utf-8')
    html = re.sub(r'\{\{([A-Z_]+)\}\}',lambda match:fields[match[1]],template)
    assert '{{' not in html
    return html

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=ROOT/'index.html')
    args = parser.parse_args()
    args.output.write_bytes(render().encode('utf-8'))
    print(args.output)
