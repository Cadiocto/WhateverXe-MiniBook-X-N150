"""Extend TL07's single-lock RAM fixture to track the second-level root."""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
replace('CHECK(!rw&&l==&unit.immu_ctx_rwlock);rw=1;return 1;',
        '''if(l==&asr.swpg_rwlock){
            CHECK(rw==1 && mode==RW_WRITER);
            rw=2;return 1;
        }
        CHECK(!rw&&l==&unit.immu_ctx_rwlock);rw=1;return 1;''')
replace('CHECK(rw);rw=0;', '''if(l==&asr.swpg_rwlock){
            CHECK(rw==2);rw=1;return;
        }
        CHECK(rw==1 && l==&unit.immu_ctx_rwlock);rw=0;''')
p.write_text(s)
