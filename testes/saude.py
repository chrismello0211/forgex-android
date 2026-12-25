"""Saude do Android (Health Connect), com a pagina minima: permissao na tela do sistema, gravar, atualizar, apagar, e ler o
que outro app gravou. O "testador" faz o papel da balanca e do relogio."""
import base64, json, sys, time
from aparelho import *
OUTRO='io.github.chrismello0211.testador'
print('Android',API,'| Chrome',(re.search(r'versionName=(\S+)',sh('dumpsys','package','com.android.chrome')) or ['','?'])[1],flush=True)
sh('pm','grant',PKG,'android.permission.POST_NOTIFICATIONS'); acende(); sh('wm','dismiss-keyguard')
for x in ('WRITE_WEIGHT','WRITE_BODY_FAT','WRITE_HEART_RATE','WRITE_ACTIVE_CALORIES_BURNED','WRITE_TOTAL_CALORIES_BURNED','READ_EXERCISE','READ_WEIGHT','READ_BODY_FAT'):
    r=sh('pm','grant',OUTRO,'android.permission.health.'+x)
    if r.strip(): print('  grant',x,r.strip()[:200])
AG=int(time.time()*1000)
def outro(**k):
    adb('logcat','-c','Testador:*'); j=base64.b64encode(json.dumps(k).encode()).decode()
    sh('am','start','-W','-n',OUTRO+'/.TelaActivity','--es','j',j)
    l=espera(lambda:[x for x in log('Testador') if k['faz']+' ' in x],25,.5,'resposta do testador')
    r=l[-1].split('Testador',1)[1].split(k['faz']+' ',1)[1] if l else ''; time.sleep(1.2)
    return r
print('  balanca:',outro(faz='peso',em=AG-26*3600_000,kg=80.4,pct=18.2)); print('  relogio:',outro(faz='treino',ini=AG-200*60_000,fim=AG-80*60_000,ka=620,kt=804),outro(faz='hora',ini=AG-6*3600_000,fim=AG,ka=2400))
adb('logcat','-c')
sh('monkey','-p',PKG,'-c','android.intent.category.LAUNCHER','1'); time.sleep(12); foto('01-abriu')
p=Pagina(); confere('abriu o site no Chrome',p.liga(90))
if not p.ws: print('\n'.join(log('')[-100:])); sys.exit(fecha())
confere('canal aberto',espera(lambda:p.js('PORTAS'),40,1))
MSG="EV.filter(e=>e.msg).map(e=>JSON.parse(e.msg))"
oi=espera(lambda:p.js(MSG+".filter(m=>m.t==='oi').pop()"),8); confere('o app conta que o aparelho tem a Saude',oi and oi.get('saude')=='ok',oi)
def pergunta(o,t=15):
    pergunta.n=getattr(pergunta,'n',100)+1; o=dict(o,id=pergunta.n)
    p.js('manda(%s)'%json.dumps(o)); return espera(lambda:p.js(MSG+".find(m=>m.id===%d)"%o['id']),t,.4,o['t'])
def situacao():
    n=p.js(MSG+".filter(m=>m.t==='saude').length"); p.js("manda({t:'saude?'})")
    return espera(lambda:p.js("(()=>{const l=%s.filter(m=>m.t==='saude');return l.length>%d? l.pop() : null})()"%(MSG,n)),10)
s=situacao(); confere('antes: nada liberado',s and s['st']=='ok' and not any(s['p'].values()),s)
r=pergunta({'t':'saude-m','desde':AG-7*864e5}); confere('sem permissao: nao le e nao quebra',r and 'p' not in r and 'g' not in r,r)
r=pergunta({'t':'saude-g','lote':[{'k':'p','id':'x0','v':1,'em':AG-1000,'n':70}]}); confere('sem permissao: nao grava, e avisa',r and r.get('erro')=='perm',r)
# ---- a tela de permissao do proprio Android, aberta pelo site
n0=p.js(MSG+".filter(m=>m.t==='saude').length")
p.js("location.href='intent://pedido/saude#Intent;scheme=forgex;package=%s;end'"%PKG); time.sleep(6); foto('02-permissao')
if toca(r'^(Começar|Get started)$',4): print('  boas-vindas da Conexao Saude'); time.sleep(4); foto('02b-permissao')      # primeira vez, nas versoes mais antigas
nos=tela(); print('  tela:',[n.get('text') for n in nos if n.get('text')][:40])
def liga_tudo():
    # "Permitir tudo" e' uma chave no alto da lista
    q=acha(r'^(Permitir (tudo|todos)|Allow all)',tela())
    if q: sh('input','tap',str(q[0]),str(q[1])); time.sleep(1.5); return True
    return False
confere('tela do Android com os pedidos do ForgeX',any(re.search('ForgeX',n.get('text','')) for n in nos)); confere('chave de permitir tudo',espera(liga_tudo,15,1)); time.sleep(1); foto('03-tudo')
def confirma():
    bs=[n for n in tela() if re.fullmatch(r'(Permitir|Allow)',n.get('text',''),re.I)]
    if not bs: return False
    a=list(map(int,re.findall(r'\d+',bs[-1]['bounds']))); sh('input','tap',str((a[0]+a[2])//2),str((a[1]+a[3])//2)); return True
confere('botao de confirmar',espera(confirma,10,1)); time.sleep(4); foto('04-voltou')
s=espera(lambda:p.js("(()=>{const l=%s.filter(m=>m.t==='saude');return l.length>%d? l.pop() : null})()"%(MSG,n0)),12); confere('o site soube na hora o que foi liberado',s and all(s['p'].values()),s)
if not (s and all(s['p'].values())):
    print('  concede pelo adb pra seguir');
    for x in ('WRITE_EXERCISE','WRITE_WEIGHT','WRITE_BODY_FAT','READ_WEIGHT','READ_BODY_FAT','READ_HEART_RATE','READ_ACTIVE_CALORIES_BURNED','READ_TOTAL_CALORIES_BURNED'): sh('pm','grant',PKG,'android.permission.health.'+x)
    if not acha('gina de teste'): sh('input','keyevent','4'); time.sleep(2)
# ---- ler o que outro app gravou (o ForgeX esta na tela, mas quem desenha e' o Chrome: o Android precisa aceitar isso)
r=pergunta({'t':'saude-m','desde':AG-7*864e5}); confere('le o peso e a gordura da balanca',r and len(r.get('p',[]))==1 and abs(r['p'][0][1]-80.4)<.01 and r['p'][0][2]==OUTRO and len(r.get('g',[]))==1 and abs(r['g'][0][1]-18.2)<.01,r)
r=pergunta({'t':'saude-t','ini':AG-3*3600_000,'fim':AG-2*3600_000}); fc=(r or {}).get('fc') or {}
confere('le batimentos do treino',fc.get('n',0)>100 and 100<=fc.get('min',0)<fc.get('med',0)<fc.get('max',0)<=159 and 30<=len(fc.get('pts',[]))<=41,{k:v for k,v in (r or {}).items() if k!='fc'} and dict(fc,pts=fc.get('pts',[])[:3]))
confere('...e as calorias, com o nome de quem mediu',r and r.get('ka')==310 and r.get('kt')==402 and r.get('de')==[OUTRO],r and {k:r.get(k) for k in ('ka','kt','de')})
r=pergunta({'t':'saude-t','ini':AG-29*3600_000,'fim':AG-28*3600_000}); confere('horario sem relogio nenhum: nao inventa numero',r and 'fc' not in r and 'ka' not in r and 'kt' not in r,r)
# ---- gravar, atualizar e apagar
ini=AG-3*3600_000; fim=AG-2*3600_000
lote=[{'k':'t','id':'T1','v':1,'tit':'Peito e triceps','ini':ini,'fim':fim,'nota':'6 exercicios'},{'k':'p','id':'M1','v':1,'em':AG-60000,'n':81.3},{'k':'g','id':'M1','v':1,'em':AG-60000,'n':17.5},{'k':'t','id':'TORTO','v':1,'tit':'x','ini':fim,'fim':ini}]
r=pergunta({'t':'saude-g','lote':lote}); confere('grava treino, peso e gordura; o registro torto fica de fora sozinho',r and sorted(r.get('ok',[]))==['g:M1','p:M1','t:T1'] and r.get('ruim')==['t:TORTO'],r)
d=json.loads(outro(faz='le',desde=AG-30*864e5) or '{}'); confere('outro app ve o treino do ForgeX',len(d.get('treinos',[]))==1 and d['treinos'][0]['tit']=='Peito e triceps' and d['treinos'][0]['tipo']==70 and d['treinos'][0]['ini']==ini and d['treinos'][0]['de']==PKG,d.get('treinos'))
confere('...e o peso e a gordura',[PKG,81.3] in d.get('pesos',[]) and [PKG,17.5] in d.get('gord',[]),(d.get('pesos'),d.get('gord')))
p=Pagina(); p.liga(30)
r=pergunta({'t':'saude-g','lote':[dict(lote[0],v=2,tit='Peito pesado'),dict(lote[1],v=2,n=81.0)],'apaga':[{'k':'g','id':'M1'},{'k':'g','id':'NUNCA'}]}); confere('manda de novo: atualiza; e apaga um',r and sorted(r.get('ok',[]))==['g:M1','g:NUNCA','p:M1','t:T1'],r)
d=json.loads(outro(faz='le',desde=AG-30*864e5) or '{}'); confere('...sem duplicar',[t['tit'] for t in d.get('treinos',[])]==['Peito pesado'] and [x for x in d.get('pesos',[]) if x[0]==PKG]==[[PKG,81]] and not [x for x in d.get('gord',[]) if x[0]==PKG],d)
p=Pagina(); p.liga(30); r=pergunta({'t':'saude-m','desde':AG-7*864e5}); confere('o que o ForgeX gravou nao volta pra ele',r and len(r.get('p',[]))==1,r)
r=pergunta({'t':'saude-g','apaga':[{'k':'t','id':'T1'},{'k':'p','id':'M1'}]}); d=json.loads(outro(faz='le',desde=AG-30*864e5) or '{}'); confere('apagou aqui, apaga la',not d.get('treinos') and not [x for x in d.get('pesos',[]) if x[0]==PKG],d)
# ---- a explicacao que o Android abre, e os ajustes
print('  ',sh('am','start','-n',PKG+'/.PorQueSaude14','-a','android.intent.action.VIEW_PERMISSION_USAGE','-c','android.intent.category.HEALTH_PERMISSIONS').strip()[-200:]); time.sleep(3); foto('05-por-que'); confere('explicacao do uso, com a politica',acha('Pol.tica de privacidade') and acha('batimentos')); toca('^Fechar$',5); time.sleep(1.5)
p=Pagina(); p.liga(30); p.js("location.href='intent://pedido/saude-ajustes#Intent;scheme=forgex;package=%s;end'"%PKG); time.sleep(4); foto('06-ajustes'); confere('ajustes da Saude, na pagina do ForgeX',any(re.search('ForgeX',n.get('text','')) for n in tela()),[n.get('text') for n in tela() if n.get('text')][:12]); sh('input','keyevent','4'); time.sleep(2)
# ---- desligar
p=Pagina(); p.liga(30); r=pergunta({'t':'saude-sai'}); confere('desligar: devolve as permissoes',r and 'erro' not in r,r)
sh('am','force-stop',PKG); time.sleep(2); g=sh('dumpsys','package',PKG); confere('...e nada fica liberado',not re.search(r'android\.permission\.health\.\w+: granted=true',g),re.findall(r'health\.(\w+): granted=true',g))
print('\n'.join(log('ForgeXSaude')[-25:]))
sys.exit(fecha())
