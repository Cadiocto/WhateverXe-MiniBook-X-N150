"""Private GTK and SVG additions with exact package identities found by P09."""
import concurrent.futures as cf
import json,os,re,shutil,subprocess as sp
from pathlib import Path
import ips11,sources11
from git11 import sha,read,require

PINS=read(Path(__file__).with_name('gi-fmri.json'))
LIB='usr/lib/amd64/'
GI='usr/lib/python3.9/vendor-packages/'
SVG='gdk-pixbuf-2.0/2.10.0/loaders/libpixbufloader_svg.so'
TYPES=('cairo','fontconfig','freetype2','xlib','xrandr','xfixes','xft','GIRepository','Rsvg')
ALIASES={'librsvg-2.so.2':'librsvg-2.so.2.61.4','libgirepository-1.0.so.1':'libgirepository-1.0.so.1.0.0'}


def select(path):
    if path.startswith(GI):
        return bool(re.fullmatch(r'(gi|cairo)/([a-zA-Z0-9_]+/)*[a-zA-Z0-9_]+(?:[.]py|[.]cpython-39[.]so)',path[len(GI):]))
    if not path.startswith(LIB):return False
    name=path[len(LIB):]
    return (name in ALIASES.values() or name==SVG or
            bool(re.fullmatch('girepository-1.0/('+'|'.join(TYPES)+r')-[0-9.]+[.]typelib',name)))


def inventory(ev):
    rows={}
    for name,pin in PINS.items():
        p=ev/('ref-'+name+'.p5m')
        require(sha(p)==pin['sha256'],'GI manifest '+name)
        source=p.read_text()
        require(source.splitlines()[0]=='set name=pkg.fmri value='+pin['identity'],'GI FMRI')
        for k,tags in ips11.files(source):
            if select(k):
                require(k not in rows,'ambiguous GI rows')
                rows[k]=tags
    require(all(k in rows for k in (GI+'gi/__init__.py',GI+'gi/_gi.cpython-39.so',
            GI+'cairo/_cairo.cpython-39.so',LIB+SVG,*[LIB+v for v in ALIASES.values()])),'GI selection')
    return rows


def collect(root,ev):
    for name,pin in PINS.items():
        path=ev/('ref-'+name+'.p5m')
        path.write_bytes(sources11.fetch(pin['url']))
    def get(row):
        k,tags=row
        b=ips11.payload(tags)
        path=root/'mate'/k
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(b)
        return k,dict(**tags,sha256=sha(path))
    with cf.ThreadPoolExecutor(5) as pool:
        rows=dict(pool.map(get,inventory(ev).items()))
    (ev/'gi-inputs.json').write_text(json.dumps(dict(manifests=PINS,files=rows),indent=2,sort_keys=True)+'\n')


def verify(ev):
    record=read(ev/'gi-inputs.json')
    rows=inventory(ev)
    require(record['manifests']==PINS and record['files'].keys()==rows.keys(),'GI set')
    for k,tags in rows.items():
        f=record['files'][k]
        require(tags.items()<=f.items() and re.fullmatch('[a-f0-9]{64}',f['sha256']),'GI digest')
    return record


def link_file(root,name,links):
    # Resolve using manifest records even when the intermediate name did not
    # exist on the first pass. Do not follow a link outside the private directory.
    chain=[]
    while True:
        require(name not in chain and re.fullmatch(r'lib[\w+.-]+[.]so(?:[.]\d+)*',name),'alias cycle or path')
        chain.append(name)
        if name not in links:break
        name=links[name]
    src=root/name
    require(src.is_file() and not src.is_symlink(),'missing SONAME target')
    digest=sha(src)
    for entry in chain[:-1]:
        path=root/entry
        if not path.exists():
            with path.open('xb') as out,src.open('rb') as f:shutil.copyfileobj(f,out)
        require(not path.is_symlink() and sha(path)==digest,'inconsistent alias')
    return dict(chain=chain,sha256=digest)


def setup(b):
    ev=b.evidence
    root=b.base/'mate'
    for k,tags in verify(ev)['files'].items():require(sha(root/k)==tags['sha256'],'GI transfer')
    lib=root/LIB
    ips=read(ev/'ips-transfer.json')
    links={Path(k).name:v for k,v in ips['links'].items() if k.startswith(LIB)}
    data={'libnotify':link_file(lib,'libnotify.so',links)}
    for k in ALIASES:data[k]=link_file(lib,k,ALIASES)
    require(data['libnotify']['sha256']==ips['files']['mate/'+LIB+'libnotify.so.4.0.0']['sha256'],'libnotify')
    env=dict(b.env,LD_LIBRARY_PATH_64=str(lib)+':'+b.env['LD_LIBRARY_PATH_64'])
    tools=[Path(folder)/'gdk-pixbuf-query-loaders' for folder in ('/usr/bin/amd64','/usr/bin','/usr/lib/amd64')]
    loader=lib/SVG
    data['svg']=False
    cache=root/'usr/share/gtk-loaders.cache'
    for t in tools:
        if t.is_file():
            q=sp.run([t,loader],env=env,capture_output=True,timeout=20)
            (ev/'gtk-loader.log').write_bytes(q.stdout+q.stderr)
            if q.returncode==0 and bytes(loader) in q.stdout and b'image/svg+xml' in q.stdout:
                system=Path('/usr/lib/amd64/gdk-pixbuf-2.0/2.10.0/loaders.cache')
                cache.write_bytes((system.read_bytes() if system.is_file() else b'')+b'\n'+q.stdout)
                data['svg']=sha(cache)
                break
    (ev/'private-links.json').write_text(json.dumps(data,indent=2)+'\n')


def environment(base,usr):
    location=usr/'lib/amd64/girepository-1.0'
    base['GI_TYPELIB_PATH']=str(location)+':/usr/lib/amd64/girepository-1.0'
    cache=usr/'share/gtk-loaders.cache'
    if cache.exists():base['GDK_PIXBUF_MODULE_FILE']=str(cache)
