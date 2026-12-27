"""Use unmodified function bodies and the port's actual data types."""
from pathlib import Path
import sys
import hashlib

root = Path(sys.argv[1]) / 'gt/uc'
ct = (root / 'intel_guc_ct.c').read_text()
mmio = (root / 'intel_guc.c').read_text()


def body(text, header):
    assert text.count('\n' + header) == 1, header
    start = text.index('\n' + header)
    stop = text.index('\n}', start) + 2
    return text[start:stop] + '\n'


code = (ct[ct.index('struct ct_request {'):ct.index('\n};', ct.index('struct ct_request {')) + 3]
        + body(ct, 'static inline struct intel_guc *ct_to_guc(')
        + body(ct, 'static u32 ct_get_next_fence(')
        + body(ct, 'int intel_guc_ct_send_nb_epoch(')
        + body(ct, 'static int ct_send(')
        + body(mmio, 'int intel_guc_send_mmio('))
print('GuC function bytes SHA256', hashlib.sha256(code.encode()).hexdigest())
Path('sends.inc').write_text(code)

rq=(root.parents[1] / 'i915_request.c').read_text()
ring=(root.parent / 'intel_ring.c').read_text()
gt=(root.parent / 'intel_gt.c').read_text()
workers=(root.parent / 'intel_gt_requests.c').read_text()
code=(body(rq, 'bool i915_request_retire(')
      + body(rq, 'void i915_request_retire_upto(')
      + body(ring, 'unsigned int intel_ring_update_space(')
      + body(ring, 'static noinline int\nwait_for_space(')
      + body(gt, 'bool intel_gt_is_bind_context_ready(')
      + body(workers, 'static void retire_work_handler(')
      + ('#ifdef __illumos__\n' + body(workers, 'static void i915n_park_retire(') + '#endif\n'
         if 'static void i915n_park_retire(' in workers else '')
      + body(workers, 'static void engine_retire(')
      + body(workers, 'static bool add_retire(')
      + body(workers, 'void intel_engine_add_retire(')
      + body(rq, 'static enum hrtimer_restart __rq_watchdog_expired(')
      + body(workers, 'void intel_gt_watchdog_work(')
      + body(workers, 'void intel_gt_unpark_requests('))
print('GT function bytes SHA256', hashlib.sha256(code.encode()).hexdigest())
Path('retire.inc').write_text(code)
