# PL/SQL kod yaratıkları

İleri Veritabanı Programlama (Oracle PL/SQL) finali için etkileşimli cheatsheet.

- 180 çözülmüş kod, adım adım bloklar halinde
- 280 İngilizce tanım, 115 hata kodu, konu listeleri ve metro haritası
- **Kocaayak (sayfadaki kıllı kafa):** İngilizce soruyu yapıştır, doğru koda götürsün ve soruya uyarlasın. Kendi bilgisayarında çalışır, soruların dışarı gitmez.
- **İngiliz anahtarı:** Kendi yazdığın kodu yapıştır, varsa Oracle'ın hatasını da ekle. Sadece yanlış satırları düzeltir ve neyi değiştirdiğini işaretler.
- **Kodda ne değişsin:** Çıkan kodu İngilizce talimatla değiştir, örneğin `Use FIRST and NEXT instead of COUNT`. Altında o koda uygun hazır öneriler de çıkar.
- İstersen kendi Oracle'ına bağlanır ve tablolarını tanır

## Ne kurmam lazım?

Hepsi şart değil. 1. adım tek başına yeter, diğerleri üstüne eklenir.

| Adım | Ne kazandırır | Ne ister |
|---|---|---|
| 1. Sayfa | Kodlar, tanımlar, arama, harita | Hiçbir şey |
| 2. Kocaayak | Soruya göre kod | Python 3, 4,7 GB model, 16 GB RAM önerilir |
| 3. Oracle ve HR | Kodları çalıştırmak, canlı şema | Docker, yaklaşık 13 GB boş yer |
| 4. Claude skill'i | "çalışma ve sınav ortamı" deyince hepsi açılır | macOS, Claude Code |

> Sınavdan önceki gün kur ve bir kez dene. İndirmeler büyük.

## 1. Sayfa

1. Bu sayfada yeşil **Code** düğmesi, **Download ZIP**. Sonra ZIP'i aç. Git kullanıyorsan:

```bash
git clone https://github.com/Daption-ciray/plsql-cheatsheet.git
```

2. `cheatsheet.html` dosyasına çift tıkla. İnternet gerekmez.

## 2. Kocaayak (yapay zekâ)

Aşağıdaki komutları **repo klasörünün içinde** aç: macOS'ta Terminal, Windows'ta PowerShell.

**a) llama.cpp kur**

macOS ([Homebrew](https://brew.sh) gerekir):

```bash
brew install llama.cpp
```

Windows:

```powershell
winget install llama.cpp
```

Kurduktan sonra terminali kapatıp yeniden aç. `llama-server --version` bir sürüm yazıyorsa tamam.

**b) Modeli indir**

Model: [Qwen 2.5 Coder 7B Instruct, Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-GGUF), Apache 2.0 lisanslı, 4,7 GB. Dosya `sunucu.py` ile **aynı klasörde** ve adı tam olarak **`model.gguf`** olmalı.

macOS:

```bash
curl -L -C - -o model.gguf https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-GGUF/resolve/main/qwen2.5-coder-7b-instruct-q4_k_m.gguf
```

Windows:

```powershell
curl.exe -L -C - -o model.gguf https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-GGUF/resolve/main/qwen2.5-coder-7b-instruct-q4_k_m.gguf
```

İndirme yarıda kesilirse aynı komutu tekrar çalıştır, kaldığı yerden devam eder. Tarayıcıdan indirirsen adını sonradan `model.gguf` yap.

**c) Aç**

macOS:

```bash
python3 sunucu.py
```

Windows:

```powershell
py sunucu.py
```

Tarayıcıda **http://127.0.0.1:8777** adresine git. Üstteki Kocaayak logosunun yanındaki nokta uyanırken sarı, **hazır olunca yeşil** olur. Terminali kapatırsan sunucu da kapanır, bitirmek için `Ctrl+C`.

macOS'ta `Baslat.command` dosyasına çift tıklamak da aynı işi yapar.

## 3. Oracle ve HR tabloları

Zaten HR şeması olan bir Oracle container'ın varsa bu adımı atla, 1521 portunu yayınlaması yeter.

> **Dikkat:** HR kurulum scripti var olan `hr` kullanıcısını **siler** ve baştan oluşturur. Sadece yeni kurulumda çalıştır.

**a)** [Docker Desktop](https://www.docker.com/products/docker-desktop/) kur ve aç.

**b)** Oracle'ı başlat. `BirSifre1` yerine kendi yönetici şifreni yaz:

```bash
docker run -d --name oracle-26ai -p 127.0.0.1:1521:1521 -e ORACLE_PWD=BirSifre1 -v oracle_data:/opt/oracle/oradata container-registry.oracle.com/database/free:latest
```

**c)** Hazır olmasını bekle. Bu komutun çıktısında `DATABASE IS READY TO USE!` yazmalı:

```bash
docker logs oracle-26ai
```

**d)** Oracle'ın resmi HR örneğini indir ve container'a kopyala:

```bash
git clone --depth 1 https://github.com/oracle-samples/db-sample-schemas.git
```

```bash
docker cp db-sample-schemas/human_resources oracle-26ai:/tmp/human_resources
```

**e)** Kur:

```bash
docker exec -it -w /tmp/human_resources oracle-26ai sqlplus "system@//localhost/FREEPDB1" "@hr_install.sql"
```

Sırayla sorar:

1. `Enter password`: **b** adımındaki yönetici şifresi
2. `Enter a password for the user HR`: `hr` için yeni bir şifre. Cheatsheet'e bunu yazacaksın
3. `Enter a tablespace for HR`: boş bırak, Enter
4. `Do you want to overwrite the schema`: Enter

Sonda `employees 107 107` satırını görüyorsan tamam. `Cannot create SPOOL file` uyarısı zararsız.

**f)** Cheatsheet'te üstteki **Tablolar ve bağlantı** düğmesine bas: kullanıcı `hr`, şifre 2. sorudaki şifre, service `FREEPDB1`, sonra **Bağlan ve oku**. Üstte "Standart HR" yerine **"HR şeması"** yazınca bağlısın.

Bilgisayarı yeniden başlatınca Oracle kendiliğinden açılmaz:

```bash
docker start oracle-26ai
```

**Şifreyi her seferinde yazmamak için (macOS, isteğe bağlı):** şifreyi Anahtar Zinciri'ne kaydet. Komut şifreyi kendisi sorar, sunucu sonraki açılışlarda kendisi bağlanır.

```bash
security add-generic-password -U -s plsql-cheatsheet -a hr -w
```

## 4. Claude skill'i: "çalışma ve sınav ortamı" (macOS)

[Claude Code](https://code.claude.com/docs) kullanıyorsan tek cümleyle sunucu, Kocaayak, Docker, Oracle, tarayıcı ve SQL notebook'ların açılır.

**a)** Ayar dosyasını oluştur ve içindeki notebook klasörünü, IDE'yi kendine göre değiştir:

```bash
cp .claude/skills/calisma-sinav-ortami/ortam.conf.example .claude/skills/calisma-sinav-ortami/ortam.conf
```

Notebook kullanmıyorsan bu adımı atla, IDE açılmaz, gerisi çalışır.

**b)** Bu klasörde Claude Code'u aç ve **"çalışma ve sınav ortamı"** yaz. "ortam açık mı" durumu söyler, "ortamı kapat" cheatsheet'i ve Kocaayak'ı kapatır.

Skill'i her klasörde kullanmak istersen, repo klasöründeyken:

```bash
mkdir -p ~/.claude/skills && ln -s "$PWD/.claude/skills/calisma-sinav-ortami" ~/.claude/skills/
```

Claude olmadan da çalışır:

```bash
.claude/skills/calisma-sinav-ortami/ortam.sh
```

SQL notebook için VS Code'a ya da Antigravity IDE'ye **Oracle SQL Developer** eklentisini kur. Notebook'ta ilk hücreyi çalıştırınca bağlantını listeden seçersin.

## Sorun çıkarsa

| Belirti | Çözüm |
|---|---|
| Kocaayak logosu gri | Terminaldeki "Bulunamadı" satırına bak: ya `llama-server` kurulu değil ya da `model.gguf` yanlış yerde |
| Kocaayak çok yavaş | RAM dolu. Tarayıcı sekmelerini ve büyük programları kapat |
| "1521 portunda çalışan Oracle container bulunamadı" | Docker'ı aç, `docker start oracle-26ai` |
| "Kullanıcı adı ya da şifre yanlış" | `system` değil `hr` şifresini yaz |
| Sayfa açılmıyor | Sunucu terminali açık mı bak. Adres `http://127.0.0.1:8777`, `https` değil |
| macOS `Baslat.command` dosyasını açmıyor | Terminalden `python3 sunucu.py` çalıştır |
| "Cheatsheet zaten açık" | Sunucu çalışıyor, sadece adresi aç |

## Ayarlar

Hepsi isteğe bağlı ortam değişkenidir.

| Ayar | Varsayılan |
|---|---|
| `CS_PORT` | 8777 |
| `CS_LLM_PORT` | 8778 |
| `CS_MODEL` | `sunucu.py` yanındaki `model.gguf` |
| `CS_CONTAINER` | 1521 portundaki container |

## Bilmen gerekenler

- Kocaayak'ın yazdığı kod **yanlış olabilir**. Kâğıda geçirmeden önce Oracle'da çalıştır, sorudaki maddeleri tek tek say.
- Sunucuya sadece kendi bilgisayarından erişilir. Oracle'dan sadece şema bilgisi okunur, şifre hiçbir dosyaya yazılmaz.
- Kurulum macOS'ta denendi. Windows komutları denenmedi, takılırsan Issues'a yaz.
- Ders notlarından çalışmak için hazırlandı, slaytlar repoda yok. Oracle ile bir ilgisi yoktur.
- Sınavında bilgisayar, not ya da yapay zekâ kullanımı serbest mi, hocana sor.
