"""Use original function bodies from the selected i915 tree."""
from pathlib import Path
import hashlib
import sys

i = Path(sys.argv[1])
uc = i / 'gt/uc'
ct = (uc / 'intel_guc_ct.c').read_text()
guc = (uc / 'intel_guc.c').read_text()
sub = (uc / 'intel_guc_submission.c').read_text()
irq = (i / 'i915_irq.c').read_text()

def fn(src, start):
    beg = src.index('\n' + start)
    # Skip a forward declaration.
    if src[beg+1:src.index('\n', beg+1)].endswith(';'):
        beg = src.index('\n' + start, beg+1)
    end = src.index('\n}', beg)+2
    return src[beg:end]+'\n'

code = (fn(ct, 'static inline struct intel_guc *ct_to_guc(')
        + fn(ct,'struct ct_incoming_msg {') + ';\n'
        + (fn(ct,'static int i915n_ct_prepare(') if 'static int i915n_ct_prepare(' in ct else '')
        + fn(ct,'static bool ct_process_incoming_requests(')
        + fn(ct,'static void ct_incoming_request_worker_func(')
        + fn(ct,'static int ct_handle_event(')
        + fn(ct,'static int ct_receive(')
        + fn(ct,'static void ct_try_receive_message(')
        + fn(ct,'static void ct_receive_tasklet_func(')
        + fn(ct,'void intel_guc_ct_event_handler(')
        + fn(guc,'static void guc_dead_worker_func(')
        + fn(sub,'static void guc_enable_busyness_worker(')
        + fn(sub,'static void __delay_sched_disable(')
        + fn(sub,'static void destroyed_worker_func(')
        + fn(sub,'static void reset_fail_worker_func(')
        + 'enum { I915N_IRQ_OPEN = 1, I915N_IRQ_RUNNING = 2 };\n'
        + fn(irq,'static irqreturn_t i915n_irq_dispatch('))
print('rx and workers SHA256', hashlib.sha256(code.encode()).hexdigest())
Path('rx.inc').write_text(code)
