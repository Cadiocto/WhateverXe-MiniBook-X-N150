"""Preserve the interrupted checkout, and check actual Xvfb key and panel evidence."""
from pathlib import Path
import re
from git11 import sha, read, require, ASSIGNMENT,BRANCH

RESUME='history/GPU-RUN011-RESUME-RU.zip'
DIGEST='f5fb45bf5f6becfc04845452838bc2a17baaab262a42b6703cd234bf5c71059b'
CHECKPOINT='327d2322fa7dcb9cf05ee1ab2a1c13f984a1b090'
DRAFTS={'gpu-n150/evidence/run011/front11.log','gpu-n150/run011/front11.c',
        'gpu-n150/run011/front11.py','gpu-n150/run011/upstream/dri_sw_winsys.c'}


def recovery(root,history,m):
    state=read(history/'RECOVERY.json')
    require(sha(history/'GPU-RUN011-TEAM-LEAD-FINAL.zip')==ASSIGNMENT,'assignment mismatch')
    require(state['branch']==BRANCH and state['checkpoint']==CHECKPOINT and
            set(state['untracked_paths'])==DRAFTS and all(
                sha(root/p)==sha(history/'wip'/p) for p in DRAFTS),'recovered bytes')
    successor,=[c for c in m['history']['checkpoints'] if c['parent']==CHECKPOINT]
    require(DRAFTS<=set(successor['files']),'first recovery commit')
    index={a['id']:(r['id'],a) for r in m['actions'] for a in r['artifacts']}
    for row in state['artifacts_metadata_only']:
        run,a=index[row['id']]
        require((row['run'],row['bytes'],row['name'],row['sha256'])==
                (run,a['size_in_bytes'],a['name'],a['digest']),'N02 or P07 changed')
    print('Resume 7 hashes, assignment, first commit, 4 drafts, N02/P07 metadata OK',flush=True)


def controls(text):
    expected=[('0','0','a'),('1','0','A'),('2','0','A'),('0','0','a'),('2000','1','Cyrillic_ef'),
              ('0','0','a'),('2000','1','Cyrillic_ef'),('2001','1','Cyrillic_EF'),('0','0','a')]
    lines=[x for x in text.splitlines() if x.startswith(('KEY ','ALT_SHIFT '))]
    want=['KEY code=38 state=0x%s group=%s symbol=%s'%r for r in expected]
    want.insert(6,'ALT_SHIFT group=1 locked=1 mods=0x0')
    want.insert(9,'ALT_SHIFT group=0 locked=0 mods=0x0')
    require(lines==want,'keyboard observation')
    panels=re.findall(r'^\s*([0-9]+)\s+([0-9]+)\s+(?:/\S*/)?mate-panel\s*$',text,re.M)
    require(len(panels)==1,'panel count')
    require('Could not find a theme' not in text and 'Cant find the layout file' not in text
            and 'Unable to load ui file' not in text and "Can't parse Caja" not in text,'desktop data')


def sessions(ev,inventory):
    report=read(ev/'desktop11.json')
    keys=[]
    for i,rec in enumerate(report['runs'],1):
        txt=(ev/('desk-%d.log'%i)).read_text(errors='replace')
        if rec['evidence']['window'] and rec['evidence']['input']:
            controls(txt)
        libs=(ev/('desk-%d-pldd.log'%i)).read_text().splitlines()
        require(libs[0].startswith(str(rec['server'])+':') and
                any('/components/prefix/lib/libXfont2.so.' in l for l in libs) and
                not any(re.search(r'/dri/|libG[LBl]|libEGL|libdrm|libgallium',v) for v in libs),
                'software display')
        if inventory['desktop'][i-1]['result']=='PASS':
            require(not rec['group_before_cleanup'] and not rec['remaining'] and
                    'org.mate.panel.applet.NotificationAreaAppletFactory' in rec['evidence']['services']
                    and rec['evidence']['exit']['services']==['org.freedesktop.DBus'],'session lifetime')
        keys.append(inventory['desktop'][i-1]['result'])
    print('Xvfb seats:',*keys,flush=True)


def bindings(text,verdict):
    """Distinguish a working private client from a stock system interpreter."""
    lines=text.splitlines()
    def exactly(prefix):
        values=[line for line in lines if line.startswith(prefix)]
        require(len(values)==1,'ambiguous control '+prefix)
        return values[0]
    stock=exactly('BINDINGS ')
    private=exactly('PRIVATE BINDINGS ')
    require(re.fullmatch(r'BINDINGS -?\d+',stock) and re.fullmatch(r'PRIVATE BINDINGS -?\d+',private),
            'binding exit code')
    ok=private=='PRIVATE BINDINGS 0'
    require(verdict['bindings']==(stock=='BINDINGS 0') and verdict['private_gi']==ok,'binding scope')
    if ok:
        require(exactly('PRIVATE GI ')=='PRIVATE GI 3.54.3 GTK 3 24' and
                exactly('PRIVATE GTK3 ')=='PRIVATE GTK3 XEmbed activation=1 popup=1 PASS','private client')
    else:
        require(not any(line.startswith('PRIVATE GTK3 ') for line in lines),'private failure')
    if stock=='BINDINGS 1':
        require("AttributeError: module 'gi' has no attribute 'require_version'" in lines,'stock control')


def preservation(rows,reference):
    require(len(rows)==len(reference)==22 and [row[:2] for row in rows]==[row[:2] for row in reference]
            and len({row[0] for row in rows})==22,'original 21 checks')
    for row in rows[1:]:
        require(len(row)==8 and all(v.strip() for v in row) and row[4:7]==['NOT TESTED']*3,
                'missing evidence or incorrect hardware claim '+row[0])


def desktop_pair(tmp):
    """The executable is held fixed across the menu and HOME control."""
    before,after=(tmp/('R11-P'+n) for n in ('10','11'))
    attempts=[]
    for root in (before,after):
        ev=root/'evidence'
        r=read(ev/'desktop11.json')
        inv=read(root/'outputs/inventory.json')
        require(len(inv['desktop'])==len(r['runs'])==2,'two independent seats')
        identity={k:r['repair'][k] for k in ('marco_binary','caja_binary','source_blob','caja_patch')}
        attempts.append((identity,read(ev/'gi-inputs.json'),read(ev/'ips-transfer.json')['files']))
        for i,v in enumerate(inv['desktop'],1):
            text=(ev/f'desk-{i}.log').read_text(errors='replace')
            require(not v['bindings'] and v['same_panel'] and v['window'] and v['input'] and
                    v['real_tray'] and v['svg_loader'] and not v['svg_warning'] and
                    not r['runs'][i-1]['group_before_cleanup'] and 'middle_click' not in text,'paired session')
            if root==before:
                require(v['result']=='BLOCKED' and not v['private_gi'] and 'Path.cwd()' in text and
                        'PermissionError: [Errno 13]' in text and 'CRITICAL' in text and
                        all('missing action '+name in text for name in ('Restore','Restore to','Snap Now','View Snap')),
                        'original control')
            else:
                require(v['result']=='PASS' and v['private_gi'] and
                        f'PRIVATE HOME desk-{i} owner/mode/identity PASS' in text.splitlines() and
                        not v['problems'] and 'missing action' not in text,'MATE acceptance')
    require(attempts[0]==attempts[1],'uncontrolled input drift')
    print('P10/P11 same Marco, Caja, 155 IPS and 42 private inputs. Two MATE seats PASS, stock GI FAIL.',flush=True)
