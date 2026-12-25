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
INSTR="""(()=>{ const L=window.__lin=[], t0=performance.now(), T=()=>Math.round(performance.now()-t0), pilha=()=>(new Error().stack||'').split('\\n').slice(2,5).map(x=>x.trim().replace(/https?:\\S*\\//,'').slice(0,60)).join(' < ');
  const f=UI.folha, x=UI.fechaFolha, c=UI._confereFolha; UI.folha=function(t){ L.push(T()+' abre '+t); return f.apply(this,arguments); }; UI.fechaFolha=function(){ const on=document.getElementById('folha').classList.contains('on'); if(on) L.push(T()+' FECHA '+(document.getElementById('folha-titulo')||{}).textContent+' | '+pilha()); return x.apply(this,arguments); };
  let n=0; const q=()=>{ n++; requestAnimationFrame(q); }; requestAnimationFrame(q);
  setInterval(()=>{ const el=document.getElementById('folha'); if(el.classList.contains('on')){ const r=el.getBoundingClientRect(); L.push(T()+' topo '+Math.round(r.top)+'/'+innerHeight+' anim '+el.getAnimations().length+' quadros '+n); } },200);
  return 1; })()"""
CONSERTO="""(()=>{ UI._confereFolha=function(tentativa, esperas){ clearTimeout(UI._confT); UI._confT=setTimeout(()=>{ const f=$('#folha'); if(!f || !f.classList.contains('on')) return; if(ARRASTAFOLHA.g){ UI._confereFolha(tentativa); return; }
  const vv=window.visualViewport, fundo=(vv && !PRESO.sinal())? vv.height+vv.offsetTop : window.innerHeight, r=f.getBoundingClientRect(); if(r.height>0 && r.top<fundo-60) return;
  if((esperas||0)<8 && f.getAnimations && f.getAnimations().length){ window.__lin.push('ESPEROU'); UI._confereFolha(tentativa,(esperas||0)+1); return; }
  if(!tentativa){ UI._limpaFolha(); UI._confereFolha(1); } else if(!UI._folhaObrigatoria) UI.fechaFolha(); }, tentativa? 450 : 420); }; return 1; })()"""
p=do_zero(); p.js(INSTR); IMAGEM=='35' and p.js(CONSERTO); entra(p,'saude')
print('  folha 1:',p.js('__lin.splice(0).join(" ; ")')); toca('Conexão Saúde',10); time.sleep(1); confere('Conexao Saude marcada',json.loads(p.js(LINHAS))[3]=='Conexão Saúde: Ligado',p.js(LINHAS)); p.js('__lin.length=0; 1'); toca('^Ativar$',10); q=perguntas(SIM,'saude-2'); print('  perguntas:',q)
ok=espera(lambda:p.js(FOLHA)=='Conexão Saúde',8); print('  folha 2:',p.js('__lin.splice(0).filter(x=>!/^\\d+ topo -?\\d+.* anim 0/.test(x) || Math.random()<.15).join(" ; ")')[:3800]); confere('depois dos avisos, a explicacao da Conexao Saude'+(' (com o conserto)' if IMAGEM=='35' else ' (sem conserto)'),ok,p.js(FOLHA)); foto('saude-3-explica')
sys.exit(fecha())
