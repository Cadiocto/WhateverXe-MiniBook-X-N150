"""Serialized synthetic Present client. One queue per isolated model device."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run004'))
from safety import need, Refused


class Present:
    def __init__(self, device):
        self.device=device
        self.pending={}

    def queue(self,producer,handle,consumer,span,domain,*,fault=None):
        d=self.device
        need(fault in (None,'map','queue'),'injection')
        offer=d.export(producer,handle,consumer)
        try:
            d.import_bo(consumer,offer,domain)
            d.bind(consumer,offer,span,synced=True,fault=fault)
            fence=d.submit(consumer,offer,span,fault=fault)
        except Refused:
            # Revoking an imported handle retains an outstanding mapping
            # until a subsequent reap receives TLB invalidation evidence.
            d.revoke(producer,handle,offer)
            raise
        d.close(consumer,offer)
        ticket=object()
        self.pending[ticket]=(fence,frozenset())
        return ticket

    def event(self,ticket,event):
        d=self.device
        need(not d.quarantined and ticket in self.pending,'unavailable')
        fence,seen=self.pending[ticket]
        need(event in ('render','idle','error') and event not in seen,'unexpected event')
        seen=seen|{event}
        if 'error' in seen or seen=={'render','idle'}:
            d.complete(fence,error='error' in seen)
            del self.pending[ticket]
        else:
            self.pending[ticket]=(fence,seen)

    def recovery(self,*,renderer_stopped,scanout_stopped,invalidated):
        need(renderer_stopped is True and scanout_stopped is True,'active consumer')
        self.device.recover(True,invalidated)
        self.pending.clear()
