"""Extend the pinned RC3 teardown mock with the RC2 callout.
Keep the original two BA timer assertions separate from the added clock.
"""
import sys
from pathlib import Path
src=Path(sys.argv.pop(1))
code=src.read_text()
for old,new in [
    ('struct iwx_softc {','struct iwx_softc { int ax218_deadline;'),
    ('static int error,giant','static int radio_timers; static int error,giant'),
    ('assert(*(x)==1);timers++;','assert(*(x)==1);if ((x)==&sc->ax218_deadline) radio_timers++; else timers++;'),
    ('timers=unmap=0;','timers=unmap=radio_timers=0;'),
    ('assert(timers==','assert(radio_timers==!!(flags & IWX_ATTACH_TIMEOUTS)); assert(timers==')]:
    assert code.count(old)==1,old
    code=code.replace(old,new)
exec(compile(code,str(src),'exec'))
