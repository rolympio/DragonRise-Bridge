"""DragonRise Bridge: Windows desktop UI and single executable entry point."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import tkinter as tk
from tkinter import ttk, messagebox
from bridge import ROOT, STOP, STATUS
import bridge
import learn
import native_hid as nh
import profiles

RESTART_MS=3500  # > the bridge's 1.5 s retry sleep, so the old process sees the pause flag before the new one starts
VERSION="0.5.1"
REPO="https://github.com/rolympio/DragonRise-Bridge"
RUNKEY=r'Software\Microsoft\Windows\CurrentVersion\Run'
RUNNAME="DragonRiseBridge"
PROFILE=ROOT/'perfil.txt'


def executable_args(mode):
    if getattr(sys,'frozen',False):return [sys.executable,mode]
    return [sys.executable,str(Path(__file__).resolve()),mode]

def spawn(mode):
    kw={}
    if os.name=='nt':kw['creationflags']=subprocess.CREATE_NO_WINDOW
    env=os.environ.copy()
    if getattr(sys,'frozen',False):env['PYINSTALLER_RESET_ENVIRONMENT']='1'
    return subprocess.Popen(executable_args(mode),env=env,**kw)

def paused():
    ROOT.mkdir(parents=True,exist_ok=True)
    STOP.touch()

def start_bridge():
    ROOT.mkdir(parents=True,exist_ok=True)
    STOP.unlink(missing_ok=True)
    spawn('--bridge')

def is_autostart():
    if os.name!='nt':return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,RUNKEY) as k:
            winreg.QueryValueEx(k,RUNNAME)
        return True
    except OSError:return False

def set_autostart(enabled):
    if os.name!='nt':return
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,RUNKEY) as k:
        if enabled:winreg.SetValueEx(k,RUNNAME,0,winreg.REG_SZ,subprocess.list2cmdline(executable_args('--bridge')))
        else:
            try:winreg.DeleteValue(k,RUNNAME)
            except FileNotFoundError:pass

def load_status():
    try:return json.loads(STATUS.read_text(encoding='utf-8'))
    except (OSError,ValueError):return {}

def open_joy():
    if os.name=='nt':subprocess.Popen(['control.exe','joy.cpl'],creationflags=subprocess.CREATE_NO_WINDOW)

def gui():
    ROOT.mkdir(parents=True,exist_ok=True)
    root=tk.Tk();root.title("DragonRise Bridge • "+VERSION);root.geometry('700x760');root.minsize(630,700)
    root.configure(bg='#101923')
    font=('Segoe UI',11)
    style=ttk.Style(root)
    style.theme_use('clam')
    style.configure('TFrame',background='#101923')
    style.configure('TLabel',background='#101923',foreground='#EAF2F7',font=font)
    style.configure('Title.TLabel',font=('Segoe UI',25,'bold'),foreground='#FFFFFF')
    style.configure('Sub.TLabel',foreground='#9CB2C3')
    style.configure('TButton',font=('Segoe UI',10,'bold'),padding=10)
    style.configure('Accent.TButton',background='#1A8D75',foreground='white')
    style.map('Accent.TButton',background=[('active','#22A68A')])
    style.configure('TCheckbutton',background='#101923',foreground='#EAF2F7',font=font)
    frame=ttk.Frame(root,padding=24);frame.pack(fill='both',expand=True)
    ttk.Label(frame,text='DragonRise Bridge',style='Title.TLabel').pack(anchor='w')
    ttk.Label(frame,text='USB HID 0079:0006  •  Xbox virtual  •  v'+VERSION,style='Sub.TLabel').pack(anchor='w',pady=(4,16))
    state=tk.Label(frame,text='Verificando status…',bg='#203648',fg='#F8FAFC',font=('Segoe UI',13,'bold'),padx=16,pady=12)
    state.pack(fill='x')
    stickrow=ttk.Frame(frame);stickrow.pack(fill='x',pady=12)
    canvases=[]
    for title in ('Analógico esquerdo','Analógico direito (Rz)'):
        panel=ttk.Frame(stickrow);panel.pack(side='left',expand=True,fill='x')
        ttk.Label(panel,text=title).pack()
        c=tk.Canvas(panel,width=120,height=120,bg='#182B3B',highlightthickness=0)
        c.pack(pady=8);c.create_oval(10,10,110,110,outline='#52697C',width=2)
        c.create_line(10,60,110,60,fill='#354C5C');c.create_line(60,10,60,110,fill='#354C5C')
        dot=c.create_oval(53,53,67,67,fill='#48D7A8',outline='')
        canvases.append((c,dot))
    commands=ttk.Label(frame,text='Botões: —    •    LT 0%    RT 0%',wraplength=580);commands.pack(anchor='w')
    descriptor=ttk.Label(frame,text='Descritor HID: aguardando…',style='Sub.TLabel',wraplength=580);descriptor.pack(anchor='w',pady=(6,14))
    row=ttk.Frame(frame);row.pack(fill='x')
    ttk.Button(row,text='Ativar controle',style='Accent.TButton',command=start_bridge).pack(side='left',padx=(0,6))
    ttk.Button(row,text='Pausar',command=paused).pack(side='left',padx=6)
    ttk.Button(row,text='Teste do Windows',command=open_joy).pack(side='left',padx=6)
    def open_log():
        log=ROOT/'bridge.log'
        if log.exists() and os.name=='nt':os.startfile(str(log))
        else:messagebox.showinfo('Diagnóstico','O log ainda não existe. Ative o controle primeiro.')
    ttk.Button(row,text='Diagnóstico',command=open_log).pack(side='left',padx=6)
    autostart=tk.BooleanVar(value=is_autostart())
    def toggle():
        try:set_autostart(autostart.get())
        except OSError as exc:messagebox.showerror('Inicialização',str(exc));autostart.set(is_autostart())
    ttk.Checkbutton(frame,text='Iniciar automaticamente ao entrar no Windows',variable=autostart,command=toggle).pack(anchor='w',pady=12)
    detected=ttk.Label(frame,text='Controle detectado: aguardando…',wraplength=620);detected.pack(anchor='w')
    pick_row=ttk.Frame(frame);pick=tk.StringVar();paths={}
    pick_combo=ttk.Combobox(pick_row,textvariable=pick,state='readonly',width=52);pick_combo.pack(side='left',pady=4)
    def choose_pad(_=None):
        p=paths.get(pick.get())
        if p:bridge.CHOICE.write_text(p,encoding='utf-8');paused();root.after(RESTART_MS,start_bridge)
    pick_combo.bind('<<ComboboxSelected>>',choose_pad)
    L={'queue':[],'wait':False,'profile':None,'ident':None}
    ORDER=['A','B','X','Y','LB','RB','BACK','START','L3','R3','LT','RT']
    adj=ttk.Frame(frame);adj.pack(fill='x',pady=6)
    learn_label=ttk.Label(frame,text='',style='Sub.TLabel',wraplength=620)
    def finish_learn(save):
        if save and L['ident']:
            profiles.save_profile(*L['ident'],L['profile']);paused();root.after(RESTART_MS,start_bridge)
        L['queue']=[];learn_label.config(text='Ajuste salvo para este controle.' if save else '')
    def start_learn():
        d=load_status();c=d.get('controle')
        if not c:messagebox.showinfo('Ajustar','Conecte o controle primeiro.');return
        inv={v:k for k,v in nh.AXES.items()}
        axes={inv[n] for n in (d.get('descriptor') or {}).get('eixos',{}) if n in inv}
        L.update(queue=list(ORDER),wait=True,ident=(c['vid'],c['pid']),
                 profile=profiles.load_profile(c['vid'],c['pid'],axes,set((d.get('descriptor') or {}).get('botoes',[])),bridge.preset()))
    def skip():
        if L['queue']:
            L['queue'].pop(0)
            if not L['queue']:finish_learn(True)
    def restore():
        c=load_status().get('controle')
        if c:L['queue']=[];profiles.reset_profile(c['vid'],c['pid']);paused();root.after(RESTART_MS,start_bridge)
    ttk.Button(adj,text='Ajustar botões (opcional)',command=start_learn).pack(side='left',padx=(0,6))
    ttk.Button(adj,text='Pular',command=skip).pack(side='left',padx=6)
    ttk.Button(adj,text='Cancelar',command=lambda:finish_learn(False)).pack(side='left',padx=6)
    ttk.Button(adj,text='Restaurar automático',command=restore).pack(side='left',padx=6)
    learn_label.pack(anchor='w')
    ttk.Label(frame,text='O driver ViGEmBus é descontinuado. Compatibilidade depende do jogo.',style='Sub.TLabel',wraplength=580).pack(anchor='w')
    def refresh():
        d=load_status()
        fresh=time.time()-d.get('time',0)<4
        st=d.get('state','Aguardando')
        if STOP.exists():st='Pausado'
        elif not fresh and not st.startswith('Erro:'):st='Inativo ou aguardando conexão'
        report=d.get('report') if fresh and not STOP.exists() else None
        st_color='#22483E' if fresh and st=='Controle virtual conectado' else '#203648'
        state.config(text=st[:100],bg=st_color)
        if not isinstance(report,list) or len(report)!=7:report=[0,0,0,0,0,0,[]]
        for (c,dot),x,y in zip(canvases,[report[0],report[2]],[report[1],report[3]]):
            x=max(-1,min(1,x));y=max(-1,min(1,y));cx=60+45*x;cy=60-45*y
            c.coords(dot,cx-7,cy-7,cx+7,cy+7)
        commands.config(text='Botões: '+(', '.join(report[6]) or '—')+f'    •    LT {report[4]:.0%}    RT {report[5]:.0%}')
        c=d.get('controle') if fresh and not STOP.exists() else None
        detected.config(text=f"Controle detectado: {c['name']} ({c['vid']:04X}:{c['pid']:04X}) — mapeado automaticamente ({c['origem']})" if c else 'Controle detectado: nenhum (conecte o USB)')
        pads=d.get('controles') or []
        if len(pads)>1:
            paths.clear();paths.update({f"{x['name']} — {i+1}":x['path'] for i,x in enumerate(pads)})
            pick_combo['values']=list(paths);pick_row.pack(fill='x',after=detected)
        else:pick_row.pack_forget()
        if L['queue'] and (not c or (c['vid'],c['pid'])!=L['ident']):finish_learn(False)  # pad changed mid-adjust: never save to another model
        if L['queue']:
            held=set((d.get('raw') or {}).get('botoes',[]))
            if L['wait']:L['wait']=bool(held)
            elif learn.next_press(set(),held) is not None:
                L['profile']=learn.apply(L['profile'],L['queue'].pop(0),learn.next_press(set(),held));L['wait']=True
                if not L['queue']:finish_learn(True)
            if L['queue']:learn_label.config(text=f"Aperte o botão que deve ser {L['queue'][0]} (solte antes de seguir)")
        info=d.get('descriptor') or {}
        axes=info.get('eixos') or {}
        descriptor.config(text='Descritor HID: '+(', '.join(axes) if axes else 'aguardando…')+(f"  |  {len(info.get('botoes',[]))} botões" if axes else ''))
        root.after(200,refresh)
    # Zero-setup: opening the app starts the bridge unless paused or already running.
    if not STOP.exists() and time.time()-load_status().get('time',0)>=4:start_bridge()
    refresh();root.mainloop()

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--bridge',action='store_true');p.add_argument('--pause',action='store_true')
    p.add_argument('--post-install',action='store_true');p.add_argument('--self-test',action='store_true')
    a=p.parse_args()
    if a.self_test:
        import hid
        import native_hid
        tk.Tcl()
        if os.name=='nt':native_hid.WindowsAPI()
        return 0
    if os.name!='nt':
        messagebox.showerror('DragonRise Bridge','Este aplicativo requer Windows.');return 1
    if a.pause:paused();return 0
    if a.bridge:
        sys.argv=['bridge.py','run'];return bridge.main()
    if a.post_install:start_bridge()
    gui();return 0
if __name__=='__main__':raise SystemExit(main())
