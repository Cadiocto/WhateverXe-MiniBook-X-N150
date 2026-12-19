"""Balance only Mesa's one-time reference, even on a load without a context."""
from pathlib import Path
import hashlib

# Hash after the two OpenIndiana hunks inherited from RUN008, before the fix.
PRIOR='69b9f21c7a15b003a415e9bc7896ea5c6dfc1a80e8be37da03cba73cf693e29e'
FINI='''#if defined(HAVE_NOATEXIT)
static void __attribute__((__destructor__))
#else
static void
#endif
one_time_fini(void)
{
   glsl_type_singleton_decref();
}'''
REF='   glsl_type_singleton_init_or_ref();'
OWNED=FINI.replace('static void __attribute__', '''/* The loader may run this finalizer even without one_time_init(). */
static unsigned mesa_owns_glsl_ref;
static void __attribute__''').replace('   glsl_type_singleton_decref();','''#if defined(HAVE_NOATEXIT)
   if (!__atomic_exchange_n(&mesa_owns_glsl_ref, 0, __ATOMIC_ACQ_REL))
      return;
#endif
   glsl_type_singleton_decref();''')
ACQUIRE=REF+'''
#if defined(HAVE_NOATEXIT)
   __atomic_store_n(&mesa_owns_glsl_ref, 1, __ATOMIC_RELEASE);
#endif'''


def apply(src,stream,edit):
    path=Path(src)/'src/mesa/main/context.c'
    before=path.read_bytes()
    if hashlib.sha256(before).hexdigest()!=PRIOR:
        raise ValueError('unexpected pre-finalizer Mesa source')
    edit(path,[(FINI,OWNED),(REF,ACQUIRE)],stream)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(ev,row,log):
    expected='6eac8d904a43538feee444abbeb718bfc9e5c2c1e8a208e08b28d3dc96d1ea80'
    text=(ev/'r9-mesa-edits.diff').read_text()
    if (row.get('finalizer')!=expected or 'Finalizer context.c '+expected not in log
          or any(text.count('+'+line)!=1 for line in (OWNED.splitlines()[2],
            '   if (!__atomic_exchange_n(&mesa_owns_glsl_ref, 0, __ATOMIC_ACQ_REL))',
            '   __atomic_store_n(&mesa_owns_glsl_ref, 1, __ATOMIC_RELEASE);'))):
        raise ValueError('Mesa ownership evidence')
    return expected
