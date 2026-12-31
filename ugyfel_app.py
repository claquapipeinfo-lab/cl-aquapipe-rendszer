# -*- coding: utf-8 -*-
# --- AUTO_SYS_PATH_START ---
import os as _os, sys as _sys
_akt_dir = _os.path.dirname(_os.path.abspath(__file__))
_szulo_dir = _os.path.dirname(_akt_dir)
for _p in [_akt_dir, _szulo_dir]:
    if _p and _p not in _sys.path:
        _sys.path.insert(0, _p)
# --- AUTO_SYS_PATH_END ---
import base64
import json
import os
import sqlite3
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components
import kozponti_torzs_es_ar_hid as hid

st.set_page_config(page_title="CL-AquaPipe Ügyfél SOS & Megrendelő", page_icon="💧", layout="centered", initial_sidebar_state="collapsed")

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
    [data-testid="stFileUploader"] section, [data-testid="stFileUploader"] section *,
    button[kind="secondary"], button[kind="secondary"] p, button[kind="secondary"] span {
        color: #0B2545 !important;
        font-weight: 700 !important;
    }
    /* === NATIV ALKALMAZAS MOD: DEPLOY, 3 PONT MENU, HEADER, FOOTER ES KULSO IKONOK ELREJTESE === */
    #MainMenu, header, footer, [data-testid="stHeader"], [data-testid="stToolbar"],
    [data-testid="stDecoration"], [data-testid="stStatusWidget"], .stDeployButton,
    [data-testid="manage-app-button"], .viewerBadge_container__1QSob, [class*="viewerBadge"] {
        display: none !important;
        visibility: hidden !important;
        height: 0 !important;
    }
    .block-container {
        padding-top: 1rem !important;
        padding-bottom: 1.5rem !important;
    }
</style>
""", unsafe_allow_html=True)



DB_UTV = os.path.join("..", "cl_aquapipe.db") if os.path.exists(os.path.join("..", "cl_aquapipe.db")) else "cl_aquapipe.db"
MANIFEST_UTV = os.path.join("..", "ugyfel_app_live_manifest.json") if os.path.exists(os.path.join("..", "ugyfel_app_live_manifest.json")) else "ugyfel_app_live_manifest.json"

def _db_conn():
    conn = sqlite3.connect(DB_UTV, timeout=30.0)
    conn.execute("""CREATE TABLE IF NOT EXISTS ugyfel_fiokok (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ceg_kod TEXT NOT NULL,
        ugyfel_azonosito TEXT UNIQUE NOT NULL,
        nev TEXT NOT NULL,
        telefon TEXT,
        email TEXT,
        cim TEXT,
        regisztralva TEXT
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS zart_csatorna_uzenetek (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ceg_kod TEXT NOT NULL,
        ugyfel_azonosito TEXT NOT NULL,
        ugyfel_nev TEXT,
        kuldo_szerep TEXT NOT NULL,
        uzenet_tipus TEXT DEFAULT 'CHAT',
        szoveg TEXT,
        media_utvonal TEXT,
        olvasva INTEGER DEFAULT 0,
        idopont TEXT
    )""")
    conn.commit()
    return conn

def _manifest_betolt(ceg_kod):
    alap = {
        "ceg_kod": ceg_kod,
        "ceg_nev": "CL-AquaPipe – Szabó László E.V.",
        "kiszallas_alap_ft": 12000,
        "kiszallas_km_ft": 350,
        "tetelek": [
            {"id": 1, "tipus": "SOS_KARELHARITAS", "nev": "SOS Csőtörés elhárítás", "leiras": "Azonnali kiszállás és hibaelhárítás.", "bom_kod": "", "munkadij_ft": 28000, "anyag_opciok": ["Csőszakasz csere", "Elzáró csap csere"]},
            {"id": 2, "tipus": "SOS_KARELHARITAS", "nev": "SOS Lefolyó duguláselhárítás", "leiras": "Gépi spirálos duguláselhárítás bontás nélkül.", "bom_kod": "", "munkadij_ft": 25000, "anyag_opciok": ["Szifon csere", "Flexicső csere"]},
            {"id": 3, "tipus": "NORMAL_MEGRENDELES", "nev": "Csaptelep / Sarokszelep csere", "leiras": "Új csaptelep vagy sarokszelep szakszerű felszerelése.", "bom_kod": "", "munkadij_ft": 18000, "anyag_opciok": ["Sarokszelep 1/2-3/8", "Flexibilis bekötőcső"]},
        ],
        "bom_csomagok": [],
    }
    if os.path.exists(MANIFEST_UTV):
        try:
            with open(MANIFEST_UTV, "r", encoding="utf-8") as f:
                adat = json.load(f)
                if adat.get("ceg_kod") == ceg_kod:
                    alap.update(adat)
        except Exception:
            pass
    return alap

st.markdown("""
<style>
.stApp { background-color: #071930; color: #FFFFFF; }
.cl-card { background: #0E294B; border: 1px solid #D4AF37; border-radius: 14px; padding: 16px; margin-bottom: 14px; }
</style>
""", unsafe_allow_html=True)

ESZKOZ_CEG_FAJL = "ugyfel_eszkoz_kapcsolat.json"

def _eszkoz_ceg_kod_betolt() -> str:
    if os.path.exists(ESZKOZ_CEG_FAJL):
        try:
            with open(ESZKOZ_CEG_FAJL, "r", encoding="utf-8") as f:
                adat = json.load(f)
                kod = str(adat.get("aktivalt_ceg_kod", "")).strip().upper()
                if kod:
                    return kod
        except Exception:
            pass
    return ""

def _eszkoz_ceg_kod_ment(uj_kod: str):
    with open(ESZKOZ_CEG_FAJL, "w", encoding="utf-8") as f:
        json.dump({"aktivalt_ceg_kod": uj_kod.strip().upper(), "aktivalt_idopont": datetime.now().strftime("%Y-%m-%d %H:%M")}, f, ensure_ascii=False, indent=2)

if "ugyfel_session" not in st.session_state:
    st.session_state["ugyfel_session"] = None

ceg_kod = _eszkoz_ceg_kod_betolt() or "CLAQUAPIPE-01"
manifest = _manifest_betolt(ceg_kod)

st.markdown(
    f"<div class='cl-card'><h2 style='color:#D4AF37;margin:0;'>💧 {manifest['ceg_nev']}</h2>"
    "<div style='color:#CBD5E1;font-size:14px;'>Hivatalos Ügyfél SOS Kárelhárító & Munkamegrendelő Alkalmazás</div></div>",
    unsafe_allow_html=True,
)

if not st.session_state["ugyfel_session"]:
    tab_login, tab_reg = st.tabs(["🔑 Belépés Ügyfélazonosítóval", "🆕 Új Ügyfél Regisztráció"])
    with tab_login:
        l_nev = st.text_input("Teljes név:", key="ua_l_nev")
        l_id = st.text_input("Ügyfélazonosító (pl. UF-0014):", key="ua_l_id").strip().upper()
        if st.button("🔓 Belépés az alkalmazásba", type="primary", use_container_width=True):
            conn = _db_conn()
            sor = conn.execute("SELECT ugyfel_azonosito, nev, telefon, email, cim FROM ugyfel_fiokok WHERE ugyfel_azonosito=?", (l_id,)).fetchone()
            conn.close()
            if sor and l_nev.strip().lower() in sor[1].lower():
                st.session_state["ugyfel_session"] = {"id": sor[0], "nev": sor[1], "tel": sor[2], "email": sor[3], "cim": sor[4]}
                st.rerun()
            else:
                st.error("Hibás név vagy ügyfélazonosító! Ha még nem regisztráltál, válaszd az Új Ügyfél Regisztráció fület.")

    with tab_reg:
        r_nev = st.text_input("Teljes név / Cégnév *:", key="ua_r_nev")
        r_tel = st.text_input("Telefonszám *:", placeholder="+36 30 123 4567", key="ua_r_tel")
        r_mail = st.text_input("E-mail cím:", key="ua_r_mail")
        r_cim = st.text_input("Helyszín pontos címe (Irsz, Város, Utca, Házszám) *:", key="ua_r_cim")
        if st.button("✅ Regisztráció & Mentés a Központi Ügyféltörzsbe", type="primary", use_container_width=True):
            if r_nev.strip() and r_tel.strip() and r_cim.strip():
                uj_uid = hid.uj_ugyfel_torzsbe_regisztral(ceg_kod, r_nev.strip(), r_tel.strip(), r_mail.strip(), r_cim.strip())
                conn = _db_conn()
                conn.execute(
                    "INSERT INTO ugyfel_fiokok (ceg_kod, ugyfel_azonosito, nev, telefon, email, cim, regisztralva) VALUES (?,?,?,?,?,?,?)",
                    (ceg_kod, uj_uid, r_nev.strip(), r_tel.strip(), r_mail.strip(), r_cim.strip(), datetime.now().strftime("%Y-%m-%d %H:%M")),
                )
                conn.commit()
                conn.close()
                st.session_state["ugyfel_session"] = {"id": uj_uid, "nev": r_nev.strip(), "tel": r_tel.strip(), "email": r_mail.strip(), "cim": r_cim.strip()}
                st.success(f"Sikeres regisztráció! Az Ön egyedi Ügyfélazonosítója: {uj_uid} (Jegyezze fel a későbbi belépéshez!)")
                st.rerun()
            else:
                st.warning("Kérjük töltse ki a Név, Telefonszám és Pontos cím mezőket!")
    st.stop()
ugyfel = st.session_state["ugyfel_session"]
if not _eszkoz_ceg_kod_betolt():
    st.markdown(
        "<div class='cl-card'><h3 style='color:#D4AF37;margin-top:0;'>🔐 Szolgáltatói Csatlakozási Kód Aktiválása</h3>"
        "<p style='color:#E2E8F0;font-size:14px;'>Adja meg a szolgáltatójától kapott egyedi vállalati kódot az élő kapcsolat létrehozásához. "
        "Biztonsági okokból a kód csak egyszer adható meg ezen a készüléken, és később az alkalmazáson belül nem jelenik meg.</p></div>",
        unsafe_allow_html=True,
    )
    beirt_kod = st.text_input("Szolgáltatói csatlakozási kód:", type="password", placeholder="Adja meg a kapott kódot...", key="ua_egyszeri_ceg_kod").strip().upper()
    if st.button("✅ Csatlakozás a Szolgáltatóhoz", type="primary", use_container_width=True):
        if len(beirt_kod) >= 4:
            _eszkoz_ceg_kod_ment(beirt_kod)
            try:
                conn_upd = _db_conn()
                conn_upd.execute("UPDATE ugyfel_fiokok SET ceg_kod = ? WHERE ugyfel_azonosito = ?", (beirt_kod, ugyfel["id"]))
                conn_upd.commit()
                conn_upd.close()
            except Exception:
                pass
            st.rerun()
        else:
            st.warning("Kérjük adja meg a szolgáltatótól kapott érvényes csatlakozási kódot!")
    st.stop()
ceg_kod = _eszkoz_ceg_kod_betolt()
manifest = _manifest_betolt(ceg_kod)
c_top1, c_top2 = st.columns([2, 1])
c_top1.success(f"👤 Bejelentkezve: **{ugyfel['nev']}** | Azonosító: **{ugyfel['id']}**")
if c_top2.button("🚪 Kilépés", use_container_width=True):
    st.session_state["ugyfel_session"] = None
    st.rerun()

with st.expander("📲 Eszközengedélyek (Kamera, GPS Helyadatok & Lezárt képernyős Értesítések)", expanded=False):
    st.caption("Engedélyezze a böngészőben/telefonon a kamerát, a GPS helyzetmeghatározást és az értesítéseket, hogy válaszunk lezárt képernyőn is megjelenjen.")
    components.html("""
    <button onclick="reqPerms()" style="width:100%;padding:12px;background:#D4AF37;color:#0B2545;font-weight:900;border:none;border-radius:8px;cursor:pointer;">
      🔔 Értesítések, Kamera & GPS Engedélyezése
    </button>
    <div id="pstat" style="color:#fff;font-size:13px;margin-top:6px;"></div>
    <script>
    async function reqPerms() {
      let msg = [];
      if ('Notification' in window) {
        let p = await Notification.requestPermission();
        msg.push('Értesítések: ' + p);
      }
      if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
          pos => { document.getElementById('pstat').innerText = 'GPS OK (' + pos.coords.latitude.toFixed(4) + ', ' + pos.coords.longitude.toFixed(4) + ') | ' + msg.join(' | '); },
          err => { document.getElementById('pstat').innerText = 'GPS: ' + err.message + ' | ' + msg.join(' | '); }
        );
      }
    }
    </script>
    """, height=80)

m_sos_seged, m_sos_var, m_norm_var, m_dijak, m_chat = st.tabs([
    "🚨 SOS Kárelhárítás Segéd",
    "⚡ SOS Munkalap Varázsló",
    "🛠️ Normál Megrendelő",
    "📊 Élő Díjtáblázat",
    "💬 Élő Chat",
])

with m_sos_seged:
    st.subheader("🚨 Azonnali Kármentési Lépések a Szakember Kiérkezéséig")
    hiba_tip = st.radio("Milyen vészhelyzet történt?", ["💦 Csőtörés / Vízszivárgás", "🚽 Lefolyó / Csatorna dugulás"], horizontal=True)
    if "Csőtörés" in hiba_tip:
        st.checkbox("1. Keresse meg a vízórá(ka)t és zárja el a fő nyomóvezeték csapját!", key="s_c1")
        st.checkbox("2. Társasház közös strangja esetén értesítse a gondnokot / közös képviselőt!", key="s_c2")
        st.checkbox("3. Ha a víz elektromos aljzatot vagy gépet ér el, azonnal áramtalanítson a biztosítéktáblánál!", key="s_c3")
        st.checkbox("4. NE kezdjen bontásba; készítsen fotókat a biztosító számára és itassa fel a vizet!", key="s_c4")
    else:
        st.checkbox("1. Azonnal kerülje a vízhasználatot az érintett területen (mosdó, WC, mosógép STOP)!", key="s_d1")
        st.checkbox("2. Közös társasházi strang dugulásánál szóljon az alsó/felső szomszédoknak is!", key="s_d2")
        st.checkbox("3. NE öntsön bele semmilyen vegyszert / lefolyótisztítót (mérgező gázveszély)!", key="s_d3")
        st.checkbox("4. NE próbálja házilag dróttal piszkálni; tegye szabaddá a munkaterületet és fotózzon!", key="s_d4")

def _render_megrendelo_varazslo(varazslo_kod, cimke):
    st.subheader(cimke)
    tetelek = [t for t in manifest.get("tetelek", []) if t.get("tipus") == varazslo_kod]
    if not tetelek:
        tetelek = manifest.get("tetelek", [])
    nevek = [f"{t['nev']} ({t['munkadij_ft']:,} Ft)".replace(",", " ") for t in tetelek]
    if not tetelek:
        if varazslo_kod == "SOS_KARELHARITAS":
            tetelek = [
                {"kategoria": "SOS_KARELHARITAS", "nev": "Csőtörés / szivárgás azonnali elhárítása", "ar_ft": 28000, "munkadij_ft": 28000, "egyseg": "alkalom", "leiras": "Azonnali kiszállás, szakaszolás és csőjavítás."},
                {"kategoria": "SOS_KARELHARITAS", "nev": "Főelzáró vagy sarokszelep sürgős cseréje", "ar_ft": 18500, "munkadij_ft": 18500, "egyseg": "db", "leiras": "Meghibásodott elzáró cseréje nyomáspróbával."},
                {"kategoria": "SOS_KARELHARITAS", "nev": "Sürgős gépi duguláselhárítás", "ar_ft": 24000, "munkadij_ft": 24000, "egyseg": "alkalom", "leiras": "Lefolyó- vagy fővezeték-dugulás azonnali megszüntetése."},
            ]
        else:
            tetelek = [
                {"kategoria": "NORMAL_MEGRENDELO", "nev": "Csaptelep / szifon / WC-tartály csere", "ar_ft": 16000, "munkadij_ft": 16000, "egyseg": "db", "leiras": "Tervezett szerelvénycsere garanciával."},
                {"kategoria": "NORMAL_MEGRENDELO", "nev": "Vízóra vagy kerti csap kiépítés", "ar_ft": 25000, "munkadij_ft": 25000, "egyseg": "db", "leiras": "Teljes körű kivitelezés anyaggal együtt."},
                {"kategoria": "NORMAL_MEGRENDELO", "nev": "Fürdőszoba / konyha vízhálózat felújítás", "ar_ft": 15000, "munkadij_ft": 15000, "egyseg": "alkalom", "leiras": "Helyszíni műszaki felmérés és tételes árajánlat."},
            ]
    val_idx = st.selectbox("1. Válassza ki a hiba / munka típusát *:", range(len(nevek)), format_func=lambda i: nevek[i], key=f"v_sel_{varazslo_kod}")
    if val_idx is None:
        st.info('Válasszon egy tételt a listából.')
        return
    akt_t = tetelek[val_idx]

    anyag_op = akt_t.get("anyag_opciok", [])
    val_anyagok = st.multiselect("2. Választható kiegészítő anyagok:", anyag_op, key=f"v_any_{varazslo_kod}")

    helyszin_cim = st.text_input("3. Munkavégzés pontos címe *:", value=ugyfel.get("cim", ""), key=f"v_cim_{varazslo_kod}")
    becsult_km = st.number_input("4. Becsült távolság a telephelytől (km):", min_value=0, value=15, step=5, key=f"v_km_{varazslo_kod}")
    hiba_leiras = st.text_area("5. Hiba rövid leírása *:", placeholder="Írja le röviden a jelenséget...", key=f"v_leir_{varazslo_kod}")

    foto = st.camera_input("6. Előtte helyszíni fotó készítése:", key=f"v_cam_{varazslo_kod}")
    if not foto:
        foto = st.file_uploader("Vagy válasszon fotót/videót a galériából:", type=["jpg", "jpeg", "png", "mp4"], key=f"v_up_{varazslo_kod}")

    bom_ar = 0
    bom_nev = "Nincs csatolt segédanyag csomag"
    for b in manifest.get("bom_csomagok", []):
        if b.get("kod") == akt_t.get("bom_kod"):
            bom_ar = int(b.get("anyag_ft", 0))
            bom_nev = f"{b.get('nev')} ({bom_ar:,} Ft)".replace(",", " ")

    kiszallas_ft = int(manifest.get("kiszallas_alap_ft", 12000)) + int(becsult_km) * int(manifest.get("kiszallas_km_ft", 350))
    munka_ft = int(akt_t.get("munkadij_ft", 0))
    vegosszeg = kiszallas_ft + munka_ft + bom_ar

    st.markdown(
        f"<div class='cl-card'><b>💰 Összesített kalkuláció:</b><br>"
        f"• Munkadíj ({akt_t['nev']}): <b>{munka_ft:,} Ft</b><br>"
        f"• Csatolt Segédanyag Csomag: <b>{bom_nev}</b><br>"
        f"• Kiszállási díj ({becsult_km} km alapján): <b>{kiszallas_ft:,} Ft</b><br>"
        f"<hr style='border-color:#D4AF37;'>"
        f"<span style='color:#D4AF37;font-size:18px;font-weight:900;'>VÉGÖSSZEG: {vegosszeg:,} Ft</span></div>".replace(",", " "),
        unsafe_allow_html=True,
    )

    elfogadva = st.checkbox("Elfogadom az összesített árakat és a megrendelési feltételeket *", key=f"v_acc_{varazslo_kod}")
    alairas_nev = st.text_input("Digitális aláírás (Teljes név begépelése a jóváhagyáshoz) *:", key=f"v_sign_{varazslo_kod}")

    minden_kitoltve = bool(helyszin_cim.strip() and hiba_leiras.strip() and elfogadva and alairas_nev.strip())

    if st.button(
        f"🚀 {cimke.upper()} BEKÜLDÉSE & PDF ÖSSZESÍTŐ GENERÁLÁSA",
        type="primary",
        use_container_width=True,
        disabled=not minden_kitoltve,
        key=f"v_send_{varazslo_kod}",
    ):
        media_ut = ""
        if foto is not None:
            os.makedirs("ugyfel_fotok", exist_ok=True)
            media_ut = os.path.join("ugyfel_fotok", f"{ugyfel['id']}_{int(datetime.now().timestamp())}_{foto.name}")
            with open(media_ut, "wb") as f:
                f.write(foto.getvalue())

        osszegzo = (
            f"[{varazslo_kod}] {akt_t['nev']} | Cím: {helyszin_cim} | Végösszeg: {vegosszeg:,} Ft | "
            f"Anyagok: {', '.join(val_anyagok) or '-'} | Leírás: {hiba_leiras} | Aláírva: {alairas_nev}"
        ).replace(",", " ")

        conn = _db_conn()
        conn.execute(
            "INSERT INTO zart_csatorna_uzenetek (ceg_kod, ugyfel_azonosito, ugyfel_nev, kuldo_szerep, uzenet_tipus, szoveg, media_utvonal, olvasva, idopont) VALUES (?,?,?,?,?,?,?,0,?)",
            (ceg_kod, ugyfel["id"], ugyfel["nev"], "UGYFEL", varazslo_kod, osszegzo, media_ut, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()
        conn.close()

        st.success("✅ Megrendelő sikeresen elküldve a zárt csatornán! A szervizautó azonnal megkapta a riasztást.")
        st.download_button(
            "📄 Megrendelő Összesítő Letöltése",
            data=osszegzo.encode("utf-8"),
            file_name=f"CL_AquaPipe_Megrendelo_{ugyfel['id']}.txt",
            use_container_width=True,
            key=f"v_dl_{varazslo_kod}",
        )

with m_sos_var:
    _render_megrendelo_varazslo("SOS_KARELHARITAS", "⚡ SOS Kármentési Megrendelő Varázsló")

with m_norm_var:
    _render_megrendelo_varazslo("NORMAL_MEGRENDELES", "🛠️ Normál Munkamegrendelő Varázsló")

with m_dijak:
    st.subheader("📊 Valós Idejű Tájékoztató Díjtáblázat")
    for t in manifest.get("tetelek", []):
        st.info(f"**{t['nev']}** — Munkadíj: **{t['munkadij_ft']:,} Ft**\n\n{t.get('leiras', '')}".replace(",", " "))

with m_chat:
    st.subheader("💬 Valós Idejű Zárt Chat a Szakemberrel")
    conn = _db_conn()
    uzik = conn.execute(
        "SELECT kuldo_szerep, szoveg, idopont FROM zart_csatorna_uzenetek WHERE ceg_kod=? AND ugyfel_azonosito=? ORDER BY id DESC LIMIT 20",
        (ceg_kod, ugyfel["id"]),
    ).fetchall()
    conn.close()
    for u in uzik:
        st.write(f"**[{u[2]}] {u[0]}:** {u[1]}")
    uj_chat = st.text_input("Üzenet írása a szerelőnek:", key="ua_chat_in")
    if st.button("📤 Küldés", type="primary", use_container_width=True, key="ua_chat_btn"):
        if uj_chat.strip():
            conn = _db_conn()
            conn.execute(
                "INSERT INTO zart_csatorna_uzenetek (ceg_kod, ugyfel_azonosito, ugyfel_nev, kuldo_szerep, uzenet_tipus, szoveg, media_utvonal, olvasva, idopont) VALUES (?,?,?,?,?,?,?,0,?)",
                (ceg_kod, ugyfel["id"], ugyfel["nev"], "UGYFEL", "CHAT", uj_chat.strip(), "", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            )
            conn.commit()
            conn.close()
            st.rerun()
