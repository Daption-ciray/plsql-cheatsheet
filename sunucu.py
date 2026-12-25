#!/usr/bin/env python3
"""PL/SQL cheatsheet sunucusu. Sadece bu bilgisayardan erişilir (127.0.0.1).

- cheatsheet.html sayfasını verir
- Qwen'i (llama-server) başlatır ve sayfaya bağlar
- Oracle'dan sadece ŞEMA bilgisini okur (tablo, kolon, anahtar, nesne adı)
Şifre hiçbir dosyaya yazılmaz, sunucu kapanınca unutulur.
İstersen şifreyi Mac'in Anahtar Zinciri'ne kendin koyarsın, sunucu açılışta oradan okuyup bağlanır:
  security add-generic-password -U -s plsql-cheatsheet -a hr -w
"""
import atexit, http.client, json, os, re, shutil, signal, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get('CS_PORT', 8777))
LLM_PORT = int(os.environ.get('CS_LLM_PORT', 8778))
MODELS = [os.path.join(HERE, 'model.gguf'), os.path.expanduser(
    '~/Library/Application Support/Antigravity IDE/HR-Local-Completion/model.gguf')]
MODEL = os.environ.get('CS_MODEL') or next((p for p in MODELS if os.path.exists(p)), MODELS[0])
LLAMA = shutil.which('llama-server') or '/opt/homebrew/bin/llama-server'
DOCKER = shutil.which('docker') or '/usr/local/bin/docker'
CONTAINER = os.environ.get('CS_CONTAINER')
KEYCHAIN = os.environ.get('CS_KEYCHAIN', 'plsql-cheatsheet')
db = {'cred': None}
llm = None

SCHEMA_SQL = r"""
SET PAGESIZE 0 LINESIZE 32767 FEEDBACK OFF HEADING OFF TRIMSPOOL ON TAB OFF VERIFY OFF DEFINE OFF LONG 100000
SELECT 'C|'||c.table_name||'|'||c.column_name||'|'||c.data_type||
  CASE WHEN c.data_type LIKE '%CHAR%' THEN '('||c.char_length||')'
       WHEN c.data_type='NUMBER' AND c.data_precision IS NOT NULL
         THEN '('||c.data_precision||CASE WHEN c.data_scale>0 THEN ','||c.data_scale END||')' END||'|'||c.nullable
FROM user_tab_columns c WHERE c.table_name NOT LIKE 'BIN$%' ORDER BY c.table_name, c.column_id;
SELECT 'K|'||k.constraint_type||'|'||k.table_name||'|'||cc.column_name||'|'||
  (SELECT r.table_name FROM user_constraints r WHERE r.constraint_name=k.r_constraint_name)
FROM user_constraints k JOIN user_cons_columns cc ON cc.constraint_name=k.constraint_name
WHERE k.constraint_type IN ('P','R') AND k.table_name NOT LIKE 'BIN$%';
SELECT 'V|'||view_name FROM user_views;
SELECT 'O|'||object_type||'|'||object_name||'|'||status FROM user_objects
WHERE object_type IN ('PROCEDURE','FUNCTION','PACKAGE','TRIGGER','SEQUENCE') ORDER BY object_type, object_name;
SELECT 'A|'||NVL2(package_name,package_name||'.',NULL)||object_name||'|'||NVL(argument_name,'RETURN')||'|'||in_out||'|'||data_type
FROM user_arguments WHERE data_level=0 AND data_type IS NOT NULL ORDER BY package_name, object_name, overload, sequence;
SELECT 'X|'||trigger_name||'|'||table_name||'|'||status FROM user_triggers;
"""


def container():
    if CONTAINER:
        return CONTAINER
    out = subprocess.run([DOCKER, 'ps', '--filter', 'publish=1521', '--format', '{{.Names}}'],
                         capture_output=True, text=True, timeout=10).stdout.split()
    if not out:
        raise RuntimeError('1521 portunda çalışan Oracle container bulunamadı. Docker açık mı?')
    return out[0]


def read_schema(user, password, service):
    if not re.fullmatch(r'[A-Za-z][\w$#]{0,127}', user or ''):
        raise RuntimeError('Kullanıcı adı geçersiz.')
    if not re.fullmatch(r'[\w.$-]{1,128}', service or ''):
        raise RuntimeError('Service adı geçersiz.')
    if not password or re.search(r'["\r\n]', password):
        raise RuntimeError('Şifre boş ya da desteklenmeyen karakter içeriyor.')
    script = ('WHENEVER SQLERROR EXIT 1\nSET DEFINE OFF\n'
              f'CONNECT {user}/"{password}"@//localhost/{service}\n{SCHEMA_SQL}\nEXIT\n')
    # -L: yanlış şifrede tekrar deneme, hesap kilitlenmesin. Şifre komut satırında görünmez.
    p = subprocess.run([DOCKER, 'exec', '-i', container(), 'sqlplus', '-s', '-L', '/nolog'],
                       input=script, capture_output=True, text=True, timeout=25)
    if p.returncode or 'ORA-' in p.stdout:
        m = re.search(r'ORA-\d+[^\n]*', p.stdout + p.stderr)
        msg = m.group(0) if m else (p.stderr.strip()[:200] or 'Bağlanılamadı')
        if 'ORA-01017' in msg:
            msg = 'Kullanıcı adı ya da şifre yanlış.'
        raise RuntimeError(msg)
    return parse_schema(p.stdout, user)


def keychain_cred():
    """Anahtar Zinciri'nde kayıt varsa (kullanıcı, şifre, service), yoksa None."""
    cmd = ['/usr/bin/security', 'find-generic-password', '-s', KEYCHAIN]
    try:
        info = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        user = re.search(r'"acct"<blob>="([^"]+)"', info.stdout)
        if info.returncode or not user:
            return None
        pw = subprocess.run(cmd + ['-w'], capture_output=True, text=True, timeout=20)
        return (user.group(1), pw.stdout.rstrip('\n'), 'FREEPDB1') if pw.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def auto_connect():
    cred = keychain_cred()
    if not cred:
        return
    for _ in range(60):   # Oracle yeni açılıyorsa beş dakikaya kadar bekle
        if db['cred']:
            return
        try:
            read_schema(*cred)
            db['cred'] = db['cred'] or cred
            return
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as e:
            if 'yanlış' in str(e) or 'ORA-28' in str(e):
                return   # yanlış şifreyi tekrar deneme, hesap kilitlenmesin
        time.sleep(5)


def parse_schema(text, user):
    T, views, objs, args, trg = {}, set(), [], {}, {}
    for line in text.splitlines():
        f = line.strip().split('|')
        if f[0] == 'C' and len(f) == 5:
            T.setdefault(f[1], []).append({'n': f[2], 't': f[3], 'nn': f[4] == 'N'})
        elif f[0] == 'K' and len(f) == 5:
            for c in T.get(f[2], []):
                if c['n'] == f[3]:
                    if f[1] == 'P':
                        c['pk'] = True
                    else:
                        c['fk'] = f[4]
        elif f[0] == 'V':
            views.add(f[1])
        elif f[0] == 'O' and len(f) == 4:
            objs.append({'type': f[1], 'n': f[2], 'ok': f[3] == 'VALID'})
        elif f[0] == 'A' and len(f) == 5:
            args.setdefault(f[1], []).append({'n': f[2], 'm': f[3], 't': f[4]})
        elif f[0] == 'X' and len(f) == 4:
            trg[f[1]] = {'on': f[2], 'enabled': f[3] == 'ENABLED'}
    return {'user': user.upper(), 'live': True, 'at': time.strftime('%H:%M'),
            'tables': [{'n': n, 'view': n in views, 'cols': c} for n, c in T.items()],
            'objects': objs, 'args': args, 'triggers': trg}


def start_llm():
    global llm
    if not os.path.exists(MODEL) or not os.path.exists(LLAMA):
        eksik = 'llama-server' if not os.path.exists(LLAMA) else MODEL
        print('Kocaayak kurulu değil, sayfa onsuz çalışacak. Bulunamadı:', eksik)
        return
    # 0: soruyu okur, 1: kod yazar, 2: IDE'deki tamamlama eklentisine açık. -kvu ile üçü aynı belleği paylaşır.
    yardim = subprocess.run([LLAMA, '--help'], capture_output=True, text=True, errors='ignore').stdout
    # Boş yerler silinmesin: silinirse sonraki soru 1 yerine 13 saniye sürüyor.
    yer = ['-np', '3', '-kvu', '--no-cache-idle-slots'] if '--no-cache-idle-slots' in yardim else ['-np', '2']
    log = open(os.devnull, 'w')
    llm = subprocess.Popen([LLAMA, '-m', MODEL, '--host', '127.0.0.1', '--port', str(LLM_PORT), '--offline',
                            '--no-webui', '-c', '14336', *yer, '-t', '4'], stdout=log, stderr=log)


def stop_llm(*_):
    if llm and llm.poll() is None:
        llm.terminate()


def llm_state():
    if not llm or llm.poll() is not None:
        return 'off'
    try:
        c = http.client.HTTPConnection('127.0.0.1', LLM_PORT, timeout=2)
        c.request('GET', '/health')
        return 'ready' if c.getresponse().status == 200 else 'loading'
    except OSError:
        return 'loading'


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'

    def log_message(self, *a):
        pass

    def ok_origin(self):
        good = {f'127.0.0.1:{PORT}', f'localhost:{PORT}'}
        o = self.headers.get('Origin')
        return self.headers.get('Host') in good and (o is None or o.replace('http://', '') in good)

    def send(self, code, body, ctype='application/json; charset=utf-8'):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self.ok_origin():
            return self.send(403, {'error': 'yasak'})
        if self.path in ('/', '/cheatsheet.html'):
            with open(os.path.join(HERE, 'cheatsheet.html'), 'rb') as f:
                return self.send(200, f.read(), 'text/html; charset=utf-8')
        # arkadaşların notları: ayrı sayfa, içerik arkadaslar/ klasöründe (repoda yok)
        yol = self.path.split('?')[0]
        if yol == '/arkadaslar.html' or re.fullmatch(r'/arkadaslar/[a-z0-9-]+\.js', yol):
            dosya = os.path.join(HERE, *yol[1:].split('/'))
            if os.path.isfile(dosya):
                with open(dosya, 'rb') as f:
                    return self.send(200, f.read(), ('text/html' if yol.endswith('html') else 'text/javascript') + '; charset=utf-8')
        if self.path == '/api/status':
            return self.send(200, {'llm': llm_state(), 'db': bool(db['cred'])})
        self.send(404, {'error': 'yok'})

    def do_POST(self):
        if not self.ok_origin() or 'application/json' not in self.headers.get('Content-Type', ''):
            return self.send(403, {'error': 'yasak'})
        raw = self.rfile.read(min(int(self.headers.get('Content-Length', 0)), 2_000_000))
        try:
            if self.path == '/api/db':
                q = json.loads(raw or b'{}')
                cred = (q['user'], q['password'], q.get('service') or 'FREEPDB1') if q.get('user') else db['cred']
                if not cred:
                    return self.send(400, {'error': 'Önce bağlan.'})
                s = read_schema(*cred)
                db['cred'] = cred
                return self.send(200, s)
            if self.path == '/api/llm':
                return self.proxy(raw)
        except subprocess.TimeoutExpired:
            return self.send(504, {'error': 'Oracle 25 saniyede cevap vermedi.'})
        except (RuntimeError, OSError, ValueError, KeyError) as e:
            return self.send(400, {'error': str(e)})
        self.send(404, {'error': 'yok'})

    def proxy(self, raw):
        c = http.client.HTTPConnection('127.0.0.1', LLM_PORT, timeout=180)
        c.request('POST', '/v1/chat/completions', raw, {'Content-Type': 'application/json'})
        r = c.getresponse()
        self.send_response(r.status)
        self.send_header('Content-Type', r.getheader('Content-Type', 'application/json'))
        self.end_headers()
        try:
            while True:
                b = r.read1(4096)
                if not b:
                    break
                self.wfile.write(b)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass   # sayfa isteği iptal etti, Qwen'i de durdur
        finally:
            c.close()


if __name__ == '__main__':
    try:
        srv = ThreadingHTTPServer(('127.0.0.1', PORT), H)
    except OSError:
        print('Cheatsheet zaten açık.')
        sys.exit(0)
    if '--no-llm' not in sys.argv:
        start_llm()
    threading.Thread(target=auto_connect, daemon=True).start()
    atexit.register(stop_llm)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    if hasattr(signal, 'SIGHUP'):   # Windows'ta yok
        signal.signal(signal.SIGHUP, lambda *_: sys.exit(0))
    print(f'Cheatsheet hazır: http://127.0.0.1:{PORT}')
    print('Bu pencereyi kapatma. Bitirmek için Ctrl+C.')
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
