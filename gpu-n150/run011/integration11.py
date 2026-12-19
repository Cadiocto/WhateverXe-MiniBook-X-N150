"""Grade synthetic observations. No device, service or network calls."""
import configparser,hashlib,json,stat,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCES=json.loads((HERE.parent/'evidence/run011/integration-sources.json').read_text())
AUTO='.config/autostart/ax101-wifi-tray.desktop'
EXEC='/usr/local/lib/ax101/tray'
EPOCH=('association','lease','route','dns','traffic')


def accepted(flag,reason):
    if not flag:raise ValueError(reason)


def validate_hal(rule,nodes,manual=()):
    path=rule['solaris.devfs_path']
    options={'Protocol':'VUID','Buttons':'3','Emulate3Buttons':'false','RelToAbs':'0'}
    accepted(rule['info.solaris.driver']=='tp_iichid' and rule['input.device']=='/dev/chuwipad' and
        rule['input.x11_driver']=='mouse' and rule['info.category']=='input' and
        all(rule['input.x11_options.'+k]==v for k,v in options.items()),'HAL configuration')
    seen=set()
    for driver,devfs,device in [*nodes,*manual]:
        accepted(device not in seen,'duplicate input')
        seen.add(device)
        if driver=='tp_iichid' or device==rule['input.device'] or devfs==path:
            accepted((driver,devfs,device)==('tp_iichid',path,'/dev/chuwipad') and
                     (driver,devfs,device) in nodes,'HAL match')
    accepted('/dev/chuwipad' in seen,'no pad')
    return len(seen)


def entry(disabled):
    # Inert data fixture. Rendered only inside a disposable test directory.
    return ('[Desktop Entry]\nType=Application\nVersion=1.0\nName=AX101 Wi-Fi\n'
            'Comment=Сети Wi-Fi и диагностика Intel AX101\nIcon=network-wireless\n'
            'Terminal=false\nStartupNotify=false\nExec='+EXEC+' --autostart\n'+
            ('Hidden=true\n' if disabled else '')).encode()


def launcher(home):
    p=home/AUTO
    accepted(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and
             not stat.S_IMODE(p.stat().st_mode)&0o022 and p.stat().st_uid==home.stat().st_uid,'file')
    cfg=configparser.ConfigParser(interpolation=None)
    cfg.read(p,encoding='utf-8')
    d=cfg['Desktop Entry']
    accepted(d['Exec']==EXEC+' --autostart' and d['Type']=='Application' and
             not d.getboolean('Terminal') and p.read_bytes()==entry(d.getboolean('Hidden',False)),'entry')
    return not d.getboolean('Hidden',False)


def grade(history,known):
    """Cold start resets the association. MATE logout resets only the icon."""
    session=boot=epoch=0
    tray=radio=False
    link=None
    verified={}
    result=[]
    diagnostics=0
    for op,n in history:
        if op=='boot':
            boot+=1
            tray=False
            radio=True
            link=None
            epoch+=1
            verified={}
        elif op=='login':
            accepted(boot and not tray,'duplicate launch')
            session+=1
            tray=True
        elif op=='logout':
            accepted(tray,'missing icon')
            tray=False
        elif op in ('off','on','loss','disconnect','join'):
            if op in ('off','on'):radio=op=='on'
            if op=='join':
                accepted(radio and n in known and known[n]['allowed'],'unauthorized selection')
                link=n
            else:link=None
            epoch+=1
            verified={}
        elif op in EPOCH:
            accepted(link and n==epoch and len(verified)<len(EPOCH) and EPOCH[len(verified)]==op,
                     'stale or out of order')
            verified[op]=n
        elif op=='scan':
            accepted(tray and radio and len(set(n))==len(n) and 'mobile' in n,'scan replay')
        elif op in ('icon','menu','diagnostics'):
            accepted(tray and n==session,'old desktop callback')
            diagnostics+=op=='diagnostics'
            result.append(dict(session=session,boot=boot,event=op,profile=link,
                               connected=bool(link and len(verified)==len(EPOCH)),epoch=epoch))
        else:raise ValueError(op)
    return dict(observations=result,diagnostics=diagnostics,boots=boot,logins=session)


def sample():
    known={k:{'allowed':k!='public','rank':i} for i,k in enumerate(['five','two','mobile','public'])}
    policy=dict(switch_on_failure=False,mode='saved',profiles=known)
    flow=[]
    def act(op,n=None):flow.append((op,n))
    def connect(profile,n,session):
        act('join',profile)
        act('icon',session)
        for k in EPOCH:act(k,n)
        act('icon',session)
    act('boot')
    act('login')
    act('icon',1)
    connect('five',2,1)
    act('scan',list(known))
    act('menu',1)
    act('diagnostics',1)
    act('logout')
    act('login')
    act('icon',2)
    for i,k in enumerate(('two','mobile','five','mobile','two','five'),3):connect(k,i,2)
    act('loss')
    act('icon',2)
    connect('two',10,2)
    act('disconnect')
    act('off')
    act('icon',2)
    act('on')
    connect('mobile',14,2)
    act('boot')
    act('login')
    act('icon',3)
    connect('five',16,3)
    act('diagnostics',3)
    with tempfile.TemporaryDirectory() as tmp:
        home=Path(tmp).resolve()
        p=home/AUTO
        p.parent.mkdir(parents=True)
        p.write_bytes(entry(False))
        p.chmod(0o600)
        profile=home/'synthetic.json'
        profile.write_text(json.dumps(policy,sort_keys=True))
        before=profile.read_bytes()
        accepted(launcher(home),'disabled')
        record=grade(flow,json.loads(before)['profiles'])
        accepted(profile.read_bytes()==before==json.dumps(policy,sort_keys=True).encode() and
                 p.read_bytes()==entry(False),'profile drift')
        record.update(scope='synthetic only',input=flow,profile_sha256=hashlib.sha256(before).hexdigest(),
                      autostart_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
        return record


if __name__=='__main__':print(json.dumps(sample(),indent=2))
