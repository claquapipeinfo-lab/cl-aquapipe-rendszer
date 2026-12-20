import os
import re
import csv
import sqlite3
import pandas as pd
from supabase import create_client

SUPABASE_URL = "https://" + "wveiouzslaqeihyhkcaw.supabase.co"
SUPABASE_KEY = "sb_publishable_yjYJuPNcPYrH2_bYJpheOg_71U67WKZ"
BUCKET_NEV = "cl-aquapipe-fajlok"
DB_FAJL = "cl_aquapipe.db"
NAPTAR_CSV = "munkanaptar.csv"
AJANLAT_CSV = "ajanlatok_crm.csv"

def get_sb():
    return create_client(SUPABASE_URL, SUPABASE_KEY)

def _szam(s):
    d = re.sub(r"[^\d]", "", str(s or "0"))
    return int(d) if d else 0

def felho_szinkronizacio():
    sb = get_sb()
    eredmeny = {"ugyfelek": 0, "ajanlatok": 0, "naptar": 0, "jotallas": 0, "fajlok": 0}

    # 1. ÜGYFELEK & JÓTÁLLÁSOK KÉTIRÁNYÚ SZINKRONJA
    if os.path.exists(DB_FAJL):
        conn = sqlite3.connect(DB_FAJL)
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS ugyfelek (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nev TEXT, cim TEXT, telefon TEXT, email TEXT,
                adoszam TEXT, ingatlan TEXT, megjegyzes TEXT, letrehozva TEXT
            )
        """)
        helyi_sorok = cur.execute(
            "SELECT nev, cim, telefon, email, adoszam, ingatlan, megjegyzes, letrehozva FROM ugyfelek"
        ).fetchall()
        felho_u = sb.table("ugyfelek").select("*").execute().data or []
        felho_kulcsok = {(str(r.get("nev", "")).strip(), str(r.get("cim", "")).strip()) for r in felho_u}

        for s in helyi_sorok:
            kulcs = (str(s[0] or "").strip(), str(s[1] or "").strip())
            if kulcs[0] and kulcs not in felho_kulcsok:
                sb.table("ugyfelek").insert({
                    "nev": s[0], "cim": s[1], "telefon": s[2], "email": s[3],
                    "adoszam": s[4], "ingatlan": s[5], "megjegyzes": s[6], "letrehozva": s[7]
                }).execute()
                eredmeny["ugyfelek"] += 1

        felho_u = sb.table("ugyfelek").select("*").execute().data or []
        helyi_kulcsok = {(str(s[0] or "").strip(), str(s[1] or "").strip()) for s in helyi_sorok}
        for r in felho_u:
            kulcs = (str(r.get("nev", "")).strip(), str(r.get("cim", "")).strip())
            if kulcs[0] and kulcs not in helyi_kulcsok:
                cur.execute(
                    "INSERT INTO ugyfelek (nev, cim, telefon, email, adoszam, ingatlan, megjegyzes, letrehozva) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (r.get("nev", ""), r.get("cim", ""), r.get("telefon", ""), r.get("email", ""),
                     r.get("adoszam", ""), r.get("ingatlan", "Családi ház"), r.get("megjegyzes", ""), r.get("letrehozva", ""))
                )
                eredmeny["ugyfelek"] += 1

        # Jótállások szinkronja
        cur.execute("""
            CREATE TABLE IF NOT EXISTS jotallasok (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ugyfel_id INTEGER, ugyfel_nev TEXT, berendezes TEXT,
                telepites_datum TEXT, garancia_honap INTEGER, lejarat_datum TEXT, megjegyzes TEXT
            )
        """)
        helyi_j = cur.execute("SELECT ugyfel_nev, berendezes, telepites_datum, garancia_honap, lejarat_datum, megjegyzes FROM jotallasok").fetchall()
        felho_j = sb.table("jotallasok").select("*").execute().data or []
        fj_kulcsok = {(str(r.get("ugyfel_nev", "")).strip(), str(r.get("berendezes", "")).strip()) for r in felho_j}
        for j in helyi_j:
            k = (str(j[0] or "").strip(), str(j[1] or "").strip())
            if k[0] and k not in fj_kulcsok:
                sb.table("jotallasok").insert({
                    "ugyfel_nev": j[0], "berendezes": j[1], "telepites_datum": j[2],
                    "garancia_honap": j[3] or 12, "lejarat_datum": j[4], "megjegyzes": j[5] or ""
                }).execute()
                eredmeny["jotallas"] += 1

        felho_j = sb.table("jotallasok").select("*").execute().data or []
        hj_kulcsok = {(str(j[0] or "").strip(), str(j[1] or "").strip()) for j in helyi_j}
        for r in felho_j:
            k = (str(r.get("ugyfel_nev", "")).strip(), str(r.get("berendezes", "")).strip())
            if k[0] and k not in hj_kulcsok:
                cur.execute(
                    "INSERT INTO jotallasok (ugyfel_nev, berendezes, telepites_datum, garancia_honap, lejarat_datum, megjegyzes) VALUES (?, ?, ?, ?, ?, ?)",
                    (r.get("ugyfel_nev", ""), r.get("berendezes", ""), r.get("telepites_datum", ""),
                     r.get("garancia_honap", 12), r.get("lejarat_datum", ""), r.get("megjegyzes", ""))
                )
                eredmeny["jotallas"] += 1

        conn.commit()
        conn.close()

    # 2. ÁRAJÁNLATOK KÉTIRÁNYÚ SZINKRONJA (Törléskövetéssel)
    oszlopok_11 = ["Dátum", "Státusz", "Ügyfél", "Cím", "Telefon", "Email", "Típus", "Munkadíj (HUF)", "Anyagköltség (HUF)", "Végösszeg (HUF)", "Tételek"]
    meglevo_sorok = []
    if os.path.exists(AJANLAT_CSV):
        with open(AJANLAT_CSV, "r", encoding="utf-8-sig") as f:
            for i, sor in enumerate(csv.reader(f, delimiter=";")):
                if i == 0 and sor and sor[0] == "Dátum":
                    continue
                if len(sor) >= 11:
                    meglevo_sorok.append(sor[:11])

    felho_a = sb.table("ajanlatok").select("*").execute().data or []
    # Csak az új helyi PC-s tételeket (amiben nincs [CLA- előtag) töltjük fel
    for sor in meglevo_sorok:
        dat, stat, ugy, cim, veg, tet = sor[0], sor[1], sor[2], sor[3], sor[9], sor[10]
        if "[CLA-" not in tet and ugy and not any(str(x.get("datum")) == dat and str(x.get("ugyfel")) == ugy and _szam(x.get("vegosszeg")) == _szam(veg) for x in felho_a):
            sb.table("ajanlatok").insert({
                "datum": dat, "ugyfel": ugy, "cim": cim,
                "munkadij": _szam(sor[7]), "anyagkoltseg": _szam(sor[8]),
                "vegosszeg": str(_szam(veg)), "statusz": stat, "tetelek": tet[:500]
            }).execute()
            eredmeny["ajanlatok"] += 1

    # A közös felhő aktuális állapotából építjük újra a listát (így a mobilon törölt ajánlatok a PC-ről is eltűnnek)
    felho_a = sb.table("ajanlatok").select("*").order("id", desc=True).execute().data or []
    vegleges_sorok = []
    for r in felho_a:
        dat = str(r.get("datum", ""))
        ugy = str(r.get("ugyfel", "")).strip()
        cim = str(r.get("cim", ""))
        m_szam = _szam(r.get("munkadij", 0))
        a_szam = _szam(r.get("anyagkoltseg", 0))
        veg_szam = _szam(r.get("vegosszeg", 0))
        if m_szam == 0 and a_szam == 0:
            m_szam = veg_szam
        ssz = str(r.get("sorszam") or f"CLA-{r.get('id', '')}")
        stat = str(r.get("statusz", "📝 Kiküldve / Függőben"))
        tet = f"[{ssz}] {r.get('tetelek', '')}"
        if ugy:
            vegleges_sorok.append([
                dat, stat, ugy, cim, "-", "-", f"Mobil ({ssz})",
                str(m_szam), str(a_szam), str(veg_szam), tet
            ])
            eredmeny["ajanlatok"] += 1

    with open(AJANLAT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        iro = csv.writer(f, delimiter=";")
        iro.writerow(oszlopok_11)
        iro.writerows(vegleges_sorok)

    # 3. MUNKANAPTÁR KÉTIRÁNYÚ SZINKRONJA
    felho_n = sb.table("naptar").select("*").execute().data or []
    if os.path.exists(NAPTAR_CSV):
        df_n = pd.read_csv(NAPTAR_CSV, sep=";", encoding="utf-8-sig")
        for _, r in df_n.iterrows():
            dat = str(r.get("Datum", ""))
            ugy = str(r.get("Ugyfel", ""))
            fel = str(r.get("Feladat", ""))
            if ugy and not any(str(x.get("datum")) == dat and str(x.get("ugyfel")) == ugy and str(x.get("feladat")) == fel for x in felho_n):
                sb.table("naptar").insert({
                    "datum": dat, "idosav": str(r.get("Idosav", "")), "ugyfel": ugy,
                    "helyszin": str(r.get("Helyszin", "")), "feladat": fel,
                    "tipus": str(r.get("Tipus", "")), "statusz": str(r.get("Statusz", "")),
                    "nap_zarolva": ("zárolt" in str(r.get("Statusz", "")).lower())
                }).execute()
                eredmeny["naptar"] += 1

    felho_n = sb.table("naptar").select("*").execute().data or []
    if felho_n:
        uj_n = pd.DataFrame([{
            "Datum": r.get("datum", ""), "Idosav": r.get("idosav", ""), "Ugyfel": r.get("ugyfel", ""),
            "Helyszin": r.get("helyszin", ""), "Feladat": r.get("feladat", ""),
            "Tipus": r.get("tipus", ""), "Statusz": "🔴 ZÁROLT NAP" if r.get("nap_zarolva") else r.get("statusz", "")
        } for r in felho_n])
        uj_n.to_csv(NAPTAR_CSV, sep=";", index=False, encoding="utf-8-sig")

    # 4. PDF-EK, FOTÓK LETÖLTÉSE + PC RENDSZERFÁJLOK FELTÖLTÉSE
    for m_felho, m_helyi in [("pdf", "Mentett_PDF_Ajanlatok"), ("fotok", "helyszini_fotok")]:
        os.makedirs(m_helyi, exist_ok=True)
        try:
            lista = sb.storage.from_(BUCKET_NEV).list(m_felho) or []
            for f in lista:
                nev = f.get("name", "")
                if nev and not nev.startswith("."):
                    cel = os.path.join(m_helyi, nev)
                    if not os.path.exists(cel):
                        adat = sb.storage.from_(BUCKET_NEV).download(f"{m_felho}/{nev}")
                        with open(cel, "wb") as fp:
                            fp.write(adat)
                        eredmeny["fajlok"] += 1
        except Exception:
            pass

    for rf in ("vallalkozo_alairas.png", "sajat_munkadijak.csv", "anyaglista.csv"):
        if os.path.exists(rf):
            try:
                with open(rf, "rb") as fp:
                    sb.storage.from_(BUCKET_NEV).upload(f"rendszer/{rf}", fp.read(), {"x-upsert": "true"})
            except Exception:
                pass

    return eredmeny
