import json,tempfile,unittest
from pathlib import Path
import profiles as p

class Tests(unittest.TestCase):
    def test_deduce_dragonrise_like(self):
        r=p.deduce({0x30,0x31,0x32,0x35,0x39},set(range(1,13)))
        self.assertEqual((r['left'],r['right'],r['lt'],r['rt']),((0x30,0x31),(0x32,0x35),('button',7),('button',8)))
        self.assertEqual(r['buttons'][1],'A');self.assertEqual(r['origin'],'deduzido')
    def test_deduce_xinput_like(self):
        r=p.deduce({0x30,0x31,0x33,0x34,0x32},set(range(1,11)))
        self.assertEqual(r['right'],(0x33,0x34));self.assertEqual(r['lt'],('axis',0x32));self.assertIsNone(r['rt'])
        self.assertEqual((r['buttons'][7],r['buttons'][8]),('BACK','START'))
    def test_deduce_single_stick(self):
        r=p.deduce({0x30,0x31},{1,2});self.assertIsNone(r['right']);self.assertIsNone(r['lt'])
    def test_precedence(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);ax={0x30,0x31,0x32,0x35};bt=set(range(1,13))
            self.assertEqual(p.load_profile(0x79,6,ax,bt,root=d)['origin'],'fabrica')
            self.assertEqual(p.load_profile(1,2,ax,bt,root=d)['origin'],'deduzido')
            q=p.deduce(ax,bt);q['buttons'][1]='B';p.save_profile(0x79,6,q,root=d)
            r=p.load_profile(0x79,6,ax,bt,root=d)
            self.assertEqual((r['origin'],r['buttons'][1]),('usuario','B'))
    def test_corrupt_json(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);ax={0x30,0x31};bt={1}
            (d/'0079_0006.json').write_text('{not json')
            self.assertEqual(p.load_profile(0x79,6,{0x30,0x31,0x32,0x35},bt,root=d)['origin'],'fabrica')
            (d/'0001_0002.json').write_text(json.dumps({'buttons':5}))
            self.assertEqual(p.load_profile(1,2,ax,bt,root=d)['origin'],'deduzido')
    def test_malformed_shapes_fall_back(self):
        base=p.deduce({0x30,0x31},{1})
        for bad in ({'lt':['axis']},{'lt':[]},{'left':[[1],[2]]},{'rt':['x',1]},{'right':[1]}):
            with tempfile.TemporaryDirectory() as d:
                (Path(d)/'0001_0002.json').write_text(json.dumps({**base,**bad}))
                self.assertEqual(p.load_profile(1,2,{0x30,0x31},{1},root=Path(d))['origin'],'deduzido',bad)
    def test_factory_follows_descriptor(self):
        r=p.factory(0x79,6,'padrao',{0x30,0x31,0x33,0x34},set(range(1,17)))
        self.assertEqual(r['right'],(0x33,0x34));self.assertEqual(r['buttons'][14],'RIGHT');self.assertNotIn(13,[k for k,v in r['buttons'].items() if v=='GUIDE'])
        r=p.factory(0x79,6,'padrao',{0x30,0x31,0x32,0x35,0x39},set(range(1,14)))
        self.assertEqual((r['right'],r['buttons'][13]),((0x32,0x35),'GUIDE'))
if __name__=='__main__':unittest.main()
