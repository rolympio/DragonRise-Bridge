"""DragonRise native Windows HID -> Xbox 360. No SDL mapping."""
import argparse,ctypes as C,logging,logging.handlers,os,time,json
from ctypes import wintypes as W
from pathlib import Path
import native_hid as nh
import profiles

ROOT=Path(os.environ.get('LOCALAPPDATA',str(Path.home()))) / 'DragonRiseRoblox'
STOP=ROOT/'pausado.flag'
STATUS=ROOT/'status.json'
PROFILE=ROOT/'perfil.txt'
CHOICE=ROOT/'controle.txt'
BUTTONS=dict(A='A',B='B',X='X',Y='Y',LB='LEFT_SHOULDER',RB='RIGHT_SHOULDER',BACK='BACK',
             START='START',GUIDE='GUIDE',L3='LEFT_THUMB',R3='RIGHT_THUMB',UP='DPAD_UP',DOWN='DPAD_DOWN',
             LEFT='DPAD_LEFT',RIGHT='DPAD_RIGHT')


def status(message,report=None,descriptor=None,extra=None):
    try:
        ROOT.mkdir(parents=True,exist_ok=True)
        payload={'state':message,'time':time.time(),'report':report,'descriptor':descriptor,**(extra or {})}
        tmp=ROOT/'status.tmp'
        tmp.write_text(json.dumps(payload,ensure_ascii=False),encoding='utf-8')
        tmp.replace(STATUS)
    except OSError:
        pass

def neutral(pad):
    if pad is not None:
        try:pad.reset();pad.update()
        except Exception:logging.exception('Falha ao liberar comandos virtuais')

def emit(pad,vg,report):
    lx,ly,rx,ry,lt,rt,buttons=report
    pad.reset()
    pad.left_joystick_float(x_value_float=lx,y_value_float=ly)
    pad.right_joystick_float(x_value_float=rx,y_value_float=ry)
    pad.left_trigger_float(value_float=lt)
    pad.right_trigger_float(value_float=rt)
    for b in buttons:pad.press_button(button=getattr(vg.XUSB_BUTTON,'XUSB_GAMEPAD_'+BUTTONS[b]))
    pad.update()

def preset():
    p=PROFILE.read_text(encoding='utf-8-sig').strip().lower() if PROFILE.exists() else 'padrao'
    return p if p in nh.PRESETS else 'padrao'

def chosen():
    try:return CHOICE.read_text(encoding='utf-8').strip() or None
    except OSError:return None

def run():
    import vgamepad as vg
    import hid
    pad=dev=desc=state=last=None
    retry=0.
    warned=False
    path_check=0.;next_status=0.;details=None;profile=info=None;devlist=[]
    def extra():
        held=sorted(set().union(*state.button_groups.values())) if state and state.button_groups else []
        return {'controle':{'name':info['name'],'vid':info['vid'],'pid':info['pid'],'origem':profile['origin']},
                'controles':devlist,
                'raw':{'botoes':held}}
    def disconnect():
        nonlocal pad,dev,desc,state,last
        neutral(pad);pad=None
        if dev is not None:
            try:dev.close()
            except Exception:pass
        if desc is not None:desc.close()
        dev=desc=state=last=None
    try:
        logging.info('v0.5 HID nativo aguardando qualquer joystick HID; preset %s',preset())
        status('Aguardando controle USB')
        while not STOP.exists():
            try:
                if dev is None:
                    if time.monotonic()>=retry:
                        retry=time.monotonic()+1.5
                        result=nh.open_device(chosen())
                        if result:
                            dev,desc,path,info=result
                            profile=profiles.load_profile(info['vid'],info['pid'],set(desc.axis_caps),desc.button_ids,preset())
                            state=nh.InputState(desc,preset(),profile)
                            pad=vg.VX360Gamepad();neutral(pad)
                            details={'eixos':{nh.AXES[u]:[cap.LogicalMin,cap.LogicalMax] for u,cap in desc.axis_caps.items()},'botoes':sorted(desc.button_ids)}
                            status('Controle virtual conectado',descriptor=details,extra=extra())
                            logging.info('Xbox virtual conectado, leitura HID nativa')
                            warned=False
                        elif not warned:
                            logging.info('Aguardando colecao HID DragonRise')
                            warned=True
                    time.sleep(.05)
                    continue
                if time.monotonic()>=path_check:
                    path_check=time.monotonic()+1.
                    cur=nh.list_devices()
                    devlist[:]=[{'path':nh._p(d['path']),'name':d.get('product_string') or 'Controle USB'} for d in cur]
                    if not any(d['path']==path for d in cur):
                        disconnect();status('Aguardando controle USB');logging.info('Controle fisico removido');continue
                # Drain a few pending reports, preserving all active button groups.
                for _ in range(8):
                    data=dev.read(desc.caps.InputReportByteLength)
                    if not data:break
                    a,b=desc.decode(data);report=state.update(a,b)
                    if report!=last:emit(pad,vg,report);last=report
                if time.monotonic()>=next_status:
                    next_status=time.monotonic()+.08
                    status('Controle virtual conectado',last,details,extra())
                time.sleep(.008)
            except Exception:
                logging.exception('Falha na leitura HID; controle virtual zerado')
                disconnect();status('Falha HID; tentando reconectar');time.sleep(1.5)
    finally:disconnect();status('Ponte pausada');logging.info('Ponte encerrada')

def driver_test():
    import hid
    import vgamepad as vg
    pad=vg.VX360Gamepad()
    try:pad.reset();pad.update();print('Teste do Xbox virtual: OK.')
    finally:neutral(pad)

def probe():
    import hid
    found=nh.list_devices()
    print('Colecoes USB encontradas:',len(found))
    r=nh.open_device()
    if not r: print('Nenhuma colecao de joystick HID utilizavel. Conecte o controle e veja bridge.log.');return 1
    dev,desc,path,_=r
    try:
        print('Controles anunciados no descritor HID:')
        for u,c in desc.axis_caps.items():
            print(f'{nh.AXES[u]}: uso=0x{u:02X} faixa={c.LogicalMin}..{c.LogicalMax} report={c.ReportID}')
        print('Botoes:',sorted(desc.button_ids))
        print('Rz 0x35:', 'encontrado' if 0x35 in desc.axis_caps else 'NAO encontrado')
        return 0
    finally:dev.close();desc.close()

def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('run','driver-test','probe'));args=p.parse_args()
    if os.name!='nt':raise SystemExit('Windows necessario')
    ROOT.mkdir(parents=True,exist_ok=True)
    if args.mode=='run' and STOP.exists():return 0
    k=C.WinDLL('kernel32',use_last_error=True)
    k.CreateMutexW.argtypes=(C.c_void_p,W.BOOL,W.LPCWSTR);k.CreateMutexW.restype=W.HANDLE
    k.WaitForSingleObject.argtypes=(W.HANDLE,W.DWORD);k.WaitForSingleObject.restype=W.DWORD
    k.ReleaseMutex.argtypes=(W.HANDLE,);k.ReleaseMutex.restype=W.BOOL
    k.CloseHandle.argtypes=(W.HANDLE,);k.CloseHandle.restype=W.BOOL
    h=k.CreateMutexW(None,False,r'Local\DragonRiseRobloxBridge')
    if not h: print('Erro ao criar mutex',C.get_last_error());return 1
    owned=False
    try:
        wait=k.WaitForSingleObject(h,15000 if args.mode!='run' else 0)  # not 'status': would shadow status()
        if wait not in (0,0x80):
            print('Outra instancia ativa' if wait==0x102 else f'Erro mutex {wait}');return 1
        owned=True
        handler=logging.handlers.RotatingFileHandler(ROOT/'bridge.log',maxBytes=500_000,backupCount=2,encoding='utf-8')
        logging.basicConfig(handlers=[handler],level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
        if args.mode=='driver-test': driver_test()
        elif args.mode=='probe':return probe()
        else:run()
        return 0
    except Exception as exc:logging.exception('Falha');status('Erro: '+str(exc));print(type(exc).__name__,str(exc));return 1
    finally:
        if owned:k.ReleaseMutex(h)
        k.CloseHandle(h)
if __name__=='__main__':raise SystemExit(main())
