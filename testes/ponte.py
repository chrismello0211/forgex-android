"""Prova da parte arriscada com uma pagina minima: canal site-app, contagem, botoes, fim com som, processo fechado."""
import json, sys, time
from aparelho import *
print('Android',API,'| Chrome',(re.search(r'versionName=(\S+)',sh('dumpsys','package','com.android.chrome')) or ['','?'])[1],flush=True)
sh('pm','grant',PKG,'android.permission.POST_NOTIFICATIONS'); acende(); sh('wm','dismiss-keyguard')
adb('logcat','-c'); sh('monkey','-p',PKG,'-c','android.intent.category.LAUNCHER','1'); time.sleep(12); foto('01-abriu')
p=Pagina(); confere('abriu o site no Chrome',p.liga(90))
if not p.ws: print('\n'.join(log('')[-200:])); sys.exit(fecha())
v=espera(lambda:p.js('PORTAS'),40,1,'canal'); print(json.dumps(p.js('EV'),ensure_ascii=False)[:1500]); print('\n'.join(log()[-25:]))
confere('canal aberto',v,v); foto('02-canal')
if not v: sys.exit(fecha())
confere('app se apresentou',espera(lambda:p.js('EV.some(e=>e.msg&&JSON.parse(e.msg).t==="oi")'),8))
def desc(seg,id): p.js(f"manda({{t:'desc',id:'{id}',resta:{seg*1000},total:{seg},tit:'Descanso',sub:'Próxima: Supino reto, série 3 de 4 · 80 kg × 8',som:true,vibra:true,m:[['3 de 4','Série'],['80 kg × 8','Próxima']],x:{{a:1}}}})")
desc(95,'r1'); n=espera(lambda:notifs().get('4101'),8); confere('contagem apareceu',n,n and {k:n[k] for k in n if k!='bruto'})
confere('site recebeu a confirmacao',espera(lambda:p.js('EV.some(e=>e.msg&&JSON.parse(e.msg).t==="desc-ok"&&JSON.parse(e.msg).ok)'),6))
sh('cmd','statusbar','expand-notifications'); time.sleep(4); foto('03-central'); sh('cmd','statusbar','collapse'); time.sleep(1)
# tela bloqueada com senha
sh('locksettings','set-pin','1234'); apaga(); time.sleep(2); acende(); time.sleep(2.5); foto('04-bloqueada')
confere('pagina escondida avisou o app',espera(lambda:any('na tela=false' in l for l in log('ForgeXPonte')),5))
# (o relogio andando impede o uiautomator de "ver" a tela: os botoes sao tocados pela posicao)
MAIS,PULA={'35':((641,695),(813,695)),'36':((641,640),(813,640)),'36.1':((439,824),(601,824)),'37.0':((540,876),(848,876))}.get(IMAGEM,((439,751),(601,751)))
def toque(p): acende(); time.sleep(.8); sh('input','tap',str(p[0]),str(p[1])); time.sleep(1.6)
toque(MAIS); foto('05-mais15'); confere('botao +15 na tela bloqueada',espera(lambda:p.js('EV.some(e=>e.msg&&JSON.parse(e.msg).t==="desc"&&JSON.parse(e.msg).e&&JSON.parse(e.msg).e.total===110)'),6))
toque(PULA); foto('06-pulou'); confere('pular na tela bloqueada tira a contagem','4101' not in notifs())
confere('site soube que pulou',p.js('EV.some(e=>e.msg&&(JSON.parse(e.msg).e||{}).estado==="pulado")'))
# fim com a tela apagada
desc(14,'r2'); time.sleep(1); apaga(); f=espera(lambda:notifs().get('4102'),30,.7); confere('fim do descanso avisou com a tela apagada',f,f and {k:f[k] for k in f if k!='bruto'})
print('\n'.join(log('ForgeXDescanso')[-3:])); acende(); time.sleep(2); foto('07-fim')
# desbloqueia, app na tela: nao avisa em dobro
sh('input','keyevent','82'); time.sleep(1); sh('input','text','1234'); sh('input','keyevent','66'); time.sleep(3); foto('08-voltou')
sh('locksettings','clear','--old','1234')
desc(8,'r3'); time.sleep(11); confere('com o app aberto o fim nao toca em dobro',('4102' not in notifs()) and ('4101' not in notifs()),list(notifs()))
# o Android fecha o processo do app no meio do descanso
desc(25,'r4'); time.sleep(1.5); sh('input','keyevent','3'); time.sleep(1); pid=sh('pidof',PKG).strip(); adb('root'); time.sleep(2); sh('kill','-9',pid); time.sleep(2)
confere('contagem continua com o app fechado','4101' in notifs(),pid); f=espera(lambda:notifs().get('4102'),40,.8); confere('fim avisou com o app fechado',f); print('\n'.join(log('ForgeXDescanso')[-3:]))
# volta pro app: a conversa e' refeita
sh('monkey','-p',PKG,'-c','android.intent.category.LAUNCHER','1'); time.sleep(6); foto('09-reaberto'); q=Pagina(); q.liga(30)
antes=q.js('PORTAS'); r=espera(lambda:q.js("(manda({t:'desc?'}),new Promise(r=>setTimeout(()=>r(EV.slice(-3).some(e=>e.msg&&JSON.parse(e.msg).t==='desc')),700)))"),15,1); confere('conversa refeita depois de fechado',r,(antes,q.js('PORTAS'))); print('\n'.join(log('ForgeXPonte')[-12:]))
# recarregou a pagina
q.js('setTimeout(()=>location.reload(),50)'); time.sleep(5); q=Pagina(); q.liga(30); confere('canal volta depois de recarregar',espera(lambda:q.js('PORTAS>0 && EV.some(e=>e.msg&&JSON.parse(e.msg).t==="oi")'),15,1)); print(json.dumps(q.js('EV'),ensure_ascii=False)[:700])
sys.exit(fecha())
