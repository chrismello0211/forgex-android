"""A primeira abertura de verdade: instala, entra sem conta, a folha dos avisos aparece sozinha e a pergunta sai uma vez.
O site e' a copia da versao nova; so o cadastro e o registro do aparelho (que precisam da internet) sao simulados."""
import glob, json, sys, time
from aparelho import *
print('Android',API,'| Chrome',(re.search(r'versionName=(\S+)',sh('dumpsys','package','com.android.chrome')) or ['','?'])[1],flush=True)
APK=(glob.glob('pacote/**/apk/emulador/*.apk',recursive=True) or glob.glob('**/emulador/*.apk',recursive=True))[0]
acende(); sh('wm','dismiss-keyguard')
SIM=r'^(Permitir|Allow)$'; NAO=r"^(Não permitir|Don.t allow|Don’t allow)$"
SIMULA="""(()=>{ NET.signup=async()=>{ S.auth={uid:'TESTE',idToken:'x',refreshToken:'x',exp:Date.now()+1e10}; salva('auth'); return S.auth; };
  PUSH.sdk=async()=>({getToken:async()=>'TOK',deleteToken:async()=>true}); NET.putD=async()=>true; return 1; })()"""
EST="JSON.stringify({perm:Notification.permission,notif:NATIVO.info&&NATIVO.info.notif,push:PUSHDEV.get(),desc:NATIVO.podeDesc(),resumo:LEMB.cfg().resumo.on,lembrete:LEMB.cfg().treino.on,tela:UI.telaAtual,toast:document.getElementById('toast').textContent})"
FOLHA="(document.getElementById('folha').classList.contains('on') && document.getElementById('folha-titulo').textContent) || ''"
LINHAS="JSON.stringify([...document.querySelectorAll('#folha .at1-l')].map(l=>l.querySelector('.nov-t').textContent+': '+l.querySelector('.chip').textContent))"
def textos(): return [n.get('text') for n in tela() if n.get('text')][:10]
def abre():
    sh('monkey','-p',PKG,'-c','android.intent.category.LAUNCHER','1'); time.sleep(10); p=Pagina(); p.liga(90); time.sleep(5); return p
def do_zero():
    adb('uninstall',PKG); sh('pm','clear','com.android.chrome'); time.sleep(2); adb('install','-r',APK); time.sleep(3); return abre()
def perguntas(resp,nome):
    """Responde o que aparecer na tela (no maximo 4) e devolve os textos de cada pergunta."""
    q=[]
    for i in range(4):
        time.sleep(3.2); a=acha(resp) or (acha(r'^(Bloquear|Block)$') if resp==NAO else None)
        if not a: break
        q.append((textos() or ['?'])[0]); foto('%s-%d'%(nome,i+1)); sh('input','tap',str(a[0]),str(a[1]))
    time.sleep(1.5); return q
def entra(p,nome):
    foto(nome+'-0-boas-vindas'); confere(nome+': instalou e abriu na tela de boas-vindas, sem perguntar nada',p.js('UI.telaAtual')=='boasVindas' and p.js(FOLHA)=='',(p.js('UI.telaAtual'),p.js(FOLHA)))
    p.js(SIMULA); p.js("(()=>{ document.querySelector('.boas-vindas input').value='Bia'; [...document.querySelectorAll('button')].find(b=>b.textContent==='Começar sem conta').click(); return 1; })()")
    ok=espera(lambda:p.js(FOLHA)=='Ative os avisos',15,.4); time.sleep(1.2); foto(nome+'-0-folha'); confere(nome+': entrou e a folha aparece sozinha',ok,p.js(FOLHA)); confere(nome+': com o descanso na tela bloqueada, e o lembrete de fora',json.loads(p.js(LINHAS))[:3]==['Notificações: Ligado','Resumo semanal: Ligado','Descanso na tela bloqueada: Ligado'],p.js(LINHAS))
DB='/data/data/com.android.chrome/app_chrome/Default/Local\\ Storage/leveldb'
def gravou(k): return sum(int(x) for x in re.findall(r'(?m)^(\d+)\s*$',sh('sh','-c',"'cat %s/* | grep -a -o %s | wc -l'"%(DB,k)))) 
for volta,sai in enumerate(('fica','casa','recentes')):
    p=do_zero(); entra(p,'v%d'%volta); toca('^Ativar$',10); q=perguntas(SIM,'v%d-p'%volta); e=json.loads(p.js(EST)); t0=time.time(); print('=====',sai,'| perguntas',len(q),'| push',e['push'],'| resumo',e['resumo'],flush=True)
    print('   ainda no app:',[(round(time.time()-t0,1),gravou('tg_pushDev'),gravou('tg_perfil'),gravou('tg_ativa1')) for _ in range(3) if not time.sleep(1)],flush=True)
    if sai=='casa': sh('input','keyevent','3')
    if sai=='recentes': sh('input','keyevent','187'); time.sleep(3); sh('input','swipe','540','1200','540','100','250')
    t1=time.time(); quando=None
    for _ in range(45):
        if gravou('tg_pushDev'): quando=round(time.time()-t1,1); break
        time.sleep(1)
    print('   gravou tg_pushDev',quando,'s depois de',sai,flush=True)
    sh('am','force-stop',PKG); sh('am','force-stop','com.android.chrome'); time.sleep(2); p=abre(); time.sleep(4); e=json.loads(p.js(EST)); confere('%s: abriu de novo com tudo ligado'%sai,e['push'].get('on') and e['resumo'] and e['tela']=='inicio' and p.js(FOLHA)=='',(quando,e))
sys.exit(fecha())
