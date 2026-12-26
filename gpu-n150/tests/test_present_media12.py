"""RUN012 synthetic transition tests and independent N02 evidence controls."""
import ast
import copy
import json
from pathlib import Path
import sys
import unittest

GPU=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(GPU/'run012'))
from video12 import Screen,Refused
from test_stream import stream,sample
from jointgate12 import present_fields
import media12


class FrameTests(unittest.TestCase):
    def front(self):
        s,_,_,rows=stream()
        screen=Screen(s)
        layout,*payload=sample('NV12',1)
        s.format(layout)
        t=s.submit(1,rows[0])
        screen.decoded(t,99,*payload)
        screen.render(t)
        screen.vblank(100,t)
        return screen,t

    def test_external_idle_refuses_repeat_and_stop_before_mutation(self):
        screen,t=self.front()
        screen.s.signal(t,'idle')
        for action,args in ((screen.vblank,(101,)),(screen.stop,(True,))):
            with self.assertRaises(Refused):action(*args)
        self.assertEqual(screen.events,[(100,1)])
        self.assertFalse(screen.closed)
        self.assertTrue(screen.s.pipe.accepting)

    def test_drain_quarantine_lost_fence(self):
        for fault in ('drain','quarantine','complete'):
            screen,t=self.front()
            pipe=screen.s.pipe
            if fault=='drain':pipe.drain()
            elif fault=='quarantine':pipe.device.quarantined=True
            else:
                fence,_=pipe.queue.pending[pipe.frames[t.token].display]
                pipe.device.complete(fence)
            with self.assertRaises(Refused):screen.vblank(101)
            self.assertEqual(screen.last,100)

    def test_wire_widths_and_pool(self):
        for n in (1,2):
            log=(GPU/f'evidence/run011/N02-{n}-client.log').read_text()
            self.assertTrue(present_fields(log))
            event=next(line for line in log.splitlines() if line.startswith('COMPLETE '))
            for slot,value in ((1,'01'),(2,'0'),(2,str(1<<32)),(3,str(1<<64)),(4,'０')):
                row=event.split()
                row[slot]=value
                self.assertFalse(present_fields(log.replace(event,' '.join(row))))
            self.assertFalse(present_fields(log+'\n'+event))


class MediaTests(unittest.TestCase):
    def test_two_independent_drm_lookups(self):
        manifest=json.loads((GPU/'evidence/run011/N02-native.json').read_bytes())['files']
        expected=json.loads((GPU/'evidence/run012/media.json').read_bytes())['load']
        src=ast.parse((GPU/'run009/contract.py').read_bytes())
        api=next(ast.literal_eval(n.value) for n in src.body if isinstance(n,ast.Assign)
                 and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='API')
        root=media12.STAGE+'/lib/'
        for order in ('clients','driver'):
            names=list(api)
            if order=='driver':names.insert(0,names.pop(names.index(media12.IHD)))
            lines=[]
            for name in names:
                lines.append('OPEN\t'+root+name)
                for sym in api[name]:
                    owner='libdrm.so.2' if sym in ('drmIoctl','drmGetDevice2') else name
                    lines.append('\t'.join(('SYMBOL',root+name,sym,root+owner)))
            lines.extend('CLOSE\t'+root+n for n in reversed(names))
            j=dict(moved=media12.STAGE,files=manifest,build_hidden=True,
                   load={order:dict(rc=0,text='\n'.join(lines))})
            self.assertEqual(media12.loader(j,order,manifest),expected[order])
            for i,line in enumerate(lines):
                if '\tdrmIoctl\t' not in line:continue
                for mutation in ([],[line,line],[line+'x']):
                    bad=copy.deepcopy(j)
                    bad['load'][order]['text']='\n'.join(lines[:i]+mutation+lines[i+1:])
                    with self.assertRaises(ValueError):media12.loader(bad,order,manifest)


if __name__=='__main__':unittest.main()
