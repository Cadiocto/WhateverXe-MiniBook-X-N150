from pathlib import Path
import json
import unittest
from media_review import focus, private_header, RECORD


class MediaReview(unittest.TestCase):
    def test_complete_target_set(self):
        row=json.loads((RECORD/'R8-S07-trials.json').read_text())['media']
        row['focus_pass']=True
        targets=row['focus_targets']
        lines=['[%d/%d] Building CXX object %s'%(i,len(targets),n)
               for i,n in enumerate(targets,1)]
        def ledger(entries):
            return focus(row,'\n'.join(entries))
        self.assertEqual(ledger(lines)['passed'],20)
        for bad in (lines[1:],lines[:-1]+lines[:1],lines+['FAILED: '+targets[0]],
                    lines+['FAILED: extra.o'],[lines[0].replace(targets[0],targets[1])]+lines[1:]):
            with self.assertRaises(ValueError):
                ledger(bad)

    def test_same_probe_header(self):
        import tempfile
        h=json.loads((RECORD/'SET_PAT.json').read_text())
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)
            p=directory/'media-edits.diff'
            line='PRIVATE i915_drm.h '+h['port']+' -> '+h['private']+'\n'
            p.write_text(line)
            good={'private_header':h['private']}
            bad={'private_header':h['port']}
            self.assertEqual(private_header(directory,good,good),h['private'])
            for a,b in [(bad,good),(good,bad),(bad,bad)]:
                with self.assertRaises(ValueError):
                    private_header(directory,a,b)
            for changed in ('',line+line,line.replace(h['port'],'0'*64)):
                p.write_text(changed)
                with self.assertRaises(ValueError):
                    private_header(directory,good,good)

    def test_graph_partition(self):
        from ninja_review import partition
        def files(group,n):
            return ['media_driver/CMakeFiles/iHD_drv_video_'+group+'.dir/unit'+str(i)+'.o'
                    for i in range(n)]
        main=files('COMMON',1450)
        known=main+files('SOFTLET_DDI',40)+files('mos_softlet',57)
        self.assertEqual(sum(partition(known,list(reversed(known)),main).values()),97)
        for actual,planned in [(known[:-1],main),(known[1:]+known[1:2],main),
                               (known,main[1:]+known[-1:]),(known,main[1:]+main[1:2])]:
            with self.assertRaises(ValueError):
                partition(known,actual,planned)
