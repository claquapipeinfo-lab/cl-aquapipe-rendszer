
import os
import json
import sqlite3
import streamlit as st
import magyar_cim_motor as mcm

import re as _re_cim

def _szetbont_magyar_cim_6(u: dict, prefix: str = "") -> dict:
    irsz = str(u.get(f"{prefix}irsz", "")).strip()
    varos = str(u.get(f"{prefix}varos", "")).strip()
    kozter = str(u.get(f"{prefix}kozterulet", "")).strip()
    hsz = str(u.get(f"{prefix}hazszam", "")).strip()
    em = str(u.get(f"{prefix}emelet", "")).strip()
    ajto = str(u.get(f"{prefix}ajto", "")).strip()
    nyers_utca = str(u.get(f"{prefix}utca", "") or u.get(f"{prefix}cim", "")).strip()

    # Ha a teljes cím egyben van (pl. "2836 Baj, Tóvárosi út 13. 3/13")
    if not irsz and nyers_utca:
        m_full = _re_cim.match(r'^(\d{4})[\.,\s]+([^,\d]+?)(?:[,\s]+(.+))?$', nyers_utca)
        if m_full:
            irsz = (m_full.group(1) or "").strip()
            varos = varos or (m_full.group(2) or "").strip()
            nyers_utca = (m_full.group(3) or "").strip()

    # Ha a nyers_utca tartalmazza az utcát, házszámot, emelet/ajtót (pl. "Tóvárosi út 13. 3/13")
    if not kozter and nyers_utca:
        reszek = [r.strip() for r in nyers_utca.split(",") if r.strip()]
        elso = reszek[0] if reszek else nyers_utca
        # Utcanév + házszám + opcionális emelet/ajtó szétválasztása
        m_u = _re_cim.match(r'^([^\d]+?)\s+(\d+[A-Za-z0-9\./-]*)(?:\s+(.*))?$', elso)
        if m_u:
            kozter = m_u.group(1).strip()
            hsz = hsz or m_u.group(2).strip()
            maradek = (m_u.group(3) or "").strip()
            if maradek and "/" in maradek and not em and not ajto:
                p = maradek.split("/", 1)
                em, ajto = p[0].strip(), p[1].strip()
            elif maradek and not em:
                em = maradek
        else:
            kozter = elso
        if len(reszek) > 1 and not em:
            if "/" in reszek[1]:
                p = reszek[1].split("/", 1)
                em, ajto = p[0].strip(), p[1].strip()
            else:
                em = reszek[1]
        if len(reszek) > 2 and not ajto:
            ajto = reszek[2]

    return {
        "irsz": irsz,
        "varos": varos,
        "utca": kozter,
        "hazszam": hsz,
        "emelet": em,
        "ajto": ajto,
    }


def vallalkozoi_kiindulo_cim() -> str:
    """Mindig a Vállalkozói profilban mentett aktuális székhelyet / kiindulási címet adja vissza."""
    vp = {}
    if os.path.exists("vallalkozoi_profil.json"):
        try:
            with open("vallalkozoi_profil.json", "r", encoding="utf-8") as f:
                vp = json.load(f)
        except Exception:
            pass

    if os.path.exists("cl_aquapipe.db"):
        try:
            conn = sqlite3.connect("cl_aquapipe.db")
            rows = conn.execute("SELECT kulcs, ertek FROM beallitasok").fetchall()
            conn.close()
            for k, v in rows:
                if v and str(v).strip() and not vp.get(k):
                    vp[k] = str(v).strip()
        except Exception:
            pass

    for kulcs in ("kiindulasi_cim", "telephely", "szekhely", "cim"):
        ertek = str(vp.get(kulcs, "")).strip()
        if ertek and len(ertek) > 4:
            return ertek

    irsz = str(vp.get("irsz", "")).strip()
    varos = str(vp.get("varos", "")).strip()
    utca = str(vp.get("utca", "")).strip()
    if irsz or varos:
        reszek = [x for x in (f"{irsz} {varos}".strip(), utca) if x]
        return ", ".join(reszek)

    return "2545 Dunaalmás, Hunyadi u. 29."

def cim_osszeallit_6(adat: dict, prefix: str = "", csak_terkep: bool = False) -> str:
    """Összeállítja a 6 mezős címet. Ha csak_terkep=True, a térképes útvonalhoz (Ir.szám Város, Utca Házszám) adja."""
    if not isinstance(adat, dict):
        return ""
    irsz = str(adat.get(f"{prefix}irsz", "")).strip()
    varos = str(adat.get(f"{prefix}varos", "")).strip()
    kozter = str(adat.get(f"{prefix}kozterulet", "") or adat.get(f"{prefix}utca", "")).strip()
    hsz = str(adat.get(f"{prefix}hazszam", "")).strip()
    em = str(adat.get(f"{prefix}emelet", "")).strip()
    ajto = str(adat.get(f"{prefix}ajto", "")).strip()

    if not (irsz or varos or kozter or hsz):
        return ""

    varos_resz = f"{irsz} {varos}".strip()
    if csak_terkep:
        tiszta_hsz = hsz.split("/")[0].split(" ")[0].strip() if hsz else ""
        utca_resz = f"{kozter} {tiszta_hsz}".strip()
        return ", ".join([x for x in (varos_resz, utca_resz) if x])

    utca_teljes = f"{kozter} {hsz}".strip()
    extra = ", ".join([x for x in (em, ajto) if x])
    return ", ".join([x for x in (varos_resz, utca_teljes, extra) if x])

def hat_cellas_cim_urlap(cel_dict: dict, state_prefix: str, cimke: str, prefix: str = "") -> dict:
    if not isinstance(cel_dict, dict):
        cel_dict = {}
    obj_key = f"_cim_obj_{state_prefix}_{prefix or 'alap'}"
    sig_key = f"_cim_sig_{state_prefix}_{prefix or 'alap'}"
    bejaro = _szetbont_magyar_cim_6(cel_dict, prefix=prefix)
    uj_sig = f"{bejaro['irsz']}|{bejaro['varos']}|{bejaro['utca']}|{bejaro['hazszam']}|{bejaro['emelet']}|{bejaro['ajto']}"

    # Ha a Törzsadatbázisból új ügyfelet választottál (megváltozott a bejövő cím), azonnal frissítjük a 6 mezőt!
    if obj_key not in st.session_state or (any(bejaro.values()) and st.session_state.get(sig_key) != uj_sig):
        st.session_state[obj_key] = dict(bejaro)
        st.session_state[sig_key] = uj_sig
        p_full = f"{state_prefix}_{prefix or 'alap'}"
        for mezo, kulcs_inp in (("irsz", "irsz"), ("varos", "varos"), ("utca", "utca"), ("hazszam", "hsz"), ("emelet", "em"), ("ajto", "ajto")):
            st.session_state[f"{p_full}_{mezo}"] = bejaro[mezo]
            st.session_state[f"inp_{p_full}_{kulcs_inp}"] = bejaro[mezo]
        st.session_state[f"{p_full}_elozo_irsz"] = bejaro["irsz"]

    res = mcm.strukturalt_cim_urlap(st.session_state[obj_key], f"{state_prefix}_{prefix or 'alap'}", cimke)
    cel_dict[f"{prefix}irsz"] = res["irsz"]
    cel_dict[f"{prefix}varos"] = res["varos"]
    cel_dict[f"{prefix}kozterulet"] = res["utca"]
    cel_dict[f"{prefix}hazszam"] = res["hazszam"]
    cel_dict[f"{prefix}emelet"] = res["emelet"]
    cel_dict[f"{prefix}ajto"] = res["ajto"]
    cel_dict[f"{prefix}utca"] = ", ".join([x for x in (f"{res['utca']} {res['hazszam']}".strip(), res["emelet"], res["ajto"]) if x])
    st.session_state[sig_key] = f"{res['irsz']}|{res['varos']}|{res['utca']}|{res['hazszam']}|{res['emelet']}|{res['ajto']}"
    if prefix == "mv_":
        st.session_state["_aktiv_mv_adat"] = dict(cel_dict)
    else:
        st.session_state["_aktiv_ugyfel_adat"] = dict(cel_dict)
    return cel_dict

def aktiv_erkezesi_cim(u: dict = None, csak_terkep: bool = True) -> str:
    """Ha van Munkavégzés helyszíne, azt adja vissza; ha üres, a Megrendelő állandó címét!"""
    mv_adat = st.session_state.get("_aktiv_mv_adat", {})
    mv_cim = cim_osszeallit_6(mv_adat, prefix="mv_", csak_terkep=csak_terkep)
    if mv_cim:
        return mv_cim

    if isinstance(u, dict):
        mv_u = cim_osszeallit_6(u, prefix="mv_", csak_terkep=csak_terkep)
        if mv_u:
            return mv_u
        u_cim = cim_osszeallit_6(u, prefix="", csak_terkep=csak_terkep)
        if u_cim:
            return u_cim

    ugyfel_adat = st.session_state.get("_aktiv_ugyfel_adat", {})
    return cim_osszeallit_6(ugyfel_adat, prefix="", csak_terkep=csak_terkep)

def munkavegzes_helyszine_mezok(u: dict, key_prefix: str) -> str:
    """Az Ügyfél törzsadatbázisban 1 db 6 cellás címet, a varázslókban pedig Megrendelő + Munkavégzés 6 cellás címeket rajzol ki."""
    if not isinstance(u, dict):
        u = {}
    st.markdown("---")
    hat_cellas_cim_urlap(u, f"{key_prefix}_megr", "🏠 Megrendelő / Ügyfél pontos címe:", prefix="")
    if "app_" not in key_prefix:
        hat_cellas_cim_urlap(u, f"{key_prefix}_mv", "📍 Munkavégzés helyszíne (ha üresen hagyod, automatikusan a Megrendelő címe lesz a kiszállás célja):", prefix="mv_")
    st.markdown("---")
    return aktiv_erkezesi_cim(u, csak_terkep=True)
