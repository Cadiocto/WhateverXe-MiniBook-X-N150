"""Apply the small SunOS userland port to a disposable, content-pinned copy."""
from pathlib import Path
import hashlib
import re
import sys

# Upstream by Intel, MIT. Keep the notices in every modified file.
EDITS = {
    'GlobalInfo/GmmInfo.cpp':2,
    'Resource/Linux/GmmResourceInfoLinCWrapper.cpp':1,
    'TranslationTable/GmmPageTableMgr.cpp':3,
    'TranslationTable/GmmUmdTranslationTable.cpp':1,
    'TranslationTable/GmmUmdTranslationTable.h':2,
    'inc/External/Common/GmmCommonExt.h':1,
    'inc/External/Common/GmmInfo.h':2,
    'inc/External/Common/GmmPageTableMgr.h':3,
    'inc/External/Common/GmmResourceInfoExt.h':1,
    'inc/External/Linux/GmmResourceInfoLinExt.h':1,
    'inc/Internal/Linux/GmmResourceInfoLinInt.h':1
}
CONDITION = '(defined(__linux__) || defined(__sun))'


def edited(raw, count):
    text = raw.decode()
    original_count = text.count('__linux__')
    text,n = re.subn(r'^#ifdef __linux__$','#if '+CONDITION,text,flags=re.M)
    text,m = re.subn(r'^(#(?:el)?if )defined(?: +__linux__|\(__linux__\))',
                     r'\1'+CONDITION,text,flags=re.M)
    if n+m!=count or text.count('__linux__')!=original_count or text.count(CONDITION)!=count:
        raise ValueError('unexpected platform clauses')
    return text.encode()


def patch(root):
    folder = root/'Source/GmmLib'
    rows = []
    for path, count in EDITS.items():
        src = folder/path
        raw = src.read_bytes()
        new = edited(raw,count)
        if path=='TranslationTable/GmmUmdTranslationTable.h':
            old = b'pthread_mutex_init(mutex, &Attr);'
            if new.count(old)!=1:
                raise ValueError('mutex attribute lifetime')
            new = new.replace(old,old+b'\n#if defined(__sun)\n    pthread_mutexattr_destroy(&Attr);\n#endif')
        rows.append((src,raw,new))
    for src,raw,new in rows:
        src.write_bytes(new)
        print(src.relative_to(root),hashlib.sha256(raw).hexdigest(),hashlib.sha256(new).hexdigest())


if __name__=='__main__':
    patch(Path(sys.argv[1]))
