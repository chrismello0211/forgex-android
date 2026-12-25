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
# ---- permite
p=do_zero(); entra(p,'sim'); confere('achou o botao Ativar',toca('^Ativar$',10)); q=perguntas(SIM,'sim-pergunta'); print('  perguntas:',q); e=json.loads(p.js(EST)); foto('sim-9-depois')
confere('permitiu: notificacoes, resumo e descanso ligados; lembrete nao',e['perm']=='granted' and e['push'].get('on') and e['desc'] and e['resumo'] and not e['lembrete'],e)
confere('uma pergunta so' if API>=37 else '(Chrome antigo: %d perguntas)'%len(q),len(q)==1 if API>=37 else len(q)<=3,q)
p.js("DESC.inicia(40,'Supino',null)"); confere('o descanso ja vai pra tela bloqueada, sem outra pergunta',espera(lambda:notifs().get('4101'),8)); p.js('DESC.para()')
sh('input','keyevent','3'); time.sleep(15)     # saiu do app antes: o Chrome grava o que o site guardou uns 4 s depois, e matar ele antes disso perde
sh('am','force-stop',PKG); sh('am','force-stop','com.android.chrome'); time.sleep(2); p=abre(); time.sleep(6); e=json.loads(p.js(EST)); foto('sim-10-de-novo')
confere('abriu de novo: nao pergunta mais, e tudo continua ligado',p.js(FOLHA)=='' and e['perm']=='granted' and e['tela']=='inicio' and e['push'].get('on') and e['resumo'] and e['desc'],(p.js(FOLHA),e))
# ---- recusa
p=do_zero(); entra(p,'nao'); toca('^Ativar$',10); time.sleep(3.2); print('  tela:',textos()); foto('nao-1-pergunta'); a=acha(NAO); confere('recusou a pergunta do Android',a); a and sh('input','tap',str(a[0]),str(a[1])); time.sleep(3.2); e=json.loads(p.js(EST)); foto('nao-2-depois'); nos=textos()
confere('recusou: o ForgeX percebe, explica e nao faz outra pergunta','Sem a permissão' in e['toast'] and not e['push'].get('on') and not acha(r'(quer enviar|wants to send|Permitir que|Allow .* to send)'),(e,nos))
p.js("UI.vai('config')"); time.sleep(1.5); p.js("(()=>{ const b=[...document.querySelectorAll('#main .menu-op')].find(b=>/^Notificações push/.test(b.textContent)); b.scrollIntoView({block:'center'}); return 1; })()"); time.sleep(1); foto('nao-3-ajustes'); toca('^Notificações push',10); q=perguntas(SIM,'nao-4-de-novo'); p.js(SIMULA); print('  em Ajustes:',q); time.sleep(1); e=json.loads(p.js(EST)); foto('nao-5-fim'); confere('mudou de ideia em Ajustes: pergunta de novo e liga',e['notif'] and e['perm']=='granted' and e['push'].get('on'),(q,e))
# ---- escolheu tambem a Conexao Saude: a explicacao dela vem depois dos avisos, e so entao o Android pergunta
p=do_zero(); entra(p,'saude')
if 'Conexão Saúde: Desligado' in p.js(LINHAS):
    toca('Conexão Saúde',10); time.sleep(1); foto('saude-1-escolheu'); confere('Conexao Saude marcada',json.loads(p.js(LINHAS))[3]=='Conexão Saúde: Ligado',p.js(LINHAS)); toca('^Ativar$',10); q=perguntas(SIM,'saude-2'); print('  perguntas:',q)
    confere('depois dos avisos, a explicacao da Conexao Saude',espera(lambda:p.js(FOLHA)=='Conexão Saúde',8),p.js(FOLHA)); time.sleep(1); foto('saude-3-explica'); toca('^Continuar$',10); time.sleep(6); foto('saude-4-android'); print('  tela:',textos()); confere('...e a tela de permissao do Android abriu',not p.js('document.hasFocus()'),p.js(FOLHA))
else: print('  (sem Conexao Saude neste aparelho)',p.js(LINHAS))
sys.exit(fecha())
