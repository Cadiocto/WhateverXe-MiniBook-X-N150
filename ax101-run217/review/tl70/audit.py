"""Cross-reference trace_map.py with the pinned tree and a supplemental Linux sample."""
import ast,csv,json,sys,hashlib
from pathlib import Path
src,old,new,obs,out=map(Path,sys.argv[1:])
def table(file):
    with file.open() as f:return list(csv.DictReader(f,delimiter='\t'))
def report(name,fields,rows):
    with (out/name).open('w') as f:
        writer=csv.writer(f,delimiter='\t',lineterminator='\n')
        writer.writerow(fields.split())
        writer.writerows(rows)
    print(name,len(rows))
def sha(b):return hashlib.sha256(b).hexdigest()
def compare(a,b):return 'added' if not a else 'removed' if not b else 'same' if a==b else 'changed'
out.mkdir(parents=True,exist_ok=True)
scope={f['path']:f['sha256'] for f in table(old/'history/scope.tsv')}
assert len(scope)==36
before,after=[{r['path']:r['sha256'] for r in table(d/'tree.tsv')} for d in (old/'map',new)]
assert all(before[p]==v for p,v in scope.items())
files=[]
for p in sorted(before.keys()|after.keys()):
    a,b=before.get(p),after.get(p)
    if b:assert sha((src/p).read_bytes())==b,p
    files.append([p,int(p in scope),compare(a,b),a or '-',b or '-'])
report('files.tsv','path scope66 status sha66 sha70',files)
def defs(d):
    rows=table(d/'definitions.tsv')
    book={}
    for r in rows:
        k=r['path'],r['qualified_name']
        if k in book:k=k[0],k[1]+'#2'
        book[k]=r
    assert len(book)==len(rows)
    return book
previous,current=defs(old/'map'),defs(new)
samples={f.stem:json.loads(f.read_text()) for f in obs.glob('*.json')}
assert len(samples)==22
def seen(p,lines):
    return ','.join(n for n,v in sorted(samples.items()) if lines.intersection(v.get(p,()))) or '-'
def contract(p):
    return {'axio':'C04','priv':'C05','telemetry':'C09','tray':'C02','widgets':'C02',
      'controller':'C03','manager':'C03','storage':'C06','desktop':'C01','survey':'C07',
      'reach':'C08','package':'C10','update':'C10','start':'C10','apply':'C11'
      }.get(Path(p).stem,'C09' if '/diagnostics/' in p else 'C11')
def own(node):
    for child in ast.iter_child_nodes(node):
        if isinstance(child,(ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)):continue
        if isinstance(child,ast.stmt):yield child.lineno
        yield from own(child)
starts={}
statements=[]
branches=[]
for p in sorted(scope|{p:None for p,n in current}):
    if not p.endswith('.py'):continue
    mod=ast.parse((src/p).read_bytes())
    for n in ast.walk(mod):
        if isinstance(n,(ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)):
            starts[p,n.lineno]=set(own(n))
        elif n in mod.body or isinstance(n,ast.Lambda):
            statements.append([p,n.lineno,n.end_lineno,type(n).__name__,contract(p),sha(ast.dump(n).encode()),seen(p,{n.lineno})])
        if isinstance(n,(ast.If,ast.For,ast.While,ast.Try,ast.ExceptHandler,ast.With)):
            for which in ('body','orelse','finalbody'):
                part=getattr(n,which,[])
                if part:
                    line=part[0].lineno
                    branches.append([p,n.lineno,type(n).__name__,which,line,seen(p,{line})])
report('module-statements.tsv','path start end kind contract ast256 sample_line',statements)
report('branch-sites.tsv','path start kind arm first_stmt sample_line',branches)
rows=[]
for p,n in sorted(previous.keys()|current.keys()):
    a,b=previous.get((p,n),{}),current.get((p,n),{})
    lines=starts.get((p,int(b.get('start',0))),set())
    missing=sorted(i for i in lines if seen(p,{i})=='-')
    r=[p,n,(b or a)['kind'],compare(a.get('ast_sha256'),b.get('ast_sha256')),contract(p)]
    for item in (a,b):r+=['%s-%s'%(item['start'],item['end']) if item else '-']
    rows.append(r+[seen(p,lines),','.join(map(str,missing)) or '-'])
report('functions.tsv','path symbol kind ast contract TL66 TL70 sample_body unsampled_statement_lines',rows)
app=[r for r in rows if '/app/' in r[0] and r[2]=='function' and r[6]!='-']
print('sample',sum(r[7]!='-' for r in app),'of',len(app),'application functions')
for i in ('added','changed','removed','same'):print(i,sum(r[3]==i for r in rows if '/app/' in r[0] and r[2]=='function'))
