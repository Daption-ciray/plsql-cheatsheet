# PL/SQL kod yaratıkları

İleri Veritabanı Programlama (Oracle PL/SQL) finali için etkileşimli cheatsheet.
179 çözülmüş kod, 280 tanım, 115 hata kodu, metro haritası ve tam listeler.

## Aç

**Sadece sayfa:** `cheatsheet.html` dosyasına çift tıkla. İnternet gerekmez. Yapay zekâ ve canlı veritabanı bu şekilde kapalıdır.

**Hepsi (macOS):** `Baslat.command` dosyasına çift tıkla ya da:

```bash
python3 sunucu.py
```

Sonra `http://127.0.0.1:8777` adresini aç. Sunucu sadece bu bilgisayardan erişilir ve ek Python paketi istemez.

## İsteğe bağlı parçalar

- **Kocaayak:** İngilizce soruyu doğru koda yönlendirir ve soruya uyarlar. `llama-server` (llama.cpp) ve Qwen 2.5 Coder 7B GGUF dosyası gerekir. Model bu repoda yoktur, yolunu `CS_MODEL` ile ver.
- **Oracle:** 1521 portunu yayınlayan bir Docker container'ı gerekir. Sadece şema bilgisi okunur. Kullanıcı ve şifre sayfadan girilir, dosyaya yazılmaz.

| Ayar | Varsayılan |
|---|---|
| `CS_PORT` | 8777 |
| `CS_LLM_PORT` | 8778 |
| `CS_MODEL` | `~/Library/Application Support/Antigravity IDE/HR-Local-Completion/model.gguf` |
| `CS_CONTAINER` | 1521 portundaki container |

Şifreyi her açılışta yazmamak için macOS Anahtar Zinciri'ne ekleyebilirsin (şifreyi kendisi sorar):

```bash
security add-generic-password -U -s plsql-cheatsheet -a hr -w
```

Kocaayak'ın yazdığı kod yanlış olabilir, kullanmadan önce Oracle'da çalıştır.
