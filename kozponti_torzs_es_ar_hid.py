# -*- coding: utf-8 -*-
from datetime import datetime
import json, os, sqlite3
import kozos_motor as km
import kiszallas_kozponti as kk

RAKTAR_DB = os.path.join("Helyi_Adatbazis", "epuletgepeszet_raktar.db")
RK_TABLA = "raktar_tetelek"
RK_OSZLOPOK = ['id', 'hely', 'cikkszam', 'megnevezes', 'fokategoria', 'anyag', 'jeloles', 'meret', 'egyseg', 'keszlet', 'min_keszlet', 'beszerzesi_ar', 'arres_szazalek', 'frissitve', 'gyarto']

def valodi_raktar_457_betolt() -> list:
    eredmeny = []
    if os.path.exists(RAKTAR_DB) and RK_OSZLOPOK:
        try:
            conn = sqlite3.connect(RAKTAR_DB, timeout=15.0)
            conn.row_factory = sqlite3.Row
            rows = conn.execute(f"SELECT * FROM {RK_TABLA}").fetchall()
            conn.close()
            for r in rows:
                d = dict(r)
                eredmeny.append({
                    "id": d.get("id"),
                    "cikkszam": str(d.get("cikkszam") or d.get("kod") or ""),
                    "gyarto": str(d.get("gyarto") or d.get("marka") or ""),
                    "nev": str(d.get("nev") or d.get("megnevezes") or ""),
                    "megnevezes": str(d.get("megnevezes") or d.get("nev") or ""),
                    "fokategoria": str(d.get("fokategoria") or d.get("kategoria") or ""),
                    "meret": str(d.get("meret") or d.get("tipus") or ""),
                    "egyseg": str(d.get("egyseg") or d.get("me") or "db"),
                    "keszlet": float(d.get("keszlet") or d.get("mennyiseg") or d.get("darab") or 0),
                    "beszerzesi_ar": int(km.szam_tisztit(d.get("beszerzesi_ar") or d.get("netto_ar") or 0)),
                    "eladasi_ar": int(km.szam_tisztit(d.get("eladasi_ar") or d.get("brutto_ar") or d.get("ar") or d.get("egysegar") or 0)),
                })
        except Exception:
            pass
    if not eredmeny:
        eredmeny = km.raktar_betolt(km.get_sb()) or []
    return eredmeny

def valodi_raktar_csomag_ment(csomag_nev: str, tetelek_db: int, ossz_ar: int, tetelek_szam: int):
    if os.path.exists(RAKTAR_DB) and RK_OSZLOPOK:
        try:
            conn = sqlite3.connect(RAKTAR_DB, timeout=15.0)
            adat = {}
            for col in RK_OSZLOPOK:
                if col == "id":
                    continue
                elif col in ("cikkszam", "kod"):
                    adat[col] = f"CSOMAG-{datetime.now().strftime('%H%M%S')}"
                elif col in ("gyarto", "marka"):
                    adat[col] = "CL-AquaPipe BOM"
                elif col in ("nev", "megnevezes"):
                    adat[col] = f"[CSOMAG] {csomag_nev}"
                elif col in ("fokategoria", "kategoria"):
                    adat[col] = "Segédanyag Csomag (BOM)"
                elif col in ("meret", "tipus"):
                    adat[col] = f"{tetelek_szam} tétel"
                elif col in ("egyseg", "me"):
                    adat[col] = "csomag"
                elif col in ("keszlet", "mennyiseg", "darab"):
                    adat[col] = int(tetelek_db)
                elif col in ("min_keszlet", "minimum"):
                    adat[col] = 1
                elif col in ("beszerzesi_ar", "netto_ar"):
                    adat[col] = int(ossz_ar * 0.8)
                elif col in ("eladasi_ar", "brutto_ar", "ar", "egysegar"):
                    adat[col] = int(ossz_ar)
            oszl = ", ".join(adat.keys())
            hely = ", ".join(["?"] * len(adat))
            conn.execute(f"INSERT INTO {RK_TABLA} ({oszl}) VALUES ({hely})", list(adat.values()))
            conn.commit()
            conn.close()
        except Exception:
            pass

def kovetkezo_uf_kod(lista: list) -> str:
    max_k = 0
    for u in lista:
        uk = str(u.get("ugyfelkod", "")).strip().upper()
        if uk.startswith("UF-"):
            try:
                sz = int(uk.replace("UF-", ""))
                if sz > max_k:
                    max_k = sz
            except Exception:
                pass
    return f"UF-{max_k + 1:04d}"

def uj_ugyfel_torzsbe_regisztral(ceg_kod: str, nev: str, tel: str, mail: str, cim: str) -> str:
    sb = km.get_sb()
    lista = km.ugyfelek_betolt(sb)
    for u in lista:
        if str(u.get("nev", "")).strip().lower() == nev.strip().lower() and (
            not tel.strip() or str(u.get("telefon", "")).strip() == tel.strip()
        ):
            uk = str(u.get("ugyfelkod", "")).strip().upper()
            if uk.startswith("UF-"):
                return uk
    uj_uf = kovetkezo_uf_kod(lista)
    bontott = kk._szetbont_magyar_cim_6({"cim": cim})
    kh_s = f"{bontott['utca']} {bontott['hazszam']}".strip()
    utca_teljes = ", ".join([x for x in (kh_s, bontott["emelet"], bontott["ajto"]) if x])
    lista.append({
        "id": datetime.now().strftime("%Y%m%d%H%M%S"),
        "ugyfelkod": uj_uf,
        "nev": nev.strip(),
        "irsz": bontott["irsz"],
        "varos": bontott["varos"],
        "kozterulet": bontott["utca"],
        "hazszam": bontott["hazszam"],
        "emelet": bontott["emelet"],
        "ajto": bontott["ajto"],
        "utca": utca_teljes,
        "cim": cim.strip(),
        "telefon": tel.strip(),
        "email": mail.strip(),
        "adoszam": "",
        "megjegyzes": f"Ügyfél App regisztráció ({ceg_kod})",
    })
    km.ugyfelek_ment_lista(sb, lista)
    return uj_uf

def meglavo_uf_ugyfel_ellenoriz(nev: str, uf_kod: str):
    sb = km.get_sb()
    lista = km.ugyfelek_betolt(sb)
    cel_kod = uf_kod.strip().upper()
    if cel_kod.isdigit():
        cel_kod = f"UF-{int(cel_kod):04d}"
    elif cel_kod.startswith("UF-") and cel_kod[3:].isdigit():
        cel_kod = f"UF-{int(cel_kod[3:]):04d}"
    for u in lista:
        uk = str(u.get("ugyfelkod", "")).strip().upper()
        if uk == cel_kod and str(u.get("nev", "")).strip().lower() == nev.strip().lower():
            return {
                "ugyfel_azonosito": uk,
                "nev": str(u.get("nev", "")).strip(),
                "telefon": str(u.get("telefon", "")).strip(),
                "email": str(u.get("email", "")).strip(),
                "cim": str(u.get("cim", "")).strip(),
            }
    return None

def kozponti_arak_es_bom_lekerdez() -> dict:
    sb = km.get_sb()
    profil = km.profil_betolt(sb) or {}
    raktar = valodi_raktar_457_betolt()
    bom_lista = []
    if os.path.exists("cl_aquapipe.db"):
        try:
            conn = sqlite3.connect("cl_aquapipe.db", timeout=30.0)
            for bid, bnev, bkat, btetelek, bleiras in conn.execute(
                "SELECT id, csomag_nev, kategoria, tetelek_json, leiras FROM bom_csomagok ORDER BY id DESC"
            ).fetchall():
                tetelek = json.loads(btetelek) if btetelek else []
                ossz_ar = sum(int(km.szam_tisztit(x.get("ar_ft", 0)) * float(x.get("mennyiseg", 1))) for x in tetelek)
                bom_lista.append({
                    "id": bid, "nev": bnev, "kategoria": bkat or "BOM Csomag", "ar_ft": ossz_ar,
                    "leiras": bleiras or ", ".join(f"{x.get('nev')} ({x.get('mennyiseg')} {x.get('egyseg','db')})" for x in tetelek),
                })
            conn.close()
        except Exception:
            pass
    return {
        "alap_kiszallas_ft": int(km.szam_tisztit(profil.get("alap_kiszallas_ft", 12000)) or 12000),
        "km_dij_ft": int(km.szam_tisztit(profil.get("km_dij_ft", 380)) or 380),
        "ingyenes_km_hatar": int(km.szam_tisztit(profil.get("ingyenes_km_hatar", 15)) or 15),
        "sos_szorzo": float(profil.get("sos_szorzo", 1.5) or 1.5),
        "raktar": raktar,
        "bom_csomagok": bom_lista,
    }


# --- MULTI-TENANT CSATORNA IZOLACIO START ---
import hashlib as _hl, json as _js, os as _os_mt

def get_aktiv_cegkod(override_kod=None):
    if override_kod and str(override_kod).strip():
        return str(override_kod).strip().upper()
    for _fn in ["ceg_konfig.json", "vallalkozoi_profil.json"]:
        if _os_mt.path.exists(_fn):
            try:
                _d = _js.loads(open(_fn, encoding="utf-8").read())
                _c = str(_d.get("ceg_kod", "")).strip().upper()
                if _c:
                    return _c
            except Exception:
                pass
    return "CLAQUAPIPE-01"

def get_izolalt_csatorna(override_kod=None):
    _ck = get_aktiv_cegkod(override_kod)
    _h = _hl.sha256(f"CL-AQUAPIPE-SECURE-CHANNEL::{_ck}".encode("utf-8")).hexdigest()[:16]
    return f"{_ck}_{_h}"
# --- MULTI-TENANT CSATORNA IZOLACIO END ---


def kozponti_arlista_lekeres():
    import pandas as pd
    if 'torzs_arlista_betolt' in globals():
        adat = torzs_arlista_betolt()
        if isinstance(adat, pd.DataFrame):
            return adat
        if isinstance(adat, list):
            return pd.DataFrame(adat)
    return pd.DataFrame()
