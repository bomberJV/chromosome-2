"""Retrieve a candidate reference snapshot; never replace the reviewed data automatically.

Run python3 tools/fetch_reference.py candidate.json (requires network).
"""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
PINNED = ROOT / 'data/dna.json'

def fetch_candidate(output):
    pinned = json.loads(PINNED.read_bytes())
    if output.resolve() == PINNED.resolve():
        raise ValueError('Cannot overwrite the pinned reference snapshot')
    for part in ('terminal', 'junction'):
        segment = pinned[part]
        request = Request(segment['sourceUrl'], headers={'User-Agent': 'Chromosome 2 reference study', 'Accept': 'application/json'})
        with urlopen(request, timeout=35) as response:
            source = json.load(response)
        if (source['genome'], source['chrom'], source['start'], source['end']) != (pinned['ucscGenome'], segment['chrom'], segment['start'], segment['end']):
            raise ValueError('Unexpected reference assembly or interval')
        seq = source['dna'].upper()
        if len(seq) != segment['end'] - segment['start'] or set(seq) - set('ACGT'):
            raise ValueError('Unexpected sequence length or unresolved base')
        digest = hashlib.sha256(seq.encode('ascii')).hexdigest()
        print(f'{part}: {digest} | matches pinned: {digest == segment["sequenceSha256"]}')
        segment['bases'] = seq
        segment['sequenceSha256'] = digest
    pinned['retrievedUtc'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
    with output.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(pinned, indent=2) + '\n')

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('output', type=Path)
    fetch_candidate(p.parse_args().output)
