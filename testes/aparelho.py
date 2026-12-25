"""Controle do emulador: adb, fotos, notificacoes e a pagina aberta no Chrome (protocolo de depuracao)."""
import json, os, re, subprocess, time, urllib.request, xml.etree.ElementTree as ET
PKG='io.github.chrismello0211.forgex'
IMAGEM=os.environ.get('IMAGEM','')
SAIDA=os.environ.get('SAIDA','saida'); os.makedirs(SAIDA,exist_ok=True)
def sh(*a,t=60,bruto=False):
    try: r=subprocess.run(['adb','shell',*a],capture_output=True,timeout=t)
    except subprocess.TimeoutExpired: print('  (adb demorou)',' '.join(a)[:80],flush=True); return b'' if bruto else ''
    return r.stdout if bruto else r.stdout.decode('utf-8','replace')
def adb(*a,t=180): r=subprocess.run(['adb',*a],capture_output=True,timeout=t); return (r.stdout+r.stderr).decode('utf-8','replace')
API=int(sh('getprop','ro.build.version.sdk').strip() or 0)
def foto(nome):
    try: b=subprocess.run(['adb','exec-out','screencap','-p'],capture_output=True,timeout=60).stdout
    except subprocess.TimeoutExpired: print('  (foto demorou)',nome,flush=True); return
    open(f'{SAIDA}/{nome}.png','wb').write(b); print('  foto',nome,len(b),flush=True)
def espera(f,t=20,passo=.4,oque=''):
    fim=time.time()+t
    while time.time()<fim:
        try:
            v=f()
            if v: return v
        except Exception as e: v=e
        time.sleep(passo)
    print('  (tempo esgotado)',oque,flush=True); return None
def acende(): sh('input','keyevent','224')
def apaga(): sh('input','keyevent','223')
def tela():
    sh('uiautomator','dump','/sdcard/t.xml',t=40); x=sh('cat','/sdcard/t.xml')
    try: return [n.attrib for n in ET.fromstring(x[x.index('<?xml'):] if '<?xml' in x else x).iter('node')]
    except Exception as e: return []
def acha(txt,nos=None):
    for n in (nos if nos is not None else tela()):
        for c in ('text','content-desc'):
            if re.search(txt,n.get(c,''),re.I):
                a=list(map(int,re.findall(r'-?\d+',n['bounds']))); return ((a[0]+a[2])//2,(a[1]+a[3])//2,n)
    return None
def toca(txt,t=10):
    p=espera(lambda:acha(txt),t,oque='achar "'+txt+'"')
    if p: sh('input','tap',str(p[0]),str(p[1])); return True
    return False
def notifs():
    """Notificacoes do app na tela agora: id -> dados."""
    d=sh('dumpsys','notification','--noredact'); o={}
    for b in re.split(r'\n\s*NotificationRecord\(',d)[1:]:
        if f'pkg={PKG}' not in b[:400]: continue
        g=lambda r:(re.search(r,b) or [None,None])[1]
        i=g(r'\bid=(\d+)')
        if i in o: continue
        o[i]=dict(canal=g(r'channel=([\w.]+)') or g(r"mId='([^']+)'"),flags=g(r'flags=(\S+)'),titulo=g(r'android\.title=\w+ \(([^)]*)\)'),texto=g(r'android\.text=\w+ \(([^)]*)\)'),
            timeout=g(r'timeout=(\S+)') or g(r'mTimeoutAfter=(\d+)'),quando=g(r'when=(\d+)'),crono=g(r'showChronometer=\w+ \((\w+)\)'),promo='PROMOTED_ONGOING' in b or 'promotedOngoing=true' in b,bruto=b[:2500])
    return o
def log(tag='ForgeX'): return [l for l in adb('logcat','-d','-v','time').splitlines() if tag in l and 'StrictMode' not in l]
def cartao():
    """Topo e base do cartao claro da contagem na tela bloqueada, medidos na foto (o relogio andando impede ler a tela)."""
    import io
    from PIL import Image
    b=subprocess.run(['adb','exec-out','screencap','-p'],capture_output=True,timeout=60).stdout
    i=Image.open(io.BytesIO(b)).convert('RGB'); q=[]; ini=None
    for y in range(60,i.height):
        r,g,z=i.getpixel((74,y)); claro=min(r,g,z)>222
        if claro and ini is None: ini=y
        if not claro and ini is not None: q.append((y-ini,ini,y)); ini=None
    return max(q)[1:] if q and max(q)[0]>90 else None
def botoes():
    """(+15, Pular) na tela bloqueada, conforme o desenho de cada Android."""
    ant=None
    for _ in range(8):                                  # espera a tela parar de se mexer
        acende(); time.sleep(.7); c=cartao()
        if c and c==ant: break
        ant=c
    if not c: print('  (cartao nao encontrado)',flush=True); return ((540,800),(850,800))
    t,b=c
    if IMAGEM.startswith('37'): return ((540,b-88),(848,b-88))
    if IMAGEM=='36.1': return ((439,b-76),(601,b-76))
    return ((641,(t+b)//2),(813,(t+b)//2))
def bloqueada(): return 'mDreamingLockscreen=true' in sh('dumpsys','window') or 'isKeyguardShowing=true' in sh('dumpsys','window')
def desbloqueia(senha='1234'):
    """Espera o teclado da senha aparecer antes de digitar, e confere se abriu."""
    for _ in range(4):
        acende(); time.sleep(.8); sh('input','keyevent','82'); time.sleep(2.5); sh('input','text',senha); time.sleep(.6); sh('input','keyevent','66'); time.sleep(3)
        if not bloqueada(): return True
        print('  (ainda bloqueada)',flush=True); apaga(); time.sleep(2)
    return False
def toca_ate(qual,feito,vezes=3):
    """Botao da contagem na tela bloqueada. O primeiro toque as vezes cai com a tela ainda se arrumando."""
    for i in range(vezes):
        q=botoes()[qual]; acende(); time.sleep(.8); sh('input','tap',str(q[0]),str(q[1])); time.sleep(1.6)
        if espera(feito,6): return True
        print('  (toque %d nao pegou)'%(i+1),flush=True)
    return False
class Pagina:
    def __init__(s,parte='treino-gym'):
        import websocket
        adb('forward','tcp:9222','localabstract:chrome_devtools_remote'); s.parte=parte; s.ws=None; s.n=0; s.websocket=websocket
    def liga(s,t=60):
        """Conecta na aba do site que ja terminou de montar (logo depois de recarregar pode haver uma aba velha na lista)."""
        def f():
            for x in json.load(urllib.request.urlopen('http://localhost:9222/json',timeout=5)):
                if x.get('type')!='page' or s.parte not in x.get('url',''): continue
                try:
                    s.ws=s.websocket.create_connection(x['webSocketDebuggerUrl'],timeout=30,suppress_origin=True); s.url=x['url']
                    if s.js("document.readyState==='complete' && (typeof NATIVO!=='undefined' || typeof PORTAS!=='undefined')"): return True
                except Exception: pass
                s.ws=None
            return None
        r=espera(f,t,1,'pagina no Chrome')
        if not r:
            try: print(urllib.request.urlopen('http://localhost:9222/json',timeout=5).read().decode()[:1500])
            except Exception as e: print('sem depuracao:',e)
        return r
    def js(s,c,promessa=True):
        s.n+=1; s.ws.send(json.dumps({'id':s.n,'method':'Runtime.evaluate','params':{'expression':c,'returnByValue':True,'awaitPromise':promessa,'userGesture':True}}))
        while True:
            m=json.loads(s.ws.recv())
            if m.get('id')==s.n:
                r=m.get('result',{})
                if 'exceptionDetails' in r: raise RuntimeError(json.dumps(r['exceptionDetails'])[:600])
                return r.get('result',{}).get('value')
R=[]
def confere(nome,ok,extra=''):
    R.append((nome,bool(ok))); print(('  ok   ' if ok else '  FALHA ')+nome+(' | '+str(extra)[:300] if (extra!='' and not ok) or (extra!='') else ''),flush=True); return ok
def fecha():
    ruins=[n for n,o in R if not o]; print(f'\n== API {API}: {len(R)-len(ruins)}/{len(R)}',flush=True)
    open(f'{SAIDA}/resultado.txt','w').write('\n'.join(('ok    ' if o else 'FALHA ')+n for n,o in R)+'\n'); open(f'{SAIDA}/log.txt','w').write('\n'.join(log())); return 1 if ruins else 0
