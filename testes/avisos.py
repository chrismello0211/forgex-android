"""Como a permissao de avisos do app (Android 13+) e a do site (Notification.permission) conversam, em cada Chrome.
Instalacao nova, sem nada liberado: o que o site ve antes, durante e depois da pergunta do Android."""
import glob, json, sys, time
from aparelho import *
print('Android',API,'| Chrome',(re.search(r'versionName=(\S+)',sh('dumpsys','package','com.android.chrome')) or ['','?'])[1],flush=True)
APK=glob.glob('pacote/**/apk/emulador/*.apk',recursive=True) or glob.glob('**/emulador/*.apk',recursive=True); print(APK[:1])
acende(); sh('wm','dismiss-keyguard')
SIM=r'^(Permitir|Allow)$'; NAO=r"^(Não permitir|Don.t allow|Don’t allow|Bloquear|Block)$"
MSG="EV.filter(e=>e.msg).map(e=>JSON.parse(e.msg))"
OUVE="(()=>{ window.__e=[]; const t0=performance.now(), p=n=>__e.push(n+'@'+Math.round(performance.now()-t0)); addEventListener('blur',()=>p('blur')); addEventListener('focus',()=>p('focus')); document.addEventListener('visibilitychange',()=>p('vis-'+document.visibilityState)); return 1; })()"
EST="JSON.stringify({perm:Notification.permission, foco:document.hasFocus(), vis:document.visibilityState, notif:((%s.filter(m=>m.t==='oi').pop()||{}).notif), ois:%s.filter(m=>m.t==='oi').length, ev:window.__e, r:window.__r})"%(MSG,MSG)
def abre():
    sh('monkey','-p',PKG,'-c','android.intent.category.LAUNCHER','1'); time.sleep(11); p=Pagina(); p.liga(90); espera(lambda:p.js('PORTAS'),40,1); time.sleep(1.5); p.js(OUVE); return p
def nova(nome):
    print('=====',nome,flush=True); adb('uninstall',PKG); adb('install','-r',APK[0]); time.sleep(3); p=abre(); foto(nome+'-1-abriu'); print('  ao abrir       ',p.js(EST)); return p
def textos(): return [n.get('text') for n in tela() if n.get('text')][:14]
def responde(p,resp,nome):
    print('  tela:',textos()); foto(nome+'-pergunta'); q=acha(resp)
    if q: sh('input','tap',str(q[0]),str(q[1]))
    time.sleep(2.5); print('  respondeu      ',bool(q),p.js(EST)); return bool(q)
def app_pede(p,resp,nome):
    p.js("location.href='intent://pedido/avisos#Intent;scheme=forgex;package=%s;end'; 1"%PKG); time.sleep(3.5); print('  com a pergunta ',p.js(EST)); responde(p,resp,nome+'-2-app')
def site_pede(p,resp,nome):
    p.js("(()=>{ window.__r='esperando'; const t=performance.now(); Notification.requestPermission().then(x=>{ window.__r=x+'@'+Math.round(performance.now()-t); }, e=>{ window.__r='erro '+e; }); return 1; })()"); time.sleep(4.5)
    print('  site pediu     ',p.js(EST)); r=p.js('window.__r')
    if r=='esperando': responde(p,resp,nome+'-3-site')
    else: print('  >>> sem outra pergunta'); foto(nome+'-3-site')
    time.sleep(3); print('  fim            ',p.js(EST))
def de_novo(nome):
    sh('am','force-stop',PKG); sh('am','force-stop','com.android.chrome'); time.sleep(2); p=abre(); print('  abriu de novo  ',p.js(EST)); foto(nome+'-4-de-novo'); return p
def tenta(f):
    try: f()
    except Exception as e: print('  ERRO',repr(e)[:300],flush=True)
def um():
    p=nova('app-sim'); app_pede(p,SIM,'app-sim'); site_pede(p,SIM,'app-sim'); de_novo('app-sim')
def dois():
    p=nova('app-nao'); app_pede(p,NAO,'app-nao'); site_pede(p,NAO,'app-nao'); de_novo('app-nao')
def tres():
    p=nova('site-sim'); site_pede(p,SIM,'site-sim'); de_novo('site-sim')
def quatro():
    p=nova('site-nao'); site_pede(p,NAO,'site-nao'); p=de_novo('site-nao'); site_pede(p,SIM,'site-nao2')
def cinco():
    p=nova('app-sim-e-fecha'); app_pede(p,SIM,'app-sim-e-fecha'); p=de_novo('app-sim-e-fecha'); site_pede(p,SIM,'app-sim-e-fecha')
for f in ([tres,quatro] if API<33 else [um,tres,quatro,cinco,dois]): tenta(f)
confere('terminou',True); sys.exit(fecha())
