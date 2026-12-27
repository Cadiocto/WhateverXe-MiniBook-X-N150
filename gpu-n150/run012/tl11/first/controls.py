"""Generate isolated CPU correctness copies. Never relax qualification or deadline tests."""
from pathlib import Path
import re
import shutil
import sys

old, src, out = map(Path, sys.argv[1:])
out.mkdir()
for name, path in (("tl10", old), ("tl11", src)):
    client = out/name/"first"
    shutil.copytree(path, client)
    policy = client/"policy.h"
    text = policy.read_text()
    needle = "FIRST_TARGET = FIRST_PAGE + 511, FIRST_NS = 100000000 };"
    if text.count(needle) != 1:
        raise ValueError("unexpected CHECK-3 budget")
    policy.write_text(text.replace(needle, needle + """
/* Isolated llvmpipe correctness only. Report elapsed time as measured. */
#if defined(CHECK3_SOFTWARE) && !defined(CHECK3_QUALIFICATION) && !defined(DEADLINE_FIXTURE)
#define FIRST_NS UINT64_C(30000000000)
#else
_Static_assert(FIRST_NS == 100000000, "CHECK-3 100 ms");
#endif"""))
    script = client/"check.sh"
    text = script.read_text()
    if text.count("timeout 10s") != 1:
        raise ValueError("unexpected harness watchdog")
    script.write_text(text.replace("timeout 10s", "timeout 90s"))

# The pre-TL10 stale-data demonstration hardcodes both waits separately.
# It runs only in the software test executable, never in the linked client.
legacy = old.parent.parent/"tl06"
(out/"tl06/first").mkdir(parents=True)
(out/"tl06/display").symlink_to(legacy/"display", target_is_directory=True)
name = "first/guarded.c"
text, count = re.subn(r"\b100000000\b", "INT64_C(30000000000)", (legacy/name).read_text())
if count != 2:
    raise ValueError("unexpected historical software budget")
(out/"tl06"/name).write_text("""#if !defined(CHECK3_SOFTWARE) || defined(CHECK3_QUALIFICATION)
#error CPU baseline only
#endif
""" + text)
print("llvmpipe correctness allowance 30 s. Deadline test and qualification retain 100 ms.")
