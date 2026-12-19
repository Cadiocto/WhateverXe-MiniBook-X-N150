"""Offline cross-check of Xvfb inputs against N02, before any resource redirection."""
from pathlib import Path
import re
from git11 import sha,read,require
import ips11,xinputs11

PINS=read(Path(__file__).with_name('desktop-fmri.json'))


def payloads(ev,ui):
    ledger=read(ev/'ips-transfer.json')
    require(ledger['manifests']==PINS and not ledger['errors'],'IPS manifest set')
    expected={}
    for name,pin in PINS.items():
        path=ev/'manifests11'/(name+'.p5m')
        require(sha(path)==pin['sha256'],'manifest '+name)
        text=path.read_text()
        for rel,tags in ips11.files(text):
            if ips11.desktop_file(rel,True) or (ui and ips11.resources(rel)):
                key='mate/'+rel
                require(expected.setdefault(key,tags)==tags,'conflicting provider')
    require(expected.keys()==ledger['files'].keys(),'IPS file selection')
    for key,tags in expected.items():
        actual=ledger['files'][key]
        require(set(actual)=={'sha1','sha512_256','sha256'} and
                tags.items()<=actual.items() and re.fullmatch('[a-f0-9]{64}',actual['sha256']),'IPS tags '+key)
    return ledger


def compare(primary,extended):
    old=primary['files']
    new=extended['files']
    require(primary['links']==extended['links'] and primary['manifests']==extended['manifests']
            and all(new.get(k)==v for k,v in old.items()),'N02 payload drift')
    extra=sorted(set(new)-set(old))
    require(len(old)==130 and len(extra)==25 and all(k.startswith('mate/') and ips11.resources(k[5:])
            for k in extra),'resources')
    return extra


def verify(n02,trial):
    primary=payloads(n02,False)
    extended=payloads(trial,True)
    extra=compare(primary,extended)
    xinputs11.verify(trial)
    trees=read(trial/'component-sources.json')
    old=read(n02/'component-sources.json')
    require(all(old[k]==v for k,v in trees.items()),'tree drift')
    downloads=read(trial/'x11-downloads.json')
    previous=read(n02/'r8-downloads.json')+read(n02/'r10-downloads.json')
    previous+=list(read(n02/'userland-deps.json').values())
    for k,(url,pin) in xinputs11.pins().items():
        require(dict(url=url,sha256=pin) in previous,'N02 input '+k)
    rules=read(n02/'r10-rules.json')
    require(rules==read(trial/'r10-rules.json'),'generated rules differ')
    return dict(reference='R11-N02',source_trees=trees,downloads=downloads,rules=rules,
                unchanged_payloads=len(primary['files']),added_ui_files=extra,
                files=extended['files'],manifests=extended['manifests'],links=extended['links'],
                hardware='NOT TESTED',scope='Xvfb inputs only, no executables supplied')


def gi_origin(catalog):
    """Match the four selected package records to P09, independent of later runs."""
    import bindings11 as gi
    before=read(catalog/'catalog-gtk.json')['manifests']
    require({k:before.get(k) for k in gi.PINS}==gi.PINS,'GI catalog drift')
    rows=gi.inventory(catalog)
    require(len(rows)==42,'unexpected private binding selection')
    return rows


def gi_inputs(catalog,trial):
    import bindings11 as gi
    before=gi_origin(catalog)
    record=gi.verify(trial)
    require(before==gi.inventory(trial) and not set(before).intersection(
        path.removeprefix('mate/') for path in read(trial/'ips-transfer.json')['files']),'GI input conflict')
    packages={}
    for k,row in gi.PINS.items():
        lines=(trial/('ref-'+k+'.p5m')).read_text().splitlines()
        packages[k]=dict(**row,license_actions=[l for l in lines if l.startswith('license ')],
                         source=[l for l in lines if l.startswith('set name=userland.info.git-')])
    return dict(reference='R11-P09',packages=packages,files=record['files'],
                private_names=read(trial/'private-links.json'),scope='isolated VM only')
