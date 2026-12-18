"""Run production scan state transitions and RX cases in Linux and OpenIndiana.
The transport's WR_PTR block comes from iwx_send_cmd. The fake device chooses
the relative order of interrupts, command responses and net80211 work.
"""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

base = Path(sys.argv[1]) / 'src/ports/wifi/iwx'
c = (base / 'build/if_iwx_illumos.c').read_text() + '\n' + (base / 'iwx_glue.c').read_text()
h = (base / 'build/dev/pci/if_iwxvar.h').read_text()
reg = (base / 'build/dev/pci/if_iwxreg.h').read_text()


def section(source, start, end):
    i = source.index(start)
    return source[i:source.index(end, i)]


def functions(names):
    parts = []
    for name in names.split():
        i = re.search(r'(?m)^(?:static )?(?:int|void)\n' + name + r'\([^;]*?\)\n\{', c).start()
        parts.append(c[i:c.index('\n}', i) + 2])
    return '\n'.join(parts) + '\n'


send = functions('iwx_send_cmd')
publish = section(send, 'if (code == IWX_WIDE_ID(IWX_LONG_GROUP, IWX_SCAN_REQ_UMAC))',
                  'IWX_WRITE(sc, IWX_HBUS_TARG_WRPTR')
assert send.index('submitted = 1;') < send.index(publish)
assert 'txdata = NULL;' in section(send, 'if (txdata->cmd_state != IWX_CMD_SLOT_FREE', 'err = EBUSY;')
assert 'if (!submitted && txdata != NULL &&' in send
stop = functions('iwx_stop')
assert stop.index('refcnt_finalize(') < stop.index('err = iwx_stop_device(sc);') < stop.index(
    'return (err);', stop.index('err = iwx_stop_device(sc);')) < stop.index('sc->sc_generation++;') < stop.index('ax217_stopped(sc);')
assert c.count('cmd->uid = htole32(sc->ax217.wire_uid);') == 2

program = r'''
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <errno.h>
#include <assert.h>
#define IWX_FLAG_BGSCAN 1
#define IWX_FLAG_SCANNING 2
#define IWX_FLAG_DETACHING 4
#define IWX_FLAG_SHUTDOWN 8
#define IWX_FLAG_HW_ERR 16
#define IEEE80211_F_BGSCAN 1
#define IFF_RUNNING 1
#define IFF_DEBUG 2
#define DEVNAME(s) "iwx-test"
#define DPRINTF(x) ((void)0)
#define IC2IFP(i) (&(i)->ic_if)
#define IFM_MODE(m) (m)
#define IFM_AUTO 0
#define IWX_SCAN_OFFLOAD_COMPLETED 1
#define IWX_SCAN_OFFLOAD_ABORTED 2
#define IWX_SCAN_COMPLETE_UMAC 1
#define IWX_SCAN_ITERATION_COMPLETE_UMAC 2
#define IWX_SCAN_REQ_UMAC 3
#define IWX_SCAN_ABORT_UMAC 4
#define IWX_WIDE_ID(g,k) (k)
#define htole32(x) ((uint32_t)(x))
#define le32toh(x) ((uint32_t)(x))
#define SYNC_RESP_STRUCT(x,p) ((x)=(p))
#define wakeup(x) ((void)0)
#define splnet() 0
#define splx(s) ((void)(s))
#define refcnt_rele_wake(x) ((void)0)
#define isset(a,b) (a)
#define ieee80211_setmode(a,b) ((void)0)
#define ieee80211_set_link_state(a,b) (links_down++)
#define ieee80211_node_cleanup(a,b) ((void)0)
#define iwx_lookup_cmd_ver(a,b,c) version77
#define iwx_del_task(a,b,c) ((void)0)
#define iwx_add_task(a,b,c) (++scheduled)
#define iwx_run_stop(s) (++loss,0)
#define iwx_deauth(s) 0
#define iwx_auth(s) (++auths,0)
#define iwx_run(s) 0
#define ax219_arm(s) ((void)0)
#define iwx_schedule_init_task(s) (++resets)
#define tsleep_nsec(a,b,c,d) wait_irq(sc)
#define gethrtime() (clock_ns)
enum ieee80211_state { IEEE80211_S_INIT, IEEE80211_S_SCAN, IEEE80211_S_AUTH,
 IEEE80211_S_ASSOC, IEEE80211_S_RUN };
static const char *ieee80211_state_name[]={"init","scan","auth","assoc","run"};
struct media_cur { int ifm_media; };
struct ifnet { int if_flags; void *if_softc; const char *if_xname; };
struct ieee80211com {
 struct ifnet ic_if;
 enum ieee80211_state ic_state;
 int ic_flags;
 struct { struct media_cur *ifm_cur; } ic_media;
};
struct iwm_il_state { int s_running,s_connected; };
''' + section(h, '#define AX217_NAP', 'struct iwx_softc {')
for name in ['iwx_umac_scan_abort', 'iwx_umac_scan_complete']:
    program += section(reg, 'struct ' + name + ' {', '} __packed') + '};\n'

program += r'''
struct iwx_softc {
 struct ieee80211com sc_ic;
 struct ax217_cache ax217;
 int sc_flags, sc_generation, sc_dma_error, sc_enabled_capa, sc_capa_n_scan_channels;
 enum ieee80211_state ns_nstate;
 int ns_arg,setkey_arg[2],setkey_cur,setkey_tail,setkey_nkeys;
 int (*sc_newstate)(struct ieee80211com *,enum ieee80211_state,int);
};
static unsigned version77,requests,callbacks,aborts,scheduled,resets,loss,auths,links_down,waits;
static int enqueue_err,after_err,early,abort_err,abort_final,wait_mode,stop_err,interrupt_flag;
static uint64_t clock_ns;
static void ieee80211_end_scan(struct ifnet *ifp) {
 struct iwx_softc *sc=ifp->if_softc;
 assert(!sc->ax217.published && !sc->ax217.foreground && !sc->ax217.submitting);
 assert(sc->sc_ic.ic_state==IEEE80211_S_SCAN || sc->sc_ic.ic_state==IEEE80211_S_RUN);
 callbacks++;
}
''' + functions('ax217_complete iwx_endscan ax217_final ax217_stopped') + r'''
static void rx(struct iwx_softc *sc,int type,uint32_t uid,unsigned status,int short_pkt) {
 struct iwx_umac_scan_complete frame={0},*pkt=&frame;
 size_t minsz=8,len=minsz+sizeof(frame)-short_pkt;
 frame.uid=uid;frame.status=status;
 switch(type) {
''' + section(c, 'case IWX_SCAN_COMPLETE_UMAC:', 'case IWX_MCC_CHUB_UPDATE_CMD:') + r'''
 }
}
static void final_irq(struct iwx_softc *sc,int status) {
 rx(sc,IWX_SCAN_COMPLETE_UMAC,sc->ax217.wire_uid,status,0);
}
static int submit(struct iwx_softc *sc,int bg) {
 int code=IWX_SCAN_REQ_UMAC;
 assert(sc->ax217.submitting && !sc->ax217.published && !sc->ax217.aborting);
 assert(sc->ax217.wire_uid<4);
 assert((sc->ax217.state==AX_BUSY) != !!sc->ax217.foreground);
 assert(bg || sc->ax217.foreground);
 if(enqueue_err) return enqueue_err;
''' + publish + r'''
 assert(sc->ax217.published);
 requests++;
 if(early) final_irq(sc,early);
 sc->sc_flags |= interrupt_flag;
 return after_err;
}
#define iwx_umac_scan_v14 submit
#define iwx_umac_scan_v17 submit
static int iwx_send_cmd_pdu(struct iwx_softc *sc,int id,int flags,size_t len,
 struct iwx_umac_scan_abort *cmd) {
 assert(id==IWX_SCAN_ABORT_UMAC && !flags && len==8);
 assert(cmd->uid==sc->ax217.wire_uid && cmd->flags==0);
 assert(sc->ax217.published && sc->ax217.aborting);
 aborts++;
 if(abort_final) final_irq(sc,abort_final);
 return abort_err;
}
static void iwm_il_getstate(struct iwx_softc *sc,struct iwm_il_state *s) {
 s->s_running=sc->sc_ic.ic_if.if_flags&IFF_RUNNING;
 s->s_connected=(sc->sc_ic.ic_state==IEEE80211_S_RUN);
}
static int stop_model(struct iwx_softc *sc) {
 sc->sc_flags|=IWX_FLAG_SHUTDOWN;
 if(stop_err) return stop_err;
 sc->sc_generation++;
 sc->sc_ic.ic_if.if_flags&=~IFF_RUNNING;
 ax217_stopped(sc);
 sc->sc_flags&=~IWX_FLAG_SHUTDOWN;
 return 0;
}
#define ax216_control(s,a,b,c) stop_model(s)
''' + functions('iwx_initiate_scan iwx_umac_scan_abort iwx_scan_abort iwx_scan iwx_bgscan ax217_request iwx_newstate') + r'''
static int wait_irq(struct iwx_softc *sc) {
 assert(sc->ax217.leaving && !loss && !links_down);
 assert(iwx_bgscan(&sc->sc_ic)==EBUSY && ax217_request(sc,0)==EBUSY);
 waits++;
 if(wait_mode==1 && waits==3) final_irq(sc,2);
 if(wait_mode==2) sc->sc_flags|=IWX_FLAG_DETACHING;
 if(wait_mode==3) sc->ns_nstate=IEEE80211_S_INIT;
 return 0;
}
''' + functions('ax217_leave_run iwx_newstate_task') + r'''
static struct media_cur cur;
static struct iwx_softc device,*s=&device;
static struct ieee80211com *ic=&device.sc_ic;
static struct ax217_cache *q=&device.ax217;
static int state_changed(struct ieee80211com *i,enum ieee80211_state st,int arg){
 i->ic_state=st;return 0;
}
static void reset_model(enum ieee80211_state st) {
 memset(s,0,sizeof(*s));
 version77=15;clock_ns=1;
 requests=callbacks=aborts=scheduled=resets=loss=auths=links_down=waits=0;
 enqueue_err=after_err=early=abort_err=abort_final=wait_mode=stop_err=interrupt_flag=0;
 s->sc_newstate=state_changed;
 s->sc_capa_n_scan_channels=67;s->sc_enabled_capa=1;
 ic->ic_state=s->ns_nstate=st;ic->ic_media.ifm_cur=&cur;
 ic->ic_if.if_flags=IFF_RUNNING;ic->ic_if.if_softc=s;
}
static void state(enum ieee80211_state st) {
 assert(!iwx_newstate(ic,st,0));iwx_newstate_task(s);
}
static void noise(void) {
 struct ax217_cache old=*q;
 unsigned cb=callbacks,flags=s->sc_flags;
 rx(s,2,q->wire_uid,1,0);rx(s,1,q->wire_uid,1,1);
 rx(s,1,q->wire_uid,0,0);rx(s,1,q->wire_uid,3,0);
 rx(s,1,q->wire_uid^0x10000,1,0);rx(s,1,(q->wire_uid+3)%4,2,0);
 assert(!memcmp(q,&old,sizeof(old)) && callbacks==cb && s->sc_flags==flags);
}
int main(void) {
 assert(sizeof(struct iwx_umac_scan_complete)==16);
 reset_model(IEEE80211_S_INIT);
 for(unsigned i=0;i<20000;i++){
  state(IEEE80211_S_SCAN);
  assert(q->wire_uid==i%4 && q->published && q->foreground);
  noise();
  state(IEEE80211_S_SCAN);iwx_endscan(s);
  assert(iwx_scan(s)==EBUSY && requests==i+1 && callbacks==i && !resets);
  final_irq(s,1);final_irq(s,1);final_irq(s,2);
  assert(!q->published && !q->foreground && callbacks==i+1 && !s->sc_flags);
 }
 puts("TL14 foreground, RX, stale UID, repeats, 20000 serial scans PASS");
 for(int fast=0;fast<=1;fast++){
  reset_model(IEEE80211_S_INIT);
  early=fast;state(IEEE80211_S_SCAN);
  if(!fast) final_irq(s,1);
  assert(callbacks==1 && !q->foreground && links_down==1);
  state(IEEE80211_S_AUTH);state(IEEE80211_S_ASSOC);state(IEEE80211_S_RUN);
  assert(ic->ic_state==IEEE80211_S_RUN && auths==1 && !resets && !loss);
  early=0;
  assert(!ax217_request(s,0) && !ax217_request(s,0) && requests==2);
  assert(iwx_scan(s)==EBUSY && iwx_bgscan(ic)==EBUSY);
  noise();final_irq(s,1);
  assert(q->state==AX_READY && callbacks==1 && links_down==1 && !resets);
  assert(ax217_request(s,0)==EBUSY);
 }
 reset_model(IEEE80211_S_SCAN);
 early=2;state(IEEE80211_S_SCAN);
 assert(!callbacks && !s->sc_flags && scheduled==2 && !resets);
 early=0;iwx_newstate_task(s);final_irq(s,1);
 assert(callbacks==1 && requests==2 && !resets);
 puts("TL14 early final, aborted foreground retry and SCAN/AUTH/ASSOC/RUN PASS");
 for(int mode=0;mode<3;mode++){
  reset_model(IEEE80211_S_RUN);
  assert(!iwx_bgscan(ic));ic->ic_flags|=IEEE80211_F_BGSCAN;
  noise();assert(iwx_bgscan(ic)==EBUSY && ax217_request(s,0)==EBUSY);
  if(mode==0){
   final_irq(s,1);assert(callbacks==1 && !aborts && !links_down && !resets);
  } else {
   abort_err=(mode==2)?EIO:0;
   assert(iwx_scan(s)==(abort_err?EIO:EBUSY));
   assert(!ic->ic_flags && !callbacks && !links_down && aborts==1);
   assert(q->foreground && q->published && iwx_scan(s)==EBUSY && requests==1);
   final_irq(s,mode);assert(!callbacks && !q->foreground);
   assert(!iwx_scan(s));noise();final_irq(s,1);
   assert(callbacks==1 && requests==2 && !resets);
  }
  reset_model(IEEE80211_S_RUN);
  early=1;assert(iwx_bgscan(ic)==EAGAIN && !callbacks && !q->published);
  assert(!s->sc_flags && !ic->ic_flags);
  early=0;assert(!ax217_request(s,0));q->count=12;
  abort_final=(mode==0)?2:0;abort_err=(mode==2)?EIO:0;
  assert(ax217_request(s,1)==abort_err && aborts==1 && !q->count);
  clock_ns+=4000000000ULL;
  if(mode){
   assert(q->state==AX_DRAIN && q->published && ax217_request(s,0)==EBUSY);
   assert(!ax217_request(s,1) && aborts==1 && iwx_scan(s)==EBUSY);
   noise();final_irq(s,mode);
  }
  assert(q->state==AX_FAILED && !q->published && !callbacks && !links_down);
  assert(!ax217_request(s,0));noise();final_irq(s,1);
  assert(q->state==AX_READY && !resets && !loss);
 }
 puts("TL14 legacy BG and AX217, abort failure, ACK before/after final PASS");
 for(int bg=0;bg<2;bg++) for(int m=0;m<5;m++){
  reset_model(IEEE80211_S_RUN);
  if(bg){assert(!iwx_bgscan(ic));ic->ic_flags|=IEEE80211_F_BGSCAN;}
  else assert(!ax217_request(s,0));
  clock_ns+=4000000000ULL;
  wait_mode=m;abort_final=m==4?2:0;
  state(IEEE80211_S_SCAN);
  assert(aborts==1 && !ic->ic_flags);
  if(m==1 || m==4){
   assert(waits==(m==1?3:0) && loss==1 && links_down==1 && !resets);
   assert(!q->leaving && requests==2 && q->foreground && q->published);
   noise();final_irq(s,1);assert(callbacks==1);
  }else{
   assert(requests==1 && !loss && !links_down && q->published);
   assert(waits==(m==0?20:1) && resets==(m==0?1:0));
  }
 }
 puts("TL14 link loss, delayed/missing final, detach and superseded state PASS");
 /* net80211 DEAUTH and DISASSOC request AUTH and ASSOC directly. */
 for(int dest=IEEE80211_S_AUTH;dest<=IEEE80211_S_ASSOC;dest++){
  for(int m=0;m<4;m++){
   reset_model(IEEE80211_S_RUN);
   assert(!ax217_request(s,0));
   wait_mode=m;
   state(dest);
   assert(aborts==1);
   if(m==1){
    assert(waits==3 && !q->published && loss==1 && !resets);
    assert(ic->ic_state==dest && auths==(dest==IEEE80211_S_AUTH));
   }else{
    assert(q->published && !loss && !auths);
    assert(waits==(m==0?20:1) && resets==(m==0));
   }
  }
 }
 puts("RC2 DEAUTH/DISASSOC drain final, missing, superseded and detach PASS");
 for(int path=0;path<3;path++) for(int post=0;post<2;post++){
  reset_model(IEEE80211_S_RUN);
  if(post) after_err=ETIMEDOUT; else enqueue_err=ENOMEM;
  int rc=path==0?iwx_scan(s):path==1?iwx_bgscan(ic):ax217_request(s,0);
  assert(rc==(post?ETIMEDOUT:ENOMEM) && !q->foreground && !links_down && !s->sc_flags);
  assert(!q->submitting && q->published==post && q->next_uid==post);
  after_err=enqueue_err=0;
  if(post){
   assert(q->state==AX_DRAIN && iwx_scan(s)==EBUSY && iwx_bgscan(ic)==EBUSY);
   noise();final_irq(s,1);assert(q->state==AX_FAILED && !callbacks);
  }
  assert(!iwx_scan(s));noise();final_irq(s,1);assert(callbacks==1);
 }
 puts("TL14 rejection before WR_PTR and failure after WR_PTR in all paths PASS");
 for(int off_fail=0;off_fail<2;off_fail++) for(int path=0;path<3;path++){
  reset_model(IEEE80211_S_RUN);
  assert(!(path==0?iwx_scan(s):path==1?iwx_bgscan(ic):ax217_request(s,0)));
  stop_err=off_fail?EIO:0;
  assert(ax217_request(s,2)==stop_err && q->disabled && !q->transition);
  final_irq(s,1);assert(!callbacks && iwx_scan(s)==ENETDOWN);
  if(off_fail){
   assert(q->published && ax217_request(s,3)==ENXIO);
  } else {
   assert(!q->published && !q->foreground && !q->since && q->state==AX_IDLE);
   assert(!ax217_request(s,3) && requests==1);
   assert(!iwx_scan(s) && q->wire_uid==1);
   noise();final_irq(s,1);assert(callbacks==1);
  }
 }
 for(int flag=IWX_FLAG_DETACHING;flag<=IWX_FLAG_SHUTDOWN;flag*=2){
  reset_model(IEEE80211_S_SCAN);interrupt_flag=flag;
  assert(iwx_scan(s)==ENXIO && q->published && !links_down);
  final_irq(s,1);
  assert(q->published && !callbacks && ax217_request(s,0)==ENXIO);
  iwx_newstate_task(s);assert(!resets && requests==1);
 }
 reset_model(IEEE80211_S_RUN);
 version77=255;assert(ax217_request(s,0)==EOPNOTSUPP && !requests);
 version77=17;q->next_uid=2;assert(!iwx_scan(s) && !q->wire_uid);
 puts("TL14 OFF/ON, failed stop, detach/shutdown, version gate PASS");
 puts("TL14_LIFECYCLE=PASS");
 return 0;
}
'''
with tempfile.TemporaryDirectory() as td:
    src = Path(td) / 'tl14.c'
    exe = Path(td) / 'tl14'
    src.write_text(program)
    cmd = (['/usr/gcc/14/bin/gcc'] if sys.platform.startswith('sunos') else
           ['gcc', '-no-pie', '-fsanitize=address,undefined', '-fno-sanitize-recover=all'])
    subprocess.run(cmd + ['-std=gnu11', '-O1', str(src), '-o', str(exe)], check=True)
    subprocess.run([str(exe)], env=dict(os.environ, ASAN_OPTIONS='detect_leaks=0'), check=True)
