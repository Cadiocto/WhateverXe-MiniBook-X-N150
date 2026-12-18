"""Require matching exposed ELF contracts, retain changed relocation histograms."""
from collections import Counter
import json
from pathlib import Path


def same(ok, msg):
    if not ok:
        raise ValueError(msg)


def histogram(path):
    lines = path.read_text().splitlines()
    result = Counter(l.split()[0] for l in lines if l.strip().startswith('R_AMD64_'))
    same(result, 'no relocations')
    return dict(sorted(result.items()))


def compare(e):
    shadow = e/'isolated'
    links = json.loads((shadow/'links.json').read_text())
    before, after = [json.loads((x/'inspection.json').read_text()) for x in (e,shadow)]
    report = {}
    same(set(after) == set(links) == {'display','headless'},'variant set')
    for name in sorted(after):
        a,b = before[name],after[name]
        link = links[name]
        same(link['baseline'] == link['control'] == a['sha256'] and
             link['original_tu'] == link['control_tu'] != link['candidate_tu'] and
             link['candidate'] == b['sha256'] != a['sha256'], name+' link')
        same(a['result'] == b['result'] == 'PASS',name+' checks')
        same({k:v for k,v in a.items() if k not in ('sha256','size')} ==
             {k:v for k,v in b.items() if k not in ('sha256','size')},name+' ELF')
        for path in [name+'-'+x+'.txt' for x in ('imports','exports','weak')]+[name+'/resolution.tsv']:
            same((e/path).read_bytes() == (shadow/path).read_bytes(),path)
        hist = [histogram(root/name/'elfdump-r.txt') for root in (e,shadow)]
        same(hist[0].keys() == hist[1].keys(),name+' relocation classes')
        report[name] = dict(links=link, sizes=[a['size'],b['size']], relocations=hist,
                            imports=a['imports'],exports=a['exports'],weak=a['weak'],
                            deps=a['deps'],flagged=a['flagged'],ctf=a['ctf_section'])
    return report
