"""Androids sem Chrome novo no emulador: a parte nativa sozinha, com o site de mentira mandando os recados."""
import base64, json, sys, time
from aparelho import *
print('Android',API,flush=True); acende(); sh('wm','dismiss-keyguard'); adb('logcat','-c')
def manda(o): return sh('am','broadcast','-a','forgex.teste','-n',PKG+'/io.github.chrismello0211.forgex.TesteReceiver','--es','j',base64.b64encode(json.dumps(o).encode()).decode())
def desc(seg,id): manda(dict(t='desc',id=id,resta=seg*1000,total=seg,tit='Descanso · Supino reto',sub='Série 3 de 4 · 80 kg × 8',av='Supino reto · série 3 de 4 · 80 kg × 8',ex='Supino reto',m=[['3 de 4','Série'],['80 kg','Carga']],som=True,vibra=True))
desc(90,'n1'); n=espera(lambda:notifs().get('4101'),8); confere('contagem apareceu',n,n and {k:n[k] for k in n if k!='bruto'})
sh('cmd','statusbar','expand-notifications'); time.sleep(4); foto('01-central'); sh('cmd','statusbar','collapse'); time.sleep(1)
sh('locksettings','set-pin','1234'); apaga(); time.sleep(2); acende(); time.sleep(2.5); foto('02-bloqueada')
desc(14,'n2'); time.sleep(1); apaga(); f=espera(lambda:notifs().get('4102'),30,.7); confere('fim avisou com a tela apagada',f); print('  ',log('ForgeXDescanso')[-1:]); acende(); time.sleep(2.5); foto('03-fim')
confere('uma vez so (alarme e prazo chegam juntos)',len([l for l in log('ForgeXDescanso') if 'acabou, atraso' in l])==1,log('ForgeXDescanso')[-3:])
sh('locksettings','clear','--old','1234'); sh('wm','dismiss-keyguard')
desc(30,'n3'); time.sleep(1); manda(dict(t='desc-x')); time.sleep(1); confere('cancelar tira tudo','4101' not in notifs() and '4102' not in notifs()); time.sleep(31); confere('...e nada toca depois','4102' not in notifs())
# widget: a semana vira sozinha
def semana(ms): manda(dict(t='semana',ms=ms)); time.sleep(.8); return json.loads(log('ForgeXTeste')[-1].split('semana ',1)[1])
import datetime
hoje=datetime.date.today(); seg=hoje-datetime.timedelta(days=hoje.weekday()); ms=lambda d,h=12: int(datetime.datetime(d.year,d.month,d.day,h).timestamp()*1000)
W=dict(t='widget',sem=str(seg),dias=[1,0,1,1,0,0,0],n=3,meta=3,seq=6,prox=dict(id='r2',tit='Costas e bíceps'),ativo=False,tema='escuro')
manda(W); s=semana(ms(seg+datetime.timedelta(days=4))); confere('mesma semana: 3 dias, 6 semanas',s['feitos']==3 and s['seq']==6 and s['dias']==[1,0,1,1,0,0,0] and s['hoje']==4,s)
s=semana(ms(seg+datetime.timedelta(days=7))); confere('segunda seguinte: zera os dias e mantem a sequencia (meta batida)',s['feitos']==0 and s['seq']==6 and sum(s['dias'])==0 and s['hoje']==0,s)
s=semana(ms(seg+datetime.timedelta(days=15))); confere('duas semanas parado: sequencia zera',s['seq']==0 and s['feitos']==0,s)
W['n']=2; manda(W); s=semana(ms(seg+datetime.timedelta(days=7))); confere('semana sem bater a meta: sequencia zera na virada',s['seq']==0,s)
W['n']=3; manda(W); acende(); sh('wm','dismiss-keyguard'); time.sleep(1); sh('am','start','-n',PKG+'/io.github.chrismello0211.forgex.QuadroActivity'); time.sleep(4); foto('04-tamanhos'); sh('input','swipe','540','1900','540','700','300'); time.sleep(1.2); foto('05-tamanhos-claro')
confere('nenhuma queda do app',not any('FATAL' in l for l in adb('logcat','-d','-b','crash').splitlines()))
sys.exit(fecha())
