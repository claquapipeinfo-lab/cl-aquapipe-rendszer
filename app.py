import magyar_cim_motor as mcm
import kiszallas_kozponti as kk
import nyomasproba_modul as npm
from io import BytesIO
import zipfile
import sys
import re
import streamlit as st
import os
import json
import base64
from datetime import datetime
import streamlit.components.v1 as components
import kozos_motor as km
import adatbazis as db
import arazas_motor as am
import arlista_import as ai
import terkep_es_penzugy as tp
db.inicializal_db()
import rendszer_szerkeszto as rsz

st.set_page_config(page_title="CL-AquaPipe Központi Elérőegység", page_icon="🔧", layout="wide", initial_sidebar_state="collapsed")

# === GLOBALIS NAGY KONTRASZT FEHER FELIRATOK (CL-AQUAPIPE) ===
st.markdown("""
<style>
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
        background-color: #0B2545 !important;
        color: #FFFFFF !important;
    }
    [data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label,
    label, .stMarkdown, .stMarkdown p, .stMarkdown span, .stCaption, [data-testid="stCaptionContainer"],
    h1, h2, h3, h4, h5, h6, [data-testid="stMetricLabel"], [data-testid="stMetricValue"] {
        color: #FFFFFF !important;
    }
    button[data-baseweb="tab"], button[data-baseweb="tab"] p, button[data-baseweb="tab"] span {
        color: #FFFFFF !important;
        font-weight: 600 !important;
    }
    button[data-baseweb="tab"][aria-selected="true"], button[data-baseweb="tab"][aria-selected="true"] p {
        color: #D4AF37 !important;
        font-weight: 800 !important;
    }
    [data-testid="stExpander"] summary, [data-testid="stExpander"] summary p, [data-testid="stExpander"] summary span {
        color: #FFFFFF !important;
    }
    input, textarea, select, [data-baseweb="input"] input, [data-baseweb="textarea"] textarea,
    [data-baseweb="select"] > div {
        background-color: #FFFFFF !important;
        color: #0B2545 !important;
        -webkit-text-fill-color: #0B2545 !important;
        font-weight: 600 !important;
    }
    [data-baseweb="select"] span, [data-baseweb="select"] div[value] {
        color: #0B2545 !important;
        -webkit-text-fill-color: #0B2545 !important;
    }
    [data-testid="stFileUploader"] section, [data-testid="stFileUploader"] section * {
        color: #0B2545 !important;
    }
</style>
""", unsafe_allow_html=True)


st.markdown("<meta name='google' content='notranslate'>", unsafe_allow_html=True)
sb = km.get_sb()

# --- 1. INDÍTÓ INTRO VIDEÓ ---
if "intro_lejatszva" not in st.session_state:
    st.session_state.intro_lejatszva = False

if not st.session_state.intro_lejatszva and os.path.exists(r"C:\CL-AquaPipe_Rendszer\static\intro_fullhd.mp4"):
    st.markdown("""<style>
    header, footer, #MainMenu, [data-testid="stToolbar"] { display: none !important; }
    .stApp { background-color: #000000 !important; }
    .block-container { padding: 0 !important; max-width: 100% !important; }
    </style>""", unsafe_allow_html=True)
    components.html("""
    <style>html, body { margin:0; padding:0; width:90%; height:90%; background:#000; overflow:hidden; }</style>
    <video id="iv" autoplay muted playsinline style="position:fixed;top:0;left:0;width:100vw;height:100vh;object-fit:contain;background:#000;">
      <source src="/app/static/intro_fullhd.mp4" type="video/mp4">
    </video>
    <script>
      const v = document.getElementById('iv');
      function tovabb() {
        const bs = window.parent.document.querySelectorAll('button');
        for (let i = 0; i < bs.length; i++) {
          if (bs[i].innerText.includes('TOVÁBB')) { bs[i].click(); break; }
        }
      }
      v.onended = tovabb;
      v.play().catch(() => { v.muted = true; v.play(); });
      setTimeout(tovabb, 14000);
    </script>
    """, height=820)
    if st.button("⏭️ TOVÁBB A KÖZPONTI ELÉRŐEGYSÉGHEZ ➡️", type="primary", use_container_width=True):
        st.session_state.intro_lejatszva = True
        st.rerun()
    st.stop()

_bg_css = ""
if os.path.exists("logo.png"):
    _bg_b64 = base64.b64encode(open("logo.png", "rb").read()).decode("ascii")
    _bg_css = f'background-image: linear-gradient(rgba(11, 37, 69, 0.72), rgba(11, 37, 69, 0.78)), url("data:image/png;base64,{_bg_b64}") !important; background-size: contain !important; background-position: center center !important; background-repeat: no-repeat !important; background-attachment: fixed !important;'

st.markdown(f"""<style>
header, footer, #MainMenu, [data-testid="stToolbar"] {{ display: none !important; }}
.stApp {{ background-color: #0B2545 !important; {_bg_css} color: #FFFFFF !important; }}
.kartya-doboz {{
    background: rgba(11, 37, 69, 0.88) !important;
    border: 2px solid #D4AF37 !important;
    border-radius: 14px !important;
    padding: 16px !important;
    margin-bottom: 12px !important;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35) !important;
}}
label, label p, [data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p,
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p,
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p,
[data-testid="stMetricValue"], [data-testid="stMetricValue"] div,
div[data-testid="stRadio"] label, div[data-testid="stRadio"] label p,
div[data-testid="stCheckbox"] label, div[data-testid="stCheckbox"] label p,
div[data-testid="stExpander"] summary, div[data-testid="stExpander"] summary p,
button[data-baseweb="tab"], button[data-baseweb="tab"] *, [data-testid="stTabs"] [role="tab"], [data-testid="stTabs"] [role="tab"] *, [data-testid="stTab"], [data-testid="stTab"] * {{
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}}
div[data-testid="stRadio"] > div[role="radiogroup"] > label {{
    background-color: rgba(11, 37, 69, 0.92) !important;
    border: 2px solid #D4AF37 !important;
    border-radius: 10px !important;
    padding: 6px 14px !important;
    margin-right: 8px !important;
}}
button[data-baseweb="tab"] {{
    background-color: rgba(11, 37, 69, 0.92) !important;
    border: 1.5px solid #D4AF37 !important;
    border-radius: 8px 8px 0 0 !important;
    padding: 8px 16px !important;
    margin-right: 4px !important;
}}
.stButton > button {{
    background-color: #FFFFFF !important;
    color: #0B2545 !important;
    -webkit-text-fill-color: #0B2545 !important;
    border: 2px solid #D4AF37 !important;
    border-radius: 12px !important;
    font-weight: 800 !important;
}}
.stButton > button * {{
    color: #0B2545 !important;
    -webkit-text-fill-color: #0B2545 !important;
}}
.stButton > button[kind="primary"] {{
    background-color: #D4AF37 !important;
}}
input, textarea, select {{
    background-color: #FFFFFF !important;
    color: #0B2545 !important;
    -webkit-text-fill-color: #0B2545 !important;
}}
</style>""", unsafe_allow_html=True)

__import__("arculat_tema_css").alkalmaz()

if "profil" not in st.session_state:
    st.session_state["profil"] = km.profil_betolt(sb)
if "elrendezes" not in st.session_state:
    st.session_state["elrendezes"] = km.elrendezes_betolt(sb)

def vallalkozoi_profil_urlap(prof_akt: dict, elso_inditas: bool = False):
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>🏢 Vállalkozói Profil & Székhely Adatai</h3></div>", unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    uj_ceg = c1.text_input("Vállalkozás / Cégnév *:", value=prof_akt.get("cegnev", "Szabó László Egyéni Vállalkozó"))
    uj_ado = c2.text_input("Adószám *:", value=prof_akt.get("adoszam", "92285398-1-31"))
    uj_evny = c1.text_input("Nyilvántartási szám (EVNY / Cg.):", value=prof_akt.get("evny", "62679192"))
    uj_cim = c2.text_input("Székhely / Kiindulási cím *:", value=prof_akt.get("cim", "2545 Dunaalmás, Hunyadi u. 29."))
    uj_tel = c1.text_input("Telefonszám *:", value=prof_akt.get("telefon", "+36 30 657 5044"))
    uj_mail = c2.text_input("Hivatalos E-mail cím:", value=prof_akt.get("email", ""))
    uj_bank = c1.text_input("Bankszámlaszám:", value=prof_akt.get("bankszamla", ""))
    uj_afa = c2.selectbox("ÁFA státusz:", ["Alanyi adómentes (AAM)", "27% ÁFA körös"], index=0 if "AAM" in str(prof_akt.get("afa", "AAM")) else 1)

    st.markdown("**🔧 Fő tevékenységi körök (PDF fejléchez — válaszd ki a jelölőnégyzetekkel):**")
    szakma_opciok = [
        "Vízvezeték-szerelés és javítás",
        "Duguláselhárítás és csatornatisztítás",
        "Csőtörés-bemérés és elhárítás",
        "Fűtésszerelés és radiátorcsere",
        "Padlófűtés és osztó-gyűjtő kiépítés",
        "Gázkészülék- és kazánbekötés",
        "Szaniter- és csaptelep-szerelés",
        "Hőszivattyús rendszerek szerelése",
        "0–24 órás sürgősségi gyorsszerviz",
        "Kamerás csatornavizsgálat"
    ]
    mentett_sz = prof_akt.get("szakmak", [])
    if isinstance(mentett_sz, str):
        mentett_sz = [x.strip() for x in mentett_sz.split(",") if x.strip()]

    sc1, sc2 = st.columns(2)
    uj_szakmak = []
    for idx, sz_nev in enumerate(szakma_opciok):
        oszlop = sc1 if idx % 2 == 0 else sc2
        alap_pipa = (sz_nev in mentett_sz) or (not mentett_sz and idx < 4)
        if oszlop.checkbox(sz_nev, value=alap_pipa, key=f"prof_sz_{idx}"):
            uj_szakmak.append(sz_nev)

    if st.button("💾 VÁLLALKOZÓI PROFIL MENTÉSE & SZINKRONIZÁLÁSA", type="primary", use_container_width=True, key="prof_ment_btn"):
        if not uj_ceg.strip() or not uj_cim.strip():
            st.error("⚠️ A cégnév és a székhely cím megadása kötelező!")
        else:
            uj_p = {
                "beallitva": True,
                "cegnev": uj_ceg.strip(),
                "adoszam": uj_ado.strip(),
                "evny": uj_evny.strip(),
                "cim": uj_cim.strip(),
                "telefon": uj_tel.strip(),
                "email": uj_mail.strip(),
                "bankszamla": uj_bank.strip(),
                "afa": uj_afa,
                "szakmak": uj_szakmak
            }
            km.profil_ment(sb, uj_p)
            st.session_state["profil"] = uj_p
            if elso_inditas:
                st.session_state["aktiv_oldal"] = "fooldal"
            st.success("✅ Vállalkozói profil, székhely és tevékenységi körök elmentve!")
            st.rerun()

def _pin_ellenorzes(modul_nev: str):
    elr_p = st.session_state.get("elrendezes", {})
    pin_kod = str(elr_p.get("admin_pin", "")).strip()
    if pin_kod and not st.session_state.get("pin_feloldva"):
        st.markdown(f"<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>🔐 Ügyvezetői PIN-védelem — {modul_nev}</h3></div>", unsafe_allow_html=True)
        if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="pin_vissza"):
            st.session_state["aktiv_oldal"] = "fooldal"
            st.rerun()
        be_pin = st.text_input("Add meg a 4 jegyű Ügyvezetői PIN-kódot:", type="password", max_chars=8, key="pin_inp")
        if st.button("🔓 FELOLDÁS", type="primary", use_container_width=True, key="pin_ok_btn"):
            if be_pin.strip() == pin_kod:
                st.session_state["pin_feloldva"] = True
                st.rerun()
            else:
                st.error("❌ Hibás PIN-kód!")
        st.stop()
_meglevo_ids = [c.get("id") for c in st.session_state["elrendezes"].get("csempek", [])]
for _uj_cs in [
    {"id": "kozponti_dijszabas", "ikon": "⚙️", "nev": "KÖZPONTI MUNKADÍJ & KM-DÍJ", "aktiv": True},
    {"id": "arlista_import", "ikon": "📥", "nev": "EXCEL / PDF ÁRLISTA IMPORT", "aktiv": True},
    {"id": "ai_diagnosztika", "ikon": "🔍", "nev": "AI HIBA- ÉS KÉPDIAGNOSZTIKA", "aktiv": True},
    {"id": "gyorsszerviz", "ikon": "⚡", "nev": "GYORSSZERVIZ & DÍJKALKULÁTOR", "aktiv": True},
    {"id": "analitika", "ikon": "📊", "nev": "ÜZLETI ANALITIKA & ÁRRÉS", "aktiv": True},
    {"id": "utvonaltervezo", "ikon": "🗺️", "nev": "ÚTVONALTERVEZÉS & KM-KALKULÁTOR", "aktiv": True},
    {"id": "raktar_anyag", "ikon": "📦", "nev": "RAKTÁR & ANYAGRENDELÉS", "aktiv": True},
    {"id": "ugyfel_app_studio", "ikon": "📱", "nev": "KÖZPONTI ÜGYFÉL APP STÚDIÓ", "aktiv": True},
    {"id": "garancia_figyelo", "ikon": "🛡️", "nev": "GARANCIA & KARBANTARTÁS", "aktiv": True},
    {"id": "szamlazo_export", "ikon": "🧾", "nev": "SZÁMLÁZÓ & NAV ELŐKÉSZÍTŐ", "aktiv": True},
    {"id": "torzsadatbazis", "ikon": "🗄️", "nev": "TÖRZSADATBÁZIS & ÜGYFÉLTÖRZS", "aktiv": True},
    {"id": "uj_szerzodes", "ikon": "📜", "nev": "VÁLLALKOZÁSI SZERZŐDÉS", "aktiv": True},
    {"id": "bovitmenyek", "ikon": "🧩", "nev": "BŐVÍTMÉNYEK ÉS CSOMAGOK", "aktiv": True},
]:
    if _uj_cs["id"] not in _meglevo_ids:
        st.session_state["elrendezes"].setdefault("csempek", []).append(_uj_cs)

if "aktiv_oldal" not in st.session_state:
    st.session_state["aktiv_oldal"] = "fooldal"

# HA MÉG NINCS KITÖLTVE A VÁLLALKOZÓI PROFIL -> KÖTELEZŐ ELSŐ INDÍTÁSI PROFILVARÁZSLÓ
if not st.session_state["profil"].get("beallitva") or not st.session_state["profil"].get("cegnev"):
    vallalkozoi_profil_urlap(st.session_state["profil"], elso_inditas=True)
    st.stop()

# ==============================================================================
# KEZDŐLAP (ADMIN ÁLTAL TESTRESZABHATÓ CSEMPE-ELRENDEZÉSSEL)
# ==============================================================================
if st.session_state["aktiv_oldal"] == "fooldal":
    st.session_state["pin_feloldva"] = False
    prof = st.session_state["profil"]
    elr = st.session_state["elrendezes"]

    st.markdown(f"<div class='kartya-doboz' style='text-align:center;'><h2 style='color:#D4AF37;margin:0;'>🔧 {prof.get('cegnev', 'CL-AquaPipe')} — Központi Elérőegység</h2><p style='margin:4px 0 0 0;font-size:13px;'>{km.profil_szoveges_blokk(prof)}</p></div>", unsafe_allow_html=True)

    try:
        import importlib.util as _ilu_sos
        _sp_sos = _ilu_sos.spec_from_file_location("csomag_02_sos_kozpont", os.path.join("bovitesek", "csomag_02_sos_kozpont.py"))
        _md_sos = _ilu_sos.module_from_spec(_sp_sos); _sp_sos.loader.exec_module(_md_sos)
        _md_sos.render_sos_csempe_felul(sb)
    except Exception:
        pass

    top_m, top_s, top2, top3 = st.columns([1.2, 1.2, 1.0, 1.0])
    if top_m.button("💾 Mentés", type="primary", use_container_width=True, key="fo_ment_btn"):
        _p = dict(st.session_state.get("profil", {})); _p["beallitva"] = True; st.session_state["profil"] = _p
        km.profil_ment(sb, _p); km.elrendezes_ment(sb, st.session_state.get("elrendezes", {})); km.csomagok_ment(sb, km.csomagok_betolt(None)); km.ugyfelek_ment_lista(sb, km.ugyfelek_betolt(None)); km.naptar_ment(sb, km.naptar_betolt(None)); km.raktar_ment(sb, km.raktar_betolt(None))
        try:
            _rdb_p = os.path.join("Helyi_Adatbazis", "epuletgepeszet_raktar.db")
            if os.path.exists(_rdb_p) and sb is not None:
                with open(_rdb_p, "rb") as _rf:
                    sb.storage.from_(km.BUCKET_NEV).upload("rendszer/epuletgepeszet_raktar.db", _rf.read(), {"upsert": "true"})
        except Exception:
            pass
        st.success(f"✅ Mentve a közös felhőbe! ({datetime.now().strftime('%H:%M:%S')})")
    if top_s.button("🔄 Szinkronizáció", use_container_width=True, key="fo_szink_btn"):
        _regi_p = dict(st.session_state.get("profil", {}))
        for _fn in ["vallalkozoi_profil.json", "admin_elrendezes.json", "dokumentum_csomagok.json", "ugyfelek_helyi.json", "naptar_adatok.json", "raktar_keszlet.json"]:
            if os.path.exists(_fn): os.remove(_fn)
        _uj_p = km.profil_betolt(sb)
        if _regi_p.get("beallitva") and not _uj_p.get("beallitva"):
            _uj_p.update(_regi_p); km.profil_ment(sb, _uj_p)
        st.session_state["profil"] = _uj_p; st.session_state["elrendezes"] = km.elrendezes_betolt(sb); km.csomagok_betolt(sb); km.ugyfelek_betolt(sb); km.naptar_betolt(sb); km.raktar_betolt(sb)
        try:
            if sb is not None:
                _rdb_bytes = sb.storage.from_(km.BUCKET_NEV).download("rendszer/epuletgepeszet_raktar.db")
                if _rdb_bytes and len(_rdb_bytes) > 100:
                    os.makedirs("Helyi_Adatbazis", exist_ok=True)
                    with open(os.path.join("Helyi_Adatbazis", "epuletgepeszet_raktar.db"), "wb") as _rf:
                        _rf.write(_rdb_bytes)
        except Exception:
            pass
        st.success(f"✅ Szinkronizálva! ({datetime.now().strftime('%H:%M:%S')})"); st.rerun()
    if top2.button("⚙️ Adminisztrátor", use_container_width=True, key="fo_admin_btn"):
        st.session_state["aktiv_oldal"] = "admin_szerkeszto"; st.rerun()
    if top3.button("📱 Mobil Link & QR", use_container_width=True, key="mob_link_btn"):
        st.session_state["mutat_mobil_link"] = not st.session_state.get("mutat_mobil_link", False); st.rerun()

    if st.session_state.get("mutat_mobil_link"):
        import socket
        try:
            _s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            _s.connect(("8.8.8.8", 80))
            helyi_ip = _s.getsockname()[0]
            _s.close()
        except Exception:
            helyi_ip = "127.0.0.1"
        wifi_url = f"http://{helyi_ip}:8502"
        https_url = open("mobil_link.txt", encoding="utf-8").read().strip() if os.path.exists("mobil_link.txt") else ""
        if not https_url:
            try:
                _md = json.loads(sb.storage.from_(km.BUCKET_NEV).download("rendszer/mobil_link.json").decode("utf-8"))
                https_url = _md.get("url", "")
            except Exception:
                pass
        st.markdown("<div class='kartya-doboz'><h4 style='color:#D4AF37;margin:0;'>📱 Telefonos Elérés (Helyi Wi-Fi & Távoli Mobilnet HTTPS)</h4></div>", unsafe_allow_html=True)
        mc1, mc2 = st.columns([2.2, 1])
        with mc1:
            st.success(f"🌐 **Bárhonnan elérhető (Mobilnet / HTTPS):** `{https_url or 'Indítás folyamatban — frissíts 5 mp múlva!'}`")
            st.info(f"🏠 **Otthoni / Irodai Wi-Fi cím:** `{wifi_url}`")
            st.caption("💡 Nyisd meg a linket a telefonod böngészőjében, majd a böngésző menüjében válaszd a 'Hozzáadás a kezdőképernyőhöz' opciót!")
        with mc2:
            cel_qr = https_url or wifi_url
            import qrcode
            from io import BytesIO
            _qb = BytesIO()
            qrcode.make(cel_qr).save(_qb, format="PNG")
            st.image(_qb.getvalue(), caption="Olvasd be telefonnal!", width=180)
    st.markdown("<style>div[data-testid='column'] button { height: 135px !important; white-space: pre-wrap !important; font-size: 16px !important; }</style>", unsafe_allow_html=True)
    # Felesleges vagy adminisztrátori csempék szűrése a kezdőlapról
    tiltott_kezdolap_id = {"gyorsszerviz", "bovitmenyek"}
    aktiv_csempek = [c for c in elr.get("csempek", []) if c.get("aktiv", True) and c.get("id") not in tiltott_kezdolap_id]

    # Élő KPI számlálók lekérdezése (Raktárhiány + Esedékes Garancia/Karbantartás)
    _raktar_hiany_db = 0
    try:
        import sqlite3 as _sq_kpi
        _rdb_kpi = os.path.join("Helyi_Adatbazis", "epuletgepeszet_raktar.db")
        if os.path.exists(_rdb_kpi):
            _ck = _sq_kpi.connect(_rdb_kpi)
            _raktar_hiany_db = int(_ck.execute("SELECT COUNT(*) FROM raktar_tetelek WHERE min_keszlet > 0 AND keszlet <= min_keszlet").fetchone()[0])
            _ck.close()
    except Exception:
        _raktar_hiany_db = 0

    _gar_esedekes_db = 0
    try:
        from datetime import timedelta as _td_kpi
        _ma_kpi = datetime.now().date()
        _hatar_kpi = _ma_kpi + _td_kpi(days=30)
        for _cs_g in km.csomagok_betolt(None):
            if not isinstance(_cs_g, dict):
                continue
            _g_dat = str(_cs_g.get("kovetkezo_karbantartas") or _cs_g.get("garancia_lejarat") or "").strip()[:10].replace(".", "-").replace("/", "-")
            if len(_g_dat) == 10 and _g_dat[4] == "-":
                try:
                    _gd = datetime.strptime(_g_dat, "%Y-%m-%d").date()
                    if _ma_kpi <= _gd <= _hatar_kpi:
                        _gar_esedekes_db += 1
                except Exception:
                    pass
    except Exception:
        _gar_esedekes_db = 0

    for _cs_item in aktiv_csempek:
        if _cs_item.get("id") == "nyomasproba_varazslo":
            _cs_item["nev"] = "NYOMÁSPRÓBA JEGYZŐKÖNYV"
        elif _cs_item.get("id") == "raktar_anyag":
            _jel = f"🔴 {_raktar_hiany_db} hiány" if _raktar_hiany_db > 0 else "🟢 Rendben"
            _cs_item["nev"] = f"RAKTÁR & ANYAGRENDELÉS ({_jel})"
        elif _cs_item.get("id") == "garancia_figyelo":
            _gjel = f"🟡 {_gar_esedekes_db} esedékes" if _gar_esedekes_db > 0 else "0 esedékes"
            _cs_item["nev"] = f"GARANCIA & KARBANTARTÁS ({_gjel})"

    if not any(c.get("id") == "ugyfel_app_studio" for c in aktiv_csempek):
        aktiv_csempek.insert(3, {
            "id": "ugyfel_app_studio",
            "ikon": "📱",
            "nev": "KÖZPONTI ÜGYFÉL APP STÚDIÓ",
            "aktiv": True
        })

    if not any(c.get("id") == "ugyfel_app_studio" for c in aktiv_csempek):
        aktiv_csempek.insert(3, {
            "id": "ugyfel_app_studio",
            "ikon": "📱",
            "nev": "KÖZPONTI ÜGYFÉL APP STÚDIÓ",
            "aktiv": True
        })

    if not any(c.get("id") == "nyomasproba_varazslo" for c in aktiv_csempek):
        aktiv_csempek.insert(2, {
            "id": "nyomasproba_varazslo",
            "ikon": "🧪",
            "nev": "NYOMÁSPRÓBA JEGYZŐKÖNYV",
            "aktiv": True
        })
    oszlop_szam = int(elr.get("pc_oszlop", 3))

    for i in range(0, len(aktiv_csempek), oszlop_szam):
        cols = st.columns(oszlop_szam)
        for j in range(oszlop_szam):
            if i + j < len(aktiv_csempek):
                cs = aktiv_csempek[i + j]
                if cols[j].button(f"{cs['ikon']}\n\n{cs['nev']}", key=f"tile_{cs['id']}", use_container_width=True):
                    st.session_state["aktiv_oldal"] = cs["id"]
                    st.rerun()
    st.stop()

# ==============================================================================
# VÁLLALKOZÓI PROFIL FÜL
# ==============================================================================
elif st.session_state["aktiv_oldal"] == "beerkezett_sos_munkalapok":
    import importlib.util as _ilu_sos2
    _sp_sos2 = _ilu_sos2.spec_from_file_location("csomag_02_sos_kozpont", os.path.join("bovitesek", "csomag_02_sos_kozpont.py"))
    _md_sos2 = _ilu_sos2.module_from_spec(_sp_sos2); _sp_sos2.loader.exec_module(_md_sos2)
    _md_sos2.render_beerkezett_sos_ablak(sb)

elif st.session_state["aktiv_oldal"] == "vallalkozoi_profil":
    _pin_ellenorzes("Vállalkozói Profil")
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()
    vallalkozoi_profil_urlap(st.session_state["profil"], elso_inditas=False)
    import varazslo_bovites as _vb_prof; _vb_prof.render_vallalkozo_alairas_kezelo(sb)
    st.stop()

# ==============================================================================
# ADMINISZTRÁTORI FELÜLET- ÉS ELRENDEZÉSSZERKESZTŐ
# ==============================================================================
elif st.session_state["aktiv_oldal"] == "admin_szerkeszto":
    _pin_ellenorzes("Adminisztrátor")
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>⚙️ Adminisztrátor — Kezdőlap Csempe- és Rács-szerkesztő</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="adm_vissza"):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()
    try:
        import rendszer_mag_es_flotta as _rmf_adm
        _rmf_adm.adatbazis_init()
        _cfg_adm = _rmf_adm.konfig_betolt()
        with st.expander("🏢 Vállalati Azonosító (CEG_KOD), NAS & Integrációs Központ", expanded=True):
            _rmf_adm.render_flotta_selejt_es_bom_kozpont()
            import ugyfel_studio_es_csatorna as _usc
            _usc.render_ugyfel_app_studio(sb)
    except Exception as _eadm:
        st.error(f"Rendszermag hiba: {_eadm}")

    elr = st.session_state["elrendezes"]
    c1, c2 = st.columns(2)
    elr["pc_oszlop"] = c1.selectbox("PC kezdőlap oszlopok száma:", [2, 3, 4], index=[2, 3, 4].index(int(elr.get("pc_oszlop", 3))))
    elr["mobil_oszlop"] = c2.selectbox("Mobil kezdőlap oszlopok száma:", [1, 2], index=[1, 2].index(int(elr.get("mobil_oszlop", 2))))

    rsz.rendszer_szerkeszto_fulek_megjelenit()
    st.divider()
    with st.expander("🧩 Bővítmények és Modulcsomagok Kezelése (Adminisztrátori felület)", expanded=False):
        try:
            import bovitmeny_fogado as _bf_adm
            _bf_adm.render_bovitmenyek_oldal(sb)
        except Exception as _e_adm:
            st.info("A bővítménykezelő megnyitásához kattints az alábbi gombra:")
            if st.button("🧩 Bővítmények megnyitása", key="adm_bov_nyit"):
                st.session_state["aktiv_oldal"] = "bovitmenyek"
                st.rerun()


    try:
        import mentes_modul as _mm_adm
        _mm_adm.render_mentes_panel()
    except Exception:
        pass

    st.markdown("### 🧩 Csempék sorrendje (Bal egérgombbal húzható / 'Fogd és vidd' + Fel/Le gombok)")
    csempek = elr.get("csempek", [])

    # Bal egergombos Drag & Drop vizualis kartyasor
    kartyak_html = "".join([
        f"<div class='dd-item' draggable='true' data-id='{c['id']}' style='background:#FFFFFF;color:#0B2545;border:2px solid #D4AF37;border-radius:10px;padding:10px 14px;margin-bottom:6px;cursor:grab;display:flex;justify-content:space-between;align-items:center;font-family:sans-serif;font-weight:800;box-shadow:0 2px 6px rgba(0,0,0,0.25);'>"
        f"<span>☰ &nbsp; <b style='color:#B8860B;'>#{idx+1}</b> &nbsp; {c['ikon']} &nbsp; {c['nev']}</span>"
        f"<span style='font-size:12px;color:#555;'>{'✅ Aktív' if c.get('aktiv', True) else '⛔ Rejtett'} — Húzd bal egérgombbal</span></div>"
        for idx, c in enumerate(csempek)
    ])
    components.html(f"""
    <div id='dd-list' style='padding:4px;'>{kartyak_html}</div>
    <script>
    const list = document.getElementById('dd-list');
    let dragged = null;
    list.addEventListener('dragstart', e => {{ dragged = e.target.closest('.dd-item'); dragged.style.opacity = '0.5'; }});
    list.addEventListener('dragend', e => {{
        if(dragged) dragged.style.opacity = '1';
        const ids = Array.from(list.querySelectorAll('.dd-item')).map(el => el.dataset.id).join(',');
        const tas = window.parent.document.querySelectorAll('textarea');
        for(let i=0; i<tas.length; i++) {{
            if(tas[i].getAttribute('aria-label') === 'ADM_DD_ORDER') {{
                tas[i].focus();
                Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set.call(tas[i], ids);
                tas[i].dispatchEvent(new Event('input', {{bubbles:true}}));
                tas[i].dispatchEvent(new Event('change', {{bubbles:true}}));
                tas[i].blur();
                break;
            }}
        }}
        setTimeout(() => {{
            const bs = window.parent.document.querySelectorAll('button');
            for(let j=0; j<bs.length; j++) if(bs[j].innerText.includes('Húzott sorrend alkalmazása')) {{ bs[j].click(); break; }}
        }}, 200);
    }});
    list.addEventListener('dragover', e => {{
        e.preventDefault();
        const target = e.target.closest('.dd-item');
        if(target && target !== dragged) {{
            const rect = target.getBoundingClientRect();
            const next = (e.clientY - rect.top) > (rect.height / 2);
            list.insertBefore(dragged, next ? target.nextSibling : target);
        }}
    }});
    </script>
    """, height=len(csempek) * 54 + 16)

    st.button("🔄 Húzott sorrend alkalmazása", key="adm_dd_apply")
    uj_sorrend_str = st.text_area("ADM_DD_ORDER", height=1, label_visibility="collapsed")
    if uj_sorrend_str and "," in uj_sorrend_str:
        id_lista = [x.strip() for x in uj_sorrend_str.split(",") if x.strip()]
        if len(id_lista) == len(csempek) and id_lista != [c["id"] for c in csempek]:
            lekepezes = {c["id"]: c for c in csempek}
            elr["csempek"] = [lekepezes[i] for i in id_lista if i in lekepezes]
            st.rerun()

    st.markdown("---")
    st.markdown("### ✏️ Csempék nevének, ikonjának és láthatóságának szerkesztése")
    for idx, cs in enumerate(list(csempek)):
        st.markdown(f"<div style='color:#D4AF37;font-weight:800;margin-top:6px;'>#{idx+1}. pozíció</div>", unsafe_allow_html=True)
        r1, r2, r3 = st.columns([0.9, 1.0, 4.5])
        cs["aktiv"] = r1.checkbox("Aktív", value=cs.get("aktiv", True), key=f"adm_akt_{cs['id']}")
        cs["ikon"] = r2.text_input("Ikon", value=cs.get("ikon", ""), key=f"adm_ik_{cs['id']}")
        cs["nev"] = r3.text_input("Csempe neve", value=cs.get("nev", ""), key=f"adm_nv_{cs['id']}")

    st.markdown("---")
    st.markdown("### 🔐 Ügyvezetői PIN-kód Védelem (Pénzügyek & Beállítások)")
    pc1, pc2 = st.columns([1.2, 1.8])
    elr["pin_aktiv"] = pc1.checkbox("PIN-védelem bekapcsolása", value=bool(elr.get("pin_aktiv", False)), key="adm_pin_chk")
    elr["admin_pin"] = pc2.text_input("Ügyvezetői PIN-kód (pl. 1234):", value=str(elr.get("admin_pin", "")), type="password", max_chars=8, key="adm_pin_val")

    st.markdown("---")
    st.markdown("### 📦 Teljes Rendszer Biztonsági Mentés (ZIP Archívum)")
    if st.button("🗜️ TELJES BIZTONSÁGI MENTÉS KÉSZÍTÉSE MOST", use_container_width=True, key="adm_zip_btn"):
        import zipfile
        from io import BytesIO
        os.makedirs("Biztonsagi_Mentesek", exist_ok=True)
        z_nev = f"CL-AquaPipe_Teljes_Mentes_{datetime.now().strftime('%Y%m%d_%H%M')}.zip"
        z_ut = os.path.join("Biztonsagi_Mentesek", z_nev)
        buf = BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for fn in os.listdir("."):
                if fn.endswith((".json", ".csv", ".db", ".png", ".pdf")):
                    zf.write(fn)
            for mappa_n in ["Mentett_PDF_Ajanlatok", "Mentett_PDF_Arajanlatok", "PDF_Ajanlatok", "helyszini_fotok"]:
                if os.path.isdir(mappa_n):
                    for root_d, _, files_d in os.walk(mappa_n):
                        for fd in files_d:
                            zf.write(os.path.join(root_d, fd))
        z_bytes = buf.getvalue()
        open(z_ut, "wb").write(z_bytes)
        st.success(f"✅ Biztonsági mentés elkészült: {z_ut} ({len(z_bytes)//1024} KB)")
        st.download_button("⬇️ ZIP Mentés letöltése számítógépre", data=z_bytes, file_name=z_nev, mime="application/zip", use_container_width=True, key="adm_zip_dl")

    if st.button("💾 ADMINISZTRÁTORI MÓDOSÍTÁSOK MENTÉSE & SZINKRONIZÁLÁSA", type="primary", use_container_width=True, key="adm_ment"):
        if not elr.get("pin_aktiv"): elr["admin_pin"] = ""
        km.elrendezes_ment(sb, elr)
        st.session_state["elrendezes"] = elr
        st.session_state["pin_feloldva"] = False
        st.success("✅ Csempe-elrendezés elmentve és szinkronizálva!")
        st.rerun()
    st.stop()

elif st.session_state["aktiv_oldal"] == "bovitmenyek":
    if st.button("⬅ Vissza a főoldalra", key="bov_vissza"): st.session_state["aktiv_oldal"] = "fooldal"; st.rerun()
    try:
        import bovitmeny_fogado as _bf; _bf.render_bovitmeny_kozpont(sb)
    except Exception as _bh:
        st.error(f"Bővítmény-fogadó hiba: {_bh}")
elif st.session_state["aktiv_oldal"] == "uj_szerzodes":
    import importlib, szerzodes_varazslo as szv_m
    # importlib.reload(szv_m)
    szv_m.render_vallalkozasi_szerzodes_varazslo(sb)

elif st.session_state["aktiv_oldal"] == "uj_projekt":
    import dokumentumok as dok
    import iranyitoszamok as irsz_mod
    import fitz

    if "proj_uj" not in st.session_state:
        st.session_state["proj_uj"] = {
            "lepes": 0,
            "dok_tipus": "Tételes Árajánlat",
            "javito_forras": "",
            "ugyfel": {"nev": "", "irsz": "", "varos": "", "utca": "", "tel": "", "email": "", "adoszam": ""},
            "tetelek": [],
            "fizetes": "Átutalás (8 nap)",
            "zaradekok": (list(sz.keys()) if isinstance((sz:=st.session_state["profil"].get("szakmak",[])),dict) else list(sz)) if isinstance(st.session_state["profil"].get("szakmak"), dict) else list(st.session_state["profil"].get("szakmak", [])),
            "pipak": {"garancia": True, "helyszin_tiszta": True, "anyag_eloleg": False, "utemterv": True},
            "megjegyzes": "",
            "fotok_elotte": []
        }

    pu = st.session_state["proj_uj"]
    c_top1, c_top2 = st.columns([4, 1])
    c_top1.markdown(f"<div class='kartya-doboz' style='padding:10px 14px;margin:0;'><b>📄 Új Projekt / Fődokumentum Varázsló</b> {pu.get('javito_forras', '')}</div>", unsafe_allow_html=True)
    if c_top2.button("❌ Bezárás", use_container_width=True):
        del st.session_state["proj_uj"]
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()

    import importlib, varazslo_bovites as vb
    pass
    LEPESEK = ["1. Típus & Ügyfél", "2. Műszaki & Statika", "3. Tételek (Online/TERC)", "4. Záradékok & [X]", "5. Előtte Fotók", "6. Aláírás & PDF"]
    l_cols = st.columns(6)
    for li, ln in enumerate(LEPESEK):
        if l_cols[li].button(f"🟡 {ln}" if li == pu["lepes"] else ln, key=f"pl_{li}", use_container_width=True):
            pu["lepes"] = li
            st.rerun()
    try:
        import felmeres_atadas_modul as _fam
        _fam.render_felmeres_atadas(sb, km, pu)
    except Exception:
        pass
    if vb.render_elso_negy_oldal(sb, pu): pass
    elif vb.render_masodik_oldal(pu): pass
    elif pu["lepes"] == 2 and "árajánlat" not in str(pu.get("dok_tipus", "")).lower() and "arajanlat" not in str(pu.get("dok_tipus", "")).lower():
        import raktar_kozponti as _rk_v1
        _rk_v1.varazslo_raktar_beilleszto(pu.setdefault("tetelek", []), str(pu.get("sorszam", "")), "proj_raktar")
        vb.render_harmadik_negyedik_otodik(pu)
    elif vb.render_harmadik_negyedik_otodik(pu): pass
    elif pu["lepes"] == 5:
        st.subheader("6. Digitális Aláírás, Nyomdakész PDF & Mentés a Projektek közé")
        components.html(base64.b64decode("PGRpdiBzdHlsZT0nYm9yZGVyOjJweCBzb2xpZCAjRDRBRjM3O2JvcmRlci1yYWRpdXM6MTBweDtiYWNrZ3JvdW5kOiNGRkY7cGFkZGluZzo4cHg7Jz48Y2FudmFzIGlkPSdwX3BhZCcgd2lkdGg9JzUwMCcgaGVpZ2h0PScxNTAnIHN0eWxlPSd3aWR0aDoxMDAlO2hlaWdodDoxNTBweDt0b3VjaC1hY3Rpb246bm9uZTtjdXJzb3I6Y3Jvc3NoYWlyOyc+PC9jYW52YXM+PGRpdiBzdHlsZT0nZGlzcGxheTpmbGV4O2dhcDo4cHg7bWFyZ2luLXRvcDo2cHg7Jz48YnV0dG9uIHR5cGU9J2J1dHRvbicgb25jbGljaz0idmFyIGM9ZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoJ3BfcGFkJyk7Yy5nZXRDb250ZXh0KCcyZCcpLmNsZWFyUmVjdCgwLDAsYy53aWR0aCxjLmhlaWdodCk7IiBzdHlsZT0nZmxleDoxO3BhZGRpbmc6MTBweDtiYWNrZ3JvdW5kOiM0NTVBNjQ7Y29sb3I6I0ZGRjtmb250LXdlaWdodDpib2xkO2JvcmRlcjpub25lO2JvcmRlci1yYWRpdXM6OHB4O2N1cnNvcjpwb2ludGVyOyc+VMO2cmzDqXM8L2J1dHRvbj48YnV0dG9uIHR5cGU9J2J1dHRvbicgb25jbGljaz0idmFyIGQ9ZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoJ3BfcGFkJykudG9EYXRhVVJMKCdpbWFnZS9wbmcnKTt2YXIgZG9jcz1bZG9jdW1lbnRdO3RyeXtpZih3aW5kb3cucGFyZW50JiZ3aW5kb3cucGFyZW50LmRvY3VtZW50KWRvY3MucHVzaCh3aW5kb3cucGFyZW50LmRvY3VtZW50KTt9Y2F0Y2goZSl7fXRyeXtpZih3aW5kb3cudG9wJiZ3aW5kb3cudG9wLmRvY3VtZW50KWRvY3MucHVzaCh3aW5kb3cudG9wLmRvY3VtZW50KTt9Y2F0Y2goZSl7fWZvcih2YXIgaz0wO2s8ZG9jcy5sZW5ndGg7aysrKXt2YXIgdD1kb2NzW2tdLnF1ZXJ5U2VsZWN0b3JBbGwoJ3RleHRhcmVhJyk7Zm9yKHZhciBpPTA7aTx0Lmxlbmd0aDtpKyspe2lmKHRbaV0uZ2V0QXR0cmlidXRlKCdhcmlhLWxhYmVsJyk9PT0nUF9BTCd8fCh0W2ldLnBsYWNlaG9sZGVyJiZ0W2ldLnBsYWNlaG9sZGVyLmluZGV4T2YoJ1BfQUwnKSE9PS0xKSl7dFtpXS5mb2N1cygpO09iamVjdC5nZXRPd25Qcm9wZXJ0eURlc2NyaXB0b3Iod2luZG93LkhUTUxUZXh0QXJlYUVsZW1lbnQucHJvdG90eXBlLCd2YWx1ZScpLnNldC5jYWxsKHRbaV0sZCk7dFtpXS5kaXNwYXRjaEV2ZW50KG5ldyBFdmVudCgnaW5wdXQnLHtidWJibGVzOnRydWV9KSk7dFtpXS5kaXNwYXRjaEV2ZW50KG5ldyBFdmVudCgnY2hhbmdlJyx7YnViYmxlczp0cnVlfSkpO3RbaV0uYmx1cigpO319dmFyIGJzPWRvY3Nba10ucXVlcnlTZWxlY3RvckFsbCgnYnV0dG9uJyk7Zm9yKHZhciBqPTA7ajxicy5sZW5ndGg7aisrKXtpZihic1tqXS5pbm5lclRleHQmJmJzW2pdLmlubmVyVGV4dC5pbmRleE9mKCdBbMOhw61yw6FzIHLDoWhlbHllesOpc2UnKSE9PS0xKXtzZXRUaW1lb3V0KChmdW5jdGlvbihiKXtyZXR1cm4gZnVuY3Rpb24oKXtiLmNsaWNrKCk7fTt9KShic1tqXSksMTgwKTt9fX0iIHN0eWxlPSdmbGV4OjI7cGFkZGluZzoxMHB4O2JhY2tncm91bmQ6IzBCMjU0NTtjb2xvcjojRDRBRjM3O2ZvbnQtd2VpZ2h0OmJvbGQ7Ym9yZGVyOm5vbmU7Ym9yZGVyLXJhZGl1czo4cHg7Y3Vyc29yOnBvaW50ZXI7Jz5NZWdyZW5kZWzFkSBhbMOhw61yw6Fzw6FuYWsgcsO2Z3rDrXTDqXNlPC9idXR0b24+PC9kaXY+PC9kaXY+PHNjcmlwdD52YXIgYz1kb2N1bWVudC5nZXRFbGVtZW50QnlJZCgncF9wYWQnKSx4PWMuZ2V0Q29udGV4dCgnMmQnKSxyPWZhbHNlO3gubGluZVdpZHRoPTM7eC5saW5lQ2FwPSdyb3VuZCc7eC5zdHJva2VTdHlsZT0nIzBCMjU0NSc7Yy5vbnRvdWNoc3RhcnQ9Yy5vbm1vdXNlZG93bj1lPT57ZS5wcmV2ZW50RGVmYXVsdCgpO3I9dHJ1ZTt2YXIgYj1jLmdldEJvdW5kaW5nQ2xpZW50UmVjdCgpLHQ9ZS50b3VjaGVzP2UudG91Y2hlc1swXTplO3guYmVnaW5QYXRoKCk7eC5tb3ZlVG8oKHQuY2xpZW50WC1iLmxlZnQpKihjLndpZHRoL2Iud2lkdGgpLCh0LmNsaWVudFktYi50b3ApKihjLmhlaWdodC9iLmhlaWdodCkpO307Yy5vbnRvdWNobW92ZT1jLm9ubW91c2Vtb3ZlPWU9PntpZighcilyZXR1cm47ZS5wcmV2ZW50RGVmYXVsdCgpO3ZhciBiPWMuZ2V0Qm91bmRpbmdDbGllbnRSZWN0KCksdD1lLnRvdWNoZXM/ZS50b3VjaGVzWzBdOmU7eC5saW5lVG8oKHQuY2xpZW50WC1iLmxlZnQpKihjLndpZHRoL2Iud2lkdGgpLCh0LmNsaWVudFktYi50b3ApKihjLmhlaWdodC9iLmhlaWdodCkpO3guc3Ryb2tlKCk7fTtjLm9udG91Y2hlbmQ9Yy5vbm1vdXNldXA9KCk9PnI9ZmFsc2U7PC9zY3JpcHQ+").decode("utf-8"), height=225)
        st.button("📡 Aláírás ráhelyezése a PDF-re", key="p_al_sync_btn")
        al_b64 = st.text_area("P_AL", height=68, placeholder="P_AL_DATA", label_visibility="collapsed")
        if al_b64 and al_b64.startswith("data:image/png;base64,") and st.session_state.get("p_utolso_al") != al_b64:
            open("ugyfel_alairas_akt.png", "wb").write(base64.b64decode(al_b64.split(",")[1]))
            st.session_state["p_utolso_al"] = al_b64
            st.rerun()
        up_p_al = st.file_uploader("Vagy aláíráskép feltöltése (PNG/JPG):", type=["png", "jpg", "jpeg"], key="p_al_up_file")
        if up_p_al and st.button("💾 Feltöltött aláírás ráhelyezése", key="p_al_up_btn"):
            open("ugyfel_alairas_akt.png", "wb").write(up_p_al.getvalue())
            st.rerun()
        if os.path.exists("ugyfel_alairas_akt.png"):
            ac1, ac2, ac3 = st.columns([2.2, 1.3, 1])
            ac1.success("✅ Megrendelő aláírása rögzítve és ráhelyezve a dokumentumra!")
            ac2.image("ugyfel_alairas_akt.png", width=160)
            if ac3.button("🗑️ Aláírás törlése", key="p_al_del"):
                os.remove("ugyfel_alairas_akt.png")
                st.session_state["p_utolso_al"] = ""
                st.rerun()

        u = pu["ugyfel"]
        if hasattr(km, "auto_torzs_ugyfel_mentes_teljes"):
            km.auto_torzs_ugyfel_mentes_teljes(u, pu.get("dok_tipus", "Új Projekt"))
        prof_snap = json.loads(json.dumps(st.session_state["profil"]))
        ssz_elo = pu.get("elozetes_ssz") or km.uj_csomag_sorszam(sb, "PROJEKT")
        pu["elozetes_ssz"] = ssz_elo
        ma_str = datetime.now().strftime("%Y.%m.%d.")
        veg = sum(km.szam_tisztit(x["Összesen"]) for x in pu["tetelek"])
        cs_adat = vb.osszeallit_cs_adat(pu, u, prof_snap, ssz_elo, ma_str, veg)
        import dokumentumok as dok
        pdf_bytes = dok.general_hivatalos_dokumentum(cs_adat).getvalue()
        if st.button("👁️ PDF Előnézet megtekintése (Oldalkép)", key="p_pdf_prev_btn", use_container_width=True):
            st.session_state["p_pdf_prev_aktiv"] = not st.session_state.get("p_pdf_prev_aktiv", False)
        if st.session_state.get("p_pdf_prev_aktiv"):
            try:
                import fitz as _fz_p
                doc_v = _fz_p.open(stream=pdf_bytes, filetype="pdf")
                st.info(f"📄 Elkészült dokumentum oldalképei ({len(doc_v)} oldal):")
                for pi in range(len(doc_v)):
                    st.image(doc_v.load_page(pi).get_pixmap(dpi=170).tobytes("png"), caption=f"{pi+1}. oldal", use_container_width=True)
                doc_v.close()
            except Exception as _ep:
                st.error(f"Oldalkép megjelenítési hiba: {_ep}")

        if st.button("💾 PROJEKT CSOMAG MENTÉSE A FELHŐBE", type="primary", use_container_width=True):
            def _proj_up(utv, adat_b, mime_t):
                import httpx, time
                _sb_c = km.get_sb()
                _url = f"{_sb_c.supabase_url}/storage/v1/object/{km.BUCKET_NEV}/{utv}"
                _hdr = {"Authorization": f"Bearer {_sb_c.supabase_key}", "apikey": _sb_c.supabase_key, "Content-Type": mime_t, "x-upsert": "true", "Connection": "close"}
                for _pr in range(4):
                    try:
                        with httpx.Client(http2=False, timeout=45.0) as _cl:
                            _r = _cl.post(_url, content=adat_b, headers=_hdr)
                            if _r.status_code < 300: return
                    except Exception:
                        if _pr == 3: raise
                        time.sleep(0.8)
            pdf_nev = f"{ssz_elo}_{km.biztonsagos_nev(pu['dok_tipus'])}.pdf"
            _proj_up(f"csomagok/{ssz_elo}/{pdf_nev}", pdf_bytes, "application/pdf")
            elotte_lista = []
            dok_lista = [{"cim": pu["dok_tipus"], "fajlnev": pdf_nev, "utvonal": f"csomagok/{ssz_elo}/{pdf_nev}", "datum": ma_str}]
            for fi, fk in enumerate(pu["fotok_elotte"]):
                f_path = f"csomagok/{ssz_elo}/elotte/{fi+1}_{km.biztonsagos_nev(fk['nev'])}.jpg"
                _proj_up(f_path, fk["bytes"], "image/jpeg")
                elotte_lista.append({"nev": fk["nev"], "utvonal": f_path})
            if pu["fotok_elotte"]:
                fpdf_bytes = dok.general_fotodokumentacio_pdf(cs_adat, pu["fotok_elotte"], "ELŐTTE ÁLLAPOT").getvalue()
                fpdf_nev = f"{ssz_elo}_Elotte_Fotodokumentacio.pdf"
                _proj_up(f"csomagok/{ssz_elo}/{fpdf_nev}", fpdf_bytes, "application/pdf")
                dok_lista.append({"cim": "Előtte Fotódokumentáció (PDF)", "fajlnev": fpdf_nev, "utvonal": f"csomagok/{ssz_elo}/{fpdf_nev}", "datum": ma_str})
            alap_ssz = pu.get("csatolva_csomaghoz", "")
            if alap_ssz:
                _proj_up(f"csomagok/{alap_ssz}/{pdf_nev}", pdf_bytes, "application/pdf")
                _sb_m = km.get_sb()
                _alap_cs = next((x for x in km.csomagok_betolt(_sb_m) if x.get("sorszam") == alap_ssz), None)
                if _alap_cs:
                    _alap_cs.setdefault("dokumentumok", []).append({"cim": f"Vállalkozási Szerződés ({ssz_elo})", "fajlnev": pdf_nev, "utvonal": f"csomagok/{alap_ssz}/{pdf_nev}", "datum": ma_str})
                    km.csomag_hozzaad_vagy_frissit(_sb_m, _alap_cs)
                del st.session_state["proj_uj"]
                st.success(f"✅ A(z) {ssz_elo} sorszámú Vállalkozási Szerződés csatolva a(z) {alap_ssz} csomaghoz!")
                st.session_state["nyitott_csomag_ssz"] = alap_ssz
                st.session_state["aktiv_oldal"] = "mentett_dok"
                st.rerun()
            uj_cs = {
                "sorszam": ssz_elo, "kategoria": "PROJEKT", "dok_tipus": pu["dok_tipus"],
                "datum": ma_str, "statusz": "AKTÍV", "javito_forras": pu["javito_forras"],
                "ugyfel": u, "vegosszeg": veg, "profil_pillanatkep": prof_snap,
                "dokumentumok": dok_lista,
                "fotok_elotte": elotte_lista, "fotok_kozben": [], "fotok_utana": []
            }
            for _pr in range(3):
                try:
                    km.csomag_hozzaad_vagy_frissit(km.get_sb(), uj_cs)
                    break
                except Exception:
                    if _pr == 2: raise
                    import time; time.sleep(0.6)
            del st.session_state["proj_uj"]
            st.success(f"✅ A(z) {ssz_elo} sorszámú Projekt csomag elmentve!")
            st.session_state["aktiv_oldal"] = "fooldal"
            st.rerun()

# ==============================================================================
# TÖRZSADATBÁZIS (ÜGYFÉLTÖRZS FELVITEL, MÓDOSÍTÁS ÉS VÉGLEGES TÖRLÉS)
# ====================================================================
elif st.session_state["aktiv_oldal"] == "nyomasproba_varazslo":
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="np_vissza_fo"):
        st.session_state["np_dosszie_lock"] = False
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()
    npm.nyomasproba_varazslo_oldal()

elif st.session_state["aktiv_oldal"] == "sos_munka":
    import fitz
    import base64
    import dokumentumok as dok

    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>🚨 SOS Hibaelhárítás & Kármentés Varázsló</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="sos_vissza_fo"):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()

    if "sos_uj" not in st.session_state:
        st.session_state["sos_uj"] = {
            "lepes": 0,
            "javito_forras": "",
            "bejelentes": datetime.now().strftime("%Y.%m.%d. %H:%M"),
            "kierkezes": datetime.now().strftime("%Y.%m.%d. %H:%M"),
            "ingatlan": "Családi ház",
            "ugyfel": {"nev": "", "irsz": "", "varos": "", "utca": "", "tel": "", "email": "", "adoszam": ""},
            "hibak": {
                "csotores_fal": False, "flexibilis_cso": False, "elzaro_hiba": False,
                "bojler_folyas": False, "futes_szivargas": False, "fagykar": False,
                "dugulas_mosogato": False, "dugulas_wc": False, "gepi_spiral": False,
                "magasnyomasu": False, "elontes_elharitas": False, "azonnali_elzaras": True,
                "szakaszolas": False, "ideiglenes": False, "vegleges_javitas": True,
                "nyomasproba_ok": True, "biztosito_dok": True
            },
            "tetelek": st.session_state.pop("elotoltott_tetelek", None) or __import__("sos_sablon_motor").alapsablon_tetelek(),
            "fizetes": "Készpénz",
            "megjegyzes": "",
            "fotok": []
        }
    su = st.session_state["sos_uj"]
    su.setdefault("fotok", [])
    if su.get("lepes") == 2:
        import raktar_kozponti as _rk_sos
        _rk_sos.varazslo_raktar_beilleszto(su.setdefault("tetelek", []), str(su.get("sorszam", "SOS")), "sos_raktar")

    sc1, sc2, sc3, sc4, sc5 = st.columns(5)
    if sc1.button("1. Helyszín & Ügyfél", type="primary" if su["lepes"] == 0 else "secondary", use_container_width=True):
        su["lepes"] = 0; st.rerun()
    if sc2.button("2. SOS Hiba & Kár", type="primary" if su["lepes"] == 1 else "secondary", use_container_width=True):
        su["lepes"] = 1; st.rerun()
    if sc3.button("3. Tételek & Árak", type="primary" if su["lepes"] == 2 else "secondary", use_container_width=True):
        su["lepes"] = 2; st.rerun()
    if sc4.button("4. 📸 Fotók", type="primary" if su["lepes"] == 3 else "secondary", use_container_width=True):
        su["lepes"] = 3; st.rerun()
    if sc5.button("5. Aláírás & Mentés", type="primary" if su["lepes"] == 4 else "secondary", use_container_width=True):
        su["lepes"] = 4; st.rerun()

    import sos_bovites as sbov
    if sbov.render_sos_lepesek_1_4(su, sb, km): pass
    elif su["lepes"] == 4:
        st.subheader("5. Digitális Aláírás, Nyomdakész PDF & Mentés az SOS Munkák közé")
        components.html(base64.b64decode("PGRpdiBzdHlsZT0nYm9yZGVyOjJweCBzb2xpZCAjRDRBRjM3O2JvcmRlci1yYWRpdXM6MTBweDtiYWNrZ3JvdW5kOiNGRkY7cGFkZGluZzo4cHg7Jz48Y2FudmFzIGlkPSdzX3BhZCcgd2lkdGg9JzUwMCcgaGVpZ2h0PScxNTAnIHN0eWxlPSd3aWR0aDoxMDAlO2hlaWdodDoxNTBweDt0b3VjaC1hY3Rpb246bm9uZTtjdXJzb3I6Y3Jvc3NoYWlyOyc+PC9jYW52YXM+PGRpdiBzdHlsZT0nZGlzcGxheTpmbGV4O2dhcDo4cHg7bWFyZ2luLXRvcDo2cHg7Jz48YnV0dG9uIHR5cGU9J2J1dHRvbicgb25jbGljaz0idmFyIGM9ZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoJ3NfcGFkJyk7Yy5nZXRDb250ZXh0KCcyZCcpLmNsZWFyUmVjdCgwLDAsYy53aWR0aCxjLmhlaWdodCk7IiBzdHlsZT0nZmxleDoxO3BhZGRpbmc6MTBweDtiYWNrZ3JvdW5kOiM0NTVBNjQ7Y29sb3I6I0ZGRjtmb250LXdlaWdodDpib2xkO2JvcmRlcjpub25lO2JvcmRlci1yYWRpdXM6OHB4O2N1cnNvcjpwb2ludGVyOyc+VMO2cmzDqXM8L2J1dHRvbj48YnV0dG9uIHR5cGU9J2J1dHRvbicgb25jbGljaz0idmFyIGQ9ZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoJ3NfcGFkJykudG9EYXRhVVJMKCdpbWFnZS9wbmcnKTt2YXIgZG9jcz1bZG9jdW1lbnRdO3RyeXtpZih3aW5kb3cucGFyZW50JiZ3aW5kb3cucGFyZW50LmRvY3VtZW50KWRvY3MucHVzaCh3aW5kb3cucGFyZW50LmRvY3VtZW50KTt9Y2F0Y2goZSl7fXRyeXtpZih3aW5kb3cudG9wJiZ3aW5kb3cudG9wLmRvY3VtZW50KWRvY3MucHVzaCh3aW5kb3cudG9wLmRvY3VtZW50KTt9Y2F0Y2goZSl7fWZvcih2YXIgaz0wO2s8ZG9jcy5sZW5ndGg7aysrKXt2YXIgdD1kb2NzW2tdLnF1ZXJ5U2VsZWN0b3JBbGwoJ3RleHRhcmVhJyk7Zm9yKHZhciBpPTA7aTx0Lmxlbmd0aDtpKyspe2lmKHRbaV0uZ2V0QXR0cmlidXRlKCdhcmlhLWxhYmVsJyk9PT0nU19BTCd8fCh0W2ldLnBsYWNlaG9sZGVyJiZ0W2ldLnBsYWNlaG9sZGVyLmluZGV4T2YoJ1NfQUwnKSE9PS0xKSl7dFtpXS5mb2N1cygpO09iamVjdC5nZXRPd25Qcm9wZXJ0eURlc2NyaXB0b3Iod2luZG93LkhUTUxUZXh0QXJlYUVsZW1lbnQucHJvdG90eXBlLCd2YWx1ZScpLnNldC5jYWxsKHRbaV0sZCk7dFtpXS5kaXNwYXRjaEV2ZW50KG5ldyBFdmVudCgnaW5wdXQnLHtidWJibGVzOnRydWV9KSk7dFtpXS5kaXNwYXRjaEV2ZW50KG5ldyBFdmVudCgnY2hhbmdlJyx7YnViYmxlczp0cnVlfSkpO3RbaV0uYmx1cigpO319dmFyIGJzPWRvY3Nba10ucXVlcnlTZWxlY3RvckFsbCgnYnV0dG9uJyk7Zm9yKHZhciBqPTA7ajxicy5sZW5ndGg7aisrKXtpZihic1tqXS5pbm5lclRleHQmJmJzW2pdLmlubmVyVGV4dC5pbmRleE9mKCdBbMOhw61yw6FzIHLDoWhlbHllesOpc2UnKSE9PS0xKXtzZXRUaW1lb3V0KChmdW5jdGlvbihiKXtyZXR1cm4gZnVuY3Rpb24oKXtiLmNsaWNrKCk7fTt9KShic1tqXSksMTgwKTt9fX0iIHN0eWxlPSdmbGV4OjI7cGFkZGluZzoxMHB4O2JhY2tncm91bmQ6IzBCMjU0NTtjb2xvcjojRDRBRjM3O2ZvbnQtd2VpZ2h0OmJvbGQ7Ym9yZGVyOm5vbmU7Ym9yZGVyLXJhZGl1czo4cHg7Y3Vyc29yOnBvaW50ZXI7Jz5NZWdyZW5kZWzFkSBhbMOhw61yw6Fzw6FuYWsgcsO2Z3rDrXTDqXNlPC9idXR0b24+PC9kaXY+PC9kaXY+PHNjcmlwdD52YXIgYz1kb2N1bWVudC5nZXRFbGVtZW50QnlJZCgnc19wYWQnKSx4PWMuZ2V0Q29udGV4dCgnMmQnKSxyPWZhbHNlO3gubGluZVdpZHRoPTM7eC5saW5lQ2FwPSdyb3VuZCc7eC5zdHJva2VTdHlsZT0nIzBCMjU0NSc7Yy5vbnRvdWNoc3RhcnQ9Yy5vbm1vdXNlZG93bj1lPT57ZS5wcmV2ZW50RGVmYXVsdCgpO3I9dHJ1ZTt2YXIgYj1jLmdldEJvdW5kaW5nQ2xpZW50UmVjdCgpLHQ9ZS50b3VjaGVzP2UudG91Y2hlc1swXTplO3guYmVnaW5QYXRoKCk7eC5tb3ZlVG8oKHQuY2xpZW50WC1iLmxlZnQpKihjLndpZHRoL2Iud2lkdGgpLCh0LmNsaWVudFktYi50b3ApKihjLmhlaWdodC9iLmhlaWdodCkpO307Yy5vbnRvdWNobW92ZT1jLm9ubW91c2Vtb3ZlPWU9PntpZighcilyZXR1cm47ZS5wcmV2ZW50RGVmYXVsdCgpO3ZhciBiPWMuZ2V0Qm91bmRpbmdDbGllbnRSZWN0KCksdD1lLnRvdWNoZXM/ZS50b3VjaGVzWzBdOmU7eC5saW5lVG8oKHQuY2xpZW50WC1iLmxlZnQpKihjLndpZHRoL2Iud2lkdGgpLCh0LmNsaWVudFktYi50b3ApKihjLmhlaWdodC9iLmhlaWdodCkpO3guc3Ryb2tlKCk7fTtjLm9udG91Y2hlbmQ9Yy5vbm1vdXNldXA9KCk9PnI9ZmFsc2U7PC9zY3JpcHQ+").decode("utf-8"), height=225)
        st.button("📡 Aláírás ráhelyezése a PDF-re", key="s_al_sync_btn")
        al_b64 = st.text_area("S_AL", height=68, placeholder="S_AL_DATA", label_visibility="collapsed")
        if al_b64 and al_b64.startswith("data:image/png;base64,") and st.session_state.get("s_utolso_al") != al_b64:
            open("ugyfel_alairas_akt.png", "wb").write(base64.b64decode(al_b64.split(",")[1])); st.session_state["s_utolso_al"] = al_b64; st.rerun()
        up_s_al = st.file_uploader("Vagy aláíráskép feltöltése (PNG/JPG):", type=["png", "jpg", "jpeg"], key="s_al_up_file")
        if up_s_al and st.button("💾 Feltöltött aláírás ráhelyezése", key="s_al_up_btn"):
            open("ugyfel_alairas_akt.png", "wb").write(up_s_al.getvalue()); st.rerun()
        if os.path.exists("ugyfel_alairas_akt.png"):
            ac1, ac2, ac3 = st.columns([2.2, 1.3, 1])
            ac1.success("✅ Megrendelő aláírása rögzítve!")
            ac2.image("ugyfel_alairas_akt.png", width=160)
            if ac3.button("🗑️ Aláírás törlése", key="s_al_del"): os.remove("ugyfel_alairas_akt.png"); st.session_state["s_utolso_al"] = ""; st.rerun()
        prof_snap = dict(st.session_state["profil"])
        u = su["ugyfel"]
        if hasattr(km, "auto_torzs_ugyfel_mentes_teljes"): km.auto_torzs_ugyfel_mentes_teljes(u, "SOS Munkalap")
        ssz_elo = su.get("elozetes_ssz") or km.uj_csomag_sorszam(sb, "SOS")
        su["elozetes_ssz"] = ssz_elo
        ma_str = datetime.now().strftime("%Y.%m.%d.")
        cs_adat = sbov.osszeallit_sos_cs_adat(su, prof_snap, ssz_elo, ma_str, km, dok)
        veg = km.szam_tisztit(cs_adat.get("vegosszeg", 0))
        pdf_bytes = dok.general_hivatalos_dokumentum(cs_adat).getvalue()
        if st.button("👁️ PDF Előnézet megtekintése (Oldalkép)", use_container_width=True, key="sos_prev_btn"):
            st.session_state["sos_pdf_prev_aktiv"] = not st.session_state.get("sos_pdf_prev_aktiv", False)
        if st.session_state.get("sos_pdf_prev_aktiv"):
            try:
                import fitz as _fz_sos
                doc_v = _fz_sos.open(stream=pdf_bytes, filetype="pdf")
                for pi in range(len(doc_v)): st.image(doc_v.load_page(pi).get_pixmap(dpi=170).tobytes("png"), caption=f"{pi+1}. oldal", use_container_width=True)
                doc_v.close()
            except Exception as _esos: st.error(f"Oldalkép hiba: {_esos}")

        import time as _t
        import urllib.request as _ur
        def _sos_up(utv, ad, mm):
            try:
                return sb.storage.from_(km.BUCKET_NEV).upload(utv, ad, {"content-type": mm, "x-upsert": "true"})
            except Exception:
                url = f"{sb.supabase_url}/storage/v1/object/{km.BUCKET_NEV}/{utv}"
                req = _ur.Request(url, data=ad, method="POST")
                req.add_header("Authorization", f"Bearer {sb.supabase_key}")
                req.add_header("apikey", sb.supabase_key)
                req.add_header("Content-Type", mm)
                req.add_header("x-upsert", "true")
                with _ur.urlopen(req, timeout=30) as r:
                    return r.read()
        if st.button("💾 SOS CSOMAG MENTÉSE A FELHŐBE", type="primary", use_container_width=True, key="sos_save_btn"):
            if not u.get("nev", "").strip():
                st.error("⚠️ Add meg a bejelentő / megrendelő nevét az 1. lépésben!")
            else:
                pdf_nev = f"{ssz_elo}_SOS_Munkalap.pdf"
                _sos_up(f"csomagok/{ssz_elo}/{pdf_nev}", pdf_bytes, "application/pdf")
                elotte_lista = []
                dok_lista = [{"cim": "SOS Hibaelhárítási Munkalap", "fajlnev": pdf_nev, "utvonal": f"csomagok/{ssz_elo}/{pdf_nev}", "datum": ma_str}]
                for fi, fk in enumerate(su["fotok"]):
                    f_path = f"csomagok/{ssz_elo}/elotte/{fi+1}_{km.biztonsagos_nev(fk['nev'])}.jpg"
                    _sos_up(f_path, fk["bytes"], "image/jpeg")
                    elotte_lista.append({"nev": fk["nev"], "utvonal": f_path})
                if su["fotok"]:
                    fpdf_bytes = dok.general_fotodokumentacio_pdf(cs_adat, su["fotok"], "SOS KÁRHELYSZÍN & HIBAELHÁRÍTÁS").getvalue()
                    fpdf_nev = f"{ssz_elo}_SOS_Fotodokumentacio.pdf"
                    _sos_up(f"csomagok/{ssz_elo}/{fpdf_nev}", fpdf_bytes, "application/pdf")
                    dok_lista.append({"cim": "SOS Fotódokumentáció (PDF)", "fajlnev": fpdf_nev, "utvonal": f"csomagok/{ssz_elo}/{fpdf_nev}", "datum": ma_str})
                uj_cs = {
                    "sorszam": ssz_elo, "kategoria": "SOS", "dok_tipus": "SOS Hibaelhárítási Munkalap",
                    "datum": ma_str, "statusz": "AKTÍV", "javito_forras": su.get("javito_forras", ""),
                    "ugyfel": u, "vegosszeg": veg, "profil_pillanatkep": prof_snap,
                    "dokumentumok": dok_lista,
                    "fotok_elotte": elotte_lista, "fotok_kozben": [], "fotok_utana": []
                }
                km.csomag_hozzaad_vagy_frissit(sb, uj_cs)
                del st.session_state["sos_uj"]
                st.success(f"✅ A(z) {ssz_elo} sorszámú SOS csomag elmentve az SOS Munkák közé!")
                st.session_state["aktiv_oldal"] = "fooldal"
                st.rerun()
        try:
            import sos_atadas_hid as _sah
            def _gyors_sos_ment():
                _uj_c = {"sorszam": ssz_elo, "kategoria": "SOS", "dok_tipus": "SOS Hibaelhárítási Munkalap", "datum": ma_str, "statusz": "AKTÍV", "javito_forras": su.get("javito_forras", ""), "ugyfel": u, "vegosszeg": veg, "profil_pillanatkep": prof_snap, "dokumentumok": [], "fotok_elotte": [], "fotok_kozben": [], "fotok_utana": []}
                km.csomag_hozzaad_vagy_frissit(sb, _uj_c)
            _sah.render_sos_gyors_atadas(su, u, ssz_elo, _gyors_sos_ment)
        except Exception:
            pass
        sbov.sos_nav_gombok(su, 4, None, kihagy_callback=lambda: (os.remove("ugyfel_alairas_akt.png") if os.path.exists("ugyfel_alairas_akt.png") else None))
    st.stop()

elif st.session_state["aktiv_oldal"] == "mentett_dok":
    import urllib.parse as _up, urllib.request as _ur
    def _dosszie_dl(utv):
        import os as _os
        helyi = _os.path.join("Mentett_PDF_Ajanlatok", _os.path.basename(str(utv)))
        try:
            return sb.storage.from_(km.BUCKET_NEV).download(utv)
        except Exception:
            try:
                enc = _up.quote(str(utv).lstrip("/"), safe="/")
                url = f"{sb.supabase_url}/storage/v1/object/{km.BUCKET_NEV}/{enc}"
                req = _ur.Request(url, method="GET")
                req.add_header("Authorization", f"Bearer {sb.supabase_key}")
                req.add_header("apikey", sb.supabase_key)
                with _ur.urlopen(req, timeout=30) as r:
                    return r.read()
            except Exception:
                if _os.path.exists(helyi):
                    b = open(helyi, "rb").read()
                    try:
                        km.biztonsagos_upload(sb, utv, b, "application/pdf")
                    except Exception:
                        pass
                    return b
                raise

    import dokumentumok as dok
    import fitz

    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>📁 Mentett Dokumentumok & Projekt-dossziék</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.session_state["nyitott_csomag_ssz"] = None
        st.session_state["foto_varazslo_ssz"] = None
        st.session_state["sztorno_ssz"] = None
        st.rerun()

    csomagok = km.csomagok_betolt(sb)

    # 1. ALABLAK: ADATCSOMAG MEGNYITÁSA (PROJEKT-DOSSZIÉ)
    if st.session_state.get("nyitott_csomag_ssz"):
        ny_ssz = st.session_state["nyitott_csomag_ssz"]
        cs = next((x for x in csomagok if x.get("sorszam") == ny_ssz), None)
        if st.button("⬅️ Vissza a Mentett Dokumentumok listájához", type="primary", use_container_width=True):
            st.session_state["nyitott_csomag_ssz"] = None
            st.session_state["dosszie_pdf_nev"] = None
            st.rerun()
        if cs:
            u = cs.get("ugyfel", {})
            st.markdown(f"<div class='kartya-doboz'><h4 style='color:#D4AF37;margin:0;'>📂 Adatcsomag: {cs['sorszam']} — {u.get('nev', '')}</h4><p style='margin:4px 0 0 0;'>Dátum: {cs.get('datum')} | Státusz: <b>{cs.get('statusz')}</b> | Összeg: <b>{km.szam_tisztit(cs.get('vegosszeg')):,} Ft</b></p></div>", unsafe_allow_html=True)

            if st.session_state.get("dosszie_pdf_nev"):
                p_ut = st.session_state["dosszie_pdf_ut"]
                if st.button("❌ Oldalnézet bezárása", type="primary", use_container_width=True):
                    st.session_state["dosszie_pdf_nev"] = None
                    st.rerun()
                p_bytes = _dosszie_dl(p_ut)
                doc_v = fitz.open(stream=p_bytes, filetype="pdf")
                for pi in range(len(doc_v)):
                    st.image(doc_v.load_page(pi).get_pixmap(dpi=190).tobytes("png"), width=740)
                doc_v.close()
                st.stop()

            if st.session_state.get("aldok_mod") == "potmunka":
                if "pm_varazslo" not in st.session_state or st.session_state["pm_varazslo"].get("alap_ssz") != ny_ssz:
                    st.session_state["pm_varazslo"] = {"alap_ssz": ny_ssz, "lepes": 0, "dok_tipus": "PÓTMUNKA-MEGRENDELŐ ÉS MŰSZAKI MÓDOSÍTÁS", "javito_forras": "", "ugyfel": {"nev": str(u.get("nev","")), "irsz": str(u.get("irsz","")), "varos": str(u.get("varos","")), "utca": str(u.get("utca", u.get("cim",""))), "tel": str(u.get("tel", u.get("telefon",""))), "email": str(u.get("email","")), "adoszam": str(u.get("adoszam",""))}, "tetelek": [], "fizetes": "Készpénz", "zaradekok": list(st.session_state["profil"].get("szakmak",{}).keys()) if isinstance(st.session_state["profil"].get("szakmak"), dict) else list(st.session_state["profil"].get("szakmak",[])), "pipak": {"garancia": True, "helyszin_tiszta": True, "anyag_eloleg": False, "utemterv": True}, "megjegyzes": "", "fotok_elotte": []}
                pmv = st.session_state["pm_varazslo"]
                c_top1, c_top2 = st.columns([4, 1])
                c_top1.markdown(f"<div class='kartya-doboz' style='padding:10px 14px;margin:0;'><b>➕ Pótmunka-megrendelő Varázsló (Alapdokumentum: {ny_ssz})</b> {pmv.get('javito_forras', '')}</div>", unsafe_allow_html=True)
                if c_top2.button("❌ Bezárás", use_container_width=True):
                    del st.session_state["pm_varazslo"]
                    st.session_state["aldok_mod"] = None
                    st.rerun()

                LEPESEK = ["1. Típus & Ügyfél", "2. Tételek (Online/TERC)", "3. Záradékok & [X]", "4. Előtte Fotók", "5. Aláírás & PDF"]
                l_cols = st.columns(5)
                for li, ln in enumerate(LEPESEK):
                    if l_cols[li].button(f"🟡 {ln}" if li == pmv["lepes"] else ln, key=f"pl_{li}", use_container_width=True):
                        pmv["lepes"] = li
                        st.rerun()

                if pmv["lepes"] == 0:
                    st.subheader("1. Megrendelő adatai (Alapdokumentum: {ny_ssz})")
                    pmv["dok_tipus"] = "PÓTMUNKA-MEGRENDELŐ ÉS MŰSZAKI MÓDOSÍTÁS"

                    mentett_u = km.ugyfelek_betolt(sb)
                    val_u = "-- Új ügyfél kézi megadása --"
                    if mentett_u:
                        u_op = ["-- Új ügyfél kézi megadása --"] + [f"{x.get('nev')} — {x.get('irsz', '')} {x.get('varos', '')}, {x.get('utca', x.get('cim', ''))}".strip(", ") for x in mentett_u]
                        val_u = st.selectbox("👥 Gyors kiválasztás a Törzsadatbázisból:", u_op, key="pu_ugyfel_valaszto")
                        if val_u != "-- Új ügyfél kézi megadása --" and st.session_state.get("pu_utolso_val") != val_u:
                            kiv = mentett_u[u_op.index(val_u) - 1]
                            p_irsz = str(kiv.get("irsz", "")).strip()
                            p_varos = str(kiv.get("varos", "")).strip()
                            p_utca = str(kiv.get("utca", "")).strip()
                            if not p_irsz and not p_varos:
                                nyers = str(kiv.get("cim", "")).strip()
                                m = re.match(r"^(\d{4})[\.,\s]+([^,\d]+?)(?:[,\s]+(.+))?$", nyers)
                                if m:
                                    p_irsz, p_varos, p_utca = m.group(1) or "", (m.group(2) or "").strip(), (m.group(3) or "").strip()
                                else:
                                    p_utca = nyers
                            pmv["ugyfel"] = {
                                "nev": str(kiv.get("nev", "")),
                                "irsz": p_irsz,
                                "varos": p_varos,
                                "utca": p_utca,
                                "tel": str(kiv.get("telefon", "")),
                                "email": str(kiv.get("email", "")),
                                "adoszam": str(kiv.get("adoszam", ""))
                            }
                            st.session_state["pu_utolso_val"] = val_u
                            st.rerun()

                    u = pmv["ugyfel"]
                    k_pref = f"pu_{val_u}"
                    u["nev"] = st.text_input("Megrendelő / Cégnév *:", value=u["nev"], key=f"{k_pref}_nev")
                    ca1, ca2, ca3 = st.columns([1, 1.5, 2.5])
                    uj_irsz = ca1.text_input("Irányítószám:", value=u["irsz"], max_chars=4, key=f"{k_pref}_irsz")
                    if uj_irsz != u["irsz"]:
                        u["irsz"] = uj_irsz
                        v = irsz_mod.varos_keres(uj_irsz)
                        if v:
                            u["varos"] = v
                    u["varos"] = ca2.text_input("Város:", value=u["varos"], key=f"{k_pref}_varos")
                    _ujp_munkavegzes_cel = kk.munkavegzes_helyszine_mezok(u, "uj_projekt")
                    if _ujp_munkavegzes_cel:
                        pmv["munkavegzes_helye"] = _ujp_munkavegzes_cel
                        u["munkavegzes_helye"] = _ujp_munkavegzes_cel
                    cb1, cb2, cb3 = st.columns(3)
                    u["tel"] = cb1.text_input("Telefonszám:", value=u["tel"], key=f"{k_pref}_tel")
                    u["email"] = cb2.text_input("E-mail cím:", value=u["email"], key=f"{k_pref}_email")
                    u["adoszam"] = cb3.text_input("Adószám (opcionális):", value=u["adoszam"], key=f"{k_pref}_ado")
                    if st.button("➡️ Tovább a tételekhez", type="primary", use_container_width=True):
                        if not u["nev"].strip():
                            st.error("⚠️ A Megrendelő neve kötelező!")
                        else:
                            pmv["lepes"] = 1
                            st.rerun()

                elif pmv["lepes"] == 1:
                    st.subheader("2. Pótmunka Tételes Árazás (Központi Árazás & Kiszállás)")
                    pm_forras = st.radio("Tétel betöltése:", ["📦 Nagykereskedelmi Anyagok (Árréssel)", "🛠️ Saját Munkadíjak & Rezsióradíj", "🚚 Automatikus Kiszállás (Km)", "✍️ Egyedi kézi tétel"], horizontal=True, key="pm_forras_rad")
                    if pm_forras == "📦 Nagykereskedelmi Anyagok (Árréssel)":
                        pm_ker = st.text_input("Anyag keresése:", key="pm_mat_ker")
                        pm_tal = am.varazslo_anyagok_lekerdez(pm_ker)
                        if pm_tal:
                            pm_op = [f"{x['nev']} [{x['cikkszam']}] — {int(x['eladasi_netto_ar']):,} Ft / {x['egyseg']}".replace(",", " ") for x in pm_tal]
                            _rk_m = {}
                            try:
                                import sqlite3 as _sq
                                _rkp = os.path.join('Helyi_Adatbazis', 'epuletgepeszet_raktar.db')
                                if os.path.exists(_rkp):
                                    _c = _sq.connect(_rkp)
                                    _rk_m = {str(r[0]).lower(): float(r[1] or 0) for r in _c.execute('SELECT megnevezes, SUM(keszlet) FROM raktar_tetelek GROUP BY megnevezes').fetchall()}
                                    _c.close()
                            except Exception:
                                pass
                            def _rk_j(s_txt):
                                nv = s_txt.split(' — ', 1)[0].strip().lower()
                                db = _rk_m.get(nv, 0)
                                return f'{s_txt}  [✅ Raktár: {int(db) if db.is_integer() else db}]' if db != 0 else f'{s_txt}  [⚠️ Raktár: 0]'
                            pm_val_m = st.selectbox("Válassz anyagot:", [_rk_j(x) for x in pm_op], key="pm_mat_sel")
                            pm_val = pm_val_m.split('  [', 1)[0]
                            pmc1, pmc2 = st.columns([1, 2])
                            pm_m = pmc1.number_input("Mennyiség:", min_value=0.1, value=1.0, step=0.5, key="pm_mat_m")
                            if pmc2.button("➕ Anyag hozzáadása a pótmunkához", type="primary", key="pm_mat_add"):
                                kiv = pm_tal[pm_op.index(pm_val)]
                                ear = int(kiv["eladasi_netto_ar"])
                                pmv["tetelek"].append({"Típus": "Anyag", "Megnevezés": kiv["nev"], "Mennyiség": pm_m, "Egység": kiv["egyseg"], "Egységár": ear, "Összesen": int(round(pm_m * ear))})
                                st.rerun()
                    elif pm_forras == "🛠️ Saját Munkadíjak & Rezsióradíj":
                        pm_md = am.varazslo_munkadijak_lekerdez(sos_mod=False)
                        if pm_md:
                            pm_opm = [f"[{x['kategoria']}] {x['nev']} — {int(x['egysegar']):,} Ft / {x['egyseg']}".replace(",", " ") for x in pm_md]
                            pm_valm = st.selectbox("Válassz saját eljárást / óradíjat:", pm_opm, key="pm_md_sel")
                            pmc1, pmc2 = st.columns([1, 2])
                            pm_mm = pmc1.number_input("Menny. / Óra:", min_value=0.1, value=1.0, step=0.5, key="pm_md_m")
                            if pmc2.button("➕ Munkadíj hozzáadása", type="primary", key="pm_md_add"):
                                kiv = pm_md[pm_opm.index(pm_valm)]
                                ear = int(kiv["egysegar"])
                                pmv["tetelek"].append({"Típus": "Munkadíj", "Megnevezés": kiv["nev"], "Mennyiség": pm_mm, "Egység": kiv["egyseg"], "Egységár": ear, "Összesen": int(round(pm_mm * ear))})
                                st.rerun()
                    elif pm_forras == "🚚 Automatikus Kiszállás (Km)": 
                        pu_u = pmv.get("ugyfel", {}) 
                        pm_cel = (kk.cim_osszeallit_6(pu_u, csak_terkep=True) or pmv.get("munkavegzes_helye", "").strip() or kk.aktiv_erkezesi_cim() or f"{pu_u.get('irsz','')} {pu_u.get('varos','')}, {pu_u.get('utca','')}".strip(", ")).strip() 
                        st.caption(f"Célállomás: **{pm_cel or 'Nincs megadva ügyfélcím'}** (Kiindulás: vállalkozói székhely)") 
                        pmk1, pmk2 = st.columns([1, 2]) 
                        pm_kezi_km = pmk1.number_input("Kézi km felülírás (0 = automatikus):", min_value=0.0, value=0.0, step=1.0, key="pm_kezi_km_inp") 
                        if pmk2.button("🚚 Kiszállási díj kiszámítása és beszúrása", type="primary", key="pm_km_btn"): 
                            res = tp.szekhely_kiszallas_kalkulacio(pm_cel, sos_mod=False, manualis_km=pm_kezi_km if pm_kezi_km > 0 else None) 
                            if res.get("sikeres"): 
                                dij = int(res.get("osszeg_netto", 0)) 
                                cel_kiir = pm_cel or kk.aktiv_erkezesi_cim() or "Helyszín" 
                                pmv["tetelek"].append({"Típus": "Kiszállás", "Megnevezés": f"Pótmunka kiszállási díj ({res['szekhely']} -^> {cel_kiir}, {res['egyszeri_km']} km)", "Mennyiség": 1, "Egység": "alkalom", "Egységár": dij, "Összesen": dij}) 
                                st.rerun() 
                            else: 
                                st.error(f"⚠️ {res.get('hiba', 'Sikertelen távolságszámítás')}") 
                    else:
                        et_tip = st.selectbox("Tétel kategóriája:", ["Előkészítési munkálatok", "Munkadíj", "Anyag"], key="pm_kt_tip")
                        et_nev = st.text_input("Tétel megnevezése:", key="pm_kt_nev")
                        ec1, ec2, ec3 = st.columns([1, 1.2, 1.3])
                        et_menny = ec1.number_input("Mennyiség:", min_value=1, value=1, key="pm_kt_m")
                        et_egys = ec2.selectbox("Mértékegység:", km.MERTEKEGYSEGEK, key="pm_kt_e")
                        et_ar = ec3.number_input("Egységár (Ft):", min_value=0, value=4500, step=500, key="pm_kt_a")
                        if st.button("➕ Tétel rögzítése", type="primary", key="pm_kt_add") and et_nev.strip():
                            pmv["tetelek"].append({"Típus": et_tip, "Megnevezés": et_nev.strip(), "Mennyiség": et_menny, "Egység": et_egys, "Egységár": et_ar, "Összesen": et_menny * et_ar})
                            st.rerun()

                    for i, it in enumerate(pmv["tetelek"]):
                        c1, c2 = st.columns([5, 0.6])
                        eg = it.get("Egység", "db")
                        c1.write(f"**{i+1}. [{it['Típus']}]** {it['Megnevezés']} ({it['Mennyiség']} {eg} × {it['Egységár']:,} Ft/{eg}) = **{it['Összesen']:,} Ft**")
                        if c2.button("🗑️", key=f"p_del_{i}"):
                            pmv["tetelek"].pop(i)
                            st.rerun()

                    veg = sum(km.szam_tisztit(x["Összesen"]) for x in pmv["tetelek"])
                    st.success(f"💰 **Mindösszesen:** {veg:,} Ft".replace(",", " "))
                    if st.button("➡️ Tovább a záradékokhoz", type="primary", use_container_width=True):
                        pmv["lepes"] = 2
                        st.rerun()
                elif pmv["lepes"] == 2:
                    st.subheader("3. Szakmaspecifikus Záradékok, Jelölőnégyzetek & Megjegyzés")
                    pmv["fizetes"] = st.selectbox("Fizetési mód:", ["Készpénz", "Azonnali banki átutalás", "Átutalás (8 napos fizetési határidő)", "50% anyagelőleg + 50% átadáskor"], index=0)
                    pmv["zaradekok"] = st.multiselect("Beemelendő szakmai szerződéses záradékok:", list(km.SZAKMAI_SZERZODES_ZARADEKOK.keys()), default=[z for z in pmv["zaradekok"] if z in km.SZAKMAI_SZERZODES_ZARADEKOK])
                    pp = pmv["pipak"]
                    pp["garancia"] = st.checkbox("[ X ] A Vállalkozó az elvégzett munkára a hatályos jogszabályok szerinti jótállást és szavatosságot vállalja.", value=pp["garancia"])
                    pp["helyszin_tiszta"] = st.checkbox("[ X ] A Megrendelő a munkaterületet munkavégzésre alkalmas állapotban biztosítja.", value=pp["helyszin_tiszta"])
                    pp["anyag_eloleg"] = st.checkbox("[ X ] Az anyagköltség megrendeléskor esedékes, a munkadíj műszaki átadáskor fizetendő.", value=pp["anyag_eloleg"])
                    pp["utemterv"] = st.checkbox("[ X ] Előre nem látható műszaki akadály esetén a felek Pótmunka-megrendelőt vesznek fel.", value=pp["utemterv"])
                    pmv["megjegyzes"] = st.text_area("Megjegyzés / Egyedi megállapodás:", value=pmv["megjegyzes"], height=110)
                    if st.button("➡️ Tovább az Előtte fotókhoz", type="primary", use_container_width=True):
                        pmv["lepes"] = 3
                        st.rerun()

                elif pmv["lepes"] == 3:
                    st.subheader("4. Előtte Fotódokumentáció (Munkakezdés előtti állapot)")
                    fg1, fg2 = st.columns(2)
                    if fg1.button("📁 Képek feltöltése az eszközről", type="primary", use_container_width=True, key="pm_up_btn"):
                        import tkinter as tk
                        from tkinter import filedialog
                        root_tk = tk.Tk()
                        root_tk.withdraw()
                        root_tk.wm_attributes("-topmost", 1)
                        fajlok = filedialog.askopenfilenames(title="Válassz képeket", filetypes=[("Képfájlok", "*.jpg *.jpeg *.png *.webp")])
                        root_tk.destroy()
                        for utv in fajlok:
                            pmv["fotok_elotte"].append({"nev": os.path.splitext(os.path.basename(utv))[0], "bytes": open(utv, "rb").read()})
                        if fajlok:
                            st.rerun()

                    if fg2.button("📸 Kamera megnyitása / Fotó készítése", use_container_width=True, key="pm_cam_btn"):
                        st.session_state["pm_cam_aktiv"] = not st.session_state.get("p_cam_aktiv", False)
                        st.rerun()

                    if st.session_state.get("p_cam_aktiv"):
                        if "p_cam_idx" not in st.session_state:
                            st.session_state["pm_cam_idx"] = 0
                        kam_p = st.camera_input("📸 Készíts felvételt a kamerával:", key=f"pkam_{st.session_state['p_cam_idx']}")
                        if kam_p:
                            pmv["fotok_elotte"].append({"nev": f"Elotte_foto_{len(pmv['fotok_elotte'])+1}", "bytes": kam_p.getvalue()})
                            st.session_state["pm_cam_idx"] += 1
                            st.rerun()

                    for idx, fk in enumerate(list(pmv["fotok_elotte"])):
                        c1, c2, c3 = st.columns([1, 4, 0.6])
                        c1.image(fk["bytes"], width=80)
                        fk["nev"] = c2.text_input("Fotó elnevezése:", value=fk["nev"], key=f"pe_n_{idx}")
                        if c3.button("🗑️", key=f"pe_d_{idx}"):
                            pmv["fotok_elotte"].pop(idx)
                            st.rerun()
                    if st.button("💾 Fotók rögzítése és tovább az aláíráshoz ➡️", type="primary", use_container_width=True):
                        pmv["lepes"] = 4
                        st.rerun()

                elif pmv["lepes"] == 4:
                    st.subheader("5. Digitális Aláírás, Nyomdakész PDF & Mentés a Dossziéba")
                    components.html(base64.b64decode("PGRpdiBzdHlsZT0nYm9yZGVyOjJweCBzb2xpZCAjRDRBRjM3O2JvcmRlci1yYWRpdXM6MTBweDtiYWNrZ3JvdW5kOiNGRkY7cGFkZGluZzo4cHg7Jz48Y2FudmFzIGlkPSdwbV9wYWQnIHdpZHRoPSc1MDAnIGhlaWdodD0nMTUwJyBzdHlsZT0nd2lkdGg6MTAwJTtoZWlnaHQ6MTUwcHg7dG91Y2gtYWN0aW9uOm5vbmU7Y3Vyc29yOmNyb3NzaGFpcjsnPjwvY2FudmFzPjxkaXYgc3R5bGU9J2Rpc3BsYXk6ZmxleDtnYXA6OHB4O21hcmdpbi10b3A6NnB4Oyc+PGJ1dHRvbiB0eXBlPSdidXR0b24nIG9uY2xpY2s9InZhciBjPWRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCdwbV9wYWQnKTtjLmdldENvbnRleHQoJzJkJykuY2xlYXJSZWN0KDAsMCxjLndpZHRoLGMuaGVpZ2h0KTsiIHN0eWxlPSdmbGV4OjE7cGFkZGluZzoxMHB4O2JhY2tncm91bmQ6IzQ1NUE2NDtjb2xvcjojRkZGO2ZvbnQtd2VpZ2h0OmJvbGQ7Ym9yZGVyOm5vbmU7Ym9yZGVyLXJhZGl1czo4cHg7Y3Vyc29yOnBvaW50ZXI7Jz5Uw7ZybMOpczwvYnV0dG9uPjxidXR0b24gdHlwZT0nYnV0dG9uJyBvbmNsaWNrPSJ2YXIgZD1kb2N1bWVudC5nZXRFbGVtZW50QnlJZCgncG1fcGFkJykudG9EYXRhVVJMKCdpbWFnZS9wbmcnKTt2YXIgZG9jcz1bZG9jdW1lbnRdO3RyeXtpZih3aW5kb3cucGFyZW50JiZ3aW5kb3cucGFyZW50LmRvY3VtZW50KWRvY3MucHVzaCh3aW5kb3cucGFyZW50LmRvY3VtZW50KTt9Y2F0Y2goZSl7fXRyeXtpZih3aW5kb3cudG9wJiZ3aW5kb3cudG9wLmRvY3VtZW50KWRvY3MucHVzaCh3aW5kb3cudG9wLmRvY3VtZW50KTt9Y2F0Y2goZSl7fWZvcih2YXIgaz0wO2s8ZG9jcy5sZW5ndGg7aysrKXt2YXIgdD1kb2NzW2tdLnF1ZXJ5U2VsZWN0b3JBbGwoJ3RleHRhcmVhJyk7Zm9yKHZhciBpPTA7aTx0Lmxlbmd0aDtpKyspe2lmKHRbaV0uZ2V0QXR0cmlidXRlKCdhcmlhLWxhYmVsJyk9PT0nUE1fQUwnfHwodFtpXS5wbGFjZWhvbGRlciYmdFtpXS5wbGFjZWhvbGRlci5pbmRleE9mKCdQTV9BTCcpIT09LTEpKXt0W2ldLmZvY3VzKCk7T2JqZWN0LmdldE93blByb3BlcnR5RGVzY3JpcHRvcih3aW5kb3cuSFRNTFRleHRBcmVhRWxlbWVudC5wcm90b3R5cGUsJ3ZhbHVlJykuc2V0LmNhbGwodFtpXSxkKTt0W2ldLmRpc3BhdGNoRXZlbnQobmV3IEV2ZW50KCdpbnB1dCcse2J1YmJsZXM6dHJ1ZX0pKTt0W2ldLmRpc3BhdGNoRXZlbnQobmV3IEV2ZW50KCdjaGFuZ2UnLHtidWJibGVzOnRydWV9KSk7dFtpXS5ibHVyKCk7fX12YXIgYnM9ZG9jc1trXS5xdWVyeVNlbGVjdG9yQWxsKCdidXR0b24nKTtmb3IodmFyIGo9MDtqPGJzLmxlbmd0aDtqKyspe2lmKGJzW2pdLmlubmVyVGV4dCYmYnNbal0uaW5uZXJUZXh0LmluZGV4T2YoJ0Fsw6HDrXLDoXMgcsOhaGVseWV6w6lzZScpIT09LTEpe3NldFRpbWVvdXQoKGZ1bmN0aW9uKGIpe3JldHVybiBmdW5jdGlvbigpe2IuY2xpY2soKTt9O30pKGJzW2pdKSwxODApO319fSIgc3R5bGU9J2ZsZXg6MjtwYWRkaW5nOjEwcHg7YmFja2dyb3VuZDojMEIyNTQ1O2NvbG9yOiNENEFGMzc7Zm9udC13ZWlnaHQ6Ym9sZDtib3JkZXI6bm9uZTtib3JkZXItcmFkaXVzOjhweDtjdXJzb3I6cG9pbnRlcjsnPk1lZ3JlbmRlbMWRIGFsw6HDrXLDoXPDoW5hayByw7ZnesOtdMOpc2U8L2J1dHRvbj48L2Rpdj48L2Rpdj48c2NyaXB0PnZhciBjPWRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCdwbV9wYWQnKSx4PWMuZ2V0Q29udGV4dCgnMmQnKSxyPWZhbHNlO3gubGluZVdpZHRoPTM7eC5saW5lQ2FwPSdyb3VuZCc7eC5zdHJva2VTdHlsZT0nIzBCMjU0NSc7Yy5vbnRvdWNoc3RhcnQ9Yy5vbm1vdXNlZG93bj1lPT57ZS5wcmV2ZW50RGVmYXVsdCgpO3I9dHJ1ZTt2YXIgYj1jLmdldEJvdW5kaW5nQ2xpZW50UmVjdCgpLHQ9ZS50b3VjaGVzP2UudG91Y2hlc1swXTplO3guYmVnaW5QYXRoKCk7eC5tb3ZlVG8oKHQuY2xpZW50WC1iLmxlZnQpKihjLndpZHRoL2Iud2lkdGgpLCh0LmNsaWVudFktYi50b3ApKihjLmhlaWdodC9iLmhlaWdodCkpO307Yy5vbnRvdWNobW92ZT1jLm9ubW91c2Vtb3ZlPWU9PntpZighcilyZXR1cm47ZS5wcmV2ZW50RGVmYXVsdCgpO3ZhciBiPWMuZ2V0Qm91bmRpbmdDbGllbnRSZWN0KCksdD1lLnRvdWNoZXM/ZS50b3VjaGVzWzBdOmU7eC5saW5lVG8oKHQuY2xpZW50WC1iLmxlZnQpKihjLndpZHRoL2Iud2lkdGgpLCh0LmNsaWVudFktYi50b3ApKihjLmhlaWdodC9iLmhlaWdodCkpO3guc3Ryb2tlKCk7fTtjLm9udG91Y2hlbmQ9Yy5vbm1vdXNldXA9KCk9PnI9ZmFsc2U7PC9zY3JpcHQ+").decode("utf-8"), height=225)
                    st.button("📡 Aláírás ráhelyezése a PDF-re", key="pm_al_sync_btn")
                    al_b64 = st.text_area("PM_AL", height=68, placeholder="PM_AL_DATA", label_visibility="collapsed")
                    if al_b64 and al_b64.startswith("data:image/png;base64,") and st.session_state.get("pm_utolso_al") != al_b64:
                        open("ugyfel_alairas_akt.png", "wb").write(base64.b64decode(al_b64.split(",")[1])); st.session_state["pm_utolso_al"] = al_b64; st.rerun()
                    up_pm_al = st.file_uploader("Vagy aláíráskép feltöltése (PNG/JPG):", type=["png", "jpg", "jpeg"], key="pm_al_up_file")
                    if up_pm_al and st.button("💾 Feltöltött aláírás ráhelyezése", key="pm_al_up_btn"):
                        open("ugyfel_alairas_akt.png", "wb").write(up_pm_al.getvalue()); st.rerun()
                    if os.path.exists("ugyfel_alairas_akt.png"):
                        ac1, ac2, ac3 = st.columns([2.2, 1.3, 1])
                        ac1.success("✅ Megrendelő aláírása rögzítve!")
                        ac2.image("ugyfel_alairas_akt.png", width=160)
                        if ac3.button("🗑️ Aláírás törlése", key="pm_al_del"): os.remove("ugyfel_alairas_akt.png"); st.session_state["pm_utolso_al"] = ""; st.rerun()
                    u = pmv["ugyfel"]
                    if hasattr(km, "auto_torzs_ugyfel_mentes_teljes"): km.auto_torzs_ugyfel_mentes_teljes(u, "Pótmunka-megrendelő")
                    prof_snap = json.loads(json.dumps(st.session_state["profil"]))
                    ssz_elo = f"{ny_ssz}-POT-{len(cs.get('dokumentumok', []))}"
                    pmv["elozetes_ssz"] = ssz_elo
                    ma_str = datetime.now().strftime("%Y.%m.%d.")
                    veg = sum(km.szam_tisztit(x["Összesen"]) for x in pmv["tetelek"])
                    pp = pmv["pipak"]
                    zar_szoveg = "\n\n".join([f"• {z}: {km.SZAKMAI_SZERZODES_ZARADEKOK.get(z, z)}" for z in pmv["zaradekok"]])
                    pipa_szoveg = "\n".join([
                        dok.jelolonegyzet(pp["garancia"], "Jótállási és szavatossági kötelezettség vállalása"),
                        dok.jelolonegyzet(pp["helyszin_tiszta"], "Munkaterület munkavégzésre alkalmas átadása"),
                        dok.jelolonegyzet(pp["anyag_eloleg"], "Anyagköltség megrendeléskor, munkadíj átadáskor esedékes"),
                        dok.jelolonegyzet(pp["utemterv"], "Műszaki eltérés esetén Pótmunka-megrendelő felvétele")
                    ])
                    lab = f"Jelen dokumentum a(z) {pmv['javito_forras']} sorszámú sztornózott dokumentum helyett kiállított hivatalos javító dokumentum." if pmv["javito_forras"] else ""
                    _pm_mv = km.munkavegzes_cim_kinyer(u, pmv.get("munkavegzes_helye", ""))
                    cs_adat = {
                        "dok_cim": pmv["dok_tipus"], "sorszam": ssz_elo, "datum": ma_str,
                        "hivatkozas_fejlec": f"Kapcsolódó alapdokumentum sorszáma: {ny_ssz}",
                        "labjegyzet": lab, "profil_pillanatkep": prof_snap, "szakma_blokk": km.profil_szoveges_blokk(prof_snap),
                        "ugyfel_nev": u["nev"], "ugyfel_cim": f"{u['irsz']} {u['varos']}, {u['utca']}".strip(", "),
                        "ugyfel_tel": u["tel"], "ugyfel_email": u["email"], "ugyfel_adoszam": u["adoszam"],
                        "munkavegzes_helye": _pm_mv,
                        "fizetes": pmv["fizetes"], "tetelek": pmv["tetelek"], "vegosszeg": f"{veg:,}".replace(",", " "),
                        "torzs_szoveg": f"SZAKMAI ÉS SZERZŐDÉSES FELTÉTELEK:\n{zar_szoveg}\n\nNYILATKOZATOK:\n{pipa_szoveg}\n\nMEGJEGYZÉS:\n{pmv['megjegyzes']}",
                        "ugyfel_alairas": "ugyfel_alairas_akt.png" if os.path.exists("ugyfel_alairas_akt.png") else "",
                        "vallalkozo_alairas": "vallalkozo_alairas.png" if os.path.exists("vallalkozo_alairas.png") else ""
                    }
                    import dokumentumok as dok
                    pdf_bytes = dok.general_hivatalos_dokumentum(cs_adat).getvalue()
                    if st.button("👁️ PDF Előnézet megtekintése (Oldalkép)", key="pm_pdf_prev_btn", use_container_width=True):
                        st.session_state["pm_pdf_prev_aktiv"] = not st.session_state.get("pm_pdf_prev_aktiv", False)
                    if st.session_state.get("pm_pdf_prev_aktiv"):
                        try:
                            import fitz as _fz_pm
                            doc_v = _fz_pm.open(stream=pdf_bytes, filetype="pdf")
                            for pi in range(len(doc_v)): st.image(doc_v.load_page(pi).get_pixmap(dpi=170).tobytes("png"), caption=f"{pi+1}. oldal", use_container_width=True)
                            doc_v.close()
                        except Exception as _epm: st.error(f"Oldalkép hiba: {_epm}")

                    try:
                        import raktar_auto_levonas as _ral
                        _ral.render_modul_keszlet_levonas(pmv.get("tetelek", []), ssz_elo, f"app_pm_levon_{ny_ssz}")
                    except Exception:
                        pass
                    if st.button("💾 PÓTMUNKA-MEGRENDELŐ MENTÉSE A CSOMAGBA", type="primary", use_container_width=True):
                        def _proj_up(utv, adat_b, mime_t):
                            import httpx, time
                            _sb_c = km.get_sb()
                            _url = f"{_sb_c.supabase_url}/storage/v1/object/{km.BUCKET_NEV}/{utv}"
                            _hdr = {"Authorization": f"Bearer {_sb_c.supabase_key}", "apikey": _sb_c.supabase_key, "Content-Type": mime_t, "x-upsert": "true", "Connection": "close"}
                            for _pr in range(4):
                                try:
                                    with httpx.Client(http2=False, timeout=45.0) as _cl:
                                        _r = _cl.post(_url, content=adat_b, headers=_hdr)
                                        if _r.status_code < 300: return
                                except Exception:
                                    if _pr == 3: raise
                                    time.sleep(0.8)
                        pfn = f"{ssz_elo}_Potmunka_Megrendelo.pdf"
                        _proj_up(f"csomagok/{ny_ssz}/{pfn}", pdf_bytes, "application/pdf")
                        cs.setdefault("dokumentumok", []).append({"cim": f"Pótmunka-megrendelő ({ssz_elo})", "fajlnev": pfn, "utvonal": f"csomagok/{ny_ssz}/{pfn}", "datum": ma_str})
                        for fi, fk in enumerate(pmv["fotok_elotte"]):
                            fp = f"csomagok/{ny_ssz}/kozben/{ssz_elo}_{fi+1}_{km.biztonsagos_nev(fk['nev'])}.jpg"
                            _proj_up(fp, fk["bytes"], "image/jpeg")
                            cs.setdefault("fotok_kozben", []).append({"nev": fk["nev"], "utvonal": fp})
                        if pmv["fotok_elotte"]:
                            fb = dok.general_fotodokumentacio_pdf(cs_adat, pmv["fotok_elotte"], f"PÓTMUNKA FOTÓDOKUMENTÁCIÓ ({ssz_elo})").getvalue()
                            fn = f"{ssz_elo}_Potmunka_Fotok.pdf"
                            _proj_up(f"csomagok/{ny_ssz}/{fn}", fb, "application/pdf")
                            cs["dokumentumok"].append({"cim": f"Pótmunka Fotódokumentáció ({ssz_elo})", "fajlnev": fn, "utvonal": f"csomagok/{ny_ssz}/{fn}", "datum": ma_str})
                        cs["vegosszeg"] = km.szam_tisztit(cs.get("vegosszeg", 0)) + veg
                        km.csomag_hozzaad_vagy_frissit(km.get_sb(), cs)
                        if st.session_state.get("aldok_mod") == "potmunka":
                            import potmunka_modul as pmm
                            pmm.potmunka_varazslo_urlap(sb, cs)
                            st.stop()

            if st.session_state.get("aldok_mod") == "nyomasproba":
                st.markdown(f"<div class='kartya-doboz'><h4 style='color:#D4AF37;margin:0;'>🔬 Szakmai Nyomáspróba Jegyzőkönyv (Alapdokumentum: {ny_ssz})</h4></div>", unsafe_allow_html=True)
                if st.button("❌ Jegyzőkönyv varázsló bezárása", key="ny_bezar"):
                    st.session_state["aldok_mod"] = None
                    st.rerun()
                ny_tip = st.selectbox("Jegyzőkönyv szabványa / típusa:", ["MSZ EN 806-4 Ivóvízhálózat nyomáspróba jegyzőkönyv", "Fűtési és padlófűtési rendszer nyomáspróba jegyzőkönyv", "Gáztömörségi és műszaki biztonsági jegyzőkönyv"], key="ny_tip")
                nc1, nc2, nc3 = st.columns(3)
                ny_cso = nc1.selectbox("Csővezeték anyaga:", ["Ötrétegű (PEX-AL-PEX)", "Rézcső (forrasztott/press)", "PP-R műanyag", "KPE / PE-Xa", "Acélcső"], key="ny_cso")
                ny_bar = nc2.text_input("Próbanyomás (bar):", value="10,0 bar", key="ny_bar")
                ny_perc = nc3.text_input("Vizsgálati időtartam:", value="60 perc", key="ny_perc")
                nm1, nm2 = st.columns(2)
                ny_muszer = nm1.text_input("Hitelesített mérőműszer típusa / gyári száma:", value="Digitális manométer (0–16 bar)", key="ny_musz")
                ny_eses = nm2.text_input("Mért nyomásesés a vizsgálat végén:", value="0,0 bar (nyomásesés nem tapasztalható)", key="ny_eses")
                np1 = st.checkbox("[ X ] A csővezetékek és kötések szemrevételezése hibátlan, szivárgásmentes", value=True, key="np1")
                np2 = st.checkbox("[ X ] A hálózat légtelenítése és üzemi nyomás alatti ellenőrzése megtörtént", value=True, key="np2")
                np3 = st.checkbox("[ X ] Rejtett vezetékek elburkolása előtti nyomáspróba teljesült", value=True, key="np3")
                np4 = st.checkbox("[ X ] Biztonsági és elzáró szerelvények rendeltetésszerűen működnek", value=True, key="np4")
                ny_min = st.radio("Műszaki minősítés:", ["MEGFELELT (Üzembe helyezhető)", "NEM FELELT MEG (Javítás szükséges)"], horizontal=True, key="ny_min")
                ny_megj = st.text_area("Műszaki megjegyzés / Mérési észrevételek:", key="ny_megj")
                if st.button("💾 NYOMÁSPRÓBA JEGYZŐKÖNYV MENTÉSE A CSOMAGBA", type="primary", use_container_width=True, key="ny_save"):
                    ma_s = datetime.now().strftime("%Y.%m.%d.")
                    ny_ssz_al = f"{ny_ssz}-JZK-{len(cs.get('dokumentumok', []))}"
                    szov = "\n".join([
                        f"Vizsgálat tárgya: {ny_tip}",
                        f"Csőanyag: {ny_cso}  |  Próbanyomás: {ny_bar}  |  Tartási idő: {ny_perc}",
                        f"Mérőműszer: {ny_muszer}  |  Mért nyomásesés: {ny_eses}",
                        "",
                        dok.jelolonegyzet(np1, "Kötések és csőszakaszok szemrevételezése hibátlan"),
                        dok.jelolonegyzet(np2, "Légtelenítés és üzemi nyomáspróba teljesült"),
                        dok.jelolonegyzet(np3, "Elburkolás előtti tömörségi próba igazolva"),
                        dok.jelolonegyzet(np4, "Biztonsági és elzáró szerelvények működőképesek"),
                        "",
                        f"VÉGSŐ MINŐSÍTÉS: {ny_min}",
                        f"MEGJEGYZÉS:\n{ny_megj}"
                    ])
                    pb = dok.general_hivatalos_dokumentum({
                        "dok_cim": ny_tip.upper(),
                        "sorszam": ny_ssz_al, "datum": ma_s,
                        "hivatkozas_fejlec": f"Alapdokumentum sorszáma: {ny_ssz}",
                        "profil_pillanatkep": cs.get("profil_pillanatkep", st.session_state["profil"]),
                        "ugyfel_nev": u.get("nev", ""), "ugyfel_cim": f"{u.get('irsz', '')} {u.get('varos', '')}, {u.get('utca', '')}".strip(", "),
                        "ugyfel_tel": u.get("tel", ""), "ugyfel_email": u.get("email", ""),
                        "torzs_szoveg": szov,
                        "vallalkozo_alairas": "vallalkozo_alairas.png" if os.path.exists("vallalkozo_alairas.png") else ""
                    }).getvalue()
                    pfn = f"{ny_ssz_al}_Nyomasproba_Jegyzokonyv.pdf"
                    sb.storage.from_(km.BUCKET_NEV).upload(f"csomagok/{ny_ssz}/{pfn}", pb, {"content-type": "application/pdf", "x-upsert": "true"})
                    cs.setdefault("dokumentumok", []).append({"cim": f"{ny_tip} ({ny_ssz_al})", "fajlnev": pfn, "utvonal": f"csomagok/{ny_ssz}/{pfn}", "datum": ma_s})
                    km.csomag_hozzaad_vagy_frissit(sb, cs)
                    st.session_state["aldok_mod"] = None
                    st.success("✅ Nyomáspróba Jegyzőkönyv csatolva a csomaghoz!")
                    st.rerun()
                st.stop()

            if st.session_state.get("aldok_mod") == "atadas":
                import atadas_modul as atm
                atm.atadas_varazslo_urlap(sb, cs)
                st.stop()

            st.subheader("📄 Csomagban lévő hivatalos dokumentumok (PDF)")
            for di, dk in enumerate(cs.get("dokumentumok", [])):
                dc1, dc2 = st.columns([4, 1.2])
                dc1.info(f"📄 **{dk.get('cim')}** ({dk.get('datum', '')})")
                if dc2.button("👁️ Oldalnézet", key=f"dpv_{ny_ssz}_{di}", use_container_width=True):
                    st.session_state["dosszie_pdf_nev"] = dk.get("fajlnev")
                    st.session_state["dosszie_pdf_ut"] = dk.get("utvonal")
                    st.rerun()

            # --- JOGI & MŰSZAKI DOSSZIÉ ELLENŐRZŐLISTA, STÁTUSZ & .ZIP EXPORT ---
            dok_nevek = " | ".join(d.get("cim", "") + " " + d.get("fajlnev", "") for d in cs.get("dokumentumok", [])).lower()
            van_ajanlat = ("ajánlat" in dok_nevek) or ("ajanlat" in dok_nevek) or ("szerződés" in dok_nevek)
            van_nyomas = ("nyomáspróba" in dok_nevek) or ("nyomasproba" in dok_nevek)
            van_atadas = ("átadás" in dok_nevek) or ("jótállás" in dok_nevek)
            van_foto = bool(cs.get("fotok_elotte") or cs.get("fotok_utana") or ("fotó" in dok_nevek))

            st.markdown("---")
            st.markdown("**⚖️ Jogszabályi & Műszaki Dosszié-készültség (191/2009. Korm. rend. & Ptk.):**")
            chk1, chk2, chk3, chk4 = st.columns(4)
            if van_ajanlat:
                chk1.success("✅ Ajánlat / Szerződés")
            else:
                chk1.warning("⚠️ Ajánlat / Szerződés")
            if van_nyomas:
                chk2.success("✅ Nyomáspróba Jkv.")
            else:
                chk2.warning("⚠️ Nyomáspróba Jkv.")
            if van_atadas:
                chk3.success("✅ Műszaki Átadás")
            else:
                chk3.warning("⚠️ Műszaki Átadás")
            if van_foto:
                chk4.success("✅ Fotódokumentáció")
            else:
                chk4.warning("⚠️ Fotódokumentáció")

            st_col1, st_col2 = st.columns([2, 1])
            with st_col1:
                statuszok = ["AKTÍV", "FOLYAMATBAN", "MŰSZAKILAG ÁTADVA", "LEZÁRVA / SZÁMLÁZVA"]
                akt_st = cs.get("statusz", "AKTÍV")
                st_idx = statuszok.index(akt_st) if akt_st in statuszok else 0
                uj_st = st.selectbox("Projekt életciklus-státusza:", statuszok, index=st_idx, key=f"st_sel_{ny_ssz}")
                if uj_st != akt_st:
                    cs["statusz"] = uj_st
                    try:
                        import json as _js
                        _all = _js.load(open("dokumentum_csomagok.json", "r", encoding="utf-8"))
                        for _item in _all:
                            if _item.get("sorszam") == ny_ssz:
                                _item["statusz"] = uj_st
                        _js.dump(_all, open("dokumentum_csomagok.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
                    except Exception:
                        pass
                    try:
                        km.csomag_hozzaad_vagy_frissit(sb, cs)
                    except Exception:
                        pass
                    st.toast(f"Projekt státusza frissítve: {uj_st}")
                    st.rerun()
            with st_col2:
                st.write("")
                if st.button("📦 .ZIP Dosszié Összeállítása", key=f"zip_prep_{ny_ssz}", use_container_width=True):
                    import io as _io, zipfile as _zf
                    zip_buf = _io.BytesIO()
                    with _zf.ZipFile(zip_buf, "w", _zf.ZIP_DEFLATED) as zf:
                        for d_item in cs.get("dokumentumok", []):
                            try:
                                b_adat = _dosszie_dl(d_item.get("utvonal") or "")
                                if b_adat:
                                    zf.writestr(d_item.get("fajlnev") or "dok.pdf", b_adat)
                            except Exception:
                                pass
                    st.session_state[f"zip_ready_{ny_ssz}"] = zip_buf.getvalue()
                if st.session_state.get(f"zip_ready_{ny_ssz}"):
                    st.download_button("⬇️ .ZIP Letöltése most", data=st.session_state[f"zip_ready_{ny_ssz}"], file_name=f"{ny_ssz}_Teljes_Dosszie.zip", mime="application/zip", use_container_width=True, key=f"zip_dl_{ny_ssz}")
            st.markdown("---")

            st.subheader("➕ Utólagos Hivatalos Dokumentumok Kiállítása (Fődokumentumhoz csatolva)")
            ug1, ug2, ug3, ug4 = st.columns(4)
            if ug1.button("➕ Pótmunka-megrendelő", key=f"ub_pot_{ny_ssz}", use_container_width=True):
                st.session_state["aldok_mod"] = "potmunka"
                st.rerun()
            if ug2.button("🔬 Nyomáspróba Jegyzőkönyv", key=f"ub_nyom_{ny_ssz}", use_container_width=True):
                u_d = cs.get("ugyfel", {})
                st.session_state["np_elotolt_proj"] = ny_ssz
                st.session_state["np_dosszie_lock"] = True
                st.session_state["np_elotolt_nev"] = u_d.get("nev", "")
                st.session_state["np_elotolt_cim"] = f"{u_d.get('irsz', '')} {u_d.get('varos', '')}, {u_d.get('utca', '')}".strip(", ")
                st.session_state["aktiv_oldal"] = "nyomasproba"
                st.rerun()
            if ug3.button("✅ Műszaki Átadás & Jótállás", key=f"ub_atad_{ny_ssz}", use_container_width=True):
                st.session_state["aldok_mod"] = "atadas"
                st.rerun()
            if ug4.button("📜 Vállalkozási Szerződés", key=f"ub_szerz_{ny_ssz}", use_container_width=True):
                import szerzodes_varazslo as szv_m
                a_s, m_s, _ = szv_m.ajanlat_osszegek_kinyer(cs)
                op_i = szv_m.opciok_betolt()
                st.session_state["szerz_uj"] = {"lepes": 0, "alap_ajanlat_ssz": ny_ssz, "alap_ajanlat_datum": cs.get("datum", ""), "csatolva_csomaghoz": ny_ssz, "elozetes_ssz": f"{ny_ssz}-SZERZ", "ugyfel": dict(u), "munkavegzes_helye": "", "munka_targya": "Épületgépészeti / vízszerelési kivitelezési munkák elvégzése", "kezdes_datum": datetime.now().strftime("%Y.%m.%d."), "befejezes_datum": datetime.now().strftime("%Y.%m.%d."), "anyag_koltseg": a_s, "munkadij_koltseg": m_s, "afa_jelleg": "Bruttó / ÁFA-törvény szerint", "fizetesi_utem": "40% anyagelőleg munkakezdéskor, 60% végszámla műszaki átadáskor", "fizetesi_mod": "Átutalás (8 nap)", "jotallas_ido": "12 hónap (181/2003. Korm. rend. szerint)", "pipak": {k: {x: True for x in v} for k, v in op_i.items()}, "rogzitett": {0, 1, 2, 3}, "oldal_megj": {}}
                st.session_state["aktiv_oldal"] = "uj_szerzodes"
                st.rerun()
            ug5, ug6 = st.columns(2)
            if ug5.button("📜 Kivitelezői Megfelelőségi Nyilatkozat (191/2009. Korm. rend.)", key=f"ub_nyil_{ny_ssz}", use_container_width=True):
                st.session_state["aldok_mod"] = "megfelelosegi_nyilatkozat"
                st.rerun()
            if ug6.button("✍️ Munkalap & Teljesítésigazolás (Ptk. / Számlázási alap)", key=f"ub_tig_{ny_ssz}", use_container_width=True):
                st.session_state["aldok_mod"] = "teljesitesigazolas"
                st.rerun()

            if st.session_state.get("aldok_mod") == "megfelelosegi_nyilatkozat":
                import jogszabalyi_okiratok as jo_m
                jo_m.megfelelosegi_nyilatkozat_urlap(sb, cs)
            elif st.session_state.get("aldok_mod") == "teljesitesigazolas":
                import jogszabalyi_okiratok as jo_m
                jo_m.teljesitesigazolas_urlap(sb, cs)

            st.subheader("🖼️ Elkülönített Fotógaléria Mappák")
            g_t1, g_t2, g_t3 = st.tabs([
                f"📸 Előtte fotók ({len(cs.get('fotok_elotte', []))})",
                f"🛠️ Munkafolyamat (Közben) fotók ({len(cs.get('fotok_kozben', []))})",
                f"✅ Utána fotók ({len(cs.get('fotok_utana', []))})"
            ])
            for tab_obj, kulcs_nev in [(g_t1, "fotok_elotte"), (g_t2, "fotok_kozben"), (g_t3, "fotok_utana")]:
                with tab_obj:
                    f_lista = cs.get(kulcs_nev, [])
                    if not f_lista:
                        st.info("Ebben a galériamappában még nincs rögzített fénykép.")
                    else:
                        g_cols = st.columns(3)
                        for fi, fk in enumerate(f_lista):
                            try:
                                kb = _dosszie_dl(fk["utvonal"])
                                g_cols[fi % 3].image(kb, caption=f"{fi+1}. {fk.get('nev', '')}", use_container_width=True)
                            except Exception:
                                g_cols[fi % 3].warning(fk.get("nev", "Kép"))
        st.stop()

    # 2. ALABLAK: FÁZIS-CÍMZETT FOTÓDOKUMENTÁCIÓ KÉSZÍTÉSE VARÁZSLÓ
    if st.session_state.get("foto_varazslo_ssz"):
        fv_ssz = st.session_state["foto_varazslo_ssz"]
        cs = next((x for x in csomagok if x.get("sorszam") == fv_ssz), None)
        if st.button("⬅️ Bezárás (Vissza a listához)", use_container_width=True):
            st.session_state["foto_varazslo_ssz"] = None
            st.session_state["fv_kepek"] = []
            st.rerun()
        if cs:
            st.markdown(f"<div class='kartya-doboz'><h4 style='color:#D4AF37;margin:0;'>📸 Fotódokumentáció Készítése — {fv_ssz} ({cs.get('ugyfel', {}).get('nev', '')})</h4></div>", unsafe_allow_html=True)
            fazis_val = st.radio("Válaszd ki a célmappát (melyik munkafázishoz készülnek a fotók):", ["📸 Előtte fotók", "🛠️ Közben fotók", "✅ Utána fotók"], horizontal=True)
            if "fv_kepek" not in st.session_state:
                st.session_state["fv_kepek"] = []

            fg1, fg2 = st.columns(2)
            if fg1.button("📁 Képek feltöltése az eszközről", type="primary", use_container_width=True, key="fv_up"):
                import tkinter as tk
                from tkinter import filedialog
                rtk = tk.Tk()
                rtk.withdraw()
                rtk.wm_attributes("-topmost", 1)
                fajlok = filedialog.askopenfilenames(title="Válassz képeket", filetypes=[("Képfájlok", "*.jpg *.jpeg *.png *.webp")])
                rtk.destroy()
                for utv in fajlok:
                    st.session_state["fv_kepek"].append({"nev": os.path.splitext(os.path.basename(utv))[0], "bytes": open(utv, "rb").read()})
                if fajlok:
                    st.rerun()
            if fg2.button("📸 Kamera megnyitása / Fotó készítése", use_container_width=True, key="fv_cam_b"):
                st.session_state["fv_cam_on"] = not st.session_state.get("fv_cam_on", False)
                st.rerun()
            if st.session_state.get("fv_cam_on"):
                if "fv_ci" not in st.session_state:
                    st.session_state["fv_ci"] = 0
                kam = st.camera_input("📸 Készíts felvételt:", key=f"fvk_{st.session_state['fv_ci']}")
                if kam:
                    st.session_state["fv_kepek"].append({"nev": f"Foto_{len(st.session_state['fv_kepek'])+1}", "bytes": kam.getvalue()})
                    st.session_state["fv_ci"] += 1
                    st.rerun()

            for idx, fk in enumerate(list(st.session_state["fv_kepek"])):
                c1, c2, c3 = st.columns([1, 4, 0.6])
                c1.image(fk["bytes"], width=85)
                fk["nev"] = c2.text_input("Fotó elnevezése:", value=fk["nev"], key=f"fvn_{idx}")
                if c3.button("🗑️", key=f"fvd_{idx}"):
                    st.session_state["fv_kepek"].pop(idx)
                    st.rerun()

            if st.session_state["fv_kepek"] and st.button(f"💾 FOTÓSOROZAT MENTÉSE ({fazis_val} mappába)", type="primary", use_container_width=True):
                mappa_kulcs = "fotok_elotte" if "Előtte" in fazis_val else ("fotok_kozben" if "Közben" in fazis_val else "fotok_utana")
                mappa_nev = "elotte" if "Előtte" in fazis_val else ("kozben" if "Közben" in fazis_val else "utana")
                meglevo_db = len(cs.get(mappa_kulcs, []))
                for fi, fk in enumerate(st.session_state["fv_kepek"]):
                    f_ut = f"csomagok/{fv_ssz}/{mappa_nev}/{meglevo_db+fi+1}_{km.biztonsagos_nev(fk['nev'])}.jpg"
                    sb.storage.from_(km.BUCKET_NEV).upload(f_ut, fk["bytes"], {"content-type": "image/jpeg", "x-upsert": "true"})
                    cs.setdefault(mappa_kulcs, []).append({"nev": fk["nev"], "utvonal": f_ut})
                fpdf_b = dok.general_fotodokumentacio_pdf({"sorszam": fv_ssz, "datum": datetime.now().strftime("%Y.%m.%d."), "ugyfel_nev": cs.get("ugyfel", {}).get("nev", ""), "ugyfel_cim": cs.get("ugyfel", {}).get("utca", "")}, st.session_state["fv_kepek"], fazis_val.upper()).getvalue()
                fpdf_n = f"{fv_ssz}_{mappa_nev}_fotodokumentacio_{datetime.now().strftime('%H%M')}.pdf"
                sb.storage.from_(km.BUCKET_NEV).upload(f"csomagok/{fv_ssz}/{fpdf_n}", fpdf_b, {"content-type": "application/pdf", "x-upsert": "true"})
                cs.setdefault("dokumentumok", []).append({"cim": f"{fazis_val} melléklet (PDF)", "fajlnev": fpdf_n, "utvonal": f"csomagok/{fv_ssz}/{fpdf_n}", "datum": datetime.now().strftime("%Y.%m.%d.")})
                km.csomag_hozzaad_vagy_frissit(sb, cs)
                st.session_state["fv_kepek"] = []
                st.session_state["foto_varazslo_ssz"] = None
                st.success(f"✅ A képek sikeresen elmentve a(z) {fazis_val} galériamappába!")
                st.rerun()
        st.stop()

    # 3. ALABLAK: SZTORNÓZÁS MEGERŐSÍTÉSE
    if st.session_state.get("sztorno_ssz"):
        sz_ssz = st.session_state["sztorno_ssz"]
        cs = next((x for x in csomagok if x.get("sorszam") == sz_ssz), None)
        if cs:
            st.markdown(f"<div class='kartya-doboz' style='border-color:#DC2626;'><h4 style='color:#FCA5A5;margin:0;'>🚫 Dokumentumcsomag Sztornózása: {sz_ssz}</h4></div>", unsafe_allow_html=True)
            sz_ok = st.text_input("Sztornózás indoklása *:", value="Hibás adatok rögzítése miatt érvénytelenítve")
            sc1, sc2 = st.columns(2)
            if sc1.button("🚫 SZTORNÓZÁS VÉGLEGESÍTÉSE", type="primary", use_container_width=True) and sz_ok.strip():
                cs["statusz"] = f"🚫 SZTORNÓZVA ({sz_ok.strip()})"
                ma_s = datetime.now().strftime("%Y.%m.%d.")
                sz_pdf = dok.general_hivatalos_dokumentum({
                    "dok_cim": "SZTORNÓ BIZONYLAT / ÉRVÉNYTELENÍTŐ JEGYZŐKÖNYV",
                    "sorszam": f"{sz_ssz}-SZT", "datum": ma_s,
                    "hivatkozas_fejlec": f"Érvénytelenített eredeti sorszám: {sz_ssz}",
                    "profil_pillanatkep": cs.get("profil_pillanatkep", st.session_state["profil"]),
                    "ugyfel_nev": cs.get("ugyfel", {}).get("nev", ""),
                    "ugyfel_cim": cs.get("ugyfel", {}).get("utca", ""),
                    "torzs_szoveg": f"A felek rögzítik, hogy a(z) {sz_ssz} sorszámú dokumentumcsomag érvénytelenítésre (sztornózásra) került. Sztornózás oka: {sz_ok.strip()}",
                    "vallalkozo_alairas": "vallalkozo_alairas.png" if os.path.exists("vallalkozo_alairas.png") else ""
                }).getvalue()
                szn = f"{sz_ssz}_SZTORNO_Igazolas.pdf"
                sb.storage.from_(km.BUCKET_NEV).upload(f"csomagok/{sz_ssz}/{szn}", sz_pdf, {"content-type": "application/pdf", "x-upsert": "true"})
                cs.setdefault("dokumentumok", []).append({"cim": "Sztornó Igazolás (PDF)", "fajlnev": szn, "utvonal": f"csomagok/{sz_ssz}/{szn}", "datum": ma_s})
                km.csomag_hozzaad_vagy_frissit(sb, cs)
                st.session_state["sztorno_ssz"] = None
                st.rerun()
            if sc2.button("Mégse", use_container_width=True):
                st.session_state["sztorno_ssz"] = None
                st.rerun()
        st.stop()

    # 4. FŐNÉZET: PROJEKTEK ÉS SOS MUNKÁK KÜLÖN LAPFÜLÖN + KERESŐSÁV
    kereses = st.text_input("🔍 Keresés név, dátum vagy sorszám szerint:", placeholder="pl. Minta Mihály, 2026.12., CLA-2026-0001")

    def _gyujt_csomag_fajlok(cs_elem: dict, kategoria_override: str = ""):
        ev_str = datetime.now().strftime("%Y")
        is_sos = (kategoria_override == "SOS") or (cs_elem.get("kategoria") == "SOS")
        kat_mappa = "SOS Munkák" if is_sos else "Projektek"
        u_nev = km.biztonsagos_nev(cs_elem.get("ugyfel", {}).get("nev", "Ugyfel"))
        cs_nev = f"{cs_elem['sorszam']}_{u_nev}"
        fajlok_mem = []
        for dk in cs_elem.get("dokumentumok", []):
            try:
                b = _dosszie_dl(dk["utvonal"])
                fajlok_mem.append((["Dokumentumok_PDF", dk["fajlnev"]], b))
            except Exception:
                pass
        for kulcs, alm in [("elotte_fotok", "Fotok_Elotte"), ("fotok_elotte", "Fotok_Elotte"), ("fotok_kozben", "Fotok_Kozben"), ("fotok_utana", "Fotok_Utana")]:
            fl = cs_elem.get(kulcs, [])
            if fl:
                for fi, fk in enumerate(fl):
                    try:
                        kb = _dosszie_dl(fk["utvonal"])
                        fajlok_mem.append(([alm, f"{fi+1}_{km.biztonsagos_nev(fk.get('nev','foto'))}.jpg"], kb))
                    except Exception:
                        pass
        return fajlok_mem, ev_str, kat_mappa, cs_nev

    def _pc_mappa_tallozas_es_mentes(cs_elem: dict, kategoria_override: str = ""):
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        valasztott = filedialog.askdirectory(title="Válassza ki a célmappát (ezen belül jön létre a CL-AquaPipe Dok. mappa)")
        root.destroy()
        if not valasztott:
            return None
        fajlok_mem, ev_str, kat_mappa, cs_nev = _gyujt_csomag_fajlok(cs_elem, kategoria_override)
        cs_mappa = os.path.join(valasztott, "CL-AquaPipe Dok.", ev_str, kat_mappa, cs_nev)
        os.makedirs(cs_mappa, exist_ok=True)
        for rel_lista, adat_b in fajlok_mem:
            cel_f = os.path.join(cs_mappa, *rel_lista)
            os.makedirs(os.path.dirname(cel_f), exist_ok=True)
            open(cel_f, "wb").write(adat_b)
        return cs_mappa

    def csomag_lista_megjelenit(szurt_lista: list, tab_jel: str):
        if not szurt_lista:
            st.info("Nincs a keresésnek megfelelő mentett dokumentumcsomag.")
            return
        for cs in szurt_lista:
            ssz = cs.get("sorszam", "")
            u = cs.get("ugyfel", {})
            st_akt = str(cs.get("statusz", "AKTÍV"))
            sztornozott = "SZTORNÓZVA" in st_akt
            ikon = "🚫" if sztornozott else ("🚨" if cs.get("kategoria") == "SOS" else "📁")
            st.markdown(f"<div class='kartya-doboz' style='padding:10px 14px;margin-bottom:6px;'><b>{ikon} {ssz}</b> — <b>{u.get('nev', '')}</b> | {cs.get('dok_tipus', '')} | 📅 {cs.get('datum', '')} | 💰 {km.szam_tisztit(cs.get('vegosszeg')):,} Ft | <i>{st_akt}</i></div>", unsafe_allow_html=True)
            _g1, _g2 = st.columns(2)
            if _g1.button(f"📦 Anyagok küldése a Nagyker Anyagrendelőbe ({ssz})", key=f"btn_besz_{tab_jel}_{ssz}", use_container_width=True):
                try:
                    import arazas_motor as _am_besz
                    _tet = cs.get("tetelek", [])
                    _db = _am_besz.projekt_anyagok_beszerzesbe(ssz, u.get("nev", ""), _tet)
                    if _db > 0:
                        st.success(f"✅ {_db} db anyag tétel átküldve a Raktár & Nagykereskedelmi Anyagrendelőbe!")
                    else:
                        st.info("ℹ️ Ebben a dokumentumban nem található külön beszerezhető anyag tétel.")
                except Exception as _ex:
                    st.error(f"Hiba az anyagok átadásakor: {_ex}")
            if _g2.button(f"🧪 Új Nyomáspróba Jegyzőkönyv ehhez ({ssz})", key=f"btn_np_{tab_jel}_{ssz}", use_container_width=True):
                st.session_state["np_elotolt_proj"] = ssz
                st.session_state["np_dosszie_lock"] = True
                st.session_state["np_elotolt_nev"] = u.get("nev", "")
                st.session_state["np_elotolt_cim"] = f"{u.get('irsz', '')} {u.get('varos', '')}, {u.get('utca', '')}".strip(", ")
                st.session_state["aktiv_oldal"] = "nyomasproba_varazslo"
                st.rerun()

            b1, b2, b3, b4, b5 = st.columns([1.2, 1.3, 1.1, 1.1, 0.7])
            if b1.button("📂 Adatcsomag megnyitása", key=f"op_{tab_jel}_{ssz}", use_container_width=True):
                st.session_state["nyitott_csomag_ssz"] = ssz
                st.rerun()
            if b2.button("📸 Fotódokumentáció készítése", key=f"ft_{tab_jel}_{ssz}", use_container_width=True):
                st.session_state["foto_varazslo_ssz"] = ssz
                st.session_state["fv_kepek"] = []
                st.rerun()
            if b3.button("💾 Mentés eszközre", key=f"sv_{tab_jel}_{ssz}", use_container_width=True):
                kat_ov = "SOS" if tab_jel == "sos" else "PROJ"
                if os.name == "nt":
                    mentett_ut = _pc_mappa_tallozas_es_mentes(cs, kat_ov)
                    if mentett_ut:
                        st.success(f"✅ Sikeresen elmentve a kiválasztott helyre: {mentett_ut}")
                    else:
                        st.info("ℹ️ A mappaválasztás megszakítva.")
                else:
                    st.session_state["mobil_mentes_ssz"] = ssz
                    st.session_state["mobil_mentes_tab"] = tab_jel

            if os.name != "nt" and st.session_state.get("mobil_mentes_ssz") == ssz and st.session_state.get("mobil_mentes_tab") == tab_jel:
                kat_ov = "SOS" if tab_jel == "sos" else "PROJ"
                f_lista, ev_s, kat_s, cs_n = _gyujt_csomag_fajlok(cs, kat_ov)
                st.info(f"📁 Célkategória: **CL-AquaPipe Dok. / {ev_s} / {kat_s} / {cs_n}** ({len(f_lista)} fájl)")
                if f_lista:
                    zbuf = BytesIO()
                    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as zf:
                        for rl, ab in f_lista:
                            zf.writestr(f"CL-AquaPipe Dok./{ev_s}/{kat_s}/{cs_n}/" + "/".join(rl), ab)
                    zip_nev = f"CL-AquaPipe_Dok_{ev_s}_{kat_s}_{cs_n}.zip".replace(" ", "_")
                    zip_adat = zbuf.getvalue()

                    # 1. Nativ Streamlit letolto gomb (PC bongeszoben es sok mobilon azonnal mukodik)
                    st.download_button(f"📦 Teljes adatcsomag letöltése ({zip_nev})", data=zip_adat, file_name=zip_nev, mime="application/zip", type="primary", use_container_width=True, key=f"dlz_{tab_jel}_{ssz}")
                    fo_pdf = next(((rl[-1], ab) for rl, ab in f_lista if rl[-1].lower().endswith(".pdf")), None)
                    if fo_pdf:
                        st.download_button(f"📄 Fő dokumentum PDF letöltése ({fo_pdf[0]})", data=fo_pdf[1], file_name=fo_pdf[0], mime="application/pdf", use_container_width=True, key=f"dlp_{tab_jel}_{ssz}")

                    # 2. Supabase HTTPS link_button (telepitett PWA-ban es Android Chrome-ban megnyitja a rendszer-letoltot!)
                    try:
                        zip_ut = f"temp_letoltes/{zip_nev}"
                        sb.storage.from_(km.BUCKET_NEV).upload(zip_ut, zip_adat, {"content-type": "application/zip", "x-upsert": "true"})
                        res_z = sb.storage.from_(km.BUCKET_NEV).create_signed_url(zip_ut, 3600, {"download": zip_nev})
                        z_url = res_z.get("signedURL") or res_z.get("signedUrl") or ""
                        if not z_url:
                            z_url = sb.storage.from_(km.BUCKET_NEV).get_public_url(zip_ut)
                        if z_url:
                            st.link_button(f"📲 Közvetlen letöltés telefonra (PWA / Böngésző)", url=z_url, use_container_width=True)
                    except Exception as ex_z:
                        st.warning(f"ℹ️ Felhő link megjegyzés: {ex_z}")

                    # 3. Egyedi PDF-ek es fotok kulon letoltese
                    for idx_m, (rl, ab) in enumerate(f_lista):
                        f_nev_ki = f"{ev_s}_{kat_s}_{cs_n}_{rl[-1]}".replace(" ", "_")
                        mime_ki = "application/pdf" if rl[-1].lower().endswith(".pdf") else "image/jpeg"
                        ikon_ki = "📄" if mime_ki == "application/pdf" else "🖼️"
                        st.download_button(f"{ikon_ki} {rl[-1]}", data=ab, file_name=f_nev_ki, mime=mime_ki, use_container_width=True, key=f"dlone_{tab_jel}_{ssz}_{idx_m}")
                else:
                    st.warning("⚠️ Ehhez az adatcsomaghoz még nincs csatolt PDF vagy fotó.")
            if not sztornozott:
                if b4.button("🚫 Sztornó", key=f"sz_{tab_jel}_{ssz}", use_container_width=True):
                    st.session_state["sztorno_ssz"] = ssz
                    st.rerun()
            else:
                if b4.button("🔄 Javító dokumentum", key=f"jv_{tab_jel}_{ssz}", type="primary", use_container_width=True):
                    if cs.get("kategoria") == "SOS":
                        st.session_state["sos_uj"] = {"lepes": 0, "javito_forras": ssz, "bejelentes": datetime.now().strftime("%Y.%m.%d. %H:%M"), "kierkezes": datetime.now().strftime("%Y.%m.%d. %H:%M"), "ingatlan": "Családi ház", "ugyfel": u.copy(), "hibak": {"csotores_fal": False, "flexibilis_cső": False, "elzaro_hiba": False, "bojler_folyas": False, "futes_szivargas": False, "fagykar": False, "dugulas_mosogato": False, "dugulas_wc": False, "gepi_spiral": False, "magasnyomasu": False, "elontes_elharitas": False, "azonnali_elzaras": True, "szakaszolas": False, "ideiglenes": False, "vegleges_javitas": True, "nyomasproba_ok": True, "biztosito_dok": False}, "tetelek": st.session_state.pop("elotoltott_tetelek", None) or [], "fizetes": "Készpénz", "megjegyzes": "", "fotok": []}
                        st.session_state["aktiv_oldal"] = "sos_munka"
                    else:
                        st.session_state["proj_uj"] = {"lepes": 0, "dok_tipus": cs.get("dok_tipus", "Tételes Árajánlat"), "javito_forras": ssz, "ugyfel": u.copy(), "tetelek": st.session_state.pop("elotoltott_tetelek", None) or [], "fizetes": "Átutalás (8 nap)", "zaradekok": (list(sz.keys()) if isinstance((sz:=st.session_state["profil"].get("szakmak",[])),dict) else list(sz)), "pipak": {"garancia": True, "helyszin_tiszta": True, "anyag_eloleg": False, "utemterv": True}, "megjegyzes": "", "fotok_elotte": []}
                        st.session_state["aktiv_oldal"] = "uj_projekt"
                    st.rerun()
            if b5.button("🗑️ Törlés", key=f"dl_{tab_jel}_{ssz}", use_container_width=True):
                torlendo_utak = [d.get("utvonal") for d in cs.get("dokumentumok", []) if d.get("utvonal")]
                for k_n in ["fotok_elotte", "fotok_kozben", "fotok_utana"]:
                    torlendo_utak.extend([f.get("utvonal") for f in cs.get(k_n, []) if f.get("utvonal")])
                if torlendo_utak:
                    try:
                        sb.storage.from_(km.BUCKET_NEV).remove(torlendo_utak)
                    except Exception:
                        pass
                uj_lista = [x for x in csomagok if x.get("sorszam") != ssz]
                km.csomagok_ment(sb, uj_lista)
                st.rerun()

    k_low = kereses.lower().strip()
    szurt = [c for c in csomagok if not k_low or k_low in str(c.get("sorszam", "")).lower() or k_low in str(c.get("datum", "")).lower() or k_low in str(c.get("ugyfel", {}).get("nev", "")).lower()]

    st.markdown("<style>button[data-baseweb='tab'], button[data-baseweb='tab'] p, button[data-baseweb='tab'] span { color: #FFFFFF !important; font-weight: 800 !important; font-size: 16px !important; } div[data-baseweb='tab-list'] { background-color: rgba(11, 37, 69, 0.9) !important; border-bottom: 2px solid #D4AF37 !important; }</style>", unsafe_allow_html=True)
    for _c in szurt:
        if "SOS" in str(_c.get("sorszam", "")).upper() or "SOS" in str(_c.get("dok_tipus", "")).upper():
            _c["kategoria"] = "SOS"
    tab_p, tab_s = st.tabs(["📁 Projektek", "🚨 SOS Munkák"])
    with tab_p:
        csomag_lista_megjelenit([x for x in szurt if x.get("kategoria") != "SOS"], "proj")
    with tab_s:
        csomag_lista_megjelenit([x for x in szurt if x.get("kategoria") == "SOS"], "sos")
    try:
        import penzugy_statusz_modul as _psm
        _psm.render_statusz_panel(sb, km, telj_nezet=False)
    except Exception:
        pass

elif st.session_state["aktiv_oldal"] == "munkanaptar":
    import calendar
    from datetime import date, timedelta
    import urllib.parse as _up_cal

    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>📅 Ipari Munkanaptár & Napi Ütemező (0–24 óra)</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="nap_vissza"):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()

    ma = date.today()
    if "cal_ev" not in st.session_state: st.session_state["cal_ev"] = ma.year
    if "cal_ho" not in st.session_state: st.session_state["cal_ho"] = ma.month
    if "cal_kiv_nap" not in st.session_state: st.session_state["cal_kiv_nap"] = ma
    ho_nevek = ["Január", "Február", "Március", "Április", "Május", "Június", "Július", "Augusztus", "Szeptember", "Október", "November", "December"]

    nc1, nc2, nc3, nc4, nc5 = st.columns([0.7, 0.7, 1.2, 1.4, 0.7])
    if nc1.button("◀ Előző", use_container_width=True, key="cal_prev"):
        if st.session_state["cal_ho"] == 1:
            st.session_state["cal_ho"] = 12
            st.session_state["cal_ev"] -= 1
        else:
            st.session_state["cal_ho"] -= 1
        st.rerun()
    if nc2.button("📍 Ma", use_container_width=True, key="cal_today"):
        st.session_state["cal_kiv_nap"] = ma
        st.session_state["cal_ev"] = ma.year
        st.session_state["cal_ho"] = ma.month
        st.rerun()
    st.session_state["cal_ev"] = nc3.selectbox("Év:", list(range(ma.year - 2, ma.year + 4)), index=list(range(ma.year - 2, ma.year + 4)).index(st.session_state["cal_ev"]), key="cal_ev_sel")
    st.session_state["cal_ho"] = nc4.selectbox("Hónap:", list(range(1, 13)), index=st.session_state["cal_ho"] - 1, format_func=lambda x: ho_nevek[x - 1], key="cal_ho_sel")
    if nc5.button("Következő ▶", use_container_width=True, key="cal_next"):
        if st.session_state["cal_ho"] == 12:
            st.session_state["cal_ho"] = 1
            st.session_state["cal_ev"] += 1
        else:
            st.session_state["cal_ho"] += 1
        st.rerun()

    naptar_lista = km.naptar_betolt(sb)
    _meglevo_ssz = {str(x.get("dok_ssz", "")) for x in naptar_lista if x.get("dok_ssz")}
    for _cs in km.csomagok_betolt(sb):
        if not isinstance(_cs, dict):
            continue
        _ssz_c = str(_cs.get("sorszam", ""))
        _ugyf_obj = _cs.get("ugyfel", {}) if isinstance(_cs.get("ugyfel"), dict) else {}
        _u_nev = _ugyf_obj.get("nev") or _cs.get("ugyfel_nev") or "Ügyfél"
        _u_cim = _cs.get("munkavegzes_helye") or f"{_ugyf_obj.get('irsz', '')} {_ugyf_obj.get('varos', '')}, {_ugyf_obj.get('utca', '')}".strip(", ")
        _u_tel = _ugyf_obj.get("tel") or _ugyf_obj.get("telefon") or ""

        # 1. Tervezett munkakezdés / határidő átemelése
        _d_raw = str(_cs.get("tervezett_datum") or _cs.get("munkakezdes") or _cs.get("hatarido") or "").strip()[:10].replace(".", "-").replace("/", "-")
        if len(_d_raw) == 10 and _d_raw[4] == "-" and _ssz_c and _ssz_c not in _meglevo_ssz:
            _kat_m = "🚨 SOS" if str(_cs.get("kategoria", "")).upper() == "SOS" else "🔧 Kivitelezés"
            naptar_lista.append({
                "id": "dok_" + _ssz_c, "dok_ssz": _ssz_c, "datum": _d_raw, "idosav": "08:00–16:00",
                "kategoria": _kat_m, "ugyfel": _u_nev, "cim": _u_cim, "telefon": _u_tel,
                "feladat": f"[{_cs.get('dok_tipus') or _cs.get('tipus', 'Munka')}] {_ssz_c}",
                "statusz": "Dokumentumból", "zarolt": False
            })
            _meglevo_ssz.add(_ssz_c)

        # 2. Éves garanciális karbantartás automatikus átemelése
        _g_raw = str(_cs.get("kovetkezo_karbantartas") or _cs.get("garancia_lejarat") or "").strip()[:10].replace(".", "-").replace("/", "-")
        _gar_id = "gar_" + _ssz_c
        if len(_g_raw) == 10 and _g_raw[4] == "-" and _ssz_c and _gar_id not in _meglevo_ssz:
            naptar_lista.append({
                "id": _gar_id, "dok_ssz": _gar_id, "datum": _g_raw, "idosav": "09:00–11:00",
                "kategoria": "🛠️ Karbantartás", "ugyfel": _u_nev, "cim": _u_cim, "telefon": _u_tel,
                "feladat": f"Éves garanciális karbantartás & felülvizsgálat ({_ssz_c})",
                "statusz": "Tervezett", "zarolt": False
            })
            _meglevo_ssz.add(_gar_id)

    bal_cal, jobb_cal = st.columns([1.45, 1])

    with bal_cal:
        st.markdown("""
        <style>
        div[data-testid='column'] button[kind='secondary'][id*='cal_d_'] {
            height: 64px !important; padding: 2px !important; font-size: 14px !important;
            line-height: 1.25 !important; white-space: pre-line !important; overflow: visible !important; } div[data-testid="column"] button[id*="cal_d_"] p { white-space: pre-line !important; text-align: center !important; margin: 0 !important; line-height: 1.25 !important;
        }
        div[data-testid='column'] button[kind='primary'][id*='cal_d_'] {
            height: 64px !important; padding: 2px !important; font-size: 14px !important;
            line-height: 1.2 !important; white-space: pre-wrap !important; overflow: visible !important;
            background-color: #D4AF37 !important; color: #0B2545 !important;
            border: 3px solid #FFFFFF !important; box-shadow: 0 0 12px rgba(212,175,55,0.9) !important;
        }
        </style>
        """, unsafe_allow_html=True)
        h_cols = st.columns(7)
        for hi, hnev in enumerate(["Hétfő", "Kedd", "Szerda", "Csütörtök", "Péntek", "Szombat", "Vasárnap"]):
            h_cols[hi].markdown(f"<div style='text-align:center;color:#D4AF37;font-weight:800;padding:4px 0;'>{hnev}</div>", unsafe_allow_html=True)

        kiv_str = str(st.session_state["cal_kiv_nap"])
        for het in calendar.monthcalendar(st.session_state["cal_ev"], st.session_state["cal_ho"]):
            w_cols = st.columns(7)
            for di, nap in enumerate(het):
                if nap == 0:
                    w_cols[di].markdown("<div style='height:64px;'></div>", unsafe_allow_html=True)
                else:
                    ds = f"{st.session_state['cal_ev']}-{st.session_state['cal_ho']:02d}-{nap:02d}"
                    esemenyek = [x for x in naptar_lista if x.get("datum") == ds]
                    zarolt = any(x.get("zarolt") for x in esemenyek)
                    aktiv_ev = [x for x in esemenyek if not x.get("zarolt")]
                    aktiv_db = len(aktiv_ev)
                    van_sos = any("SOS" in str(x.get("kategoria", "")) or "SOS" in str(x.get("feladat", "")) for x in aktiv_ev)
                    jel = "🔴" if zarolt else (f"🚨 {aktiv_db} db" if van_sos else (f"🟡 {aktiv_db} db" if aktiv_db > 0 else "🟢"))
                    if w_cols[di].button(f"{nap}.\\n{jel}", key=f"cal_d_{ds}", type="primary" if ds == kiv_str else "secondary", use_container_width=True):
                        st.session_state["cal_kiv_nap"] = date(st.session_state["cal_ev"], st.session_state["cal_ho"], nap)
                        st.rerun()
        st.caption("Jelmagyarázat: 🟢 Szabad nap  |  🟡 Foglalt munka  |  🚨 SOS munka  |  🔴 Zárolt nap  |  Arany keret: Kiválasztott nap")

        # Napi Üzemi Összesítő & Szervizautó Anyagfedezet Ellenőrző
        st.divider()
        st.markdown("#### 🚐 Napi Üzemi Készlet- és Menetrend Ellenőrző")
        try:
            import sqlite3 as _sq_nap
            _rdb_n = os.path.join("Helyi_Adatbazis", "epuletgepeszet_raktar.db")
            if os.path.exists(_rdb_n):
                _cn = _sq_nap.connect(_rdb_n)
                _auto_hiany_n = int(_cn.execute("SELECT COUNT(*) FROM raktar_tetelek WHERE hely='szervizauto' AND min_keszlet > 0 AND keszlet < min_keszlet").fetchone()[0])
                _cn.close()
                if _auto_hiany_n > 0:
                    st.warning(f"⚠️ **Szervizautó figyelmeztetés:** Indulás előtt **{_auto_hiany_n} tétel** a minimum készlet alatt van a kocsiban!")
                    if st.button("🔄 Szervizautó feltöltése (Áttárolás megnyitása)", key="nap_raktar_btn"):
                        st.session_state["aktiv_oldal"] = "raktar_anyag"
                        st.rerun()
                else:
                    st.success("✅ **Szervizautó készlet rendben:** Minden minimum-szintű anyag elérhető az autóban.")
        except Exception:
            pass

    with jobb_cal:
        def _cal_datum_valt():
            uj_d = st.session_state["cal_val_nap_inp"]
            st.session_state["cal_kiv_nap"] = uj_d
            st.session_state["cal_ev"] = uj_d.year
            st.session_state["cal_ho"] = uj_d.month
        st.date_input("📅 Kiválasztott dátum (Enterrel azonnal vált):", value=st.session_state["cal_kiv_nap"], key="cal_val_nap_inp", on_change=_cal_datum_valt)

        v_str = str(st.session_state["cal_kiv_nap"])
        nap_esemenyek = [x for x in naptar_lista if x.get("datum") == v_str]
        nap_zar = any(x.get("zarolt") for x in nap_esemenyek)

        st.markdown(f"<div class='kartya-doboz' style='padding:10px 14px;margin-bottom:8px;'><h4 style='color:#D4AF37;margin:0;'>📌 Kijelölt nap: {v_str}</h4></div>", unsafe_allow_html=True)
        _napi_utv_cimek = [x.get("cim", "") for x in nap_esemenyek if x.get("cim", "").strip() and not x.get("zarolt")]
        if _napi_utv_cimek:
            _wp_cal = "|".join(_napi_utv_cimek[:-1])
            _g_cal_url = f"https://www.google.com/maps/dir/?api=1&destination={_up_cal.quote(_napi_utv_cimek[-1])}&waypoints={_up_cal.quote(_wp_cal)}&travelmode=driving" if _wp_cal else f"https://www.google.com/maps/dir/?api=1&destination={_up_cal.quote(_napi_utv_cimek[0])}&travelmode=driving"
            st.markdown(f"<a href='{_g_cal_url}' target='_blank' style='display:block;text-align:center;background:#D4AF37;color:#0B2545;padding:9px;border-radius:8px;font-weight:800;text-decoration:none;margin-bottom:8px;'>🗺️ Napi útvonal megnyitása Google Térképen ({len(_napi_utv_cimek)} cím)</a>", unsafe_allow_html=True)

        uj_zar = st.toggle("🔴 Egész nap zárolása (szabadság / pihenőnap)", value=nap_zar, key=f"cal_zar_{v_str}")
        if uj_zar != nap_zar:
            naptar_lista = [x for x in naptar_lista if not (x.get("datum") == v_str and x.get("zarolt"))]
            if uj_zar:
                naptar_lista.append({"id": datetime.now().strftime("%Y%m%d%H%M%S"), "datum": v_str, "idosav": "00:00–24:00", "ugyfel": "ZÁROLT NAP", "feladat": "Zárolva", "statusz": "Zárolt", "zarolt": True})
            km.naptar_ment(sb, naptar_lista)
            st.rerun()

        aktiv_napi = sorted([ev for ev in nap_esemenyek if not ev.get("zarolt")], key=lambda z: str(z.get("idosav", "08:00")))
        if not aktiv_napi and not nap_zar:
            st.info("🟢 Szabad nap — ezen a napon még nincs rögzített teendő.")

        orasavok = [f"{h:02d}:00–{h+1:02d}:00" if h < 23 else "23:00–24:00" for h in range(24)]
        kat_opciok = ["🔧 Kivitelezés", "🚨 SOS Hibaelhárítás", "🛠️ Karbantartás", "📋 Helyszíni Felmérés"]

        for ei, ev in enumerate(aktiv_napi):
            ev_id = ev.get("id", str(ei))
            st_jel = ev.get("statusz", "Tervezett")
            kat_jel = ev.get("kategoria", "🔧 Kivitelezés")
            with st.expander(f"{kat_jel} | {ev.get('idosav', '')} | {ev.get('ugyfel', '')} ({st_jel})"):
                ak1, ak2, ak3 = st.columns(3)
                if ak1.button("📄 Munkalap indítása", key=f"nap_ml_{ev_id}", use_container_width=True):
                    st.session_state.pop("proj_uj", None)
                    st.session_state["proj_uj"] = {
                        "lepes": 0,
                        "dok_tipus": "Munkalap",
                        "javito_forras": f"Naptárból ({v_str})",
                        "ugyfel": {"nev": ev.get("ugyfel", ""), "irsz": ev.get("irsz", ""), "varos": ev.get("varos", ""), "utca": ev.get("utca", ev.get("cim", "")), "tel": ev.get("telefon", ""), "email": ev.get("email", ""), "adoszam": ""},
                        "tetelek": [{"Megnevezés": ev.get("feladat", "Helyszíni munkavégzés"), "Mennyiség": 1, "Egység": "alkalom", "Egységár": 0, "Összesen": 0}],
                        "fizetes": "Készpénz",
                        "zaradekok": [],
                        "pipak": {"garancia": True, "helyszin_tiszta": True, "anyag_eloleg": False, "utemterv": True},
                        "megjegyzes": ev.get("feladat", ""),
                        "fotok_elotte": []
                    }
                    st.session_state["aktiv_oldal"] = "uj_projekt"
                    st.rerun()
                if ak2.button("🚨 SOS Varázsló", key=f"nap_sos_{ev_id}", use_container_width=True):
                    st.session_state.pop("sos_uj", None)
                    st.session_state["sos_uj"] = {
                        "lepes": 0,
                        "javito_forras": f"Naptárból ({v_str})",
                        "bejelentes": datetime.now().strftime("%Y.%m.%d. %H:%M"),
                        "kierkezes": datetime.now().strftime("%Y.%m.%d. %H:%M"),
                        "ingatlan": "Családi ház",
                        "ugyfel": {"nev": ev.get("ugyfel", ""), "irsz": ev.get("irsz", ""), "varos": ev.get("varos", ""), "utca": ev.get("utca", ev.get("cim", "")), "tel": ev.get("telefon", ""), "email": ev.get("email", ""), "adoszam": ""},
                        "hibak": {"csotores_fal": False, "flexibilis_cso": False, "elzaro_hiba": False, "bojler_folyas": False, "futes_szivargas": False, "fagykar": False, "dugulas_mosogato": False, "dugulas_wc": False, "gepi_spiral": False, "magasnyomasu": False, "elontes_elharitas": False, "azonnali_elzaras": True, "szakaszolas": False, "ideiglenes": False, "vegleges_javitas": True, "nyomasproba_ok": True, "biztosito_dok": True},
                        "tetelek": [
                            {"Megnevezés": "SOS sürgősségi kiszállási és hibafeltárási díj", "Mennyiség": 1, "Egység": "alkalom", "Egységár": 18000, "Összesen": 18000},
                            {"Megnevezés": ev.get("feladat", "Azonnali elzárás és hibaelhárítás"), "Mennyiség": 1, "Egység": "db", "Egységár": 32000, "Összesen": 32000},
                        ],
                        "fizetes": "Készpénz",
                        "megjegyzes": ev.get("feladat", ""),
                        "fotok": []
                    }
                    st.session_state["aktiv_oldal"] = "sos_munka"
                    st.rerun()

                _d_ics = v_str.replace("-", "")
                _ora_k = str(ev.get("idosav", "08:00–09:00"))[:5].replace(":", "") + "00"
                _ora_v = str(ev.get("idosav", "08:00–09:00"))[-5:].replace(":", "") + "00"
                _ics_tartalom = "\\r\\n".join(["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//CL-AquaPipe//Munkanaptar//HU","BEGIN:VEVENT",f"UID:{ev_id}@claquapipe.hu",f"DTSTAMP:{_d_ics}T060000",f"DTSTART:{_d_ics}T{_ora_k}",f"DTEND:{_d_ics}T{_ora_v}",f"SUMMARY:{ev.get('ugyfel', '')} - {ev.get('feladat', '')}",f"LOCATION:{ev.get('cim', '')}",f"DESCRIPTION:Tel: {ev.get('telefon', '')}","BEGIN:VALARM","TRIGGER:-PT60M","ACTION:DISPLAY","DESCRIPTION:Munkakezdes 1 ora mulva","END:VALARM","END:VEVENT","END:VCALENDAR"]).encode("utf-8")
                ak3.download_button("📲 Telefon Naptár (.ics)", data=_ics_tartalom, file_name=f"Munka_{v_str}_{ev_id}.ics", mime="text/calendar", key=f"ics_{ev_id}", use_container_width=True)

                uj_kat = st.selectbox("Munkatípus:", kat_opciok, index=kat_opciok.index(kat_jel) if kat_jel in kat_opciok else 0, key=f"ed_kat_{ev_id}")
                uj_ido = st.selectbox("Idősáv módosítása:", orasavok, index=orasavok.index(ev.get("idosav")) if ev.get("idosav") in orasavok else 8, key=f"ed_ido_{ev_id}")
                uj_ugyf = st.text_input("Ügyfél neve:", value=ev.get("ugyfel", ""), key=f"ed_ugy_{ev_id}")
                uj_cim = st.text_input("Helyszín címe:", value=ev.get("cim", ""), key=f"ed_cim_{ev_id}")
                uj_tel = st.text_input("Telefonszám:", value=ev.get("telefon", ""), key=f"ed_tel_{ev_id}")
                uj_fel = st.text_input("Munka / Teendő leírása:", value=ev.get("feladat", ""), key=f"ed_fel_{ev_id}")
                uj_stat = st.selectbox("Státusz:", ["Tervezett", "Folyamatban", "Elvégezve", "Halasztva"], index=["Tervezett", "Folyamatban", "Elvégezve", "Halasztva"].index(st_jel) if st_jel in ["Tervezett", "Folyamatban", "Elvégezve", "Halasztva"] else 0, key=f"ed_st_{ev_id}")
                _tel_raw = ev.get("telefon", "")
                _tel_int = km.tel_nemzetkozi(_tel_raw)
                if _tel_int:
                    _prof_e = st.session_state["profil"]
                    _msg_ind = km.ertesito_szoveg("indulas", ev.get("ugyfel", ""), ev.get("cim", ""), ev.get("idosav", ""), _prof_e.get("cegnev", "CL-AquaPipe"), _prof_e.get("telefon", "+36 30 657 5044"))
                    _wa_url = f"https://wa.me/{_tel_int}?text={_up_cal.quote(_msg_ind)}"
                    _vb_url = f"viber://chat?number=%2B{_tel_int}"
                    st.markdown(f"<div style='display:flex;gap:8px;margin:6px 0;'><a href='{_wa_url}' target='_blank' style='flex:1;text-align:center;background:#25D366;color:#FFFFFF;padding:8px;border-radius:8px;font-weight:800;text-decoration:none;'>💬 WhatsApp: Elindultam</a><a href='{_vb_url}' target='_blank' style='flex:1;text-align:center;background:#7360F2;color:#FFFFFF;padding:8px;border-radius:8px;font-weight:800;text-decoration:none;'>💜 Viber megnyitása</a></div>", unsafe_allow_html=True)
                    st.code(_msg_ind, language=None)
                mc1, mc2 = st.columns([2, 1])
                if mc1.button("💾 Módosítások mentése", type="primary", key=f"ed_save_{ev_id}", use_container_width=True):
                    for item in naptar_lista:
                        if item.get("id") == ev_id:
                            item["kategoria"] = uj_kat
                            item["idosav"] = uj_ido
                            item["ugyfel"] = uj_ugyf.strip() or "Ügyfél"
                            item["cim"] = uj_cim.strip()
                            item["telefon"] = uj_tel.strip()
                            item["feladat"] = uj_fel.strip()
                            item["statusz"] = uj_stat
                    km.naptar_ment(sb, naptar_lista)
                    st.success("✅ Módosítva!")
                    st.rerun()
                if mc2.button("🗑️ Törlés", key=f"cdel_{ev_id}", use_container_width=True):
                    naptar_lista = [x for x in naptar_lista if x.get("id") != ev_id]
                    km.naptar_ment(sb, naptar_lista)
                    st.rerun()

        st.markdown("---")
        st.markdown(f"**➕ Új időpont / munka rögzítése ({v_str}):**")
        kc_top1, kc_top2 = st.columns(2)
        k_kat = kc_top1.selectbox("Munkatípus:", kat_opciok, key="cal_uj_kat")
        orasav = kc_top2.selectbox("Idősáv (0–24 óra):", orasavok, index=8, key="cal_uj_ido")

        if any(x.get("idosav") == orasav and not x.get("zarolt") for x in aktiv_napi):
            st.warning(f"⚠️ Figyelem: Ezen a napon ({v_str}) a(z) **{orasav}** idősávban már szerepel rögzített munka!")

        u_lista = km.ugyfelek_betolt(sb)
        u_op = ["-- Kézi megadás --"] + [f"{x.get('nev', '')} — {x.get('irsz', '')} {x.get('varos', '')}, {x.get('utca', '')}".strip(" —,") for x in u_lista]
        u_val = st.selectbox("Ügyfél betöltése Törzsadatbázisból:", u_op, key="cal_uj_usel")

        if st.session_state.get("cal_utolso_usel") != u_val:
            st.session_state["cal_utolso_usel"] = u_val
            if u_val != "-- Kézi megadás --":
                kiv = u_lista[u_op.index(u_val) - 1]
                st.session_state["cal_f_nev"] = kiv.get("nev", "")
                st.session_state["cal_f_irsz"] = kiv.get("irsz", "")
                st.session_state["cal_f_varos"] = kiv.get("varos", "")
                st.session_state["cal_f_utca"] = kiv.get("utca", "")
                st.session_state["cal_f_tel"] = kiv.get("telefon") or kiv.get("tel", "")
                st.session_state["cal_f_email"] = kiv.get("email", "")
            else:
                for kf in ["cal_f_nev", "cal_f_irsz", "cal_f_varos", "cal_f_utca", "cal_f_tel", "cal_f_email"]:
                    st.session_state[kf] = ""
            st.rerun()

        k_ugyfel = st.text_input("Ügyfél neve *:", key="cal_f_nev")
        cc1, cc2, cc3 = st.columns([1.15, 1.35, 2.2])
        k_irsz = cc1.text_input("Irányítószám:", key="cal_f_irsz")
        k_varos = cc2.text_input("Város:", key="cal_f_varos")
        k_utca = cc3.text_input("Utca, házszám:", key="cal_f_utca")
        cc4, cc5 = st.columns(2)
        k_tel = cc4.text_input("Telefonszám:", key="cal_f_tel")
        k_email = cc5.text_input("E-mail cím:", key="cal_f_email")
        k_feladat = st.text_input("Munka / Teendő leírása *:", key="cal_uj_fel")
        k_statusz = st.selectbox("Kezdő státusz:", ["Tervezett", "Folyamatban", "Elvégezve", "Halasztva"], key="cal_uj_st")

        if st.button("💾 IDŐPONT MENTÉSE A NAPTÁRBA", type="primary", use_container_width=True, key="cal_uj_ment"):
            if not k_ugyfel.strip() and not k_feladat.strip():
                st.error("⚠️ Add meg az ügyfél nevét vagy a munka leírását!")
            else:
                teljes_cim = f"{k_irsz.strip()} {k_varos.strip()}, {k_utca.strip()}".strip(", ")
                naptar_lista.append({
                    "id": datetime.now().strftime("%Y%m%d%H%M%S"),
                    "datum": v_str,
                    "idosav": orasav,
                    "kategoria": k_kat,
                    "ugyfel": k_ugyfel.strip() or "Ügyfél",
                    "irsz": k_irsz.strip(),
                    "varos": k_varos.strip(),
                    "utca": k_utca.strip(),
                    "cim": teljes_cim,
                    "telefon": k_tel.strip(),
                    "email": k_email.strip(),
                    "feladat": k_feladat.strip(),
                    "statusz": k_statusz,
                    "zarolt": False
                })
                km.naptar_ment(sb, naptar_lista)
                st.success(f"✅ Időpont elmentve erre a napra: {v_str}")
                st.rerun()
    st.stop()

elif st.session_state["aktiv_oldal"] == "uzenetkozpont":
    exec(open("outlook_modul.py", encoding="utf-8").read())

elif st.session_state["aktiv_oldal"] == "ai_diagnosztika":
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="aid_vissza"):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()
    _ns_ai = {}
    exec(open(os.path.join("bovitesek","csomag_03_mernoki_ai_pro.py"), encoding="utf-8").read(), _ns_ai)
    _ns_ai["futtatas"](sb)
    st.stop()

elif st.session_state["aktiv_oldal"] == "gyorsszerviz":
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>⚡ Gyorsszerviz & Díjkalkulátor</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="gsz_vissza"):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()

    gc1, gc2 = st.columns(2)
    with gc1:
        kiszallas = st.number_input("Kiszállási díj (nettó Ft):", min_value=0.0, value=12000.0, step=1000.0)
        oradij = st.number_input("Szakipari óradíj (nettó Ft/óra):", min_value=0.0, value=14000.0, step=1000.0)
        munkaora = st.number_input("Munkaidő (óra):", min_value=0.5, value=2.0, step=0.5)
    with gc2:
        anyag_becs = st.number_input("Felhasznált szerelési segédanyag (nettó Ft):", min_value=0.0, value=8500.0, step=500.0)
        surgos = st.selectbox("Kiszállás típusa:", ["Normál munkaidő (0% felár)", "Sürgősségi / aznapi kiszállás (+30%)", "Hétvégi / ünnepnapi ügyelet (+50%)"])
        szorzo = 1.3 if "+30%" in surgos else (1.5 if "+50%" in surgos else 1.0)

    emelt_oradij = int(round(oradij * szorzo))
    munkadij_osszes = int(round(emelt_oradij * munkaora))
    netto_ossz = int(round(kiszallas + munkadij_osszes + anyag_becs))
    st.success(f"💰 Kalkulált összesen: **{netto_ossz:,} Ft + ÁFA** (Bruttó 27% ÁFÁ-val: **{int(round(netto_ossz * 1.27)):,} Ft**)")

    if st.button("🚀 TÉTELEK ÁTADÁSA AZ SOS / MUNKALAP VARÁZSLÓBA", type="primary", use_container_width=True):
        st.session_state["elotoltott_tetelek"] = [
            {"Megnevezés": "Helyszíni kiszállási díj", "Mennyiség": 1, "Egység": "alkalom", "Egységár": int(kiszallas), "Összesen": int(kiszallas)},
            {"Megnevezés": f"Gyorsszerviz szakipari munkadíj ({surgos})", "Mennyiség": munkaora, "Egység": "óra", "Egységár": emelt_oradij, "Összesen": munkadij_osszes},
            {"Megnevezés": "Szerelési segédanyagok és tömítések", "Mennyiség": 1, "Egység": "csomag", "Egységár": int(anyag_becs), "Összesen": int(anyag_becs)},
        ]
        st.session_state.pop("sos_uj", None)
        st.session_state["aktiv_oldal"] = "sos_munka"
        st.rerun()
    st.stop()

elif st.session_state["aktiv_oldal"] == "analitika":
    _pin_ellenorzes("Üzleti Analitika & Árrés")
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>📊 Üzleti Analitika & Árrés-figyelő</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="ana_vissza"):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()

    csomagok = km.csomagok_betolt(sb)
    aktiv_cs = [c for c in csomagok if "SZTORNÓ" not in str(c.get("statusz", "")).upper()]
    proj_cs = [c for c in aktiv_cs if c.get("kategoria") != "SOS" and "SOS" not in str(c.get("sorszam", "")).upper()]
    sos_cs = [c for c in aktiv_cs if c.get("kategoria") == "SOS" or "SOS" in str(c.get("sorszam", "")).upper()]

    ossz_netto = sum(km.szam_tisztit(c.get("vegosszeg", 0)) for c in aktiv_cs)
    ossz_brutto = int(round(ossz_netto * 1.27))

    ac1, ac2, ac3, ac4 = st.columns(4)
    ac1.metric("📁 Aktív projektek", f"{len(proj_cs)} db")
    ac2.metric("🚨 Aktív SOS munkák", f"{len(sos_cs)} db")
    ac3.metric("💰 Összes nettó bevétel", f"{ossz_netto:,} Ft")
    ac4.metric("🏦 Összes bruttó bevétel", f"{ossz_brutto:,} Ft")

    if aktiv_cs:
        st.markdown("### 📋 Projektenkénti és SOS munkánkénti pénzügyi bontás")
        sorok = [{
            "Sorszám": c.get("sorszam", ""),
            "Kategória": "🚨 SOS" if (c.get("kategoria") == "SOS" or "SOS" in str(c.get("sorszam", "")).upper()) else "📁 Projekt",
            "Dátum": c.get("datum", ""),
            "Ügyfél": c.get("ugyfel", {}).get("nev", ""),
            "Dokumentum": c.get("dok_tipus", ""),
            "Nettó (Ft)": f"{km.szam_tisztit(c.get('vegosszeg', 0)):,}",
            "Bruttó (Ft)": f"{int(round(km.szam_tisztit(c.get('vegosszeg', 0)) * 1.27)):,}"
        } for c in aktiv_cs]
        st.dataframe(sorok, use_container_width=True)
    else:
        st.info("Még nincs aktív mentett dokumentumcsomag az analitikához.")
    try:
        import penzugy_statusz_modul as _psm2
        _psm2.render_statusz_panel(sb, km, telj_nezet=True)
    except Exception:
        pass
    st.stop()

elif st.session_state["aktiv_oldal"] == "utvonaltervezo":
    import urllib.parse as _up
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>🗺️ Google Térkép Útvonaltervezés & Kiszállási Km-kalkulátor</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="utv_vissza"):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()

    prof = st.session_state["profil"]
    alap_indulas = (prof.get("cim") or f"{prof.get('irsz', '')} {prof.get('varos', '')}, {prof.get('utca', '')}".strip(", ") or "2545 Dunaalmás, Hunyadi u. 29.").strip()
    u_lista = km.ugyfelek_betolt(sb)

    uc1, uc2 = st.columns(2)
    amp = chr(38)
    with uc1: 
        st.subheader("📍 1. Útvonaltervezés Google Térképen") 
        indulas = st.text_input("Kiindulási cím (Telephely):", value=alap_indulas) 
        u_op = ["-- Kézi cím megadása --"] + [f"{x.get('nev', '')} - {x.get('cim', '')}" for x in u_lista] 
        val_u = st.selectbox("Célállomás kiválasztása Törzsadatbázisból:", u_op) 
        alap_cel = u_lista[u_op.index(val_u) - 1].get("cim", "") if val_u != "-- Kézi cím megadása --" else "" 
        cel_cim_egyedi = st.text_input("Célállomás pontos címe:", value=alap_cel, placeholder="pl. 6500 Baja, Petőfi Sándor utca 12.") 
        utv_6_dict = {} 
        kk.munkavegzes_helyszine_mezok(utv_6_dict, "app_3") 
        cim_6 = kk.cim_osszeallit_6(utv_6_dict, csak_terkep=True) 
        cel_cim = cim_6 if cim_6 else cel_cim_egyedi.strip() 
        if cel_cim: 
            gmaps_url = "https://www.google.com/maps/dir/?api=1" + amp + f"origin={_up.quote(indulas.strip())}" + amp + f"destination={_up.quote(cel_cim)}" + amp + "travelmode=driving"
            st.markdown(f"<a href='{gmaps_url}' target='_blank' style='display:block;text-align:center;background:#D4AF37;color:#0B2545;padding:12px;border-radius:10px;font-weight:800;text-decoration:none;margin:8px 0;'>🗺️ ÚTVONAL MEGNYITÁSA GOOGLE TÉRKÉPEN</a>", unsafe_allow_html=True) 
            st.code(gmaps_url, language=None) 
        if st.button("🧮 KALKULÁCIÓ (Km, Útidő & Kiszállási díj)", type="primary", use_container_width=True, key="utv_kalk_btn"): 
            if not cel_cim: 
                st.warning("Adj meg vagy válassz ki egy célállomást a kalkulációhoz!") 
            else: 
                import urllib.request as _ur_k; exec(open("terkep_es_penzugy.py",encoding="utf-8").read(), tp.__dict__); import urllib.request as _ur_k; exec(open("terkep_es_penzugy.py",encoding="utf-8").read(), tp.__dict__); p1, p2 = tp._koord(indulas.strip()), tp._koord(cel_cim) 
                if p1 and p2: 
                    try: 
                        ou = f"http:" + "//" + "/" .join(["router.project-osrm.org", "route", "v1", "driving", ""]) + f"{p1[0]},{p1[1]};{p2[0]},{p2[1]}?overview=full&geometries=geojson" 
                        res = json.loads(_ur_k.urlopen(_ur_k.Request(ou, headers={"User-Agent": "CL/1"}), timeout=8).read().decode()) 
                        if res.get("code") == "Ok" and res.get("routes"): 
                            km_val = round(res["routes"][0]["distance"] / 1000.0, 1) 
                            pc_val = int(round(res["routes"][0]["duration"] / 60.0)) 
                            st.session_state["utv_km"] = km_val 
                            st.session_state["utv_pc"] = pc_val 
                            st.session_state["utv_tav"] = float(km_val) 
                            st.session_state["utv_utvonal_txt"] = f"{indulas.strip()} -> {cel_cim}" 
                            st.session_state["utv_p1"] = p1
                            st.session_state["utv_p2"] = p2
                            st.session_state["utv_coords"] = res["routes"][0].get("geometry", {}).get("coordinates", [])
                            st.rerun() 
                    except Exception as ex: 
                        st.error(f"Útvonal-lekérdezési hiba: {ex}") 
                else: 
                    st.warning("A megadott cím pontos koordinátái nem találhatók, írd be kézzel a km-t a jobb oldalon!") 
        st.markdown("---") 
        st.markdown("**🚐 Napi többállomásos körút (Munkanaptár alapján):**") 
        naptar_l = km.naptar_betolt(sb) 
        nap_d = str(st.date_input("Melyik nap körútját tervezed?", key="utv_nap_d")) 
        napi_cimek = [x.get("cim", "") for x in naptar_l if x.get("datum") == nap_d and x.get("cim", "").strip() and not x.get("zarolt")] 
        if napi_cimek: 
            st.info("📌 Megállók: " + " -> ".join(napi_cimek)) 
            wp = pipe.join(napi_cimek[:-1]) 
            korut_url = ("https://www.google.com/maps/dir/?api=1" + amp + f"origin={_up.quote(indulas.strip())}" + amp + f"destination={_up.quote(napi_cimek[-1])}" + amp + f"waypoints={_up.quote(wp)}" + amp + "travelmode=driving") if wp else ("https://www.google.com/maps/dir/?api=1" + amp + f"origin={_up.quote(indulas.strip())}" + amp + f"destination={_up.quote(napi_cimek[0])}" + amp + "travelmode=driving")
            st.markdown(f"<a href='{korut_url}' target='_blank' style='display:block;text-align:center;background:#FFFFFF;color:#0B2545;border:2px solid #D4AF37;padding:10px;border-radius:10px;font-weight:800;text-decoration:none;'>🚐 TELJES NAPI KÖRÚT INDÍTÁSA GOOGLE TÉRKÉPEN</a>", unsafe_allow_html=True) 
        else: 
            st.caption("Ezen a napon nincs címmel rögzített munka a naptárban.") 
    with uc2: 
        st.subheader("🧮 2. Kiszállási Km- és Útidő-kalkulátor (Élő)") 
        import sqlite3 as _sq 
        dc = am.dijszabas_lekerdez() 
        afa = str(prof.get("afa", "")).strip() or "Alanyi adómentes (AAM)" 
        try: 
            c = _sq.connect("cl_aquapipe.db") 
            r = c.execute("SELECT ertek FROM beallitasok WHERE kulcs='afa_mod'").fetchone() 
            c.close() 
            if r and str(r[0]).strip(): afa = str(r[0]).strip() 
        except Exception: pass 
        if st.session_state.get("utv_km"): 
            st.info(f"📍 Kalkulált útvonal: {st.session_state.get('utv_utvonal_txt', '')} | 📏 {st.session_state['utv_km']} km | ⏱️ ~{st.session_state.get('utv_pc', 0)} perc (egyirányú)") 
            import utvonal_terkep_modul as _utm
            _utm.elo_utvonal_terkep_megjelenit(st.session_state.get("utv_p1"), st.session_state.get("utv_p2"), st.session_state.get("utv_coords"), indulas.strip(), cel_cim or "Célállomás")
        tav_egyirany = st.number_input("Egyirányú távolság (km):", min_value=0.0, value=float(st.session_state.get("utv_tav", 0.0)), step=0.5, key="utv_tav") 
        oda_vissza = st.checkbox("Oda-vissza út (2x km)", value=bool(dc.get("oda_vissza", 1) == 1), key="utv_ov") 
        ss = float(dc.get("sos_szorzo") or 1.5) 
        if ss <= 0: ss = 1.5 
        sos_m = st.checkbox(f"🚨 SOS kiszállás ({ss:.1f}x)", value=False, key="utv_sos") 
        ad, ih, kd = float(dc.get("alap_kiszallas_ft", 8000)), float(dc.get("ingyenes_km_hatar", 15)), float(dc.get("km_dij_ft", 380)) 
        sz = 2 if oda_vissza else 1 
        ossz_km = round(tav_egyirany * sz, 1) 
        ek = 0.0 if tav_egyirany <= ih else round((tav_egyirany - ih) * sz, 1) 
        kiszallas_netto = int(round((ad + ek * kd) * (ss if sos_m else 1.0))) 
        km_dij = int(round(kiszallas_netto / ossz_km)) if ossz_km > 0 else int(kd) 
        st.caption(f"⚙️ Alapdíj: {int(ad):,} Ft ({ih:g} km-ig) - Határ felett: {int(kd):,} Ft/km (extra: {ek:g} km) - Adónem: {afa}".replace(",", " ")) 
        if "27%" in afa: st.success(f"💰 Kiszállási díj: **{kiszallas_netto:,} Ft + 27% ÁFA** = **Bruttó {int(round(kiszallas_netto*1.27)):,} Ft**".replace(",", " ")) 
        elif "Ford" in afa: st.success(f"💰 Kiszállási díj: **{kiszallas_netto:,} Ft** (Fordított adózás)".replace(",", " ")) 
        else: st.success(f"💰 Kiszállási díj: **{kiszallas_netto:,} Ft** (Alanyi adómentes - AAM)".replace(",", " ")) 
        cel_mod = st.radio("Hová emeljük be a kiszállási díjat?", ["Új Projekt / Fődokumentum", "SOS Hibaelhárítás & Kármentés"], horizontal=True)
        if st.button("📋 KISZÁLLÁSI DÍJ ÁTADÁSA A VARÁZSLÓBA", type="primary", use_container_width=True):
            st.session_state["elotoltott_tetelek"] = [
                {"Megnevezés": f"Vidéki / helyszíni kiszállási díj ({indulas} - {cel_cim or 'Helyszín'}, {ossz_km:g} km)", "Mennyiség": ossz_km, "Egység": "km", "Egységár": int(km_dij), "Összesen": kiszallas_netto}
            ]
            if "SOS" in cel_mod:
                st.session_state.pop("sos_uj", None)
                st.session_state["aktiv_oldal"] = "sos_munka"
            else:
                st.session_state.pop("proj_uj", None)
                st.session_state["aktiv_oldal"] = "uj_projekt"
            st.rerun()
    st.stop()

elif st.session_state["aktiv_oldal"] == "ugyfel_app_studio":
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="studio_vissza"):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()
    try:
        import ugyfel_studio_es_csatorna as _usc_page
        _usc_page.render_ugyfel_app_studio(sb)
    except Exception as _est:
        st.error(f"Ügyfél App Stúdió hiba: {_est}")

elif st.session_state["aktiv_oldal"] == "raktar_anyag":
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>📦 Raktárkészlet & Nagykereskedelmi Anyagrendelő PDF</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="rak_vissza"):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()
    try:
        import rendszer_mag_es_flotta as _rmf_rak
        with st.expander("🚐 Szervizautó Flotta, Segédanyag Csomagok (BOM) & Selejt Leírás", expanded=True):
            _rmf_rak.render_flotta_selejt_es_bom_kozpont()
    except Exception as _erak:
        st.error(f"Flotta/BOM modul hiba: {_erak}")

    st.markdown("<style>div[data-testid='stTabs'] button, div[data-testid='stTabs'] button * { color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; font-weight: 800 !important; }</style>", unsafe_allow_html=True)
    rt1, rt2 = st.tabs(["📋 Projekt Anyagigény-összesítő & Rendelő PDF", "🚐 Szervizautó & Raktárkészlet Nyilvántartó"])

    with rt1:
        csomagok = km.csomagok_betolt(sb)
        if not csomagok:
            st.info("Még nincs mentett projekt- vagy SOS-csomag.")
        else:
            opciok = [f"{c['sorszam']} — {c.get('ugyfel', {}).get('nev', '')} ({c.get('dok_tipus', '')})" for c in csomagok]
            kiv_opciok = st.multiselect("Válaszd ki a projekteket, amelyekhez anyagot szeretnél rendelni:", opciok, default=opciok[:1])
            if kiv_opciok:
                osszesitett = {}
                for op in kiv_opciok:
                    c_elem = csomagok[opciok.index(op)]
                    for t in c_elem.get("tetelek", []):
                        nev = str(t.get("Megnevezés", "")).strip()
                        egyseg = str(t.get("Egység", "db")).strip()
                        menny = float(km.szam_tisztit(t.get("Mennyiség", 1)) or 1)
                        kulcs = (nev, egyseg)
                        osszesitett[kulcs] = osszesitett.get(kulcs, 0.0) + menny

                tabla = []
                ossz_besz = 0
                for k, v in osszesitett.items():
                    inf = am.nagyker_beszerzesi_adat_keres(k[0])
                    b_ear = int(round(inf["beszerzesi_netto_ar"]))
                    b_sum = int(round(b_ear * v))
                    ossz_besz += b_sum
                    tabla.append({
                        "Beszállító": inf["beszallito"],
                        "Cikkszám": inf["cikkszam"],
                        "Anyag / Tétel megnevezése": k[0],
                        "Mennyiség": f"{v:g}",
                        "Egység": k[1],
                        "Nettó beszerzési egységár": f"{b_ear:,} Ft".replace(",", " ") if b_ear > 0 else "-",
                        "Beszerzési összesen": f"{b_sum:,} Ft".replace(",", " ") if b_sum > 0 else "-"
                    })
                st.dataframe(tabla, use_container_width=True, hide_index=True)
                if ossz_besz > 0:
                    st.info(f"💰 Becsült nettó nagykereskedelmi beszerzési összköltség: **{ossz_besz:,} Ft + ÁFA**".replace(",", " "))

                if st.button("📄 NAGYKERESKEDELMI ANYAGRENDELŐ PDF GENERÁLÁSA", type="primary", use_container_width=True):
                    from fpdf import FPDF
                    def _lt(txt):
                        cs = {"á":"a","é":"e","í":"i","ó":"o","ö":"o","ő":"o","ú":"u","ü":"u","ű":"u","Á":"A","É":"E","Í":"I","Ó":"O","Ö":"O","Ő":"O","Ú":"U","Ü":"U","Ű":"U","–":"-","—":"-"}
                        return "".join(cs.get(c, c) for c in str(txt))
                    prof = st.session_state["profil"]
                    pdf = FPDF()
                    pdf.add_page()
                    pdf.set_fill_color(11, 37, 69)
                    pdf.rect(0, 0, 210, 26, "F")
                    pdf.set_font("Helvetica", "B", 14)
                    pdf.set_text_color(212, 175, 55)
                    pdf.set_xy(12, 8)
                    pdf.cell(186, 10, _lt(f"NAGYKERESKEDELMI ANYAGRENDELO - {prof.get('cegnev', 'CL-AquaPipe')}"))
                    pdf.set_text_color(20, 20, 20)
                    pdf.set_font("Helvetica", "", 9)
                    pdf.set_xy(12, 30)
                    pdf.cell(186, 6, _lt(f"Datum: {datetime.now().strftime('%Y.%m.%d.')} | Megrendelo: {prof.get('cegnev', '')} | Adoszam: {prof.get('adoszam', '')}"))
                    y = 40
                    pdf.set_font("Helvetica", "B", 8)
                    pdf.set_xy(10, y)
                    pdf.cell(28, 7, "Cikkszam", 1)
                    pdf.cell(92, 7, "Anyag / Szerelveny megnevezese", 1)
                    pdf.cell(22, 7, "Menny.", 1)
                    pdf.cell(24, 7, "Netto egysegar", 1)
                    pdf.cell(24, 7, "Netto ossz.", 1)
                    y += 7
                    pdf.set_font("Helvetica", "", 8)
                    for r in tabla:
                        if y > 270:
                            pdf.add_page()
                            y = 20
                        pdf.set_xy(10, y)
                        pdf.cell(28, 7, _lt(r["Cikkszám"])[:15], 1)
                        pdf.cell(92, 7, _lt(r["Anyag / Tétel megnevezése"])[:48], 1)
                        pdf.cell(22, 7, _lt(f"{r['Mennyiség']} {r['Egység']}"), 1)
                        pdf.cell(24, 7, _lt(r["Nettó beszerzési egységár"]), 1)
                        pdf.cell(24, 7, _lt(r["Beszerzési összesen"]), 1)
                        y += 7
                    if ossz_besz > 0:
                        pdf.set_font("Helvetica", "B", 9)
                        pdf.set_xy(10, y + 3)
                        pdf.cell(190, 8, _lt(f"NETTO BESZERZESI OSSZKOLTSEG: {ossz_besz:,} Ft + AFA").replace(",", " "), 1, align="R")
                    pdf_b = bytes(pdf.output())
                    st.download_button("⬇️ Nagykereskedelmi Anyagrendelő PDF letöltése", data=pdf_b, file_name=f"Nagyker_Anyagrendelo_{datetime.now().strftime('%Y%m%d')}.pdf", mime="application/pdf", use_container_width=True)

    with rt2:
        import raktar_kozponti as _rk_mod
        _rk_mod.raktar_es_szervizauto_oldal()
    st.stop()

elif st.session_state["aktiv_oldal"] == "garancia_figyelo":
    from datetime import date, timedelta
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>🛡️ Garancia- és Éves Karbantartás-figyelő</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="gar_vissza"):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()

    csomagok = km.csomagok_betolt(sb)
    aktiv_cs = [c for c in csomagok if "SZTORNÓ" not in str(c.get("statusz", "")).upper()]
    if not aktiv_cs:
        st.info("Még nincs lezárt projekt vagy munkalap a garanciális nyilvántartáshoz.")
    else:
        st.info("💡 A lezárt projektek és munkalapok dátuma alapján 1 kattintással beírhatod az éves karbantartási visszahívást a Munkanaptárba!")
        for ci, c in enumerate(aktiv_cs):
            u = c.get("ugyfel", {})
            d_str = str(c.get("datum", "")).strip(".")
            try:
                ev, ho, nap = [int(x) for x in d_str.split(".")[:3]]
                kov_karb = date(ev + 1, ho, min(nap, 28))
            except Exception:
                kov_karb = date.today() + timedelta(days=365)

            gc1, gc2 = st.columns([3.2, 1.3])
            gc1.markdown(f"<div class='kartya-doboz' style='padding:10px 14px;margin-bottom:6px;'><b>🛡️ {c.get('sorszam')} — {u.get('nev', '')}</b> | Munka dátuma: {c.get('datum')} | Esedékes karbantartás: <b style='color:#D4AF37;'>{kov_karb}</b><br><span style='font-size:13px;'>📍 {u.get('cim', '')} | 📞 {u.get('tel') or u.get('telefon', '')}</span></div>", unsafe_allow_html=True)
            if gc2.button("📅 Naptárba tesz", key=f"gar_cal_{ci}", type="primary", use_container_width=True):
                n_lista = km.naptar_betolt(sb)
                n_lista.append({
                    "id": datetime.now().strftime("%Y%m%d%H%M%S"), "datum": str(kov_karb), "idosav": "09:00–10:00",
                    "ugyfel": u.get("nev", "Ügyfél"), "cim": u.get("cim", ""), "telefon": u.get("tel") or u.get("telefon", ""),
                    "email": u.get("email", ""), "feladat": f"Éves karbantartás ({c.get('sorszam')})", "statusz": "Tervezett", "zarolt": False
                })
                km.naptar_ment(sb, n_lista)
                st.success(f"✅ Beírva a naptárba: {kov_karb}!")
    try:
        import karbantartas_riasztas_modul as _krm
        _krm.render_karbantartas_naplo(sb, km)
    except Exception:
        pass
    st.stop()

elif st.session_state["aktiv_oldal"] == "szamlazo_export":
    _pin_ellenorzes("Számlázó & NAV Előkészítő")
    import csv
    from io import StringIO
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>🧾 NAV Online Számla / Számlázz.hu / Billingo Előkészítő</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="szam_vissza"):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()

    csomagok = km.csomagok_betolt(sb)
    aktiv_cs = [c for c in csomagok if "SZTORNÓ" not in str(c.get("statusz", "")).upper()]
    if not aktiv_cs:
        st.info("Még nincs számlázható aktív projekt vagy SOS munka.")
    else:
        opciok = [f"{c['sorszam']} — {c.get('ugyfel', {}).get('nev', '')} ({km.szam_tisztit(c.get('vegosszeg', 0)):,} Ft + ÁFA)" for c in aktiv_cs]
        val = st.selectbox("Válaszd ki a számlázandó csomagot:", opciok)
        kiv = aktiv_cs[opciok.index(val)]
        u = kiv.get("ugyfel", {})

        st.markdown(f"<div class='kartya-doboz'><b>Vevő neve:</b> {u.get('nev', '')} &nbsp;|&nbsp; <b>Adószám:</b> {u.get('adoszam', 'Magánszemély')}<br><b>Számlázási cím:</b> {u.get('cim', '')} &nbsp;|&nbsp; <b>E-mail:</b> {u.get('email', '')}</div>", unsafe_allow_html=True)

        sorok = []
        buf = StringIO()
        w = csv.writer(buf, delimiter=";")
        w.writerow(["Vevo_Nev", "Vevo_Adoszam", "Vevo_Cim", "Vevo_Email", "Tetel_Megnevezes", "Mennyiseg", "Egyseg", "Netto_Egysegar_Ft", "AFA_Kulcs", "Netto_Osszesen_Ft", "Brutto_Osszesen_Ft"])
        for t in kiv.get("tetelek", []):
            menny = float(km.szam_tisztit(t.get("Mennyiség", 1)) or 1)
            ear = int(km.szam_tisztit(t.get("Egységár", 0)))
            netto = int(km.szam_tisztit(t.get("Összesen", 0)))
            brutto = int(round(netto * 1.27))
            sorok.append({"Megnevezés": t.get("Megnevezés", ""), "Menny.": menny, "Egység": t.get("Egység", "db"), "Nettó egységár": f"{ear:,} Ft", "Nettó összesen": f"{netto:,} Ft", "Bruttó (27%)": f"{brutto:,} Ft"})
            w.writerow([u.get("nev", ""), u.get("adoszam", ""), u.get("cim", ""), u.get("email", ""), t.get("Megnevezés", ""), menny, t.get("Egység", "db"), ear, "27%", netto, brutto])

        st.dataframe(sorok, use_container_width=True)
        st.download_button("📥 SZÁMLÁZÓPROGRAM IMPORT CSV LETÖLTÉSE (Számlázz.hu / Billingo / Excel)", data=buf.getvalue().encode("utf-8-sig"), file_name=f"Szamla_Adatlap_{kiv['sorszam']}.csv", mime="text/csv", type="primary", use_container_width=True)
    st.stop()

elif st.session_state["aktiv_oldal"] == "torzsadatbazis":
    import iranyitoszamok as irsz_mod
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>🗄️ Ügyfél Törzsadatbázis</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()

    st.subheader("➕ Új ügyfél felvitele")
    import magyar_cim_motor as mcm
    un = st.text_input("Megrendelő / Cégnév *:", key="tu_uj_nev")
    c1, c2, c3 = st.columns([1.1, 1.9, 3.0])
    u_irsz = c1.text_input("Irányítószám:", max_chars=4, key="tu_uj_irsz").strip()
    if len(u_irsz) == 4 and st.session_state.get("tu_elozo_irsz") != u_irsz:
        st.session_state["tu_elozo_irsz"] = u_irsz
        tv = mcm.irsz_bol_varos(u_irsz)
        if tv:
            st.session_state["tu_uj_varos"] = tv
            st.rerun()
    u_varos = c2.text_input("Város / Település:", key="tu_uj_varos").strip()
    utcak_teljes = mcm._telepules_osszes_utcaja(u_varos) if len(u_varos) >= 2 else []
    if utcak_teljes:
        val_u = c3.selectbox("Utca / Tér / Közterület (kezdj el gépelni a szűréshez):", ["— válassz vagy írj be egyedit —"] + utcak_teljes, key="tu_sel_utca")
        if val_u == "— válassz vagy írj be egyedit —":
            u_kozter = c3.text_input("Egyedi utcanév (ha nincs a listában):", key="tu_uj_kozter_egyedi").strip()
        else:
            u_kozter = val_u.strip()
    else:
        u_kozter = c3.text_input("Utca / Tér / Közterület:", key="tu_uj_kozter").strip()
        jav = mcm.utca_javaslatok(u_varos, u_kozter)
        if jav and u_kozter not in jav:
            val_u2 = c3.selectbox(f"📍 Talált utcanevek ({len(jav)} db):", ["— válassz utcanevet —"] + jav, key="tu_sel_utca2")
            if val_u2 != "— válassz utcanevet —":
                st.session_state["tu_uj_kozter"] = val_u2
                st.rerun()
    c4, c5, c6 = st.columns([2.0, 1.0, 1.0])
    u_hsz = c4.text_input("Házszám / Lépcsőház:", key="tu_uj_hsz").strip()
    u_em = c5.text_input("Emelet:", key="tu_uj_em").strip()
    u_ajto = c6.text_input("Ajtó:", key="tu_uj_ajto").strip()
    tk1, tk2, tk3 = st.columns(3)
    ut = tk1.text_input("Telefonszám:", key="tu_uj_tel").strip()
    ue = tk2.text_input("E-mail cím:", key="tu_uj_em_mail").strip()
    ua = tk3.text_input("Adószám (opcionális):", key="tu_uj_ado").strip()
    if st.button("💾 Ügyfél mentése a Törzsadatbázisba", type="primary", use_container_width=True):
        if not un.strip():
            st.error("⚠️ A Megrendelő / Cégnév megadása kötelező!")
        else:
            lista = km.ugyfelek_betolt(sb)
            kh_s = f"{u_kozter} {u_hsz}".strip()
            utca_teljes = ", ".join([x for x in (kh_s, u_em, u_ajto) if x])
            teljes_c = ", ".join([x for x in (f"{u_irsz} {u_varos}".strip(), utca_teljes) if x])
            lista.append({"id": datetime.now().strftime("%Y%m%d%H%M%S"), "nev": un.strip(), "irsz": u_irsz, "varos": u_varos, "kozterulet": u_kozter, "hazszam": u_hsz, "emelet": u_em, "ajto": u_ajto, "utca": utca_teljes, "cim": teljes_c, "telefon": ut, "email": str(st.session_state.get("tu_uj_em_mail") or ue).strip(), "adoszam": str(st.session_state.get("tu_uj_ado") or ua).strip()})
            km.ugyfelek_ment_lista(sb, lista)
            for k_del in ["tu_uj_nev", "tu_uj_irsz", "tu_elozo_irsz", "tu_uj_varos", "tu_uj_kozter", "tu_uj_hsz", "tu_uj_em", "tu_uj_ajto", "tu_uj_tel", "tu_uj_em_mail", "tu_uj_ado"]:
                st.session_state.pop(k_del, None)
            st.success("✅ Ügyfél sikeresen elmentve!")
            st.rerun()

    st.subheader("📋 Mentett ügyfelek listája (ABC sorrend • Állandó időrendi ügyfélkód)")
    ugyfel_lista = km.ugyfelek_betolt(sb)
    _kod_mod = False
    _max_k = max([int(str(x.get("ugyfelkod","UF-0000")).replace("UF-","")) for x in ugyfel_lista if str(x.get("ugyfelkod","")).startswith("UF-")] or [0])
    for _ui in sorted(ugyfel_lista, key=lambda x: str(x.get("id",""))):
        if not _ui.get("ugyfelkod"):
            _max_k += 1; _ui["ugyfelkod"] = f"UF-{_max_k:04d}"; _kod_mod = True
    if _kod_mod: km.ugyfelek_ment_lista(sb, ugyfel_lista)
    _hu = str.maketrans("áéíóöőúüűÁÉÍÓÖŐÚÜŰ","aeiooouuuAEIOOOUUU")
    _keres = st.text_input("🔍 Keresés névre vagy ügyfélkódra (pl. Kovács vagy UF-0001):", key="tu_kereso").strip().lower()
    _rend = sorted(enumerate(ugyfel_lista), key=lambda p: (str(p[1].get("nev","")).lower().translate(_hu), str(p[1].get("nev","")).lower()))
    _tabla_sorok = []
    _orig_indexek = []
    for orig_idx, u in _rend:
        uid = u.get("id", orig_idx)
        ukod = u.get("ugyfelkod", "UF-0000")
        _teljes_keres = f"{ukod} {ukod.lower().replace('uf-','')} {u.get('nev','')} {u.get('irsz','')} {u.get('varos','')} {u.get('utca','')} {u.get('cim','')} {u.get('telefon','')} {u.get('email','')}".lower()
        if _keres and _keres not in _teljes_keres:
            continue
        _orig_indexek.append(orig_idx)
        _tabla_sorok.append({
            "Ügyfélkód": ukod,
            "Név / Cégnév": str(u.get("nev", "")),
            "Ir. szám": str(u.get("irsz", "")),
            "Város": str(u.get("varos", "")),
            "Utca / Közterület": str(u.get("kozterulet", "") or u.get("utca", "")),
            "Házszám / Lph": str(u.get("hazszam", "")),
            "Emelet": str(u.get("emelet", "")),
            "Ajtó": str(u.get("ajto", "")),
            "Telefonszám": str(u.get("telefon", "")),
            "E-mail cím": str(u.get("email", "")),
            "Adószám": str(u.get("adoszam", "")),
            "Törlés": False,
        })

    if not _tabla_sorok:
        st.info("Nincs a keresésnek megfelelő rögzített ügyfél.")
    else:
        st.caption(f"Összesen megjelenítve: {len(_tabla_sorok)} ügyfél (kattints bármelyik cellába a közvetlen szerkesztéshez, majd nyomd meg a mentés gombot).")
        _szerkesztett = st.data_editor(
            _tabla_sorok,
            key="torzs_ugyfel_excel_tabla",
            height=440,
            use_container_width=True,
            hide_index=True,
            disabled=["Ügyfélkód"],
            column_config={
                "Ügyfélkód": st.column_config.TextColumn("Ügyfélkód", width="small"),
                "Név / Cégnév": st.column_config.TextColumn("Név / Cégnév", width="medium"),
                "Ir. szám": st.column_config.TextColumn("Ir. szám", width="small"),
                "Város": st.column_config.TextColumn("Város", width="small"),
                "Utca / Közterület": st.column_config.TextColumn("Utca / Közterület", width="medium"),
                "Házszám / Lph": st.column_config.TextColumn("Házszám", width="small"),
                "Emelet": st.column_config.TextColumn("Emelet", width="small"),
                "Ajtó": st.column_config.TextColumn("Ajtó", width="small"),
                "Telefonszám": st.column_config.TextColumn("Telefonszám", width="medium"),
                "E-mail cím": st.column_config.TextColumn("E-mail cím", width="medium"),
                "Adószám": st.column_config.TextColumn("Adószám", width="small"),
                "Törlés": st.column_config.CheckboxColumn("Törlés", width="small"),
            }
        )
        if st.button("💾 Táblázat módosításainak mentése", key="torzs_excel_mentes_gomb", type="primary"):
            _torlendo_idx = set()
            for sor_i, orig_idx in enumerate(_orig_indexek):
                sor_adat = _szerkesztett[sor_i]
                if sor_adat.get("Törlés"):
                    _torlendo_idx.add(orig_idx)
                    continue
                regi = dict(ugyfel_lista[orig_idx])
                si = str(sor_adat.get("Ir. szám", "")).strip()
                sv = str(sor_adat.get("Város", "")).strip()
                sk = str(sor_adat.get("Utca / Közterület", "")).strip()
                sh = str(sor_adat.get("Házszám / Lph", "")).strip()
                se = str(sor_adat.get("Emelet", "")).strip()
                sa = str(sor_adat.get("Ajtó", "")).strip()
                utca_teljes = ", ".join([x for x in (f"{sk} {sh}".strip(), se, sa) if x])
                teljes_cim = ", ".join([x for x in (f"{si} {sv}".strip(), utca_teljes) if x])
                regi.update({
                    "nev": str(sor_adat.get("Név / Cégnév", "")).strip(),
                    "irsz": si,
                    "varos": sv,
                    "kozterulet": sk,
                    "hazszam": sh,
                    "emelet": se,
                    "ajto": sa,
                    "utca": utca_teljes,
                    "cim": teljes_cim,
                    "telefon": str(sor_adat.get("Telefonszám", "")).strip(),
                    "email": str(sor_adat.get("E-mail cím", "")).strip(),
                    "adoszam": str(sor_adat.get("Adószám", "")).strip(),
                })
                ugyfel_lista[orig_idx] = regi
            if _torlendo_idx:
                ugyfel_lista = [u for i, u in enumerate(ugyfel_lista) if i not in _torlendo_idx]
            km.ugyfelek_ment_lista(sb, ugyfel_lista)
            st.success("✅ Az ügyféltáblázat módosításai elmentve!")
            st.rerun()
    try:
        import ugyfelkarton_modul as _ukm
        _ukm.render_ugyfelkarton(sb, km, ugyfel_lista)
    except Exception:
        pass
elif st.session_state["aktiv_oldal"] == "kozponti_dijszabas":
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="kd_vissza"):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()
    am.kozponti_dijszabas_oldal()
    st.stop()

elif st.session_state["aktiv_oldal"] == "arlista_import":
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="ai_vissza"):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()
    ai.arlista_import_oldal()
    st.stop()

else:
    st.warning("⚠️ Ismeretlen oldalazonosító.")
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()

try:
    import bovitmeny_fogado as _bf_hely
    _bf_hely.csatlakozasi_pont("MOBIL_SOS_FUL", sb)


    _bf_hely.csatlakozasi_pont(st.session_state.get("aktiv_oldal", "fooldal"), sb)
except Exception:
    pass
