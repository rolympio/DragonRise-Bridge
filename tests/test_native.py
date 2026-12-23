import ctypes as C
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
import native_hid as n
import bridge

class Tests(unittest.TestCase):
    def test_descriptor_structures(self):
        self.assertEqual(C.sizeof(n.Caps),64);self.assertEqual(C.sizeof(n.ValueCaps),72);self.assertEqual(C.sizeof(n.ButtonCaps),72)
        self.assertEqual(n.ValueCaps.LogicalMin.offset,40);self.assertEqual(n.ValueCaps.UsageUnion.offset,56)
    def test_usage_ranges(self):
        cap=n.ValueCaps();cap.IsRange=1;cap.UsageUnion[0]=0x30;cap.UsageUnion[1]=0x35
        self.assertEqual(list(n.usages(cap)),list(range(0x30,0x36)))
    def test_reports(self):
        self.assertEqual(n.normalize_report([255,1,2],4,{0}),b'\0\xff\1\2')
        self.assertEqual(n.normalize_report([0,1,2,3],4,{0}),b'\0\1\2\3')
        self.assertEqual(n.normalize_report([1,20,30],4,{1,2}),b'\1\x14\x1e\0')
        with self.assertRaises(ValueError):n.normalize_report([3,10],4,{1,2})
    def test_sign(self):
        self.assertEqual(n.signed(255,8,-128),-1);self.assertEqual(n.signed(128,8,-128),-128)
        self.assertEqual(n.signed(255,8,0),255);self.assertEqual(n.signed(0xffff,16,-32768),-1)
    def test_ranges(self):
        for lo,hi in [(0,255),(-32768,32767),(0,65535)]:
            self.assertEqual(n.norm(lo,lo,hi),-1);self.assertEqual(n.norm(hi,lo,hi),1)
            self.assertEqual(n.norm((lo+hi)//2,lo,hi),0)
    def test_all_12_buttons(self):
        for i in range(1,13):
            r=n.make_report({}, {i},None)
            if i in n.STANDARD:self.assertEqual(r[-1],(n.STANDARD[i],))
            elif i==7:self.assertEqual(r[4],1)
            elif i==8:self.assertEqual(r[5],1)
    def test_all_axes_and_rz(self):
        r=n.make_report({0x30:1,0x31:-1,0x32:1,0x35:-1,0x34:.2},set(),None)
        self.assertEqual(r[:4],(1,1,1,1))
        r=n.make_report({0x35:1},set(),None);self.assertEqual(r[3],-1)
    def test_hat(self):
        for i,b in enumerate(n.HAT):self.assertEqual(n.make_report({},set(),i)[-1],tuple(sorted(b)))
        self.assertEqual(n.make_report({},set(),8)[-1],())
    def test_split_report_and_release(self):
        cap=lambda:SimpleNamespace(LogicalMin=0,LogicalMax=255)
        desc=SimpleNamespace(axis_caps={u:cap() for u in (0x30,0x31,0x32,0x35)})
        s=n.InputState(desc)
        r=s.update({0x35:0},{(1,0):{3,7}});self.assertEqual(r[3],1);self.assertEqual(r[-1],('A',));self.assertEqual(r[4],1)
        r=s.update({0x30:255},{(2,0):{2}});self.assertEqual(r[3],1);self.assertEqual(r[-1],('A','B'))
        r=s.update({0x35:127},{(1,0):set()});self.assertEqual(r[3],0);self.assertEqual(r[-1],('B',));self.assertEqual(r[4],0)
    def test_profile_axis_trigger(self):
        d=SimpleNamespace(axis_caps={u:SimpleNamespace(LogicalMin=0,LogicalMax=255) for u in (0x30,0x31,0x32)})
        prof={'left':(0x30,0x31),'right':None,'lt':('axis',0x32),'rt':None,'buttons':{}}
        s=n.InputState(d,profile=prof)
        self.assertEqual(s.update({0x32:255},{})[4],1.0);self.assertEqual(s.update({0x32:0},{})[4],0.0)
        self.assertEqual(s.update({0x32:127},{})[4],127/255)
    def test_profile_remap(self):
        d=SimpleNamespace(axis_caps={0x30:SimpleNamespace(LogicalMin=0,LogicalMax=255)})
        prof={'left':(0x30,0x31),'right':None,'lt':None,'rt':None,'buttons':{1:'B'}}
        self.assertEqual(n.InputState(d,profile=prof).update({},{(0,0):{1,5}})[-1],('B',))
    def test_hat_null(self):
        d=SimpleNamespace(axis_caps={0x39:SimpleNamespace(LogicalMin=1,LogicalMax=8)})
        s=n.InputState(d);self.assertEqual(s.update({0x39:1},{})[-1],('UP',))
        self.assertEqual(s.update({0x39:0},{})[-1],())
    def test_virtual_output(self):
        pad=Mock();vg=SimpleNamespace(XUSB_BUTTON=SimpleNamespace(XUSB_GAMEPAD_A=4096))
        bridge.emit(pad,vg,(0,0,.3,1,1,0,('A',)))
        pad.right_joystick_float.assert_called_once_with(x_value_float=.3,y_value_float=1)
        pad.press_button.assert_called_once_with(button=4096)
        pad.left_trigger_float.assert_called_once_with(value_float=1)
        bridge.neutral(pad);self.assertEqual(pad.reset.call_count,2)
    def test_pick_first_of_many(self):
        devs=[{'path':b'a'},{'path':b'b'}]
        self.assertEqual(n.choose(devs)['path'],b'a');self.assertEqual(n.choose(devs,'b')['path'],b'b')
        self.assertEqual(n.choose(devs,'zzz')['path'],b'a');self.assertIsNone(n.choose([]))
    def test_xinput_paths_skipped(self):
        self.assertTrue(n.is_xinput({'path':b'\\?\HID#VID_045E&PID_028E&IG_00#7&1'}))
        self.assertFalse(n.is_xinput({'path':b'\\?\hid#vid_0079&pid_0006#7&1'}))
if __name__=='__main__':unittest.main()
