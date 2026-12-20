# CL-AquaPipe 0–24 SOS Ügyfél Alkalmazás (Telepítő & Megosztó Csomag)

## 1. Hogyan telepítik az ügyfelek a telefonjukra?
- **Android (Chrome):** Megnyitás után `⋮` menü → **Alkalmazás telepítése** / **Hozzáadás a kezdőképernyőhöz**.
- **iPhone (Safari):** Megnyitás után **Megosztás** ikon → **Főképernyőhöz adás**.

## 2. Weboldalba beilleszthető 0–24 SOS Gomb HTML kódja
Cseréld ki a `SAJAT_SOS_LINK` részt az élő Streamlit URL-edre:
```html
<a href="SAJAT_SOS_LINK" target="_blank" style="display:inline-block;background:#0B2545;color:#D4AF37;border:2px solid #D4AF37;padding:14px 24px;border-radius:12px;font-weight:bold;text-decoration:none;font-size:18px;">🚨 0–24 SOS Hibabejelentés & Élő Chat</a>
```
