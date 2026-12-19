"""Re-run the unchanged TL13 suite with RUN217 package names only."""
from pathlib import Path
src=Path(__file__).with_name('tl13-launch.py')
suite=src.read_text()
for old,new,count in [('AX101-TL13','AX101-RUN217-Installer',2),('INSTALL-TL13.txt','INSTALL-RUN217.txt',1),
                      ('ax101-pre-tl13-','ax101-pre-217rc5-',1)]:
    assert suite.count(old)==count
    suite=suite.replace(old,new)
suite=suite.replace('self.root/name', "self.root/'AX101-RUN217-RC5-TL64-Installer'")
suite=suite.replace('/root/AX101-RUN217-Installer/','/root/AX101-RUN217-RC5-TL64-Installer/')
suite=suite.replace("self.home/'Downloads'/archive.name","self.home/'Downloads'/'AX101-RUN217-RC5-TL64-Installer.zip'").replace('/archive.name',"/'AX101-RUN217-RC5-TL64-Installer.zip'")
exec(compile(suite,str(src),'exec'))
