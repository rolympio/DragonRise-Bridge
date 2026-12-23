"""Controller profiles: user override > factory > deduced from the HID descriptor."""
import json,os
from pathlib import Path
import native_hid as nh

ROOT=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'DragonRiseRoblox'/'perfis'
NAMES={'A','B','X','Y','LB','RB','BACK','START','GUIDE','L3','R3','UP','DOWN','LEFT','RIGHT'}
BTN_TRIG={1:'A',2:'B',3:'X',4:'Y',5:'LB',6:'RB',9:'BACK',10:'START',11:'L3',12:'R3'}
AXIS_TRIG={1:'A',2:'B',3:'X',4:'Y',5:'LB',6:'RB',7:'BACK',8:'START',9:'L3',10:'R3'}

def deduce(axes,button_ids):
    right=(0x32,0x35) if {0x32,0x35}<=axes else (0x33,0x34) if {0x33,0x34}<=axes else None
    spare=sorted(u for u in axes&{0x32,0x33,0x34,0x35} if u not in (right or ()))
    # shortcut: one axis per trigger; a combined Z trigger (XInput-style DInput) is not split, upgrade if such a pad shows up
    if spare:
        lt=('axis',spare[0]);rt=('axis',spare[1]) if len(spare)>1 else None;table=AXIS_TRIG
    else:
        lt=('button',7) if 7 in button_ids else None;rt=('button',8) if 8 in button_ids else None;table=BTN_TRIG
    return {'name':'Automático','origin':'deduzido','left':(0x30,0x31),'right':right,'lt':lt,'rt':rt,
            'buttons':{i:n for i,n in table.items() if i in button_ids}}

def factory(vid,pid,preset='padrao',axes=None,button_ids=None):
    if (vid,pid)!=(0x0079,0x0006):return None
    # mirrors the legacy make_report fallbacks: Rx/Ry when Z/Rz are absent, D-pad on buttons 13-16 when there is no hat
    ax=axes or set();bt=button_ids or set()
    right=(0x32 if not ax or 0x32 in ax else 0x33,0x35 if not ax or 0x35 in ax else 0x34)
    buttons={**nh.PRESETS.get(preset,nh.STANDARD)}
    if ax and 0x39 not in ax and {13,14,15,16}<=bt:buttons.update({13:'UP',14:'RIGHT',15:'DOWN',16:'LEFT'})
    else:buttons[13]='GUIDE'
    return {'name':'DragonRise','origin':'fabrica','left':(0x30,0x31),'right':right,'lt':('button',7),'rt':('button',8),'buttons':buttons}

def _path(vid,pid,root):return Path(root or ROOT)/f'{vid:04x}_{pid:04x}.json'

def _valid(d):
    try:
        pair=lambda t:isinstance(t,tuple) and len(t)==2 and all(isinstance(x,int) for x in t)
        trig=lambda t:t is None or (pair((0,t[1])) and len(t)==2 and t[0] in('button','axis'))
        return (isinstance(d['buttons'],dict) and all(isinstance(k,int) and v in NAMES for k,v in d['buttons'].items())
                and pair(d['left']) and (d['right'] is None or pair(d['right'])) and trig(d['lt']) and trig(d['rt']))
    except (KeyError,TypeError,IndexError):return False

def load_profile(vid,pid,axes,button_ids,preset='padrao',root=None):
    try:
        d=json.loads(_path(vid,pid,root).read_text(encoding='utf-8'))
        d['buttons']={int(k):v for k,v in d['buttons'].items()}
        for k in('left','right','lt','rt'):d[k]=tuple(d[k]) if d.get(k) is not None else None
        if _valid(d):return {**d,'origin':'usuario'}
    except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError):pass
    return factory(vid,pid,preset,set(axes),set(button_ids)) or deduce(set(axes),set(button_ids))

def save_profile(vid,pid,profile,root=None):
    f=_path(vid,pid,root);f.parent.mkdir(parents=True,exist_ok=True)
    f.write_text(json.dumps({**profile,'origin':'usuario'}),encoding='utf-8')

def reset_profile(vid,pid,root=None):_path(vid,pid,root).unlink(missing_ok=True)
