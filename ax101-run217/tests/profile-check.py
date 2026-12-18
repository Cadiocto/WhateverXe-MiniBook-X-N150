"""Offline behavior checks for existing profiles in RC3.
Run from unpacked source with Python 3; no hardware/network access.
"""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(sys.argv[1]).resolve() / 'tests'))
from fixtures import ap, row, storage
from test_stability import Stability

def check(label, second_key):
    tester = Stability()
    try:
        s = tester.setup_sim()
        first = ap(71, "Fixture Mobile")
        second = ap(72, first[0])
        current = ap(73, first[0])
        s.p.save(first, storage.derive(first, "fixture-only"))
        if second_key:
            s.p.save(second, storage.derive(second, second_key))
        # Equal priorities and default permission for both historical records.
        s.aps = [dict(row(current), psk=True)]
        s.run()
        owner = s.p.owners(s.aps, s.p.all()).get(tuple(current))
        auto = s.ops('wpa') == [current]
        print(f'{label}: profile_resolved={owner is not None} automatic_join={auto}')
        return auto
    finally:
        tester.doCleanups()

single = check("single_legacy", None)
duplicate = check("same_credential_two_legacy", "fixture-only")
conflict = check("different_credentials_two_legacy", "different-fixture")
assert single and not conflict, "control failed"
if not duplicate:
    print("TL31: compatible historical duplicate profile remains unresolved")
    sys.exit(1)
print("TL31: PASS")
