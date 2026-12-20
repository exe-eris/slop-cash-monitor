import shutil, os, json, subprocess as sp
from pathlib import Path
from datetime import datetime
from threading import Timer

paths=Path(__file__).with_name('cli-paths')
if paths.is_file():
    extra=[d for d in paths.read_text().splitlines() if os.path.isabs(d)]
    os.environ['PATH']=os.pathsep.join([os.environ.get('PATH',os.defpath),*extra])

HOME=Path.home()
BIN=HOME/'.local/bin'

def command(name):
    local=BIN/name
    if local.is_file() and os.access(local,os.X_OK):
        return str(local)
    return shutil.which(name) or name

def codex(name):
    env=os.environ.copy()
    env.pop('CODEX_HOME',None)
    with sp.Popen([command(name),'app-server'],stdin=sp.PIPE,stdout=sp.PIPE,
                  stderr=sp.DEVNULL,text=True,env=env) as proc:
        timer=Timer(35,proc.kill)
        timer.start()
        try:
            def rpc(method,idx=None,params=None):
                msg=dict(method=method,params=params)
                if idx: msg['id']=idx
                print(json.dumps(msg),file=proc.stdin,flush=True)
                if idx:
                    for line in proc.stdout:
                        obj=json.loads(line)
                        if obj.get('id')==idx:
                            return obj['result']
                    raise TimeoutError
            rpc('initialize',1,dict(clientInfo=dict(name='slopcash',version='1.0')))
            rpc('initialized')
            limits=rpc('account/rateLimits/read',2)['rateLimits']
            slots={s['windowDurationMins']:s for s in (limits.get('primary'),limits.get('secondary')) if s}
            week=slots[10080]
            return [(name,100-week['usedPercent'],week.get('resetsAt'),
                     100-slots[300]['usedPercent'] if 300 in slots else None)]
        finally:
            timer.cancel()
            proc.terminate()
            try: proc.wait(2)
            except sp.TimeoutExpired: proc.kill()

def read(name):
    if name!='agy': return codex(name)
    data=json.loads(sp.check_output([command(name),'usage','--json'],timeout=40,stderr=sp.DEVNULL))
    rows=[]
    for group in data['command']['data']['groups']:
        b={v['window']:v for v in group['buckets']}
        reset=b['weekly'].get('reset_time')
        rows.append(('agy   /   '+group['name'],100*b['weekly']['remaining_fraction'],
            datetime.fromisoformat(reset.replace('Z','+00:00')).timestamp() if reset else None,
            100*b['5h']['remaining_fraction'] if '5h' in b else None))
    if not rows: raise ValueError
    return rows
