"""Read Windows HID usages by descriptor; no guessed SDL axis indices."""
import ctypes as C
from ctypes import wintypes as W
import logging
import math
import os

SUCCESS=0x00110000
PAGE_DESKTOP=1
PAGE_BUTTON=9
AXES={0x30:'X',0x31:'Y',0x32:'Z',0x33:'Rx',0x34:'Ry',0x35:'Rz',0x39:'POV'}
U16=C.c_uint16; U8=C.c_uint8; U32=C.c_uint32; I32=C.c_int32

class Caps(C.Structure):
    _fields_=[('Usage',U16),('UsagePage',U16),('InputReportByteLength',U16),
              ('OutputReportByteLength',U16),('FeatureReportByteLength',U16),
              ('Reserved',U16*17),('NumberLinkCollectionNodes',U16),
              ('NumberInputButtonCaps',U16),('NumberInputValueCaps',U16),
              ('NumberInputDataIndices',U16),('NumberOutputButtonCaps',U16),
              ('NumberOutputValueCaps',U16),('NumberOutputDataIndices',U16),
              ('NumberFeatureButtonCaps',U16),('NumberFeatureValueCaps',U16),
              ('NumberFeatureDataIndices',U16)]
class ValueCaps(C.Structure):
    _fields_=[('UsagePage',U16),('ReportID',U8),('IsAlias',U8),('BitField',U16),
              ('LinkCollection',U16),('LinkUsage',U16),('LinkUsagePage',U16),
              ('IsRange',U8),('IsStringRange',U8),('IsDesignatorRange',U8),
              ('IsAbsolute',U8),('HasNull',U8),('Reserved',U8),
              ('BitSize',U16),('ReportCount',U16),('Reserved2',U16*5),
              ('UnitsExp',U32),('Units',U32),('LogicalMin',I32),('LogicalMax',I32),
              ('PhysicalMin',I32),('PhysicalMax',I32),('UsageUnion',U16*8)]
class ButtonCaps(C.Structure):
    _fields_=[('UsagePage',U16),('ReportID',U8),('IsAlias',U8),('BitField',U16),
              ('LinkCollection',U16),('LinkUsage',U16),('LinkUsagePage',U16),
              ('IsRange',U8),('IsStringRange',U8),('IsDesignatorRange',U8),
              ('IsAbsolute',U8),('ReportCount',U16),('Reserved2',U16),
              ('Reserved',U32*9),('UsageUnion',U16*8)]
assert C.sizeof(Caps)==64 and C.sizeof(ValueCaps)==72 and C.sizeof(ButtonCaps)==72

def usages(cap):
    if cap.IsRange:
        return range(cap.UsageUnion[0],cap.UsageUnion[1]+1)
    return (cap.UsageUnion[0],)

def signed(raw,bits,lo):
    if not 1<=bits<=32: raise ValueError('BitSize HID invalido')
    value=raw&((1<<bits)-1)
    if lo<0 and value&(1<<(bits-1)): value-=1<<bits
    return value

def norm(raw,lo,hi):
    if raw is None or hi<=lo or raw<lo or raw>hi:return 0.
    v=max(-1.,min(1.,2*(raw-lo)/(hi-lo)-1))
    return 0. if abs(v)<=.12 else math.copysign((abs(v)-.12)/.88,v)

def normalize_report(data,length,ids):
    raw=bytes(data)
    if not raw:return None
    # HIDAPI Windows strips the leading 0 for unnumbered input reports.
    if ids=={0}:
        if len(raw)==length-1:raw=b'\0'+raw
        if len(raw)!=length or raw[0]!=0:raise ValueError('Relatorio HID sem ID com tamanho inesperado')
    else:
        if raw[0] not in ids or len(raw)>length:raise ValueError('ID/tamanho HID inesperado')
        raw=raw.ljust(length,b'\0')
    return raw

STANDARD={1:'Y',2:'B',3:'A',4:'X',5:'LB',6:'RB',9:'BACK',10:'START',11:'L3',12:'R3'}
PRESETS={'padrao':STANDARD,'ngs':{**STANDARD,1:'X',2:'Y',3:'A',4:'B'},
         'sanwa':{**STANDARD,1:'A',2:'B',3:'X',4:'Y'}}
HAT=[('UP',),('UP','RIGHT'),('RIGHT',),('RIGHT','DOWN'),('DOWN',),
     ('DOWN','LEFT'),('LEFT',),('LEFT','UP')]

def profile_report(profile,values,trig,buttons,hat):
    get=lambda u:values.get(u,0.)
    def stick(pair):return (get(pair[0]),-get(pair[1])) if pair else (0.,0.)
    def trigger(t):
        if not t:return 0.
        return float(t[1] in buttons) if t[0]=='button' else trig.get(t[1],0.)
    out={profile['buttons'][i] for i in buttons if i in profile['buttons']}
    if hat is not None and 0<=hat<=7:out.update(HAT[hat])
    lx,ly=stick(profile['left']);rx,ry=stick(profile['right'])
    return lx,ly,rx,ry,trigger(profile['lt']),trigger(profile['rt']),tuple(sorted(out))

def make_report(values,buttons,hat,preset='padrao',present=(),button_ids=()):
    """Values keyed by HID usage, already normalized. Buttons numbered from 1."""
    get=lambda u:values.get(u,0.)
    # Right horizontal Z; semantic Rotation Z is right vertical.
    right_x=0x32 if not present or 0x32 in present else 0x33
    right_y=0x35 if not present or 0x35 in present else 0x34
    out={PRESETS.get(preset,STANDARD)[i] for i in buttons if i in PRESETS.get(preset,STANDARD)}
    if hat is not None and 0<=hat<=7:out.update(HAT[hat])
    if present and 0x39 not in present and {13,14,15,16}.issubset(button_ids):
        out.update(name for i,name in [(13,'UP'),(14,'RIGHT'),(15,'DOWN'),(16,'LEFT')] if i in buttons)
    elif 13 in buttons:out.add('GUIDE')
    return get(0x30),-get(0x31),get(right_x),-get(right_y),float(7 in buttons),float(8 in buttons),tuple(sorted(out))

class WindowsAPI:
    def __init__(self):
        if os.name!='nt':raise RuntimeError('Windows HID necessario')
        self.k=C.WinDLL('kernel32',use_last_error=True)
        self.h=C.WinDLL('hid',use_last_error=True)
        P=C.c_void_p
        self.k.CreateFileW.argtypes=[W.LPCWSTR,U32,U32,P,U32,U32,W.HANDLE]
        self.k.CreateFileW.restype=W.HANDLE
        self.k.CloseHandle.argtypes=[W.HANDLE];self.k.CloseHandle.restype=W.BOOL
        self.h.HidD_GetPreparsedData.argtypes=[W.HANDLE,C.POINTER(P)]
        self.h.HidD_GetPreparsedData.restype=U8
        self.h.HidD_FreePreparsedData.argtypes=[P];self.h.HidD_FreePreparsedData.restype=U8
        self.h.HidP_GetCaps.argtypes=[P,C.POINTER(Caps)];self.h.HidP_GetCaps.restype=I32
        self.h.HidP_GetValueCaps.argtypes=[I32,C.POINTER(ValueCaps),C.POINTER(U16),P]
        self.h.HidP_GetValueCaps.restype=I32
        self.h.HidP_GetButtonCaps.argtypes=[I32,C.POINTER(ButtonCaps),C.POINTER(U16),P]
        self.h.HidP_GetButtonCaps.restype=I32
        self.h.HidP_GetUsageValue.argtypes=[I32,U16,U16,U16,C.POINTER(U32),P,P,U32]
        self.h.HidP_GetUsageValue.restype=I32
        self.h.HidP_GetUsages.argtypes=[I32,U16,U16,C.POINTER(U16),C.POINTER(U32),P,P,U32]
        self.h.HidP_GetUsages.restype=I32

class Descriptor:
    def __init__(self,api,path):
        self.api=api;self.pp=C.c_void_p();self.handle=None
        path=path.decode('utf-8') if isinstance(path,bytes) else path
        h=api.k.CreateFileW(path,0,3,None,3,0,None)
        if h is None or h==C.c_void_p(-1).value:raise OSError(C.get_last_error(),'CreateFile HID')
        self.handle=h
        try:
            if not api.h.HidD_GetPreparsedData(h,C.byref(self.pp)):raise OSError(C.get_last_error(),'HidD_GetPreparsedData')
            self.caps=Caps()
            if api.h.HidP_GetCaps(self.pp,C.byref(self.caps))!=SUCCESS:raise RuntimeError('HidP_GetCaps falhou')
            if self.caps.UsagePage!=1 or self.caps.Usage not in (4,5,8):
                raise ValueError('Colecao nao e joystick/gamepad')
            if not 1<=self.caps.InputReportByteLength<=4096:raise ValueError('Relatorio HID invalido')
            n=U16(self.caps.NumberInputValueCaps)
            arr=(ValueCaps*max(1,n.value))()
            if n.value and api.h.HidP_GetValueCaps(0,arr,C.byref(n),self.pp)!=SUCCESS:raise RuntimeError('HidP_GetValueCaps falhou')
            self.axis_caps={}
            for cap in arr[:n.value]:
                if cap.UsagePage!=PAGE_DESKTOP:continue
                for usage in usages(cap):
                    if usage in AXES and cap.IsAbsolute and 1<=cap.BitSize<=32:
                        self.axis_caps.setdefault(usage,cap)
            if not all(k in self.axis_caps for k in (0x30,0x31)):raise ValueError('HID sem eixos X/Y')
            n=U16(self.caps.NumberInputButtonCaps)
            arr2=(ButtonCaps*max(1,n.value))()
            if n.value and api.h.HidP_GetButtonCaps(0,arr2,C.byref(n),self.pp)!=SUCCESS:raise RuntimeError('HidP_GetButtonCaps falhou')
            self.groups={(cap.ReportID,cap.LinkCollection) for cap in arr2[:n.value] if cap.UsagePage==PAGE_BUTTON}
            self.button_ids={u for cap in arr2[:n.value] if cap.UsagePage==PAGE_BUTTON for u in usages(cap)}
            self.report_ids={cap.ReportID for cap in self.axis_caps.values()}|{x[0] for x in self.groups}
        except Exception:
            self.close();raise

    def close(self):
        if self.pp and self.pp.value:self.api.h.HidD_FreePreparsedData(self.pp);self.pp=C.c_void_p()
        if self.handle is not None:self.api.k.CloseHandle(self.handle);self.handle=None

    def decode(self,data):
        raw=normalize_report(data,self.caps.InputReportByteLength,self.report_ids)
        if raw is None:return {},{}
        rid=raw[0];buf=C.create_string_buffer(raw,len(raw));axes={};groups={}
        for usage,cap in self.axis_caps.items():
            if cap.ReportID!=rid:continue
            out=U32()
            status=self.api.h.HidP_GetUsageValue(0,1,cap.LinkCollection,usage,C.byref(out),self.pp,buf,len(raw))
            if status!=SUCCESS:
                axes[usage]=None;continue
            axes[usage]=signed(out.value,cap.BitSize,cap.LogicalMin)
        for group in self.groups:
            if group[0]!=rid:continue
            count=U32(256);out=(U16*256)()
            status=self.api.h.HidP_GetUsages(0,PAGE_BUTTON,group[1],out,C.byref(count),self.pp,buf,len(raw))
            if status!=SUCCESS:raise RuntimeError(f'HidP_GetUsages status 0x{status&0xffffffff:08x}')
            groups[group]=set(out[:count.value])
        return axes,groups

class InputState:
    def __init__(self,descriptor,preset='padrao',profile=None):
        self.desc=descriptor;self.values={};self.button_groups={};self.hat=None
        self.preset=preset;self.rz_seen=False;self.profile=profile;self.trig={}
        self.trig_usages={t[1] for t in (profile['lt'],profile['rt']) if t and t[0]=='axis'} if profile else set()
    def update(self,axes,groups):
        for usage,raw in axes.items():
            cap=self.desc.axis_caps[usage]
            if usage==0x39:
                self.hat=raw-cap.LogicalMin if raw is not None and cap.LogicalMin<=raw<=cap.LogicalMax else None
            elif usage in self.trig_usages:
                self.trig[usage]=0. if raw is None else max(0.,min(1.,(raw-cap.LogicalMin)/(cap.LogicalMax-cap.LogicalMin))) if cap.LogicalMax>cap.LogicalMin else 0.
            else:
                self.values[usage]=norm(raw,cap.LogicalMin,cap.LogicalMax)
                if usage==0x35 and abs(self.values[usage])>.25 and not self.rz_seen:
                    logging.info('Rz HID (0x35) movimento detectado: %s -> %.3f',raw,self.values[usage])
                    self.rz_seen=True
        self.button_groups.update(groups)
        buttons=set().union(*self.button_groups.values()) if self.button_groups else set()
        if self.profile:return profile_report(self.profile,self.values,self.trig,buttons,self.hat)
        return make_report(self.values,buttons,self.hat,self.preset,self.desc.axis_caps,getattr(self.desc,'button_ids',()))

def _p(path):return path.decode('utf-8','replace') if isinstance(path,bytes) else path

def is_xinput(d):
    # XInput pads (and ViGEm's own virtual Xbox) expose an 'IG_' HID path; skip them so we never read our own output
    return b'ig_' in (d['path'] if isinstance(d['path'],bytes) else d['path'].encode()).lower()

def list_devices():
    import hid
    return [d for d in hid.enumerate() if d.get('usage_page')==PAGE_DESKTOP and d.get('usage') in (4,5) and not is_xinput(d)]

def choose(devs,prefer_path=None):
    for d in devs:
        if prefer_path and _p(d['path'])==prefer_path:return d
    return devs[0] if devs else None

def open_device(prefer_path=None):
    """Open the preferred joystick/gamepad, else the first usable one. -> (dev,desc,path,info) or None."""
    import hid
    api=WindowsAPI()
    devs=list_devices()
    first=choose(devs,prefer_path)
    for d in ([first]+[x for x in devs if x is not first] if first else []):
        desc=dev=None
        try:
            desc=Descriptor(api,d['path'])
            dev=hid.device();dev.open_path(d['path']);dev.set_nonblocking(1)
            logging.info('HID nativo: %s %04x:%04x; tamanho=%s; eixos=%s; botoes=%s',d.get('product_string'),d['vendor_id'],d['product_id'],
                         desc.caps.InputReportByteLength,{AXES[u]:(hex(u),cap.LogicalMin,cap.LogicalMax) for u,cap in desc.axis_caps.items()},sorted(desc.button_ids))
            info={'vid':d['vendor_id'],'pid':d['product_id'],'name':d.get('product_string') or 'Controle USB'}
            return dev,desc,d['path'],info
        except Exception as exc:
            if dev:dev.close()
            if desc:desc.close()
            logging.warning('Colecao HID descartada: %s',exc)
    return None
