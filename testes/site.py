"""O site de verdade (copia local da versao nova) dentro do app: permissao, serie marcada, tela bloqueada, fim, widget."""
import json, sys, time
from aparelho import *
print('Android',API,'| Chrome',(re.search(r'versionName=(\S+)',sh('dumpsys','package','com.android.chrome')) or ['','?'])[1],flush=True)
MAIS,PULA={'35':((641,695),(813,695)),'36':((641,640),(813,640)),'36.1':((439,824),(601,824)),'37.0':((540,876),(848,876))}.get(IMAGEM,((641,695),(813,695)))
acende(); sh('wm','dismiss-keyguard'); adb('logcat','-c')
sh('monkey','-p',PKG,'-c','android.intent.category.LAUNCHER','1'); time.sleep(10)
p=Pagina(); confere('abriu o site no Chrome',p.liga(90))
if not p.ws: foto('00-erro'); sys.exit(fecha())
time.sleep(6)      # o aviso "Executando no Chrome" some sozinho (tocar nele ja caiu no link dos Termos, que fica embaixo)
print('  treinos de exemplo:',p.js(open('testes/semente.js').read()))
p.js('setTimeout(()=>location.reload(),50)'); time.sleep(7); p=Pagina(); p.liga(30)
confere('a ponte ligou com o site de verdade',espera(lambda:p.js('NATIVO.on() && !!NATIVO.info.app'),25,1),p.js('JSON.stringify(NATIVO.info)')); foto('01-inicio')
if not p.js('NATIVO.on()'):
    print('--- ponte nao ligou:',p.js("JSON.stringify({vis:document.visibilityState,url:location.href,sw:!!navigator.serviceWorker.controller,estado:document.readyState})")); print('\n'.join(log('ForgeXPonte')))
    print('\n'.join(l for l in adb('logcat','-d','-v','time').splitlines() if re.search(r'PostMessage|digital_asset|OriginVerif|am_kill|am_proc_died|ActivityManager.*forgex',l))[-3500:]); sys.exit(fecha())
def nat(): return p.ws and p.js('JSON.stringify({info:NATIVO.info,nat:DESC.nat,fim:DESC.fim,total:DESC.total,tela:UI.telaAtual,ativo:S.ativo&&S.ativo.titulo})')
# ---- permissao (Android 13+): o convite aparece ao comecar o treino
sem=p.js('NATIVO.info.notif===false'); confere('app novo comeca sem permissao de avisos',sem)
p.js("ATIVO.comeca('r1')"); time.sleep(2.5); foto('02-convite')
confere('convite aberto',p.js("document.querySelector('#folha').classList.contains('on')"))
p.js("[...document.querySelectorAll('#folha .btn-p')].find(b=>b.textContent==='Permitir').click()"); time.sleep(3); foto('03-permissao')
nos=tela(); print('  dialogo:',[n.get('text') for n in nos if n.get('text')][:8]); toca(r'^(Permitir|Allow)$',8); time.sleep(2.5)
confere('permitiu: o app avisa o site',espera(lambda:p.js('NATIVO.podeDesc()'),10),nat()); foto('04-treino')
# ---- serie marcada
def marca(i): p.js(f"(()=>{{ const c=[...document.querySelectorAll('.srow .scheck')].filter(x=>x.textContent.indexOf('○')>=0)[{i}]; c.scrollIntoView({{block:'center'}}); c.click(); }})()")
marca(0); n=espera(lambda:notifs().get('4101'),8); confere('marcar a serie pos a contagem na central',n,n and {k:n[k] for k in n if k!='bruto'})
confere('o app confirmou pro site',espera(lambda:p.js('DESC.nat'),5)); time.sleep(1.5); foto('05-serie-marcada')
sh('locksettings','set-pin','1234'); apaga(); time.sleep(2); acende(); time.sleep(2.5); foto('06-bloqueada')
def toque(q): acende(); time.sleep(.8); sh('input','tap',str(q[0]),str(q[1])); time.sleep(1.6)
t0=p.js('DESC.total'); toque(MAIS); foto('07-mais15'); confere('+15 na tela bloqueada mudou o site',espera(lambda:p.js('DESC.total')==t0+15,6),(t0,p.js('DESC.total')))
toque(PULA); confere('pular na tela bloqueada fechou a barra do site',espera(lambda:p.js('DESC.fim')==0,6)); confere('...e a contagem saiu','4101' not in notifs())
# ---- fim com a tela apagada: som e vibracao
p.js("DESC.inicia(16,'Supino',CORE.proximoPasso(S.ativo.ex,0))"); time.sleep(1.5); apaga(); f=espera(lambda:notifs().get('4102'),30,.7)
confere('fim avisou com a tela apagada',f,f and {k:f[k] for k in f if k!='bruto'}); print('  ',log('ForgeXDescanso')[-1:])
c=sh('dumpsys','notification','--noredact'); m=re.search(r"mId='descanso_fim_som_vibra'[^\n]*",c); confere('canal do fim com o som do ForgeX e vibracao',m and 'fim_descanso' not in '' and 'mVibrationEnabled=true' in m[0] and 'android.resource://'+PKG in m[0],m and m[0][:400])
v=[l.strip()[:220] for l in sh('dumpsys','vibrator_manager').splitlines() if 'otification' in l]; print('  vibracao:',v[-2:])      # o formato muda por versao: so informa
acende(); time.sleep(2.5); foto('08-fim')
sh('input','keyevent','82'); time.sleep(1); sh('input','text','1234'); sh('input','keyevent','66'); time.sleep(3); sh('locksettings','clear','--old','1234'); foto('09-voltou')
confere('de volta: barra fechada e sem aviso sobrando',espera(lambda:p.js('DESC.fim')==0 and '4102' not in notifs(),8),nat())
# ---- abriu os Termos (outra aba, por cima) no meio do descanso e voltou
p.js("DESC.inicia(80,'Supino',CORE.proximoPasso(S.ativo.ex,0))"); time.sleep(1.2); p.js("window.open('termos.html','_blank')"); time.sleep(5); foto('09b-termos')
confere('(os Termos abriram por cima)',p.js('document.hidden')); confere('a contagem continua na central','4101' in notifs())
sh('input','keyevent','4'); time.sleep(3.5); foto('09c-voltou-dos-termos')
confere('voltou dos Termos: a ponte liga de novo sozinha',not p.js('document.hidden') and espera(lambda:p.js("(DESC.ajusta(15), true)") and time.sleep(1.2) is None and re.search(r'1M|2M|PT',str((notifs().get('4101') or {}).get('timeout'))) and p.js('DESC.nat'),12),nat())
q0=p.js('Math.round(DESC.fim)'); q1=(notifs().get('4101') or {}).get('quando'); confere('...e o +15 daqui chega na tela bloqueada',q1 and abs(int(q1)-q0)<1500,(q0,q1)); p.js('DESC.para()'); time.sleep(1)
# ---- contagem com outro app na frente
p.js("DESC.inicia(75,'Supino',CORE.proximoPasso(S.ativo.ex,0))"); time.sleep(1.5); sh('input','keyevent','3'); time.sleep(3); foto('10-outro-app')
sh('cmd','statusbar','expand-notifications'); time.sleep(4); foto('11-central'); sh('cmd','statusbar','collapse'); time.sleep(1)
o=p.js('performance.timeOrigin'); sh('monkey','-p',PKG,'-c','android.intent.category.LAUNCHER','1'); time.sleep(3.5)
confere('voltar pelo icone nao recarrega o site',p.js('performance.timeOrigin')==o and p.js('DESC.fim>0'),nat()); p.js('DESC.para()'); time.sleep(1); confere('pular no site tira da central','4101' not in notifs())
# ---- widget
p.js("S.ativo=null; salva('ativo'); UI.vai('config')"); time.sleep(1.2); p.js("document.querySelector('#cfg-android').scrollIntoView({block:'center'})"); time.sleep(.6); foto('12-ajustes')
toca('Widget na tela inicial',10); time.sleep(4); foto('13-pedido-widget')
nos=tela(); print('  dialogo:',[n.get('text') for n in nos if n.get('text')][:12])
ok=toca(r'^(Adicionar à tela inicial|Adicionar automaticamente|Add to home screen|Add automatically|Adicionar)$',8,) ; confere('o Android ofereceu colocar o widget',ok)
time.sleep(4)
def casa():
    # o widget pode ter ido pra segunda pagina da tela inicial
    sh('input','keyevent','3'); time.sleep(2.5)
    if not acha(r'(na semana|Meta batida)'): sh('input','swipe','900','1000','150','1000','250'); time.sleep(1.5)
casa(); foto('14-inicio-widget')
g=sh('dumpsys','appwidget'); confere('widget colocado na tela inicial',re.search(r'SemanaWidget',g.split('Widgets:')[-1] if 'Widgets:' in g else g))
nos=tela(); tx=[n.get('text') for n in nos if n.get('text')]; print('  tela inicial:',tx[:40])
confere('o site soube que o widget entrou',espera(lambda:p.js('NATIVO.info.widget')==1,8),p.js('NATIVO.info.widget'))
confere('widget com a semana, a sequencia e o proximo treino',any('de 3' in t for t in tx) and any('semana' in t for t in tx) and 'Costas e bíceps' in tx,tx[:40])
ok=toca(r'^Começar$',8); time.sleep(5); confere('Comecar do widget abriu o treino certo sem recarregar',ok and p.js('S.ativo&&S.ativo.titulo')=='Costas e bíceps' and p.js('performance.timeOrigin')==o and p.js('UI.telaAtual')=='ativo',nat()); foto('15-comecou')
casa(); foto('16-widget-em-treino'); tx=[n.get('text') for n in tela() if n.get('text')]; confere('widget mostra o treino em andamento','Continuar' in tx,tx[:30])
# ---- site fechado (arrastado dos recentes): Comecar abre do zero na ficha certa
p.js("S.ativo=null; salva('ativo')"); time.sleep(4); print('  antes de fechar:',p.js('NATIVO._wu')[:200]); sh('am','force-stop','com.android.chrome'); time.sleep(2); casa(); print('  tela:',[n.get('text') for n in tela() if n.get('text')][:16])
ok=toca(r'^Começar$',8); time.sleep(10); p=Pagina(); p.liga(40); confere('Comecar com o app fechado abre direto no treino',ok and espera(lambda:p.js('S.ativo&&S.ativo.titulo')=='Costas e bíceps' and p.js('UI.telaAtual')=='ativo',15,1),nat()); foto('17-abriu-no-treino')
confere('a ponte liga nessa abertura tambem',espera(lambda:p.js('NATIVO.on() && !!NATIVO.info.app'),15,1))
# ---- todos os tamanhos e temas do widget
p.ws and p.js("S.ativo=null; salva('ativo')"); time.sleep(3); sh('am','start','-n',PKG+'/io.github.chrismello0211.forgex.QuadroActivity'); time.sleep(3); foto('18-tamanhos')
sh('input','swipe','540','1900','540','700','300'); time.sleep(1.2); foto('19-tamanhos-claro')
print('\n'.join(l for l in adb('logcat','-d').splitlines() if 'FATAL EXCEPTION' in l or ('AndroidRuntime' in l and PKG in l))[:1500])
confere('nenhuma queda do app',not any(PKG in l and 'FATAL' in l for l in adb('logcat','-d','-b','crash').splitlines()))
sys.exit(fecha())
