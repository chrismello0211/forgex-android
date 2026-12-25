"""Ponta a ponta: o site de verdade, o app de verdade e a Conexao Saude do Android, do jeito que a pessoa usa.
O "testador" faz o papel da balanca e do relogio."""
import json, sys, time
from aparelho import *
from outro_app import *
print('Android',API,'| Chrome',(re.search(r'versionName=(\S+)',sh('dumpsys','package','com.android.chrome')) or ['','?'])[1],flush=True)
sh('pm','grant',PKG,'android.permission.POST_NOTIFICATIONS'); acende(); sh('wm','dismiss-keyguard'); concede(); AG=int(time.time()*1000)
print('  balanca:',outro(faz='peso',em=AG-26*3600_000,kg=80.4,pct=18.2)); print('  relogio:',outro(faz='treino',ini=AG-190*60_000,fim=AG-110*60_000,ka=400,kt=520))
adb('logcat','-c'); sh('monkey','-p',PKG,'-c','android.intent.category.LAUNCHER','1'); time.sleep(10)
p=Pagina(); confere('abriu o site no Chrome',p.liga(90))
if not p.ws: foto('00-erro'); sys.exit(fecha())
time.sleep(6); print('  treinos de exemplo:',p.js(open('testes/semente.js').read()))
p.js('setTimeout(()=>location.reload(),50)'); time.sleep(7); p=Pagina(); p.liga(30)
confere('a ponte ligou, e o app diz que tem a Conexao Saude',espera(lambda:p.js("NATIVO.on() && SAUDE.st==='ok'"),25,1),p.js('JSON.stringify(NATIVO.info)'))
if not p.js('NATIVO.on()'): print('\n'.join(log('ForgeXPonte'))); sys.exit(fecha())
CLICA="(q=>{ const b=[...document.querySelectorAll(q[0])].find(x=>new RegExp(q[1]).test(x.textContent)); b.scrollIntoView({block:'center'}); b.click(); return 1; })(%s)"
def clica(sel,txt): p.js(CLICA%json.dumps([sel,txt])); time.sleep(1.2)
# ---- ligar pelos Ajustes
p.js("UI.vai('config')"); time.sleep(1); p.js("document.querySelector('#cfg-saude').scrollIntoView({block:'center'})"); time.sleep(1); foto('01-ajustes'); confere('Ajustes: Conexao Saude desligada',p.js("document.querySelector('#cfg-saude .chip').textContent")=='Ligar')
clica('#cfg-saude','.'); foto('02-explica'); clica('#folha .btn-p','Continuar'); time.sleep(5); foto('02c-permissao')
libera_tudo(); p=Pagina(); p.liga(30)
confere('liberou: o site liga na hora',espera(lambda:p.js('SAUDE.ligada()'),15,1),p.js('JSON.stringify([SAUDE.st,SAUDE.p,SAUDE.l().on])')); time.sleep(3); foto('05-ligada')
# ---- a balanca
confere('o peso e a gordura da balanca entraram nas Medicoes',espera(lambda:p.js("Object.values(S.medidas).some(x=>x.peso===80.4 && x.gordura===18.2 && /^hc-/.test(x.id))"),15,1),p.js('JSON.stringify(S.medidas)'))
p.js("UI.vai('medidas')"); time.sleep(2); foto('06-medicoes')
# ---- um treino terminado: vai pra Conexao Saude, e o detalhe mostra o relogio
ini=AG-180*60_000; fim=AG-120*60_000
p.js("(()=>{ const m=Object.values(S.treinos)[0]; S.treinos.e2e=Object.assign(JSON.parse(JSON.stringify(m)),{id:'e2e',titulo:'Peito e tríceps',inicio:%d,fim:%d,volume:2560,atualizado:Date.now()}); salva('treinos'); })()"%(ini,fim))
confere('o app confirmou o treino',espera(lambda:p.js("!!(SAUDE.l().env||{})['t:e2e']"),15,1),p.js('JSON.stringify(SAUDE.l().env)'))
p.js("UI.vai('treinoDet',{id:'e2e'})"); t=espera(lambda:p.js("(document.querySelector('#sd-cartao')||{}).innerText"),15,1); time.sleep(1.5); foto('07-treino')
confere('detalhe do treino: batimentos e calorias do relogio',t and 'bpm' in t and '300 kcal' in t,t)
d=json.loads(outro(faz='le',desde=AG-30*864e5) or '{}'); ts=[x for x in d.get('treinos',[]) if x['de']==PKG]
confere('outro app ve o treino, com o nome e o resumo',any(x['tit']=='Peito e tríceps' and x['ini']==ini and x['fim']==fim and 'exercício' in (x['nota'] or '') for x in ts),ts[:3])
confere('...e nenhum treino antigo foi mandado sem pedir',all(x['fim']>AG-60*3600_000 for x in ts),[x['ini'] for x in ts])
p=Pagina(); p.liga(30); p.js("(()=>{ const x=S.treinos.e2e; x.apagado=true; x.atualizado=Date.now(); salva('treinos'); })()"); espera(lambda:p.js("!(SAUDE.l().env||{})['t:e2e']"),15,1)
d=json.loads(outro(faz='le',desde=AG-30*864e5) or '{}'); confere('apagou no ForgeX: some de la',not any(x['ini']==ini for x in d.get('treinos',[])))
# ---- fechar e abrir de novo: continua ligada
sh('am','force-stop',PKG); sh('am','force-stop','com.android.chrome'); time.sleep(2); sh('monkey','-p',PKG,'-c','android.intent.category.LAUNCHER','1'); time.sleep(10); p=Pagina(); p.liga(60)
confere('abriu de novo: continua ligada',espera(lambda:p.js('SAUDE.ligada()'),25,1),p.js('JSON.stringify([SAUDE.st,SAUDE.p])'))
p.js("UI.vai('config')"); time.sleep(1); clica('#cfg-saude','.'); foto('08-situacao'); clica('#folha .btn','Desligar'); time.sleep(3)
sh('am','force-stop',PKG); de_pe=lambda:re.findall(r'health\.(\w+): granted=true',sh('dumpsys','package',PKG)); confere('desligou: nenhuma permissao fica de pe',espera(lambda:not de_pe(),30,2),de_pe())
print('\n'.join(log('ForgeXSaude')[-15:])); sys.exit(fecha())
