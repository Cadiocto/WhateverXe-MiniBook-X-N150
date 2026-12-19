"""Restrict changes to the extracted server of the single-seat VM."""
from full10 import check
import re

PROTOCOL='b8f6921aaf1d88c74b0cd88295bdfe28b84b432200b8d2fb5b40b0d6eef6016d'
CONFIG='hw/xfree86/common/xf86Config.c'
FORCED='''    /* when forcing input devices, we use kbd. otherwise evdev, so use the
     * evdev rules set. */
#if defined(__linux__)
    if (!xf86Info.forceInputDevices)
        rules = "evdev";
    else
#endif
        rules = "base";

    /* Xkb default options. */
    XkbInitRules(&set, rules, "pc105", "us", NULL, NULL);'''
MARKS={
    'os/connection.c':[
        ('    if (!(client = NextAvailableClient((void *) oc))) {','accept'),
        ('    client->local = ComputeLocalClient(client);','locality'),
        ('    ospoll_add(server_poll, fd,\n               ospoll_trigger_edge,','poll'),
        ('    set_poll_client(client);\n\n#ifdef DEBUG','listen')],
    'dix/dispatch.c':[
        ('    InitClient(client, i, ospriv);','init'),
        ('    ReserveClientIds(client);','id'),
        ('    if (ClientStateCallback) {\n        NewClientInfoRec clientinfo;\n\n        clientinfo.client = client;\n        clientinfo.prefix = (xConnSetupPrefix *) NULL;','callbacks')]}


def apply(src,stream,edit):
    edit(src/CONFIG,[('    XkbRMLVOSet set;\n    const char *rules;', '    XkbRMLVOSet set;'),
         (FORCED,'    /* Respect the configured rules on a private void seat. */\n    XkbGetRulesDflts(&set);')],stream)
    # illumos backtrace can omit the interrupted frame of a static routine.
    edit(src/'os/osinit.c',[
        ('#include <signal.h>', '#include <signal.h>\n#include <ucontext.h>'),
        ('    /* log, cleanup, and abort */', '''#if defined(SA_SIGINFO) && defined(REG_RIP) && defined(__amd64)
    if (unused && signo == SIGSEGV) {
        ucontext_t *uctx = (ucontext_t *)unused;
        ErrorFSigSafe("RUN010 interrupted pc %p\\n",
                      (void *)uctx->uc_mcontext.gregs[REG_RIP]);
    }
#endif
    /* log, cleanup, and abort */''')],stream)
    for name,anchors in MARKS.items():
        edit(src/name,[(a,'    ErrorF("RUN010 '+tag+'\\n");\n'+a) for a,tag in anchors],stream)


def keyboard(raw):
    for part in (b'evdev',b'us+ru:2',b'English (US)',b'Russian',b'group(alt_shift_toggle)'):
        check(part in raw,'server keymap '+part.decode())
    check(len(raw)>10000,'short server XKM')


def credentials(raw,pid,uid):
    check(uid>0 and bool(re.fullmatch(str(pid)+r':\s+e/r/suid='+str(uid)+r'\s+e/r/sgid=\d+\s*',raw)),
          'private process credentials')


def module_path(log,directory,legacy=False):
    """Match the effective search list and every load, including unloaded modules."""
    expected=str(directory)+(',/usr/X11/lib/modules/' if legacy else '')
    check(re.findall(r'ModulePath set to "([^"]+)"',log)==[expected],'ModulePath')
    names=['extensions/libglx.so','libglamoregl.so','drivers/dummy_drv.so','input/void_drv.so']
    loads=re.findall(r'\(II\) Loading (/\S+)',log)
    check(set(loads)=={str(directory/name) for name in names},'module load origin')
    check('ABI class: X.Org ANSI C Emulation, version 0.4' in log,'glamoregl ABI')


def local_descriptors(raw):
    check(re.findall(r'sockname: (.*)',raw)==['AF_UNIX /tmp/.X11-unix/X910'],'display socket')
    check(not re.search(r'\bAF_INET6?\b|/dev/(?:dri|vt/|fb\b|console|kbd\b|mouse\b)|/devices/(?!pseudo/)',raw),
          'network or device')


def ledger(ev):
    rows=[line for k in ('steps.tsv','hosted.tsv') for line in (ev/k).read_text().splitlines()]
    names=['installed-tools','stack-build','packages-unchanged','stack-controls']
    check(rows==[name+'\t0' for name in names],'stack ledger')


def hosted(log):
    counts=[int(n) for n in re.findall(r'^Ran (\d+) tests in [^\n]+\n\s*OK$',log,re.M)]
    check(len(counts)==11 and counts[:-1]==[9,3,15,14,7,5,3,4,3,3] and counts[-1]>=47,
          'hosted suites')
    check(len(re.findall(r'^(?:test\w* .* \.\.\. )?ok$',log,re.M))==sum(counts) and ' ... skipped' not in log,'hosted count')
    check('-fsanitize=address,undefined -fno-sanitize-recover=all' in log and
          'bounded C parser, truncations rejected 1582, individual bit flips 12656, refusals 1856' in log
          and not re.search(r'(?:Address|Leak|UndefinedBehavior)Sanitizer|runtime error:',log),
          'hosted lfp checks')
    return sum(counts)


def active_map(raw,reference,calls,log):
    check(raw==reference and raw,'server vs standalone XKM')
    check(calls==1 and 'Error compiling keymap' not in log and "Couldn't compile keymap" not in log,
          'unexpected recompilation')
