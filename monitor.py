import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,Gdk,Gio,GLib,GdkPixbuf
import ctypes
import time,sys,threading,subprocess,json,os
from pathlib import Path
from quotas import HOME,BIN,read,command

ROOT=Path(__file__).resolve().parent
STATE=HOME/'.local/state/slopcash/alerts.json'
NAMES=['codex','codex2','agy']
APP_NAME='Slop Cash Monitor'

def load_fonts():
    fc=ctypes.CDLL('libfontconfig.so.1')
    fc.FcConfigGetCurrent.restype=ctypes.c_void_p
    config=ctypes.c_void_p(fc.FcConfigGetCurrent())
    for font in (ROOT/'assets').glob('*.ttf'):
        fc.FcConfigAppFontAddFile(config,os.fsencode(font))

CSS=b"""
window {background:#0f0e0c;color:#f3efe6;font:11pt Sans}
#card {background:#191815;border:1px solid #393630;border-radius:9px;padding:12px 17px}
#title {font:800 19pt "Bricolage Grotesque 96pt ExtraBold";letter-spacing:-0.8px}
#name {font:bold 12pt Sans;color:#f3efe6}
#dim {color:#c1baaf;font:9.5pt "JetBrains Mono"}
#headline,#accent {font:800 25pt "Bricolage Grotesque 96pt ExtraBold";letter-spacing:-1.2px}
#accent {color:#ff5a19}
#percent {color:#f3efe6;font:800 19pt "Bricolage Grotesque 96pt ExtraBold"}
#urgent {color:#ff915f;font:bold 10pt Sans}
button {background:#100f0d;color:#f3efe6;border:1px solid #49453e;border-radius:6px;padding:5px 13px;min-height:21px;box-shadow:none;text-shadow:none;font:bold 10pt Sans}
button:hover {background:#302d28;border-color:#817a70}
button#go {background:#ff5a19;border-color:#ff5a19;color:#0f0e0c;font:bold 10.5pt Sans}
button#go:hover {background:#ff793f}
button#go:active {background:#ee4d0e}
button:disabled {opacity:0.5}
combobox button {font:9.5pt "JetBrains Mono";padding:4px 10px}
combobox arrow {color:#f3efe6}
menu,menuitem {background:#191815;color:#f3efe6;font:10pt "JetBrains Mono"}
menuitem:hover {background:#453227}
progressbar trough,progressbar progress {min-height:7px;border:none;border-radius:3px;background:#403c35}
progressbar progress {background:#ff5a19}
#card.soon {background:#2e2110;border-color:#ffa620}
#card.soon #percent, #card.soon #dim {color:#ffb13b}
#card.soon progressbar progress {background:#ffa620}
#card.today {background:#301516;border-color:#ff454e}
#card.today #percent, #card.today #dim {color:#ff7379}
#card.today progressbar progress {background:#ff454e}
separator {background:#332f29;min-height:1px}
"""
def box(parent,vertical=False,gap=10,style=None,expand=False):
    b=Gtk.Box(orientation=1 if vertical else 0,spacing=gap)
    if style:b.set_name(style)
    parent.pack_start(b,expand,expand,0)
    return b

def label(parent,s,style='dim',expand=False):
    w=Gtk.Label(label=s,xalign=0)
    w.set_name(style)
    parent.pack_start(w,expand,expand,0)
    return w

def button(parent,title,action,style='normal'):
    b=Gtk.Button(label=title)
    b.set_name(style)
    b.connect('clicked',lambda _:action())
    parent.add(b)
    return b

def launch(name,model=None):
    model=model or 'gpt-6.3-astra'
    prompt=f"""Read AGENTS.md here in the Slop Cash Monitor workspace. Use this native {name} session with {model}. Select one eligible paid issue from a currently funded project, check competing work, implement and test locally under work/. Stop for review before any public action or spending."""
    path=os.pathsep.join([str(BIN),os.environ['PATH']])
    args=['--model',model]+(['-i'] if name=='agy' else [])+[prompt]
    return ['gnome-terminal','--working-directory='+str(ROOT),'--','env','-u','CODEX_HOME','PATH='+path,command(name),*args]

def reset_color(pct,reset,now):
    if not reset or pct<=0 or reset<=now:
        return None
    remaining=reset-now
    if remaining<=24*3600:
        return 'today'
    if remaining<=72*3600:
        return 'soon'
    return None

def due(pct,reset,now):
    return reset_color(pct,reset,now)=='today'

class Monitor(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='local.slopcash.Monitor',flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.busy=False
        self.results={}
        self.choices={}
        self.pref=STATE.with_name('models.json')
        try:self.choices=json.loads(self.pref.read_text())
        except (ValueError,OSError):pass
        try:self.sent=json.loads(STATE.read_text())
        except (ValueError,OSError):self.sent={}

    def do_command_line(self,cmd):
        if not hasattr(self,'win'):
            self.build()
            self.refresh()
            GLib.timeout_add_seconds(900,self.tick)
        if '--background' not in cmd.get_arguments():
            self.win.show_all()
            self.win.present()
        return 0

    def build(self):
        css=Gtk.CssProvider()
        css.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,600)
        self.win=Gtk.ApplicationWindow(application=self,title=APP_NAME,default_width=710)
        icon=ROOT/'slop-mark.svg'
        if icon.exists():
            self.win.set_icon_from_file(str(icon))
        else:
            self.win.set_icon_name('utilities-system-monitor')
        self.win.connect('delete-event',lambda w,e:w.hide_on_delete())
        main=Gtk.Box(orientation=1,spacing=12,border_width=21)
        self.win.add(main)
        header=box(main)
        if icon.exists():
            mark=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(icon),36,36,True)
            header.add(Gtk.Image.new_from_pixbuf(mark))
        label(header,APP_NAME,'title',True)
        self.reload=button(header,'Refresh',self.refresh)
        main.add(Gtk.Separator())
        heading=box(main,gap=7)
        label(heading,'WEEKLY QUOTA','headline')
        label(heading,'LEFT.','accent',True)
        self.status=label(heading,'Checking accounts…')
        self.cards=box(main,True,10)
        footer=box(main)
        label(footer,'24h reset alerts  ·  Close to keep monitoring','dim',True)
        button(footer,'Quit',self.quit)
        main.show_all()

    def tick(self):
        self.refresh()
        return True

    def refresh(self):
        if self.busy:return
        self.busy=True
        self.reload.set_sensitive(False)
        self.status.set_text('Checking accounts…')
        self.pending=set(NAMES)
        def worker(n):
            try:rows=read(n)
            except Exception:rows=[(n,None,None,None)]
            GLib.idle_add(self.receive,n,rows)
        import shutil
        self.pending={n for n in NAMES if shutil.which(command(n))}
        if not self.pending:
            self.busy=False
            self.reload.set_sensitive(True)
            self.status.set_text('No CLI found')
            for w in self.cards.get_children(): w.destroy()
            label(self.cards,'Install and sign in to codex, codex2 or agy, then refresh.')
            self.cards.show_all()
            return
        self.results={n:rows for n,rows in self.results.items() if n in self.pending}
        for n in self.pending:threading.Thread(target=worker,args=(n,),daemon=True).start()

    def receive(self,n,rows):
        self.results[n]=rows
        self.pending.remove(n)
        if not self.pending:
            self.busy=False
            self.reload.set_sensitive(True)
            self.status.set_text(time.strftime('Updated %H:%M  /  Every 15 min'))
        self.draw()

    def draw(self):
        for w in self.cards.get_children():w.destroy()
        now=time.time()
        for n in NAMES:
            for title,pct,reset,short in self.results.get(n,[]):
                card=box(self.cards,False,20,'card')
                info=box(card,True,7,expand=True)
                top=box(info)
                label(top,title.replace(' Models','').replace(' models',''),'name',True)
                if pct is None:
                    label(info,'Quota unavailable. Check CLI login or network.','urgent')
                    continue
                label(top,f'{pct:.0f}%' if not 0<pct<1 else '<1%','percent')
                bar=Gtk.ProgressBar(fraction=max(0,min(1,pct/100)))
                info.add(bar)
                when='Reset time unavailable'
                if reset:
                    when=time.strftime('Resets %a %b %d, %H:%M',time.localtime(reset)) if reset>now else 'Waiting for reset update'
                color=reset_color(pct,reset,now)
                if color:
                    card.get_style_context().add_class(color)
                label(info,when+('    ·    5h left  '+f'{short:.0f}%' if short!=None else ''),'dim')
                side=box(card,True,6)
                side.set_size_request(238,-1)
                side.set_valign(Gtk.Align.CENTER)
                models=['gpt-6.3-astra','gpt-6.2-astra','gpt-6.2-sol','gpt-6.1-terra','gpt-6.1-sol','gpt-6-astra','gpt-6-sol','gpt-6-luna','gpt-5.6-luna']
                if n=='agy':
                    if 'Gemini' in title:
                        models=[prefix+'-'+level for prefix in ['gemini-4-neon','gemini-4-carbon','gemini-helium','gemini-4-hydrogen'] for level in ['medium','high','low','xhigh'] if level!='xhigh' or prefix in ['gemini-4-neon','gemini-helium']]
                    elif 'Claude' in title:
                        models=['claude-'+kind+'-5-5-'+level for kind in ['sonnet','opus'] for level in ['medium','high','low']]
                    else:continue
                chooser=Gtk.ComboBoxText()
                for model in models:chooser.append_text(model)
                selected=self.choices.get(title)
                chooser.set_active(models.index(selected) if selected in models else 0)
                chooser.connect('changed',self.save_model,title)
                side.add(chooser)
                b=button(side,'Slop Cash   ↗',lambda account=n,c=chooser:self.start(account,c.get_active_text()),'go')
                b.set_sensitive(pct>0 and short!=0 and (not reset or reset>now))
                b.set_tooltip_text('Open '+n+' for one local issue.' if b.get_sensitive() else 'Waiting for quota to reset')
                if due(pct,reset,now) and self.sent.get(title)!=reset:
                    self.alert(title,pct,reset)
        self.cards.show_all()

    def alert(self,title,pct,reset):
        msg=f'{title} has {pct:.1f}% left until '+time.strftime('%a %H:%M',time.localtime(reset))+f'. Open {APP_NAME} to start an issue.'
        try:
            subprocess.run(['notify-send','-a',APP_NAME,'Weekly quota resets soon',msg],timeout=4,check=True)
            self.sent[title]=reset
            STATE.parent.mkdir(parents=True,exist_ok=True)
            STATE.write_text(json.dumps(self.sent))
        except (OSError,subprocess.SubprocessError):self.status.set_text('Could not deliver or save alert')

    def save_model(self,chooser,title):
        self.choices[title]=chooser.get_active_text()
        self.pref.parent.mkdir(parents=True,exist_ok=True)
        self.pref.write_text(json.dumps(self.choices))

    def start(self,n,model):
        try:
            subprocess.run(launch(n,model),check=True,timeout=10,cwd=ROOT)
            self.status.set_text('Opened '+n+'   ·   Review in the terminal before submitting work')
        except (OSError,subprocess.SubprocessError):self.status.set_text('Launch failed. Check terminal and project folder.')

if __name__=='__main__':
    load_fonts()
    GLib.set_prgname('SlopCash')
    GLib.set_application_name(APP_NAME)
    Gdk.set_program_class('SlopCash')
    sys.exit(Monitor().run(sys.argv))
