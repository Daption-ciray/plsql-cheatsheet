#!/bin/zsh
# Çalışma ve sınav ortamını açar (macOS): cheatsheet + Kocaayak, Docker + Oracle, IDE + SQL notebook.
# Sana özel ayarlar yanındaki ortam.conf dosyasında (örnek: ortam.conf.example).
# Açık olana dokunmaz, sadece eksik olanı başlatır. Tekrar tekrar çalıştırılabilir.
#   ortam.sh          her şeyi aç
#   ortam.sh durum    sadece durumu göster, hiçbir şey başlatma
#   ortam.sh kapat    sadece cheatsheet sunucusunu ve Kocaayak'ı kapat
SKILL=${0:A:h}
[[ -r $SKILL/ortam.conf ]] && source $SKILL/ortam.conf
CHEAT=${CHEAT:-$SKILL/../../..}; CHEAT=${CHEAT:A}
KUTU=${CS_CONTAINER:-${KUTU:-oracle-26ai}}
IDE_APP=${IDE_APP:-Antigravity IDE}
PORT=${CS_PORT:-8777}
URL=http://127.0.0.1:$PORT
ide_cli=(/Applications/$IDE_APP.app/Contents/Resources/app/bin/(antigravity-ide|code)(N))
IDE=$ide_cli[1]
PATH=/usr/local/bin:/opt/homebrew/bin:$PATH
hata=0
ok()  { print -r -- "TAMAM  $*" }
bad() { print -r -- "SORUN  $*"; hata=1 }
yok() { print -r -- "ATLANDI  $*" }

model_var() {
  whence llama-server >/dev/null || return 1
  [[ -n $CS_MODEL ]] && { [[ -e $CS_MODEL ]]; return }
  [[ -e $CHEAT/model.gguf || -e "$HOME/Library/Application Support/Antigravity IDE/HR-Local-Completion/model.gguf" ]]
}

oracle_durum() { docker inspect -f '{{.State.Status}}/{{if .State.Health}}{{.State.Health.Status}}{{end}}' $KUTU 2>/dev/null }
api() { curl -s -m 4 $URL/api/status 2>/dev/null }
sunucu_pid() {
  local p
  for p in $(lsof -nP -t -iTCP:$PORT -sTCP:LISTEN 2>/dev/null); do
    [[ $(ps -o command= -p $p) == *sunucu.py* ]] && print $p
  done
}

durum() {
  local s=$(oracle_durum) a=$(api)
  if ! whence docker >/dev/null; then yok "Docker kurulu değil, Oracle bağlantısı olmayacak"
  elif [[ $s == running/healthy ]]; then ok "Oracle hazır ($KUTU, 1521)"; else bad "Oracle hazır değil: ${s:-Docker kapalı ya da $KUTU adında container yok (README, 3. adım)}"; fi
  if [[ $a != *'"llm"'* ]]; then bad "Cheatsheet sunucusu kapalı"
  else
    ok "Cheatsheet açık: $URL"
    case $a in
      *'"llm": "ready"'*) ok "Kocaayak hazır" ;;
      *'"llm": "loading"'*) bad "Kocaayak hâlâ uyanıyor" ;;
      *) if model_var; then bad "Kocaayak kapalı"; else yok "Kocaayak kurulu değil (README, 2. adım)"; fi ;;
    esac
    if [[ $a == *'"db": true'* ]]; then ok "Cheatsheet Oracle'a bağlı"; else print "EKSIK  Cheatsheet Oracle'a bağlı değil"; fi
  fi
  if [[ -z $NOTEBOOKS ]]; then yok "Notebook klasörü ayarlı değil (ortam.conf)"
  elif pgrep -qf "$IDE_APP.app/Contents/MacOS/"; then ok "$IDE_APP açık. Notebook'ta ilk hücreyi çalıştır, listeden ${BAGLANTI:-bağlantını} seç"
  else bad "$IDE_APP kapalı"; fi
}

if [[ $1 == durum ]]; then durum; exit $hata; fi
if [[ $1 == kapat ]]; then
  p=($(sunucu_pid))
  if (( $#p )); then kill $p && ok "Cheatsheet sunucusu ve Kocaayak kapatıldı"; else ok "Cheatsheet sunucusu zaten kapalı"; fi
  exit 0
fi

# 1) Cheatsheet: Oracle beklenirken Kocaayak uyansın diye önce bu başlar.
if [[ $(api) != *'"llm"'* ]]; then
  if lsof -nP -iTCP:$PORT -sTCP:LISTEN >/dev/null 2>&1; then
    bad "$PORT portunu başka bir program kullanıyor, cheatsheet açılamadı"
  else
    # Yeni oturumda başlar: bu script ya da Claude kapansa da sunucu açık kalır.
    python3 - "$CHEAT" <<'PY'
import subprocess, sys
subprocess.Popen([sys.executable, 'sunucu.py'], cwd=sys.argv[1], start_new_session=True,
                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
PY
  fi
fi

# 2) Docker ve Oracle
if whence docker >/dev/null; then
if ! docker info >/dev/null 2>&1; then
  print "Docker açılıyor..."
  open -ga Docker
  for i in {1..90}; do docker info >/dev/null 2>&1 && break; sleep 2; done
fi
if [[ -n $(oracle_durum) ]]; then
  if [[ $(oracle_durum) != running/* ]]; then print "Oracle başlatılıyor..."; docker start $KUTU >/dev/null; fi
  for i in {1..120}; do [[ $(oracle_durum) == running/healthy ]] && break; sleep 2; done
fi
fi

# 3) Kocaayak uyanana, varsa Oracle bağlantısı kurulana kadar bekle
for i in {1..60}; do [[ $(api) == *'"llm": "loading"'* || -z $(api) ]] || break; sleep 1; done
if security find-generic-password -s plsql-cheatsheet >/dev/null 2>&1; then
  for i in {1..30}; do [[ $(api) == *'"db": true'* ]] && break; sleep 1; done
fi

# 4) Tarayıcı, sonra IDE: en önde IDE kalsın
[[ -z $TARAYICI_ACMA && -n $(api) ]] && open "$URL"
if [[ -n $NOTEBOOKS ]]; then
  if [[ -z $IDE ]]; then bad "$IDE_APP bulunamadı, ortam.conf içindeki IDE_APP satırına bak"
  elif [[ ! -d $NOTEBOOKS ]]; then bad "Notebook klasörü bulunamadı: $NOTEBOOKS"
  else
    [[ -n $NOTEBOOK && ! -e $NOTEBOOK ]] && { bad "Notebook bulunamadı: $NOTEBOOK"; NOTEBOOK= }
    env -u ELECTRON_RUN_AS_NODE "$IDE" "$NOTEBOOKS" ${NOTEBOOK:+"$NOTEBOOK"} >/dev/null 2>&1
    for i in {1..20}; do pgrep -qf "$IDE_APP.app/Contents/MacOS/" && break; sleep 1; done
  fi
fi

durum
exit $hata
