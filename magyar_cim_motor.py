import os
import json
import urllib.request
import urllib.parse
import streamlit as st

_CIM_CACHE_FAJL = os.path.join("Helyi_Adatbazis", "magyar_cim_cache.json")

_ALAP_IRSZ = {
    "2545": "Dunaalmás", "2544": "Neszmély", "2543": "Süttő", "2541": "Lábatlan",
    "2536": "Nyergesújfalu", "2500": "Esztergom", "2510": "Dorog", "2890": "Tata",
    "2836": "Baj", "2837": "Vértesszőlős", "2800": "Tatabánya", "2840": "Oroszlány",
    "2900": "Komárom", "2921": "Komárom", "2941": "Ács", "2870": "Kisbér",
    "9000": "Győr", "9021": "Győr", "9022": "Győr", "9023": "Győr", "9024": "Győr",
    "8000": "Székesfehérvár", "8200": "Veszprém", "8900": "Zalaegerszeg",
    "1011": "Budapest", "1021": "Budapest", "1031": "Budapest", "1041": "Budapest",
    "1051": "Budapest", "1061": "Budapest", "1071": "Budapest", "1081": "Budapest",
    "1091": "Budapest", "1101": "Budapest", "1111": "Budapest", "1121": "Budapest",
    "1131": "Budapest", "1141": "Budapest", "1151": "Budapest", "1161": "Budapest",
    "1171": "Budapest", "1181": "Budapest", "1191": "Budapest", "1201": "Budapest",
    "1211": "Budapest", "1221": "Budapest", "1238": "Budapest",
    "2000": "Szentendre", "2030": "Érd", "2040": "Budaörs", "2100": "Gödöllő",
    "2600": "Vác", "2700": "Cegléd", "3000": "Hatvan", "3100": "Salgótarján",
    "3300": "Eger", "3500": "Miskolc", "4000": "Debrecen", "4400": "Nyíregyháza",
    "5000": "Szolnok", "5600": "Békéscsaba", "6000": "Kecskemét", "6720": "Szeged",
    "7100": "Szekszárd", "7400": "Kaposvár", "7621": "Pécs", "9400": "Sopron", "9700": "Szombathely"
}

def _cache_betolt() -> dict:
    if os.path.exists(_CIM_CACHE_FAJL):
        try:
            with open(_CIM_CACHE_FAJL, "r", encoding="utf-8") as f:
                adat = json.load(f)
                if isinstance(adat, dict):
                    adat.setdefault("irsz", {})
                    adat.setdefault("varos_utcak", {})
                    return adat
        except Exception:
            pass
    return {"irsz": {}, "varos_utcak": {}}

def _cache_ment(adat: dict):
    try:
        os.makedirs(os.path.dirname(_CIM_CACHE_FAJL), exist_ok=True)
        with open(_CIM_CACHE_FAJL, "w", encoding="utf-8") as f:
            json.dump(adat, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
def irsz_bol_varos(irsz: str) -> str:
    """Bármelyik magyarországi 4 jegyű irányítószámból azonnal kikeresi a település nevét."""
    kod = "".join(c for c in str(irsz or "") if c.isdigit())[:4]
    if len(kod) != 4:
        return ""
    cache = _cache_betolt()
    if kod in cache["irsz"]:
        return cache["irsz"][kod]
    if kod in _ALAP_IRSZ:
        return _ALAP_IRSZ[kod]

    try:
        url = "https://" + "api.zippopotam.us" + f"/hu/{kod}"
        req = urllib.request.Request(url, headers={"User-Agent": "CL-AquaPipe/1.0"})
        adat = json.loads(urllib.request.urlopen(req, timeout=4).read().decode("utf-8"))
        if isinstance(adat, dict) and adat.get("places"):
            varos = str(adat["places"][0].get("place name", "")).strip()
            if varos:
                cache["irsz"][kod] = varos
                _cache_ment(cache)
                return varos
    except Exception:
        pass

    try:
        url = "https://" + "nominatim.openstreetmap.org" + f"/search?postalcode={kod}&country=Hungary&format=json&limit=1"
        req = urllib.request.Request(url, headers={"User-Agent": "CL-AquaPipe/1.0"})
        adat = json.loads(urllib.request.urlopen(req, timeout=4).read().decode("utf-8"))
        if isinstance(adat, list) and adat:
            disp = str(adat[0].get("display_name", ""))
            reszek = [r.strip() for r in disp.split(",") if r.strip() and not r.strip().isdigit()]
            if reszek:
                cache["irsz"][kod] = reszek[0]
                _cache_ment(cache)
                return reszek[0]
    except Exception:
        pass
    return ""

def _telepules_osszes_utcaja(varos: str) -> list:
    """Letölti és helyileg gyorsítótárazza az adott magyar település ÖSSZES létező utcanevét."""
    v = str(varos or "").strip()
    if len(v) < 2:
        return []
    cache = _cache_betolt()
    vkulcs = v.lower()
    if vkulcs in cache["varos_utcak"] and cache["varos_utcak"][vkulcs]:
        return cache["varos_utcak"][vkulcs]

    try:
        overpass_q = f'[out:json][timeout:8];area["name"="{v}"]["boundary"="administrative"]->.a;(way(area.a)["highway"]["name"];);out tags;'
        data = urllib.parse.urlencode({"data": overpass_q}).encode("utf-8")
        req = urllib.request.Request("https://" + "overpass-api.de" + "/api/interpreter", data=data, headers={"User-Agent": "CL-AquaPipe/1.0"})
        resp = json.loads(urllib.request.urlopen(req, timeout=8).read().decode("utf-8"))
        utcak = sorted({el.get("tags", {}).get("name", "").strip() for el in resp.get("elements", []) if el.get("tags", {}).get("name")})
        if utcak:
            cache["varos_utcak"][vkulcs] = utcak
            _cache_ment(cache)
            return utcak
    except Exception:
        pass
    return []

def _photon_utca_kereso(varos: str, q_txt: str) -> list:
    """Élő országos magyar utcanév-autokiegészítő (Photon / OSM)."""
    try:
        pq = urllib.parse.quote_plus(f"{varos} {q_txt}")
        ph_url = "https://" + "photon.komoot.io" + f"/api/?q={pq}&limit=15"
        preq = urllib.request.Request(ph_url, headers={"User-Agent": "CL-AquaPipe/1.0"})
        pdata = json.loads(urllib.request.urlopen(preq, timeout=4).read().decode("utf-8"))
        talalt = []
        for feat in pdata.get("features", []):
            props = feat.get("properties", {})
            if props.get("countrycode") == "HU":
                nev = props.get("street") or props.get("name") or ""
                if nev and nev.lower() != varos.lower() and nev not in talalt:
                    talalt.append(nev)
        return talalt[:20]
    except Exception:
        return []

def utca_javaslatok(varos: str, utca_reszlet: str) -> list:
    """2 karakter beírása után azonnal lenyíló listába gyűjti a magyar település utcáit."""
    v = str(varos or "").strip()
    q_txt = str(utca_reszlet or "").strip().lower()
    if len(v) < 2 or len(q_txt) < 2:
        return []

    osszes_utca = _telepules_osszes_utcaja(v)
    if osszes_utca:
        eleje = [u for u in osszes_utca if u.lower().startswith(q_txt)]
        kozepe = [u for u in osszes_utca if q_txt in u.lower() and not u.lower().startswith(q_txt)]
        eredmeny = (eleje + kozepe)[:20]
        if eredmeny:
            return eredmeny

    return _photon_utca_kereso(v, q_txt)
def cim_szovegge(cim_dict: dict) -> str:
    """A 6 mezős strukturált címből egységes, tiszta postai címet állít össze."""
    if not isinstance(cim_dict, dict):
        return ""
    irsz = str(cim_dict.get("irsz", "")).strip()
    varos = str(cim_dict.get("varos", "")).strip()
    utca = str(cim_dict.get("utca", "")).strip()
    hazszam = str(cim_dict.get("hazszam", "")).strip()
    emelet = str(cim_dict.get("emelet", "")).strip()
    ajto = str(cim_dict.get("ajto", "")).strip()

    helyseg = f"{irsz} {varos}".strip()
    utca_hsz = f"{utca} {hazszam}".strip()
    belso = []
    if emelet:
        belso.append(f"{emelet}. em." if emelet.isdigit() else emelet)
    if ajto:
        belso.append(f"{ajto}. ajtó" if ajto.isdigit() else ajto)
    belso_str = " ".join(belso)

    reszek = [r for r in (helyseg, utca_hsz, belso_str) if r]
    return ", ".join(reszek)

def strukturalt_cim_urlap(cim_dict: dict, prefix: str, cimke: str = "Cím adatai") -> dict:
    """6 mezős (Ir.szám, Város, Utca/Tér + lenyíló, Házszám/Lph, Emelet, Ajtó) magyar címblokk."""
    if not isinstance(cim_dict, dict):
        cim_dict = {}

    st.markdown(f"**{cimke}**")
    c1, c2, c3 = st.columns([1.1, 1.9, 3.0])

    irsz_key = f"{prefix}_irsz"
    varos_key = f"{prefix}_varos"
    elozo_irsz_key = f"{prefix}_elozo_irsz"

    if irsz_key not in st.session_state:
        st.session_state[irsz_key] = str(cim_dict.get("irsz", "")).strip()
    if varos_key not in st.session_state:
        st.session_state[varos_key] = str(cim_dict.get("varos", "")).strip()

    irsz_val = c1.text_input("Irányítószám:", value=st.session_state[irsz_key], max_chars=4, key=f"inp_{irsz_key}")
    st.session_state[irsz_key] = irsz_val.strip()

    if len(irsz_val.strip()) == 4 and irsz_val.strip() != st.session_state.get(elozo_irsz_key, ""):
        st.session_state[elozo_irsz_key] = irsz_val.strip()
        talalt_varos = irsz_bol_varos(irsz_val.strip())
        if talalt_varos:
            st.session_state[varos_key] = talalt_varos
            st.session_state[f"inp_{varos_key}"] = talalt_varos
            st.rerun()

    varos_val = c2.text_input("Város / Település:", value=st.session_state[varos_key], key=f"inp_{varos_key}")
    st.session_state[varos_key] = varos_val.strip()

    utca_key = f"{prefix}_utca"
    if utca_key not in st.session_state:
        st.session_state[utca_key] = str(cim_dict.get("utca", "")).strip()

    utca_val = c3.text_input(
        "Utca / Tér / Közterület:",
        value=st.session_state[utca_key],
        placeholder="Kezdd el írni az utcanevet (min. 2 betű)...",
        key=f"inp_{utca_key}"
    )
    st.session_state[utca_key] = utca_val.strip()

    javaslatok = utca_javaslatok(varos_val, utca_val)
    if javaslatok and utca_val.strip() not in javaslatok:
        valasztott = c3.selectbox(
            f"📍 Talált utcanevek ({len(javaslatok)} db) — válassz a listából:",
            ["— válassz utcanevet —"] + javaslatok,
            key=f"sel_{utca_key}"
        )
        if valasztott != "— válassz utcanevet —":
            utca_val = valasztott
            st.session_state[utca_key] = valasztott
            st.rerun()

    c4, c5, c6 = st.columns([2.0, 1.0, 1.0])
    hsz_val = c4.text_input("Házszám / Lépcsőház:", value=str(cim_dict.get("hazszam", "")).strip(), key=f"inp_{prefix}_hsz")
    em_val = c5.text_input("Emelet:", value=str(cim_dict.get("emelet", "")).strip(), key=f"inp_{prefix}_em")
    ajto_val = c6.text_input("Ajtó:", value=str(cim_dict.get("ajto", "")).strip(), key=f"inp_{prefix}_ajto")

    eredmeny = {
        "irsz": irsz_val.strip(),
        "varos": varos_val.strip(),
        "utca": utca_val.strip(),
        "hazszam": hsz_val.strip(),
        "emelet": em_val.strip(),
        "ajto": ajto_val.strip(),
    }
    eredmeny["teljes_cim"] = cim_szovegge(eredmeny)
    st.session_state[f"{prefix}_teljes_cim"] = eredmeny["teljes_cim"]
    if isinstance(cim_dict, dict):
        cim_dict.update(eredmeny)
    return eredmeny
