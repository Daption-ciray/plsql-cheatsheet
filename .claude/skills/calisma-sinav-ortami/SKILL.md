---
name: calisma-sinav-ortami
description: >-
  Kullanıcının PL/SQL çalışma ve sınav ortamını tek seferde açar: cheatsheet sunucusu + Kocaayak
  (yerel Qwen), Docker'daki Oracle, IDE'de SQL notebook'ları. Kullanıcı "çalışma ve sınav ortamı",
  "çalışma ortamı", "sınav ortamı", "ortamı aç", "ortamı hazırla", "bilgisayarımı hazır et" dediğinde
  ya da /calisma-sinav-ortami yazdığında kullan. "Ortamı kapat" ve "ortam açık mı" için de bunu kullan.
---

# Çalışma ve sınav ortamı

Türkçe, kısa cevap ver. Onay sorma: bu sözü söylemesi açma izni demektir. Script macOS içindir.

## Aç

Bu dosyanın yanındaki scripti çalıştır (Bash, timeout 600000):

```bash
"${CLAUDE_SKILL_DIR}/ortam.sh"
```

Script açık olana dokunmaz, sadece eksik olanı başlatır. Sırası: cheatsheet sunucusu ve Kocaayak,
Docker ve Oracle, tarayıcıda http://127.0.0.1:8777, IDE'de notebook klasörü.
Container adı, notebook klasörü ve IDE `ortam.conf` dosyasındadır. Dosya yoksa `ortam.conf.example`
dosyasını göster ve notebook klasörünü sor, kendin tahmin etme.

Sadece bakmak için `ortam.sh durum`. Kapatmak için `ortam.sh kapat`: yalnızca cheatsheet sunucusunu ve
Kocaayak'ı kapatır. Oracle'ı, Docker'ı ve IDE'yi kullanıcı açıkça istemedikçe kapatma.

## Çıktıyı oku

- `TAMAM`: hazır.
- `ATLANDI`: o parça kurulu ya da ayarlı değil. Hata sayma, bir satırla söyle. Kurmak isterse README'yi izle.
- `SORUN`: düzelt ve scripti bir kez daha çalıştır. Oracle açılmıyorsa `docker logs --tail 30 <container>`.
  Container'ı silme ya da yeniden oluşturma: kullanıcının tabloları ve nesneleri onun içinde.
- `EKSIK  Cheatsheet Oracle'a bağlı değil`: şifre Anahtar Zinciri'nde yok. Kullanıcı ya sayfadaki
  bağlantı kutusuna şifresini yazar ya da bir kereliğine kendi terminalinde şunu çalıştırır
  (şifreyi ona sorar, sunucu sonraki açılışlarda kendisi bağlanır):

```bash
security add-generic-password -U -s plsql-cheatsheet -a hr -w
```

Şifreyi sohbette isteme, kendin yazma, IDE'nin kayıtlı bağlantı dosyalarından çıkarmaya çalışma.

## IDE bağlantısı

Oracle SQL Developer eklentisinde notebook'a bağlantı script ile takılamıyor. Her açılışta bir kez elle
seçilir: ilk hücre çalıştırılınca liste çıkar, kayıtlı bağlantı seçilir. Liste çıkmazsa alttaki kırmızı
"No connection attached" yazısına tıklanır. Bunu bir satırla söyle, "bağlandı" deme.

## Cevap

Hazır olanları bir iki satırda söyle, varsa kalan tek adımı yaz. Çalışmayan bir şeyi hazır gibi gösterme.
