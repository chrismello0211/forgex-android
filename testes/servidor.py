"""Serve a copia local do site como se fosse o endereco de verdade (https, com certificado de teste)."""
import http.server, json, os, ssl, subprocess, sys
raiz, porta, digital = sys.argv[1], int(sys.argv[2]), sys.argv[3]
if not os.path.exists('/tmp/t.pem'):
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout','/tmp/t.key','-out','/tmp/t.pem','-days','30',
        '-subj','/CN=chrismello0211.github.io','-addext','subjectAltName=DNS:chrismello0211.github.io'],check=True,capture_output=True)
LINKS=[{"relation":["delegate_permission/common.handle_all_urls","delegate_permission/common.use_as_origin"],
        "target":{"namespace":"android_app","package_name":"io.github.chrismello0211.forgex","sha256_cert_fingerprints":[digital]}}]
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=raiz,**k)
    def do_GET(s):
        if s.path.startswith('/.well-known/assetlinks.json'):
            b=json.dumps(LINKS).encode(); s.send_response(200); s.send_header('Content-Type','application/json'); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b); return
        super().do_GET()
    def end_headers(s): s.send_header('Cache-Control','no-cache'); super().end_headers()
    def log_message(s,f,*a): sys.stderr.write('[srv] '+(f%a)+'\n'); sys.stderr.flush()
x=http.server.ThreadingHTTPServer(('0.0.0.0',porta),H)
c=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain('/tmp/t.pem','/tmp/t.key'); x.socket=c.wrap_socket(x.socket,server_side=True); x.serve_forever()
