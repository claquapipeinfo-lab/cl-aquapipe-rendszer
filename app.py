import sys
import re
import streamlit as st
import os
import json
import base64
from datetime import datetime
import streamlit.components.v1 as components
import kozos_motor as km

st.set_page_config(page_title="CL-AquaPipe Központi Elérőegység", page_icon="🔧", layout="wide", initial_sidebar_state="collapsed")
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
    <video id="iv" autoplay playsinline style="position:fixed;top:0;left:0;width:100vw;height:100vh;object-fit:contain;background:#000;">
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
button[data-baseweb="tab"], button[data-baseweb="tab"] p {{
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
    {"id": "ai_diagnosztika", "ikon": "🔍", "nev": "AI HIBA- ÉS KÉPDIAGNOSZTIKA", "aktiv": True},
    {"id": "gyorsszerviz", "ikon": "⚡", "nev": "GYORSSZERVIZ & DÍJKALKULÁTOR", "aktiv": True},
    {"id": "analitika", "ikon": "📊", "nev": "ÜZLETI ANALITIKA & ÁRRÉS", "aktiv": True},
    {"id": "utvonaltervezo", "ikon": "🗺️", "nev": "ÚTVONALTERVEZÉS & KM-KALKULÁTOR", "aktiv": True},
    {"id": "raktar_anyag", "ikon": "📦", "nev": "RAKTÁR & ANYAGRENDELÉS", "aktiv": True},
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

    top_m, top_s, top2, top3 = st.columns([1.2, 1.2, 1.0, 1.0])
    if top_m.button("💾 Mentés", type="primary", use_container_width=True, key="fo_ment_btn"):
        _p = dict(st.session_state.get("profil", {})); _p["beallitva"] = True; st.session_state["profil"] = _p
        km.profil_ment(sb, _p); km.elrendezes_ment(sb, st.session_state.get("elrendezes", {})); km.csomagok_ment(sb, km.csomagok_betolt(None)); km.ugyfelek_ment_lista(sb, km.ugyfelek_betolt(None)); km.naptar_ment(sb, km.naptar_betolt(None)); km.raktar_ment(sb, km.raktar_betolt(None))
        st.success(f"✅ Mentve a közös felhőbe! ({datetime.now().strftime('%H:%M:%S')})")
    if top_s.button("🔄 Szinkronizáció", use_container_width=True, key="fo_szink_btn"):
        _regi_p = dict(st.session_state.get("profil", {}))
        for _fn in ["vallalkozoi_profil.json", "admin_elrendezes.json", "dokumentum_csomagok.json", "ugyfelek_helyi.json", "naptar_adatok.json", "raktar_keszlet.json"]:
            if os.path.exists(_fn): os.remove(_fn)
        _uj_p = km.profil_betolt(sb)
        if _regi_p.get("beallitva") and not _uj_p.get("beallitva"):
            _uj_p.update(_regi_p); km.profil_ment(sb, _uj_p)
        st.session_state["profil"] = _uj_p; st.session_state["elrendezes"] = km.elrendezes_betolt(sb); km.csomagok_betolt(sb); km.ugyfelek_betolt(sb); km.naptar_betolt(sb); km.raktar_betolt(sb)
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
    aktiv_csempek = [c for c in elr.get("csempek", []) if c.get("aktiv", True)]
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
elif st.session_state["aktiv_oldal"] == "vallalkozoi_profil":
    _pin_ellenorzes("Vállalkozói Profil")
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()
    vallalkozoi_profil_urlap(st.session_state["profil"], elso_inditas=False)
    import importlib, varazslo_bovites as _vb_prof; importlib.reload(_vb_prof); _vb_prof.render_vallalkozo_alairas_kezelo(sb)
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

    elr = st.session_state["elrendezes"]
    c1, c2 = st.columns(2)
    elr["pc_oszlop"] = c1.selectbox("PC kezdőlap oszlopok száma:", [2, 3, 4], index=[2, 3, 4].index(int(elr.get("pc_oszlop", 3))))
    elr["mobil_oszlop"] = c2.selectbox("Mobil kezdőlap oszlopok száma:", [1, 2], index=[1, 2].index(int(elr.get("mobil_oszlop", 2))))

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
        import importlib, bovitmeny_fogado as _bf; importlib.reload(_bf); _bf.render_bovitmeny_kozpont(sb)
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
    importlib.reload(vb)
    LEPESEK = ["1. Típus & Ügyfél", "2. Műszaki & Statika", "3. Tételek (Online/TERC)", "4. Záradékok & [X]", "5. Előtte Fotók", "6. Aláírás & PDF"]
    l_cols = st.columns(6)
    for li, ln in enumerate(LEPESEK):
        if l_cols[li].button(f"🟡 {ln}" if li == pu["lepes"] else ln, key=f"pl_{li}", use_container_width=True):
            pu["lepes"] = li
            st.rerun()
    if vb.render_elso_negy_oldal(sb, pu): pass
    elif vb.render_masodik_oldal(pu): pass
    elif vb.render_harmadik_negyedik_otodik(pu): pass
    elif pu["lepes"] == 5:
        st.subheader("6. Digitális Aláírás, Nyomdakész PDF & Mentés a Projektek közé")
        components.html("<div style='border:2px solid #D4AF37;border-radius:10px;background:#FFF;padding:8px;'><canvas id='p_pad' width='500' height='150' style='width:100%;height:150px;touch-action:none;'></canvas><button type='button' onclick=\"var d=document.getElementById('p_pad').toDataURL('image/png');var t=window.parent.document.querySelectorAll('textarea');for(var i=0;i<t.length;i++)if(t[i].getAttribute('aria-label')==='P_AL'){t[i].focus();Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set.call(t[i],d);t[i].dispatchEvent(new Event('input',{bubbles:true}));t[i].dispatchEvent(new Event('change',{bubbles:true}));t[i].blur();break;}setTimeout(function(){var bs=window.parent.document.querySelectorAll('button');for(var j=0;j<bs.length;j++)if(bs[j].innerText.includes('Aláírás ráhelyezése')){bs[j].click();break;}},250);\" style='width:100%;padding:10px;background:#0B2545;color:#D4AF37;font-weight:bold;border:none;border-radius:8px;cursor:pointer;'>✍️ Megrendelő aláírásának rögzítése</button></div><script>var c=document.getElementById('p_pad'),x=c.getContext('2d'),r=false;x.lineWidth=3;c.ontouchstart=c.onmousedown=e=>{e.preventDefault();r=true;var b=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;x.beginPath();x.moveTo((t.clientX-b.left)*(c.width/b.width),(t.clientY-b.top)*(c.height/b.height));};c.ontouchmove=c.onmousemove=e=>{if(!r)return;e.preventDefault();var b=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;x.lineTo((t.clientX-b.left)*(c.width/b.width),(t.clientY-b.top)*(c.height/b.height));x.stroke();};c.ontouchend=c.onmouseup=()=>r=false;</script>", height=215)
        st.button("📥 Aláírás ráhelyezése a PDF-re", key="p_al_sync_btn")
        al_b64 = st.text_area("P_AL", height=1, label_visibility="collapsed")
        if al_b64 and al_b64.startswith("data:image/png;base64,") and st.session_state.get("p_utolso_al") != al_b64:
            open("ugyfel_alairas_akt.png", "wb").write(base64.b64decode(al_b64.split(",")[1]))
            st.session_state["p_utolso_al"] = al_b64
            st.rerun()
        if os.path.exists("ugyfel_alairas_akt.png"):
            ac1, ac2 = st.columns([3, 1])
            ac1.success("✅ Megrendelő aláírása rögzítve és ráhelyezve a dokumentumra!")
            if ac2.button("🗑️ Aláírás törlése", key="p_al_del"):
                os.remove("ugyfel_alairas_akt.png")
                st.session_state["p_utolso_al"] = ""
                st.rerun()

        u = pu["ugyfel"]
        prof_snap = json.loads(json.dumps(st.session_state["profil"]))
        ssz_elo = pu.get("elozetes_ssz") or km.uj_csomag_sorszam(sb, "PROJEKT")
        pu["elozetes_ssz"] = ssz_elo
        ma_str = datetime.now().strftime("%Y.%m.%d.")
        veg = sum(km.szam_tisztit(x["Összesen"]) for x in pu["tetelek"])
        cs_adat = vb.osszeallit_cs_adat(pu, u, prof_snap, ssz_elo, ma_str, veg)
        import dokumentumok as dok
        pdf_bytes = dok.general_hivatalos_dokumentum(cs_adat).getvalue()
        if st.button("👁️ PDF Előnézet megtekintése"):
            doc_v = fitz.open(stream=pdf_bytes, filetype="pdf")
            for pi in range(len(doc_v)):
                st.image(doc_v.load_page(pi).get_pixmap(dpi=190).tobytes("png"), width=720)
            doc_v.close()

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
            "tetelek": st.session_state.pop("elotoltott_tetelek", None) or [
                {"Megnevezés": "SOS sürgősségi kiszállási és hibafeltárási díj", "Mennyiség": 1, "Egység": "alkalom", "Egységár": 18000, "Összesen": 18000},
                {"Megnevezés": "Azonnali elzárás, kármentés és csőszakasz-javítás", "Mennyiség": 1, "Egység": "db", "Egységár": 32000, "Összesen": 32000},
            ],
            "fizetes": "Készpénz",
            "megjegyzes": "",
            "fotok": []
        }
    su = st.session_state["sos_uj"]
    su.setdefault("fotok", [])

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
        components.html("<div style='border:2px solid #D4AF37;border-radius:10px;background:#FFF;padding:8px;'><canvas id='s_pad' width='500' height='150' style='width:100%;height:150px;touch-action:none;'></canvas><button type='button' onclick=\"var d=document.getElementById('s_pad').toDataURL('image/png');var t=window.parent.document.querySelectorAll('textarea');for(var i=0;i<t.length;i++)if(t[i].getAttribute('aria-label')==='S_AL'){t[i].focus();Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set.call(t[i],d);t[i].dispatchEvent(new Event('input',{bubbles:true}));t[i].dispatchEvent(new Event('change',{bubbles:true}));t[i].blur();break;}setTimeout(function(){var bs=window.parent.document.querySelectorAll('button');for(var j=0;j<bs.length;j++)if(bs[j].innerText.includes('Aláírás ráhelyezése')){bs[j].click();break;}},250);\" style='width:100%;padding:10px;background:#0B2545;color:#D4AF37;font-weight:bold;border:none;border-radius:8px;cursor:pointer;'>✍️ Megrendelő aláírásának rögzítése</button></div><script>var c=document.getElementById('s_pad'),x=c.getContext('2d'),r=false;x.lineWidth=3;c.ontouchstart=c.onmousedown=e=>{e.preventDefault();r=true;var b=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;x.beginPath();x.moveTo((t.clientX-b.left)*(c.width/b.width),(t.clientY-b.top)*(c.height/b.height));};c.ontouchmove=c.onmousemove=e=>{if(!r)return;e.preventDefault();var b=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;x.lineTo((t.clientX-b.left)*(c.width/b.width),(t.clientY-b.top)*(c.height/b.height));x.stroke();};c.ontouchend=c.onmouseup=()=>r=false;</script>", height=215)
        st.button("📥 Aláírás ráhelyezése a PDF-re", key="s_al_sync_btn")
        al_b64 = st.text_area("S_AL", height=1, label_visibility="collapsed")
        if al_b64 and al_b64.startswith("data:image/png;base64,") and st.session_state.get("s_utolso_al") != al_b64:
            open("ugyfel_alairas_akt.png", "wb").write(base64.b64decode(al_b64.split(",")[1]))
            st.session_state["s_utolso_al"] = al_b64
            st.rerun()
        if os.path.exists("ugyfel_alairas_akt.png"):
            ac1, ac2 = st.columns([3, 1])
            ac1.success("✅ Megrendelő aláírása rögzítve és ráhelyezve a dokumentumra!")
            if ac2.button("🗑️ Aláírás törlése", key="s_al_del"):
                os.remove("ugyfel_alairas_akt.png")
                st.session_state["s_utolso_al"] = ""
                st.rerun()

        prof_snap = dict(st.session_state["profil"])
        u = su["ugyfel"]
        ssz_elo = su.get("elozetes_ssz") or km.uj_csomag_sorszam(sb, "SOS")
        su["elozetes_ssz"] = ssz_elo
        ma_str = datetime.now().strftime("%Y.%m.%d.")
        cs_adat = sbov.osszeallit_sos_cs_adat(su, prof_snap, ssz_elo, ma_str, km, dok)
        veg = km.szam_tisztit(cs_adat.get("vegosszeg", 0))
        pdf_bytes = dok.general_hivatalos_dokumentum(cs_adat).getvalue()
        if st.button("👁️ PDF Előnézet megtekintése (Oldalkép)", use_container_width=True, key="sos_prev_btn"):
            doc_v = fitz.open(stream=pdf_bytes, filetype="pdf")
            for pi in range(len(doc_v)):
                st.image(doc_v.load_page(pi).get_pixmap(dpi=190).tobytes("png"), width=720)
            doc_v.close()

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
        sbov.sos_nav_gombok(su, 4, None, kihagy_callback=lambda: (os.remove("ugyfel_alairas_akt.png") if os.path.exists("ugyfel_alairas_akt.png") else None))
    st.stop()

elif st.session_state["aktiv_oldal"] == "mentett_dok":
    import urllib.parse as _up, urllib.request as _ur
    def _dosszie_dl(utv):
        try:
            return sb.storage.from_(km.BUCKET_NEV).download(utv)
        except Exception:
            enc = _up.quote(str(utv).lstrip("/"), safe="/")
            url = f"{sb.supabase_url}/storage/v1/object/{km.BUCKET_NEV}/{enc}"
            req = _ur.Request(url, method="GET")
            req.add_header("Authorization", f"Bearer {sb.supabase_key}")
            req.add_header("apikey", sb.supabase_key)
            with _ur.urlopen(req, timeout=30) as r:
                return r.read()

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
                    u["utca"] = ca3.text_input("Utca, házszám:", value=u["utca"], key=f"{k_pref}_utca")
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
                    st.subheader("2. Tételes Árazás (Előkészítés, Online Anyaglista & TERC)")
                    ck1, ck2 = st.columns(2)
                    with ck1:
                        tq = st.text_input("📐 Élő TERC / Építési Normagyűjtemény keresés:", placeholder="pl. bojler, vízvezeték, kazán, radiátor")
                        if tq.strip() and st.button("🔍 TERC keresés", key="pm_tb"):
                            st.session_state["pm_tr"] = km.online_terc_kereses(tq.strip())
                        for idx, tr in enumerate(st.session_state.get("p_tr", [])[:4]):
                            eg = tr.get("egyseg", "db")
                            st.info(f"**{tr['cim']}** — {tr['ar']:,} Ft/{eg}")
                            if st.button(f"➕ Munkadíj ({tr['ar']:,} Ft/{eg})", key=f"p_ta_{idx}"):
                                pmv["tetelek"].append({"Típus": "Munkadíj", "Megnevezés": tr["cim"][:60], "Mennyiség": 1, "Egység": eg, "Egységár": tr["ar"] or 10800, "Összesen": tr["ar"] or 10800})
                                st.rerun()
                    with ck2:
                        aq = st.text_input("📦 Élő Online Anyagkereső:", placeholder="pl. cső, bojler, szelep, szifon")
                        if aq.strip() and st.button("🔍 Anyag keresés", key="pm_ab"):
                            st.session_state["pm_ar"] = km.online_anyag_kereses(aq.strip())
                        for idx, ar in enumerate(st.session_state.get("p_ar", [])[:4]):
                            eg = ar.get("egyseg", "db")
                            st.info(f"**{ar['cim']}** — {ar['ar']:,} Ft/{eg}")
                            if st.button(f"➕ Anyag ({ar['ar']:,} Ft/{eg})", key=f"p_aa_{idx}"):
                                pmv["tetelek"].append({"Típus": "Anyag", "Megnevezés": ar["cim"][:60], "Mennyiség": 1, "Egység": eg, "Egységár": ar["ar"] or 5000, "Összesen": ar["ar"] or 5000})
                                st.rerun()

                    with st.expander("➕ Tétel hozzáadása (Előkészítési munkálatok / Munkadíj / Anyag)", expanded=True):
                        et_tip = st.selectbox("Tétel kategóriája:", ["Előkészítési munkálatok", "Munkadíj", "Anyag"])
                        if et_tip == "Előkészítési munkálatok":
                            elo_val = st.selectbox("Válassz előkészítési műveletet (vagy válaszd az Egyedit):", km.ELOKESZITESI_MUNKAK + ["Egyedi előkészítési munka..."])
                            et_nev = st.text_input("Egyedi megnevezés:") if elo_val == "Egyedi előkészítési munka..." else elo_val
                        else:
                            et_nev = st.text_input("Tétel megnevezése:")
                        ec1, ec2, ec3 = st.columns([1, 1.2, 1.3])
                        et_menny = ec1.number_input("Mennyiség:", min_value=1, value=1)
                        et_egys = ec2.selectbox("Mértékegység:", km.MERTEKEGYSEGEK, index=1 if "folyóméter" in et_nev else 0)
                        et_ar = ec3.number_input(f"Egységár (Ft/{et_egys}):", min_value=0, value=4500, step=500)
                        if st.button("➕ Tétel rögzítése a listába", type="primary") and et_nev.strip():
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
                    components.html("<div style='border:2px solid #D4AF37;border-radius:10px;background:#FFF;padding:8px;'><canvas id='pm_pad' width='500' height='150' style='width:100%;height:150px;touch-action:none;'></canvas><button type='button' onclick=\"var d=document.getElementById('pm_pad').toDataURL('image/png');var t=window.parent.document.querySelectorAll('textarea');for(var i=0;i<t.length;i++)if(t[i].getAttribute('aria-label')==='PM_AL'){t[i].focus();Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set.call(t[i],d);t[i].dispatchEvent(new Event('input',{bubbles:true}));t[i].dispatchEvent(new Event('change',{bubbles:true}));t[i].blur();break;}setTimeout(function(){var bs=window.parent.document.querySelectorAll('button');for(var j=0;j<bs.length;j++)if(bs[j].innerText.includes('Aláírás ráhelyezése')){bs[j].click();break;}},250);\" style='width:100%;padding:10px;background:#0B2545;color:#D4AF37;font-weight:bold;border:none;border-radius:8px;cursor:pointer;'>✍️ Megrendelő aláírásának rögzítése</button></div><script>var c=document.getElementById('pm_pad'),x=c.getContext('2d'),r=false;x.lineWidth=3;c.ontouchstart=c.onmousedown=e=>{e.preventDefault();r=true;var b=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;x.beginPath();x.moveTo((t.clientX-b.left)*(c.width/b.width),(t.clientY-b.top)*(c.height/b.height));};c.ontouchmove=c.onmousemove=e=>{if(!r)return;e.preventDefault();var b=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;x.lineTo((t.clientX-b.left)*(c.width/b.width),(t.clientY-b.top)*(c.height/b.height));x.stroke();};c.ontouchend=c.onmouseup=()=>r=false;</script>", height=215)
                    st.button("📥 Aláírás ráhelyezése a PDF-re", key="pm_al_sync_btn")
                    al_b64 = st.text_area("PM_AL", height=1, label_visibility="collapsed")
                    if al_b64 and al_b64.startswith("data:image/png;base64,") and st.session_state.get("p_utolso_al") != al_b64:
                        open("ugyfel_alairas_akt.png", "wb").write(base64.b64decode(al_b64.split(",")[1]))
                        st.session_state["pm_utolso_al"] = al_b64
                        st.rerun()
                    if os.path.exists("ugyfel_alairas_akt.png"):
                        ac1, ac2 = st.columns([3, 1])
                        ac1.success("✅ Megrendelő aláírása rögzítve és ráhelyezve a dokumentumra!")
                        if ac2.button("🗑️ Aláírás törlése", key="pm_al_del"):
                            os.remove("ugyfel_alairas_akt.png")
                            st.session_state["pm_utolso_al"] = ""
                            st.rerun()

                    u = pmv["ugyfel"]
                    prof_snap = json.loads(json.dumps(st.session_state["profil"]))
                    ssz_elo = f"{ny_ssz}-POT-{len(cs.get('dokumentumok', []))}"
                    pmv["elozetes_ssz"] = ssz_elo
                    ma_str = datetime.now().strftime("%Y.%m.%d.")
                    veg = sum(km.szam_tisztit(x["Összesen"]) for x in pmv["tetelek"])
                    pp = pmv["pipak"]
                    zar_szoveg = "\n\n".join([f"• {z}: {km.SZAKMAI_SZERZODES_ZARADEKOK[z]}" for z in pmv["zaradekok"]])
                    pipa_szoveg = "\n".join([
                        dok.jelolonegyzet(pp["garancia"], "Jótállási és szavatossági kötelezettség vállalása"),
                        dok.jelolonegyzet(pp["helyszin_tiszta"], "Munkaterület munkavégzésre alkalmas átadása"),
                        dok.jelolonegyzet(pp["anyag_eloleg"], "Anyagköltség megrendeléskor, munkadíj átadáskor esedékes"),
                        dok.jelolonegyzet(pp["utemterv"], "Műszaki eltérés esetén Pótmunka-megrendelő felvétele")
                    ])
                    lab = f"Jelen dokumentum a(z) {pmv['javito_forras']} sorszámú sztornózott dokumentum helyett kiállított hivatalos javító dokumentum." if pmv["javito_forras"] else ""

                    cs_adat = {
                        "dok_cim": pmv["dok_tipus"], "sorszam": ssz_elo, "datum": ma_str,
                        "hivatkozas_fejlec": f"Kapcsolódó alapdokumentum sorszáma: {ny_ssz}",
                        "labjegyzet": lab, "profil_pillanatkep": prof_snap, "szakma_blokk": km.profil_szoveges_blokk(prof_snap),
                        "ugyfel_nev": u["nev"], "ugyfel_cim": f"{u['irsz']} {u['varos']}, {u['utca']}".strip(", "),
                        "ugyfel_tel": u["tel"], "ugyfel_email": u["email"], "ugyfel_adoszam": u["adoszam"],
                        "fizetes": pmv["fizetes"], "tetelek": pmv["tetelek"], "vegosszeg": f"{veg:,}".replace(",", " "),
                        "torzs_szoveg": f"SZAKMAI ÉS SZERZŐDÉSES FELTÉTELEK:\n{zar_szoveg}\n\nNYILATKOZATOK:\n{pipa_szoveg}\n\nMEGJEGYZÉS:\n{pmv['megjegyzes']}",
                        "ugyfel_alairas": "ugyfel_alairas_akt.png" if os.path.exists("ugyfel_alairas_akt.png") else "",
                        "vallalkozo_alairas": "vallalkozo_alairas.png" if os.path.exists("vallalkozo_alairas.png") else ""
                    }

                    import dokumentumok as dok
                    pdf_bytes = dok.general_hivatalos_dokumentum(cs_adat).getvalue()
                    if st.button("👁️ PDF Előnézet megtekintése"):
                        doc_v = fitz.open(stream=pdf_bytes, filetype="pdf")
                        for pi in range(len(doc_v)):
                            st.image(doc_v.load_page(pi).get_pixmap(dpi=190).tobytes("png"), width=720)
                        doc_v.close()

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
                        del st.session_state["pm_varazslo"]
                        st.session_state["aldok_mod"] = None
                        st.success(f"✅ A(z) {ssz_elo} sorszámú Pótmunka-megrendelő elmentve a csomagba!")
                        st.rerun()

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
                st.markdown(f"<div class='kartya-doboz'><h4 style='color:#D4AF37;margin:0;'>✅ Műszaki Átadás-átvétel & Jótállási Jegy (Alapdokumentum: {ny_ssz})</h4></div>", unsafe_allow_html=True)
                if st.button("❌ Átadás varázsló bezárása", key="at_bezar"):
                    st.session_state["aldok_mod"] = None
                    st.rerun()
                ac1, ac2, ac3 = st.columns(3)
                at_ber = ac1.text_input("Beépített berendezés típusa:", placeholder="pl. Hajdu Z80 EK-1 bojler", key="at_ber")
                at_gysz = ac2.text_input("Gyártási / Sorozatszám:", key="at_gysz")
                at_jot = ac3.selectbox("Jótállási időtartam:", ["12 hónap", "24 hónap", "36 hónap", "60 hónap"], index=2, key="at_jot")
                ap1 = st.checkbox("[ X ] A kivitelezés a szerződés és a szabványok szerint hiánytalanul elkészült", value=True, key="ap1")
                ap2 = st.checkbox("[ X ] A próbaüzem és a rendszerszintű működéspróba sikeresen megtörtént", value=True, key="ap2")
                ap3 = st.checkbox("[ X ] A kezelési, üzemeltetési és karbantartási útmutató átadásra került", value=True, key="ap3")
                ap4 = st.checkbox("[ X ] A munkaterület tiszta, rendeltetésszerű használatra alkalmas állapotban átadva", value=True, key="ap4")
                ap5 = st.checkbox("[ X ] A Megrendelő a teljesítést mennyiségi és minőségi kifogás nélkül átvette", value=True, key="ap5")
                at_megj = st.text_area("Átadás-átvételi megjegyzés / Jótállási feltételek:", key="at_megj")
                if st.button("💾 MŰSZAKI ÁTADÁSI JEGYZŐKÖNYV & JÓTÁLLÁS MENTÉSE", type="primary", use_container_width=True, key="at_save"):
                    ma_s = datetime.now().strftime("%Y.%m.%d.")
                    at_ssz = f"{ny_ssz}-ATD-{len(cs.get('dokumentumok', []))}"
                    szov = "\n".join([
                        f"Beépített berendezés: {at_ber or '-'}  |  Gyári szám: {at_gysz or '-'}  |  Jótállás: {at_jot}",
                        "",
                        dok.jelolonegyzet(ap1, "Szerződés és szabványok szerinti hiánytalan teljesítés"),
                        dok.jelolonegyzet(ap2, "Sikeres próbaüzem és működésellenőrzés"),
                        dok.jelolonegyzet(ap3, "Kezelési és karbantartási tájékoztató átadva"),
                        dok.jelolonegyzet(ap4, "Munkaterület tisztán átadva"),
                        dok.jelolonegyzet(ap5, "Megrendelő által mennyiségi és minőségi kifogás nélkül átvéve"),
                        "",
                        f"MEGJEGYZÉS:\n{at_megj}"
                    ])
                    pb = dok.general_hivatalos_dokumentum({
                        "dok_cim": "MŰSZAKI ÁTADÁS-ÁTVÉTELI JEGYZŐKÖNYV ÉS JÓTÁLLÁSI JEGY",
                        "sorszam": at_ssz, "datum": ma_s,
                        "hivatkozas_fejlec": f"Alapdokumentum sorszáma: {ny_ssz}",
                        "profil_pillanatkep": cs.get("profil_pillanatkep", st.session_state["profil"]),
                        "ugyfel_nev": u.get("nev", ""), "ugyfel_cim": f"{u.get('irsz', '')} {u.get('varos', '')}, {u.get('utca', '')}".strip(", "),
                        "ugyfel_tel": u.get("tel", ""), "ugyfel_email": u.get("email", ""),
                        "torzs_szoveg": szov,
                        "vallalkozo_alairas": "vallalkozo_alairas.png" if os.path.exists("vallalkozo_alairas.png") else ""
                    }).getvalue()
                    pfn = f"{at_ssz}_Muszaki_Atadas_Jotallas.pdf"
                    sb.storage.from_(km.BUCKET_NEV).upload(f"csomagok/{ny_ssz}/{pfn}", pb, {"content-type": "application/pdf", "x-upsert": "true"})
                    cs.setdefault("dokumentumok", []).append({"cim": f"Műszaki Átadás & Jótállás ({at_ssz})", "fajlnev": pfn, "utvonal": f"csomagok/{ny_ssz}/{pfn}", "datum": ma_s})
                    km.csomag_hozzaad_vagy_frissit(sb, cs)
                    st.session_state["aldok_mod"] = None
                    st.success("✅ Műszaki Átadás-átvételi Jegyzőkönyv csatolva a csomaghoz!")
                    st.rerun()
                st.stop()

            st.subheader("📄 Csomagban lévő hivatalos dokumentumok (PDF)")
            for di, dk in enumerate(cs.get("dokumentumok", [])):
                dc1, dc2 = st.columns([4, 1.2])
                dc1.info(f"📄 **{dk.get('cim')}** ({dk.get('datum', '')})")
                if dc2.button("👁️ Oldalnézet", key=f"dpv_{ny_ssz}_{di}", use_container_width=True):
                    st.session_state["dosszie_pdf_nev"] = dk.get("fajlnev")
                    st.session_state["dosszie_pdf_ut"] = dk.get("utvonal")
                    st.rerun()

            st.subheader("➕ Utólagos Hivatalos Dokumentumok Kiállítása (Fődokumentumhoz csatolva)")
            ug1, ug2, ug3, ug4 = st.columns(4)
            if ug1.button("➕ Pótmunka-megrendelő", key=f"ub_pot_{ny_ssz}", use_container_width=True):
                st.session_state["aldok_mod"] = "potmunka"
                st.rerun()
            if ug2.button("🔬 Nyomáspróba Jegyzőkönyv", key=f"ub_nyom_{ny_ssz}", use_container_width=True):
                st.session_state["aldok_mod"] = "nyomasproba"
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

    def eszkozre_ment_csomag(cs_elem: dict):
        _od = os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop"); alap_gyoker = os.path.join(_od if os.path.exists(_od) else os.path.join(os.path.expanduser("~"), "Desktop"), "CL-AquaPipe_Dokumentumok")
        kat_mappa = "SOS_Munkak" if cs_elem.get("kategoria") == "SOS" else "Projektek"
        u_nev = km.biztonsagos_nev(cs_elem.get("ugyfel", {}).get("nev", "Ugyfel"))
        cs_mappa = os.path.join(alap_gyoker, kat_mappa, f"{cs_elem['sorszam']}_{u_nev}")
        pdf_m = os.path.join(cs_mappa, "Dokumentumok_PDF")
        os.makedirs(pdf_m, exist_ok=True)
        for dk in cs_elem.get("dokumentumok", []):
            try:
                b = _dosszie_dl(dk["utvonal"])
                open(os.path.join(pdf_m, dk["fajlnev"]), "wb").write(b)
            except Exception:
                pass
        for kulcs, alm in [("fotok_elotte", "Fotok_Elotte"), ("fotok_kozben", "Fotok_Kozben"), ("fotok_utana", "Fotok_Utana")]:
            fl = cs_elem.get(kulcs, [])
            if fl:
                fm = os.path.join(cs_mappa, alm)
                os.makedirs(fm, exist_ok=True)
                for fi, fk in enumerate(fl):
                    try:
                        kb = _dosszie_dl(fk["utvonal"])
                        open(os.path.join(fm, f"{fi+1}_{km.biztonsagos_nev(fk['nev'])}.jpg"), "wb").write(kb)
                    except Exception:
                        pass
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

            b1, b2, b3, b4, b5 = st.columns([1.2, 1.3, 1.1, 1.1, 0.7])
            if b1.button("📂 Adatcsomag megnyitása", key=f"op_{tab_jel}_{ssz}", use_container_width=True):
                st.session_state["nyitott_csomag_ssz"] = ssz
                st.rerun()
            if b2.button("📸 Fotódokumentáció készítése", key=f"ft_{tab_jel}_{ssz}", use_container_width=True):
                st.session_state["foto_varazslo_ssz"] = ssz
                st.session_state["fv_kepek"] = []
                st.rerun()
            if b3.button("💾 Mentés eszközre", key=f"sv_{tab_jel}_{ssz}", use_container_width=True):
                mentett_ut = eszkozre_ment_csomag(cs)
                st.success(f"✅ Elmentve a készülékre: {mentett_ut}")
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

elif st.session_state["aktiv_oldal"] == "munkanaptar":
    import calendar
    from datetime import date
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>📅 Interaktív Munkanaptár (0–24 órás havi nézet)</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="nap_vissza"):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()

    ma = date.today()
    if "cal_ev" not in st.session_state: st.session_state["cal_ev"] = ma.year
    if "cal_ho" not in st.session_state: st.session_state["cal_ho"] = ma.month
    if "cal_kiv_nap" not in st.session_state: st.session_state["cal_kiv_nap"] = ma
    ho_nevek = ["Január", "Február", "Március", "Április", "Május", "Június", "Július", "Augusztus", "Szeptember", "Október", "November", "December"]

    nc1, nc2, nc3, nc4 = st.columns([0.7, 1.3, 1.5, 0.7])
    if nc1.button("◀ Előző hó", use_container_width=True, key="cal_prev"):
        if st.session_state["cal_ho"] == 1:
            st.session_state["cal_ho"] = 12
            st.session_state["cal_ev"] -= 1
        else:
            st.session_state["cal_ho"] -= 1
        st.rerun()
    st.session_state["cal_ev"] = nc2.selectbox("Év:", list(range(ma.year - 2, ma.year + 4)), index=list(range(ma.year - 2, ma.year + 4)).index(st.session_state["cal_ev"]), key="cal_ev_sel")
    st.session_state["cal_ho"] = nc3.selectbox("Hónap:", list(range(1, 13)), index=st.session_state["cal_ho"] - 1, format_func=lambda x: ho_nevek[x - 1], key="cal_ho_sel")
    if nc4.button("Következő ▶", use_container_width=True, key="cal_next"):
        if st.session_state["cal_ho"] == 12:
            st.session_state["cal_ho"] = 1
            st.session_state["cal_ev"] += 1
        else:
            st.session_state["cal_ho"] += 1
        st.rerun()

    naptar_lista = km.naptar_betolt(sb)
    _meglevo_ssz = {str(x.get("dok_ssz", "")) for x in naptar_lista if x.get("dok_ssz")}
    for _cs in km.csomagok_betolt(sb):
        _d_raw = str(_cs.get("tervezett_datum") or _cs.get("munkakezdes") or _cs.get("hatarido") or "").strip()[:10].replace(".", "-").replace("/", "-")
        if len(_d_raw) == 10 and _d_raw[4] == "-" and str(_cs.get("sorszam", "")) not in _meglevo_ssz:
            naptar_lista.append({"id": "dok_" + str(_cs.get("sorszam", "")), "dok_ssz": str(_cs.get("sorszam", "")), "datum": _d_raw, "idosav": "08:00–16:00", "ugyfel": _cs.get("ugyfel_nev", "Ügyfél"), "cim": _cs.get("munkavegzes_helye", ""), "feladat": f"[{_cs.get('tipus', 'Munka')}] {_cs.get('sorszam', '')}", "statusz": "Dokumentumból", "zarolt": False})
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
                    aktiv_db = len([x for x in esemenyek if not x.get("zarolt")])
                    jel = "🔴" if zarolt else (f"🟡 {aktiv_db} db" if aktiv_db > 0 else "🟢")
                    if w_cols[di].button(f"{nap}.\n{jel}", key=f"cal_d_{ds}", type="primary" if ds == kiv_str else "secondary", use_container_width=True):
                        st.session_state["cal_kiv_nap"] = date(st.session_state["cal_ev"], st.session_state["cal_ho"], nap)
                        st.rerun()
        st.caption("Jelmagyarázat: 🟢 Szabad nap   |   🟡 Foglalt munka (darabszám)   |   🔴 Zárolt nap   |   Arany keret: Kiválasztott nap")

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
            import urllib.parse as _up_cal
            _p = st.session_state["profil"]
            _orig = (_p.get("cim") or f"{_p.get('irsz', '')} {_p.get('varos', '')}, {_p.get('utca', '')}".strip(", ") or "2545 Dunaalmás, Hunyadi u. 29.").strip()
            _wp_cal = "|".join(_napi_utv_cimek[:-1])
            _g_cal_url = f"https://google.com{_up_cal.quote(_orig)}&destination={_up_cal.quote(_napi_utv_cimek[-1])}&waypoints={_up_cal.quote(_wp_cal)}&travelmode=driving" if _wp_cal else f"https://google.com{_up_cal.quote(_orig)}&destination={_up_cal.quote(_napi_utv_cimek[0])}&travelmode=driving"
            st.markdown(f"<a href='{_g_cal_url}' target='_blank' style='display:block;text-align:center;background:#D4AF37;color:#0B2545;padding:9px;border-radius:8px;font-weight:800;text-decoration:none;margin-bottom:8px;'>🗺️ Napi útvonal megnyitása Google Térképen ({len(_napi_utv_cimek)} cím)</a>", unsafe_allow_html=True)

        uj_zar = st.toggle("🔴 Egész nap zárolása (szabadság / pihenőnap)", value=nap_zar, key=f"cal_zar_{v_str}")
        if uj_zar != nap_zar:
            naptar_lista = [x for x in naptar_lista if not (x.get("datum") == v_str and x.get("zarolt"))]
            if uj_zar:
                naptar_lista.append({"id": datetime.now().strftime("%Y%m%d%H%M%S"), "datum": v_str, "idosav": "00:00–24:00", "ugyfel": "ZÁROLT NAP", "feladat": "Zárolva", "statusz": "Zárolt", "zarolt": True})
            km.naptar_ment(sb, naptar_lista)
            st.rerun()

        aktiv_napi = [ev for ev in nap_esemenyek if not ev.get("zarolt")]
        if not aktiv_napi and not nap_zar:
            st.info("🟢 Szabad nap — ezen a napon még nincs rögzített teendő.")

        orasavok = [f"{h:02d}:00–{h+1:02d}:00" if h < 23 else "23:00–24:00" for h in range(24)]
        for ei, ev in enumerate(aktiv_napi):
            ev_id = ev.get("id", str(ei))
            st_jel = ev.get("statusz", "Tervezett")
            with st.expander(f"🟡 {ev.get('idosav', '')} | {ev.get('ugyfel', '')} ({st_jel}) — Kattints a módosításhoz"):
                uj_ido = st.selectbox("Idősáv módosítása:", orasavok, index=orasavok.index(ev.get("idosav")) if ev.get("idosav") in orasavok else 8, key=f"ed_ido_{ev_id}")
                uj_ugyf = st.text_input("Ügyfél neve:", value=ev.get("ugyfel", ""), key=f"ed_ugy_{ev_id}")
                uj_cim = st.text_input("Helyszín címe:", value=ev.get("cim", ""), key=f"ed_cim_{ev_id}")
                uj_tel = st.text_input("Telefonszám:", value=ev.get("telefon", ""), key=f"ed_tel_{ev_id}")
                uj_fel = st.text_input("Munka / Teendő leírása:", value=ev.get("feladat", ""), key=f"ed_fel_{ev_id}")
                uj_stat = st.selectbox("Státusz:", ["Tervezett", "Folyamatban", "Elvégezve", "Halasztva"], index=["Tervezett", "Folyamatban", "Elvégezve", "Halasztva"].index(st_jel) if st_jel in ["Tervezett", "Folyamatban", "Elvégezve", "Halasztva"] else 0, key=f"ed_st_{ev_id}")
                _tel_raw = ev.get("telefon", "")
                _tel_int = km.tel_nemzetkozi(_tel_raw)
                if _tel_int:
                    import urllib.parse as _up_ert
                    _prof_e = st.session_state["profil"]
                    _msg_ind = km.ertesito_szoveg("indulas", ev.get("ugyfel", ""), ev.get("cim", ""), ev.get("idosav", ""), _prof_e.get("cegnev", "CL-AquaPipe"), _prof_e.get("telefon", "+36 30 657 5044"))
                    _wa_url = f"https://wa.me{_tel_int}?text={_up_ert.quote(_msg_ind)}"
                    _vb_url = f"viber://chat?number=%2B{_tel_int}"
                    st.markdown(f"<div style='display:flex;gap:8px;margin:6px 0;'><a href='{_wa_url}' target='_blank' style='flex:1;text-align:center;background:#25D366;color:#FFFFFF;padding:8px;border-radius:8px;font-weight:800;text-decoration:none;'>💬 WhatsApp: Elindultam</a><a href='{_vb_url}' style='flex:1;text-align:center;background:#7360F2;color:#FFFFFF;padding:8px;border-radius:8px;font-weight:800;text-decoration:none;'>💜 Viber megnyitása</a></div>", unsafe_allow_html=True)
                    st.code(_msg_ind, language=None)
                mc1, mc2 = st.columns([2, 1])
                if mc1.button("💾 Módosítások mentése", type="primary", key=f"ed_save_{ev_id}", use_container_width=True):
                    for item in naptar_lista:
                        if item.get("id") == ev_id:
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
        orasav = st.selectbox("Idősáv (0–24 óra):", orasavok, index=8, key="cal_uj_ido")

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
        k_irsz = cc1.text_input("Irányítószám", key="cal_f_irsz")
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
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>✉️ E-mail & Üzenetközpont</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()

    gf = km.gmail_betolt(sb)
    et1, et2, et3 = st.tabs(["✍️ Új üzenet & Dokumentumcsomag küldése", "📥 Beérkező levelek", "⚙️ Google Fiók Beállítása"])

    with et3:
        st.info("🔐 Add meg a Google e-mail címedet és a 16 betűs Google Alkalmazásjelszavadat (közös felhőben tárolva PC-re és Mobilra):")
        g_cim = st.text_input("Google e-mail cím:", value=gf.get("email", ""))
        g_jel = st.text_input("16 betűs Google Alkalmazásjelszó:", value=gf.get("jelszo", ""), type="password")
        if st.button("💾 GOOGLE FIÓK MENTÉSE", type="primary", use_container_width=True):
            km.gmail_ment(sb, g_cim, g_jel)
            st.success("✅ Google fiók elmentve!")
            st.rerun()

    with et1:
        if not gf.get("email") or not gf.get("jelszo"):
            st.warning("⚠️ Előbb állítsd be a Google fiókodat a '⚙️ Google Fiók Beállítása' fülön!")
        else:
            csomagok = km.csomagok_betolt(sb)
            cs_op = ["-- Nincs csatolt csomag --"] + [f"{c['sorszam']} — {c.get('ugyfel', {}).get('nev', '')} ({c.get('dok_tipus', '')})" for c in csomagok]
            val_cs = st.selectbox("📎 Csatolandó Mentett Dokumentumcsomag kiválasztása:", cs_op)
            kiv_cs = csomagok[cs_op.index(val_cs) - 1] if val_cs != "-- Nincs csatolt csomag --" else None

            alap_cimzett = kiv_cs.get("ugyfel", {}).get("email", "") if kiv_cs else ""
            alap_targy = f"{st.session_state['profil'].get('cegnev', 'CL-AquaPipe')} — {kiv_cs['dok_tipus']} ({kiv_cs['sorszam']})" if kiv_cs else f"{st.session_state['profil'].get('cegnev', 'CL-AquaPipe')} — Tájékoztatás"
            alap_szoveg = f"Tisztelt {kiv_cs.get('ugyfel', {}).get('nev', 'Ügyfelünk')}!\n\nMellékelten küldjük a(z) {kiv_cs['sorszam']} sorszámú dokumentumcsomagot.\n\nÜdvözlettel:\n{st.session_state['profil'].get('cegnev', '')}\n{st.session_state['profil'].get('telefon', '')}" if kiv_cs else "Tisztelt Ügyfelünk!\n\nÜdvözlettel:\n" + st.session_state["profil"].get("cegnev", "")

            cimzett = st.text_input("Címzett e-mail címe *:", value=alap_cimzett)
            targy = st.text_input("Levél tárgya *:", value=alap_targy)
            uzenet = st.text_area("Üzenet szövege:", value=alap_szoveg, height=150)

            if kiv_cs:
                st.caption(f"📎 Automatikusan csatolva lesz a csomag összes PDF dokumentuma ({len(kiv_cs.get('dokumentumok', []))} db PDF).")

            if st.button("📤 E-MAIL ELKÜLDÉSE MOST", type="primary", use_container_width=True):
                if not cimzett.strip():
                    st.error("⚠️ Add meg a címzett e-mail címét!")
                else:
                    try:
                        msg = km.MIMEMultipart()
                        msg["From"] = gf["email"]
                        msg["To"] = cimzett.strip()
                        msg["Subject"] = targy
                        msg.attach(km.MIMEText(uzenet, "plain", "utf-8"))
                        if kiv_cs:
                            for dk in kiv_cs.get("dokumentumok", []):
                                b = _dosszie_dl(dk["utvonal"])
                                part = km.MIMEApplication(b, Name=dk["fajlnev"])
                                part["Content-Disposition"] = f'attachment; filename="{dk["fajlnev"]}"'
                                msg.attach(part)
                        import socket, ssl, json as _js, urllib.request as _ur
                        def _gmail_ip(h, tartalek):
                            try:
                                return socket.gethostbyname(h)
                            except Exception:
                                for doh in [f"https://8.8.8{h}&type=A", f"https://1.1.1{h}&type=A"]:
                                    try:
                                        req = _ur.Request(doh, headers={"Accept": "application/dns-json"})
                                        r = _ur.urlopen(req, timeout=6).read().decode()
                                        ans = [a["data"] for a in _js.loads(r).get("Answer", []) if a.get("type") == 1]
                                        if ans: return ans[0]
                                    except Exception:
                                        pass
                                return tartalek
                        _ip = _gmail_ip("https://gmail.com", "142.250.102.108")
                        _ctx = ssl.create_default_context()
                        _ctx.check_hostname = False
                        try:
                            srv = km.smtplib.SMTP_SSL(_ip, 465, timeout=15, context=_ctx)
                        except Exception:
                            srv = km.smtplib.SMTP(_ip, 587, timeout=15)
                            srv.starttls(context=_ctx)
                        srv.login(gf["email"], gf["jelszo"])
                        srv.send_message(msg)
                        srv.quit()
                        st.success(f"✅ E-mail sikeresen elküldve a következő címre: {cimzett.strip()}")
                    except Exception as ex:
                        import urllib.parse as _up
                        st.warning(f"⚠️ A Windows tűzfal / vírusirtó blokkolta a közvetlen SMTP portot ({ex}).")
                        gmail_web = f"https://google.com{_up.quote(cimzett.strip())}&su={_up.quote(targy)}&body={_up.quote(uzenet)}"
                        st.link_button("🌐 KÜLDÉS A GMAIL WEBES FELÜLETÉN (1 KATTINTÁS, TŰZFALBIZTOS)", gmail_web, type="primary", use_container_width=True)
                        if kiv_cs:
                            st.info("📎 A csatolandó PDF dokumentumokat itt töltheted le 1 kattintással a levélhez:")
                            for dk in kiv_cs.get("dokumentumok", []):
                                try:
                                    pb = _dosszie_dl(dk["utvonal"])
                                    st.download_button(f"⬇️ {dk['fajlnev']}", data=pb, file_name=dk["fajlnev"], mime="application/pdf", key=f"em_dl_{dk['fajlnev']}")
                                except Exception:
                                    pass

    with et2:
        if not gf.get("email") or not gf.get("jelszo"):
            st.warning("⚠️ Előbb állítsd be a Google fiókodat!")
        elif st.button("🔄 Beérkező levelek frissítése", type="primary"):
            try:
                mail = km.imaplib.IMAP4_SSL("https://gmail.com", 993)
                mail.login(gf["email"], gf["jelszo"])
                mail.select("INBOX")
                _, data = mail.search(None, "ALL")
                ids = data[0].split()[-10:][::-1]
                for mid in ids:
                    _, mdata = mail.fetch(mid, "(RFC822)")
                    m = km.py_email.message_from_bytes(mdata[0][1])
                    subj_raw = km.decode_header(m.get("Subject", "(Nincs tárgy)"))[0]
                    subj = subj_raw[0].decode(subj_raw[1] or "utf-8", errors="ignore") if isinstance(subj_raw[0], bytes) else str(subj_raw[0])
                    st.info(f"📩 **{subj}** — Feladó: {m.get('From', '')}")
                mail.logout()
            except Exception as ex:
                st.error(f"❌ Lekérdezési hiba: {ex}")
    st.stop()

elif st.session_state["aktiv_oldal"] == "ai_diagnosztika":
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>🔍 AI Hiba- és Képdiagnosztika</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="aid_vissza"):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()

    st.info("📸 Tölts fel egy fotót a helyszíni hibáról (csőtörés, korrodált kötés, kazán, osztó-gyűjtő, szivárgás), válaszd ki a rendszert, és emeld át azonnal az árajánlatba vagy SOS munkalapba!")
    dc1, dc2 = st.columns([1, 1.35])
    with dc1:
        hiba_kep = st.file_uploader("Hiba fotó feltöltése:", type=["jpg", "jpeg", "png", "webp"], key="aid_kep")
        if hiba_kep:
            st.image(hiba_kep, caption="Feltöltött helyszíni fotó", use_container_width=True)
    with dc2:
        rendszer_tip = st.selectbox("Érintett épületgépészeti rendszer:", ["Vízellátás / Nyomóvezeték", "Szennyvíz / Lefolyó", "Fűtési rendszer / Kazán", "Padlófűtés / Osztó-gyűjtő", "Szaniter / Szerelvény"])
        tunet = st.text_area("Észlelt hiba / tünet leírása:", placeholder="Pl. Kötésnél csepegés, nyomásesés, elöregedett horganyzott csőszakasz...")
        javasolt_tetel = st.text_input("Javasolt javítási tétel:", value=f"{rendszer_tip} — helyszíni hibafeltárás és szakszerű javítás")
        javasolt_ar = st.number_input("Becsült javítási nettó ár (Ft):", min_value=0.0, value=35000.0, step=1000.0)
        cel_varazslo = st.radio("Hová vegyük át a diagnózis tételeit?", ["Új Projekt / Fődokumentum", "SOS Hibaelhárítás & Kármentés"], horizontal=True)

        if st.button("📋 DIAGNÓZIS ÁTVÉTELE A VARÁZSLÓBA", type="primary", use_container_width=True):
            t_lista = [
                {"Megnevezés": f"Műszaki diagnosztika ({rendszer_tip}): {tunet or 'Helyszíni szemle'}", "Mennyiség": 1, "Egység": "alkalom", "Egységár": 12000, "Összesen": 12000},
                {"Megnevezés": javasolt_tetel, "Mennyiség": 1, "Egység": "db", "Egységár": int(javasolt_ar), "Összesen": int(javasolt_ar)},
            ]
            if "SOS" in cel_varazslo:
                st.session_state.pop("sos_uj", None)
                st.session_state["aktiv_oldal"] = "sos_munka"
            else:
                st.session_state.pop("proj_uj", None)
                st.session_state["aktiv_oldal"] = "uj_projekt"
            st.session_state["elotoltott_tetelek"] = t_lista
            st.rerun()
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
    with uc1:
        st.subheader("📍 1. Útvonaltervezés Google Térképen")
        indulas = st.text_input("Kiindulási cím (Telephely):", value=alap_indulas)
        u_op = ["-- Kézi cím megadása --"] + [f"{x.get('nev', '')} — {x.get('cim', '')}" for x in u_lista]
        val_u = st.selectbox("Célállomás kiválasztása Törzsadatbázisból:", u_op)
        alap_cel = u_lista[u_op.index(val_u) - 1].get("cim", "") if val_u != "-- Kézi cím megadása --" else ""
        cel_cim = st.text_input("Célállomás pontos címe:", value=alap_cel, placeholder="pl. 6500 Baja, Petőfi Sándor utca 12.")

        if cel_cim.strip():
            gmaps_url = f"https://google.com{_up.quote(indulas)}&destination={_up.quote(cel_cim.strip())}&travelmode=driving"
            st.markdown(f"<a href='{gmaps_url}' target='_blank' style='display:block;text-align:center;background:#D4AF37;color:#0B2545;padding:12px;border-radius:10px;font-weight:800;text-decoration:none;margin:8px 0;'>🗺️ ÚTVONAL MEGNYITÁSA GOOGLE TÉRKÉPEN</a>", unsafe_allow_html=True)
            st.code(gmaps_url, language=None)

        st.markdown("---")
        st.markdown("**🚐 Napi többállomásos körút (Munkanaptár alapján):**")
        naptar_l = km.naptar_betolt(sb)
        nap_d = str(st.date_input("Melyik nap körútját tervezed?", key="utv_nap_d"))
        napi_cimek = [x.get("cim", "") for x in naptar_l if x.get("datum") == nap_d and x.get("cim", "").strip() and not x.get("zarolt")]
        if napi_cimek:
            st.info("📌 Megállók: " + " ➔ ".join(napi_cimek))
            wp = "|".join(napi_cimek[:-1])
            korut_url = f"https://google.com{_up.quote(indulas)}&destination={_up.quote(napi_cimek[-1])}&waypoints={_up.quote(wp)}&travelmode=driving" if wp else f"https://google.com{_up.quote(indulas)}&destination={_up.quote(napi_cimek[0])}&travelmode=driving"
            st.markdown(f"<a href='{korut_url}' target='_blank' style='display:block;text-align:center;background:#FFFFFF;color:#0B2545;border:2px solid #D4AF37;padding:10px;border-radius:10px;font-weight:800;text-decoration:none;'>🚐 TELJES NAPI KÖRÚT INDÍTÁSA GOOGLE TÉRKÉPEN</a>", unsafe_allow_html=True)
        else:
            st.caption("Ezen a napon nincs címmel rögzített munka a naptárban.")

    with uc2:
        st.subheader("🧮 2. Kiszállási Km- és Útidő-kalkulátor")
        tav_egyirany = st.number_input("Egyirányú távolság (km):", min_value=1.0, value=18.0, step=1.0)
        oda_vissza = st.checkbox("Oda-vissza út számítása (2x km)", value=True)
        km_dij = st.number_input("Nettó kilométerdíj (Ft/km):", min_value=50, value=280, step=10)
        ossz_km = tav_egyirany * (2 if oda_vissza else 1)
        kiszallas_netto = int(round(ossz_km * km_dij))

        st.success(f"🛣️ Összes távolság: **{ossz_km:g} km** | Nettó kiszállási díj: **{kiszallas_netto:,} Ft + ÁFA** (Bruttó: **{int(round(kiszallas_netto*1.27)):,} Ft**)")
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

elif st.session_state["aktiv_oldal"] == "raktar_anyag":
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>📦 Raktárkészlet & Nagykereskedelmi Anyagrendelő PDF</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="rak_vissza"):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()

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

                tabla = [{"Anyag / Tétel megnevezése": k[0], "Összesített mennyiség": f"{v:g}", "Egység": k[1]} for k, v in osszesitett.items()]
                st.dataframe(tabla, use_container_width=True)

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
                    pdf.cell(186, 10, _lt(f"ANYAGRENDELO LISTA - {prof.get('cegnev', 'CL-AquaPipe')}"))
                    pdf.set_text_color(20, 20, 20)
                    pdf.set_font("Helvetica", "", 10)
                    pdf.set_xy(12, 32)
                    pdf.cell(186, 6, _lt(f"Datum: {datetime.now().strftime('%Y.%m.%d.')} | Megrendelo ceg: {prof.get('cegnev', '')} | Adoszam: {prof.get('adoszam', '')}"))
                    y = 44
                    pdf.set_font("Helvetica", "B", 10)
                    pdf.set_xy(12, y); pdf.cell(130, 7, "Anyag / Szerelveny megnevezese", 1); pdf.cell(30, 7, "Mennyiseg", 1); pdf.cell(26, 7, "Egyseg", 1)
                    y += 7
                    pdf.set_font("Helvetica", "", 10)
                    for r in tabla:
                        if y > 270:
                            pdf.add_page(); y = 20
                        pdf.set_xy(12, y)
                        pdf.cell(130, 7, _lt(r["Anyag / Tétel megnevezése"])[:62], 1)
                        pdf.cell(30, 7, _lt(r["Összesített mennyiség"]), 1)
                        pdf.cell(26, 7, _lt(r["Egység"]), 1)
                        y += 7
                    pdf_b = bytes(pdf.output())
                    st.download_button("⬇️ Anyagrendelő Lista PDF letöltése", data=pdf_b, file_name=f"Anyagrendelo_{datetime.now().strftime('%Y%m%d')}.pdf", mime="application/pdf", use_container_width=True)

    with rt2:
        r_lista = km.raktar_betolt(sb)
        alacsony = [x for x in r_lista if float(x.get("keszlet", 0)) <= float(x.get("min_keszlet", 0))]
        if alacsony:
            st.warning(f"⚠️ Figyelem! {len(alacsony)} db tételből elértük a minimum készletet: " + ", ".join([x["nev"] for x in alacsony]))

        for ri, r in enumerate(list(r_lista)):
            rc1, rc2, rc3, rc4, rc5 = st.columns([3.2, 1, 1, 1, 0.6])
            r["nev"] = rc1.text_input("Anyag", value=r.get("nev", ""), key=f"rk_n_{ri}")
            r["keszlet"] = rc2.number_input("Készlet", value=float(r.get("keszlet", 0)), step=1.0, key=f"rk_k_{ri}")
            r["min_keszlet"] = rc3.number_input("Min.", value=float(r.get("min_keszlet", 0)), step=1.0, key=f"rk_m_{ri}")
            r["egyseg"] = rc4.text_input("Egység", value=r.get("egyseg", "db"), key=f"rk_e_{ri}")
            if rc5.button("🗑️", key=f"rk_del_{ri}"):
                r_lista.pop(ri)
                km.raktar_ment(sb, r_lista)
                st.rerun()

        if st.button("➕ Új raktári tétel felvétele"):
            r_lista.append({"id": datetime.now().strftime("%Y%m%d%H%M%S"), "nev": "Új szerelvény / idom", "egyseg": "db", "keszlet": 5, "min_keszlet": 2, "beszerzesi_ar": 1000})
            km.raktar_ment(sb, r_lista)
            st.rerun()

        if st.button("💾 RAKTÁRKÉSZLET MENTÉSE A FELHŐBE", type="primary", use_container_width=True):
            km.raktar_ment(sb, r_lista)
            st.success("✅ Raktárkészlet elmentve és szinkronizálva!")
            st.rerun()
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
    un = st.text_input("Megrendelő / Cégnév *:", key="tu_uj_nev")
    tc1, tc2, tc3 = st.columns([1, 1.5, 2.5])
    u_irsz = tc1.text_input("Irányítószám:", max_chars=4, key="tu_uj_irsz")
    auto_v = irsz_mod.varos_keres(u_irsz) if len(u_irsz) == 4 else ""
    u_varos = tc2.text_input("Város:", value=auto_v, key="tu_uj_varos")
    u_utca = tc3.text_input("Utca, házszám:", key="tu_uj_utca")
    tk1, tk2, tk3 = st.columns(3)
    ut = tk1.text_input("Telefonszám:", key="tu_uj_tel")
    ue = tk2.text_input("E-mail cím:", key="tu_uj_em")
    ua = tk3.text_input("Adószám (opcionális):", key="tu_uj_ado")
    if st.button("💾 Ügyfél mentése a Törzsadatbázisba", type="primary", use_container_width=True):
        if not un.strip():
            st.error("⚠️ A Megrendelő / Cégnév megadása kötelező!")
        else:
            lista = km.ugyfelek_betolt(sb)
            teljes_c = f"{u_irsz.strip()} {u_varos.strip()}, {u_utca.strip()}".strip(", ")
            lista.append({"id": datetime.now().strftime("%Y%m%d%H%M%S"), "nev": un.strip(), "irsz": u_irsz.strip(), "varos": u_varos.strip(), "utca": u_utca.strip(), "cim": teljes_c, "telefon": ut.strip(), "email": ue.strip(), "adoszam": ua.strip()})
            km.ugyfelek_ment_lista(sb, lista)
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
    for orig_idx, u in _rend:
        uid = u.get("id", orig_idx); ukod = u.get("ugyfelkod", "UF-0000")
        if _keres and _keres not in f"{ukod} {ukod.lower().replace('uf-','')} {u.get('nev','')} {u.get('cim','')} {u.get('telefon','')}".lower(): continue
        c1, c2, c3 = st.columns([5.2, 0.55, 0.55])
        _m = f" | \u2709\ufe0f {u.get('email')}" if u.get('email') else ""
        c1.markdown(f"<div style='background:rgba(11,37,69,0.88);border:1px solid #D4AF37;border-radius:6px;padding:6px 10px;margin-bottom:4px;font-size:13px;'><b style='color:#D4AF37;'>[{ukod}]</b> <b>{u.get('nev')}</b> \u2014 {u.get('cim')} | \U0001f4de {u.get('telefon')}{_m}</div>", unsafe_allow_html=True)
        if c2.button("\u270f\ufe0f", key=f"tu_ed_{uid}", use_container_width=True): st.session_state["tu_edit_id"] = None if st.session_state.get("tu_edit_id") == uid else uid; st.rerun()
        if c3.button("\U0001f5d1\ufe0f", key=f"tu_dl_{uid}", use_container_width=True): ugyfel_lista.pop(orig_idx); km.ugyfelek_ment_lista(sb, ugyfel_lista); st.rerun()
        if st.session_state.get("tu_edit_id") == uid:
            sn = st.text_input("Megrendelő / Cégnév:", value=u.get("nev",""), key=f"tun_{uid}")
            ec1, ec2, ec3 = st.columns([1, 1.5, 2.5])
            si = ec1.text_input("Irányítószám:", value=u.get("irsz",""), max_chars=4, key=f"tui_{uid}"); sv = ec2.text_input("Város:", value=u.get("varos",""), key=f"tuv_{uid}"); su = ec3.text_input("Utca, házszám:", value=u.get("utca",u.get("cim","")), key=f"tuu_{uid}")
            ek1, ek2, ek3 = st.columns(3)
            sp = ek1.text_input("Telefonszám:", value=u.get("telefon",""), key=f"tup_{uid}"); se = ek2.text_input("E-mail cím:", value=u.get("email",""), key=f"tue_{uid}"); sa = ek3.text_input("Adószám:", value=u.get("adoszam",""), key=f"tua_{uid}")
            if st.button("💾 Módosítás mentése", key=f"tus_{uid}", type="primary"):
                ugyfel_lista[orig_idx] = {"id": uid, "ugyfelkod": ukod, "nev": sn, "irsz": si, "varos": sv, "utca": su, "cim": f"{si} {sv}, {su}".strip(", "), "telefon": sp, "email": se, "adoszam": sa}; km.ugyfelek_ment_lista(sb, ugyfel_lista); st.session_state["tu_edit_id"] = None; st.rerun()
else:
    st.warning("⚠️ Ismeretlen oldalazonosító.")
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()

try:
    import bovitmeny_fogado as _bf_hely
    _bf_hely.csatlakozasi_pont(st.session_state.get("aktiv_oldal", "fooldal"), sb)
except Exception:
    pass
