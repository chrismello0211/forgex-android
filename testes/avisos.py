"""Como a permissao de avisos do app (Android 13+) e a do site (Notification.permission) conversam, em cada Chrome.
Instalacao nova, sem nada liberado: o que o site ve antes, durante e depois da pergunta do Android."""
import glob, json, sys, time
from aparelho import *
print('Android',API,'| Chrome',(re.search(r'versionName=(\S+)',sh('dumpsys','package','com.android.chrome')) or ['','?'])[1],flush=True)
APK=glob.glob('pacote/**/apk/emulador/*.apk',recursive=True) or glob.glob('**/emulador/*.apk',recursive=True); print(APK[:1])
acende(); sh('wm','dismiss-keyguard')
MSG="EV.filter(e=>e.msg).map(e=>JSON.parse(e.msg))"
OUVE="(()=>{ window.__e=[]; const t0=performance.now(), p=n=>__e.push(n+'@'+Math.round(performance.now()-t0)); addEventListener('blur',()=>p('blur')); addEventListener('focus',()=>p('focus')); document.addEventListener('visibilitychange',()=>p('vis-'+document.visibilityState)); return 1; })()"
EST="JSON.stringify({perm:Notification.permission, foco:document.hasFocus(), vis:document.visibilityState, notif:((%s.filter(m=>m.t==='oi').pop()||{}).notif), ois:%s.filter(m=>m.t==='oi').length, ev:window.__e})"%(MSG,MSG)
def abre():
    sh('monkey','-p',PKG,'-c','android.intent.category.LAUNCHER','1'); time.sleep(11); p=Pagina(); p.liga(90); espera(lambda:p.js('PORTAS'),40,1); time.sleep(1.5); return p
def botoes_tela(): return [n.get('text') for n in tela() if n.get('text')][:14]
def rodada(nome,resp):
    print('=====',nome,flush=True)
    adb('uninstall',PKG); adb('install','-r',APK[0]); time.sleep(3); p=abre(); foto(nome+'-1-abriu'); print('  ao abrir       ',p.js(EST)); p.js(OUVE)
    p.js("location.href='intent://pedido/avisos#Intent;scheme=forgex;package=%s;end'"%PKG); time.sleep(3.5); foto(nome+'-2-pergunta'); print('  com a pergunta ',p.js(EST)); print('  tela:',botoes_tela())
    q=acha(resp); 
    if q: sh('input','tap',str(q[0]),str(q[1]))
    time.sleep(2.5); print('  respondeu      ',bool(q),p.js(EST)); foto(nome+'-3-respondeu')
    p.js("Notification.requestPermission().then(x=>{ window.__r=x; })"); time.sleep(4); foto(nome+'-4-site-pede'); print('  site pediu     ',p.js('String(window.__r)'),p.js(EST)); print('  tela:',botoes_tela())
    q=acha(r'^(Permitir|Allow)$')
    if q: print('  >>> segunda pergunta na tela'); sh('input','tap',str(q[0]),str(q[1])); time.sleep(2.5); print('  depois dela    ',p.js('String(window.__r)'),p.js(EST)); foto(nome+'-5-segunda')
    sh('am','force-stop',PKG); sh('am','force-stop','com.android.chrome'); time.sleep(2); p=abre(); print('  abriu de novo  ',p.js(EST)); foto(nome+'-6-de-novo')
rodada('permitiu',r'^(Permitir|Allow)$'); rodada('recusou',r"^(Não permitir|Don.t allow|Don’t allow)$")
print('=====','so o site pede',flush=True); adb('uninstall',PKG); adb('install','-r',APK[0]); time.sleep(3); p=abre(); p.js(OUVE); p.js("Notification.requestPermission().then(x=>{ window.__r=x; })"); time.sleep(5); foto('site-1'); print('  site pediu     ',p.js('String(window.__r)'),p.js(EST)); print('  tela:',botoes_tela())
q=acha(r'^(Permitir|Allow)$'); q and sh('input','tap',str(q[0]),str(q[1])); time.sleep(3); print('  respondeu      ',bool(q),p.js('String(window.__r)'),p.js(EST)); foto('site-2')
confere('terminou',True); sys.exit(fecha())
