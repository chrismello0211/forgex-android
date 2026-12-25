"""O "testador": outro app de saude, que faz o papel da balanca e do relogio. E a tela de permissao da Conexao Saude."""
import base64, json, time
from aparelho import *
OUTRO='io.github.chrismello0211.testador'
def concede():
    for x in ('WRITE_WEIGHT','WRITE_BODY_FAT','WRITE_HEART_RATE','WRITE_ACTIVE_CALORIES_BURNED','WRITE_TOTAL_CALORIES_BURNED','READ_EXERCISE','READ_WEIGHT','READ_BODY_FAT'):
        r=sh('pm','grant',OUTRO,'android.permission.health.'+x)
        if r.strip(): print('  grant',x,r.strip()[:200])
def outro(**k):
    """Pede ao testador. No primeiro uso a Conexao Saude do emulador as vezes responde com erro passageiro: tenta de novo."""
    for _ in range(3):
        r=_outro(**k)
        if r and not r.startswith('erro'): return r
        print('  (testador)',r[:120]); time.sleep(3)
    return r
def _outro(**k):
    adb('logcat','-c','Testador:*'); j=base64.b64encode(json.dumps(k).encode()).decode()
    sh('am','start','-W','-n',OUTRO+'/.TelaActivity','--es','j',j)
    l=espera(lambda:[x for x in log('Testador') if k['faz']+' ' in x],25,.5,'resposta do testador')
    r=l[-1].split('Testador',1)[1].split(k['faz']+' ',1)[1] if l else ''; time.sleep(1.2)
    return r
def libera_tudo():
    """Na tela do Android: boas-vindas (se tiver), Permitir tudo, Permitir."""
    if toca(r'^(Começar|Get started)$',4): print('  boas-vindas da Conexao Saude'); time.sleep(4); foto('02b-permissao')      # primeira vez, nas versoes mais antigas
    nos=tela()
    if not any(re.search('Permitir|Allow',n.get('text','')) for n in nos):       # nao abriu: o que o Android disse
        for l in adb('logcat','-d','-v','time').splitlines():
            if re.search(r'ForgeXSaude|healthconnect|PedidoActivity|GrantPermission|RequestPermission|PermissionsActivity|permissioncontroller|AndroidRuntime|am_|ANR',l,re.I) and not re.search(r'chromium|cr_',l): print('   >',l[:330])
    print('  tela:',[n.get('text') for n in nos if n.get('text')][:40])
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
