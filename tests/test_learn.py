import unittest
import learn

PROF={'buttons':{1:'A',2:'B'},'lt':('button',7),'rt':('button',8),'left':(0x30,0x31),'right':None}

class Tests(unittest.TestCase):
    def test_next_press(self):
        self.assertEqual(learn.next_press({1},{1,3}),3);self.assertIsNone(learn.next_press({1},{1}))
    def test_apply_moves_function_and_frees_button(self):
        r=learn.apply(PROF,'A',2)
        self.assertEqual(r['buttons'],{2:'A'})   # old A on 1 removed, old B on 2 replaced
    def test_apply_trigger(self):
        r=learn.apply(PROF,'LT',8)
        self.assertEqual(r['lt'],('button',8));self.assertIsNone(r['rt'])
        self.assertEqual(PROF['lt'],('button',7))  # input not mutated
if __name__=='__main__':unittest.main()
