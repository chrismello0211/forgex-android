#!/usr/bin/env bash
# Prepara o emulador e roda os testes. Uso: rodar.sh <api>
cd "$(dirname "$0")/.." || exit 1
# nada fica pendurado: emulador travado vira falha com registro, nao espera sem fim
adb(){ timeout 150 "$ANDROID_HOME/platform-tools/adb" "$@"; local r=$?; [ $r = 124 ] && echo "adb travou: $*"; return $r; }
export IMAGEM="$1" SAIDA="$PWD/saida"
# segunda tentativa: guarda o que a primeira deixou, pra dar pra investigar
[ -f "$SAIDA/logcat.txt" ] && { mv "$SAIDA" "$PWD/antes"; mkdir -p "$SAIDA"; mv "$PWD/antes" "$SAIDA/primeira"; }
mkdir -p "$SAIDA"
APK=$(ls pacote/apk/emulador/*.apk pacote/*.apk 2>/dev/null | head -1)
FERR=$(ls -d "$ANDROID_HOME"/build-tools/* | sort -V | tail -1)
DIG=$("$FERR/apksigner" verify --print-certs "$APK" | grep -i 'SHA-256' | head -1 | sed 's/.*: *//' | tr a-f A-F | sed 's/../&:/g; s/:$//')
echo "apk $APK, digital $DIG"
SITE="${SITE:-testes/mini}"; TESTE="${TESTE:-ponte}"
{ [ "$TESTE" = site ] || [ "${TESTE#primeira}" != "$TESTE" ] || [ "$TESTE" = saude_site ]; } && { rm -rf /tmp/site; git clone -q --depth 1 -b site "https://github.com/$GITHUB_REPOSITORY.git" /tmp/site && SITE=/tmp/site; }
python3 testes/servidor.py "$SITE" 0 "$DIG"          # so gera os certificados
python3 testes/servidor.py "$SITE" 8443 "$DIG" > "$SAIDA/servidor.txt" 2>&1 &
SRV=$!
adb root; sleep 3; adb wait-for-device
# aparelho em portugues e no horario de Brasilia, como o de quem usa
# (no 16.1 reiniciar a interface trava o emulador: la fica em ingles)
[ "$1" != 36.1 ] && { adb shell "setprop persist.sys.locale pt-BR; setprop persist.sys.timezone America/Sao_Paulo; settings put system system_locales pt-BR; setprop ctl.restart zygote"; sleep 12
for i in $(seq 1 60); do [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ] && adb shell pm path android >/dev/null 2>&1 && break; sleep 2; done; sleep 10; }
H=$(openssl x509 -inform PEM -subject_hash_old -in /tmp/ca.pem | head -1)
adb shell mkdir -p /data/misc/user/0/cacerts-added; adb push /tmp/ca.pem /data/misc/user/0/cacerts-added/$H.0
adb shell "chown -R system:system /data/misc/user/0/cacerts-added; chmod 755 /data/misc/user/0/cacerts-added; chmod 644 /data/misc/user/0/cacerts-added/$H.0; restorecon -R /data/misc/user/0/cacerts-added"
if [ "$TESTE" = site ] || [ "$TESTE" = avisos ] || [ "${TESTE#primeira}" != "$TESTE" ] || [ "${TESTE#saude}" != "$TESTE" ]; then adb install -r "$APK"; else adb install -r -g "$APK"; fi
[ "${TESTE#saude}" != "$TESTE" ] && adb install -r -g testador-apk/*.apk
# o Chrome do emulador fala so com a copia local: o endereco de verdade cai aqui, e o resto da internet nao existe
echo "chrome --disable-fre --no-default-browser-check --no-first-run --remote-allow-origins=* --host-resolver-rules=\"MAP chrismello0211.github.io 10.0.2.2:8443,MAP * ~NOTFOUND,EXCLUDE 10.0.2.2\"" > /tmp/linha
adb push /tmp/linha /data/local/tmp/chrome-command-line; adb shell chmod 644 /data/local/tmp/chrome-command-line
adb shell am set-debug-app --persistent com.android.chrome
adb shell am force-stop com.android.chrome
adb shell settings put global hide_error_dialogs 1
adb shell settings put global stay_on_while_plugged_in 0
adb shell svc power stayon false
adb shell settings put system screen_off_timeout 600000
sleep 25                                              # o sistema recem-ligado ainda esta se arrumando
# nos primeiros segundos o Android reinicia a tela da Conexao Saude, e um pedido feito ali volta recusado sem ninguem tocar
if [ "${TESTE#saude}" != "$TESTE" ]; then
  for i in $(seq 1 45); do adb logcat -d 2>/dev/null | grep -q "change com.google.android.healthconnect.controller\|Delete local export files completed" && break; sleep 3; done; sleep 20
fi
curl -sk --resolve chrismello0211.github.io:8443:127.0.0.1 https://chrismello0211.github.io:8443/.well-known/assetlinks.json; echo
timeout 1100 python3 testes/"$TESTE".py; R=$?
adb logcat -d -v time > "$SAIDA/logcat.txt" 2>/dev/null; tail -c 3000000 "$SAIDA/logcat.txt" > "$SAIDA/l" && mv "$SAIDA/l" "$SAIDA/logcat.txt"
kill $SRV
exit $R
