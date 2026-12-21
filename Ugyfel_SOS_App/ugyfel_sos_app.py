import os, io, json, uuid, base64, hashlib, urllib.request
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
import kozos_motor as km
import dokumentumok as dok
import sos_bovites as sbv

st.set_page_config(page_title="CL-AquaPipe SOS Kárbejelentő", page_icon="🚨", layout="centered")

st.markdown("""
<style>
.stApp { background-color: #0B2545; color: #FFFFFF; }
h1, h2, h3, label, p, span, div { color: #FFFFFF; }
.stTextInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] > div {
    background-color: #FFFFFF !important; color: #0B2545 !important; border: 2px solid #D4AF37 !important; border-radius: 8px !important;
}
.stButton button[kind="primary"] {
    background: linear-gradient(135deg, #D32F2F, #B71C1C) !important; color: #FFFFFF !important; border: 2px solid #FFD54F !important; font-weight: 800 !important; border-radius: 12px !important; min-height: 54px !important;
}
.stButton button[kind="secondary"] {
    background: #13315C !important; color: #FFD54F !important; border: 2px solid #D4AF37 !important; font-weight: 700 !important; border-radius: 12px !important; min-height: 54px !important;
}
.kartya { background: #13315C; border: 2px solid #D4AF37; border-radius: 14px; padding: 14px; margin-bottom: 12px; }
</style>
""", unsafe_allow_html=True)

sb = km.get_sb()

def _sb_get_json(utvonal, alap=None):
    try:
        if sb:
            adat = sb.storage.from_("cl_aquapipe_tarolo").download(utvonal)
            return json.loads(adat.decode("utf-8"))
    except Exception:
        pass
    helyi = os.path.join("sos_felho_cache", utvonal.replace("/", "_"))
    if os.path.exists(helyi):
        try:
            return json.loads(open(helyi, "r", encoding="utf-8").read())
        except Exception:
            pass
    return [] if alap is None else alap

def _sb_put_json(utvonal, adat):
    raw = json.dumps(adat, ensure_ascii=False, indent=2).encode("utf-8")
    os.makedirs("sos_felho_cache", exist_ok=True)
    open(os.path.join("sos_felho_cache", utvonal.replace("/", "_")), "wb").write(raw)
    if sb:
        try:
            sb.storage.from_("cl_aquapipe_tarolo").upload(utvonal, raw, {"content-type": "application/json", "upsert": "true"})
        except Exception:
            try:
                sb.storage.from_("cl_aquapipe_tarolo").remove([utvonal])
                sb.storage.from_("cl_aquapipe_tarolo").upload(utvonal, raw, {"content-type": "application/json"})
            except Exception:
                pass

def _sb_get_bytes(utvonal):
    try:
        if sb and utvonal:
            return sb.storage.from_("cl_aquapipe_tarolo").download(utvonal)
    except Exception:
        pass
    return None

def _sb_put_bytes(utvonal, raw_bytes, mime="application/octet-stream"):
    if sb:
        try:
            sb.storage.from_("cl_aquapipe_tarolo").upload(utvonal, raw_bytes, {"content-type": mime, "upsert": "true"})
        except Exception:
            try:
                sb.storage.from_("cl_aquapipe_tarolo").remove([utvonal])
                sb.storage.from_("cl_aquapipe_tarolo").upload(utvonal, raw_bytes, {"content-type": mime})
            except Exception:
                pass

def _sb_del_files(utak):
    if sb and utak:
        try:
            sb.storage.from_("cl_aquapipe_tarolo").remove(utak)
        except Exception:
            pass

def _push_kuld(csatorna, cim, uzenet, link=""):
    if not csatorna or not csatorna.strip():
        return False
    try:
        url = "https://" + "ntfy.sh/" + csatorna.strip()
        req = urllib.request.Request(url, data=uzenet.encode("utf-8"), method="POST")
        req.add_header("Title", cim.encode("latin-1", "ignore").decode("latin-1"))
        req.add_header("Priority", "urgent")
        req.add_header("Tags", "rotating_light,wrench")
        if link and link.strip():
            req.add_header("Click", link.strip())
        urllib.request.urlopen(req, timeout=5)
        return True
    except Exception:
        return False

def _jelszo_hash(jelszo):
    return hashlib.sha256(("cl_aquapipe_salt_" + str(jelszo).strip()).encode("utf-8")).hexdigest()

def _kovetkezo_uf_kod(lista):
    max_szam = 0
    for u in lista:
        kod = str(u.get("ugyfelkod") or u.get("ugyfel_kod") or "").strip().upper()
        if kod.startswith("UF-"):
            try:
                sz = int(kod.split("-")[1])
                if sz > max_szam:
                    max_szam = sz
            except Exception:
                pass
    return f"UF-{max_szam + 1:04d}"

def _magyar_abc_kulcs(u):
    nev = str(u.get("nev", "")).strip().lower()
    csere = str.maketrans("áéíóöőúüű", "aeiooouuu")
    return (nev.translate(csere), nev)

def _torzs_es_fiok_ment(u_adat, jelszo_nyers=""):
    lista = km.ugyfelek_betolt(sb)
    if not isinstance(lista, list):
        lista = []
    tel_tiszta = "".join(c for c in str(u_adat.get("tel", "")) if c.isdigit())
    keresett_kod = str(u_adat.get("ugyfelkod") or "").strip().upper()
    talalat = None
    for x in lista:
        x_kod = str(x.get("ugyfelkod") or x.get("ugyfel_kod") or "").strip().upper()
        x_tel = "".join(c for c in str(x.get("telefon") or x.get("tel") or "") if c.isdigit())
        if (keresett_kod and x_kod == keresett_kod) or (len(tel_tiszta) >= 7 and x_tel == tel_tiszta):
            talalat = x
            break
    irsz = str(u_adat.get("irsz", "")).strip()
    varos = str(u_adat.get("varos", "")).strip()
    utca = str(u_adat.get("utca", "")).strip()
    teljes_cim = f"{irsz} {varos}, {utca}".strip(", ")
    if talalat:
        uf_kod = str(talalat.get("ugyfelkod") or talalat.get("ugyfel_kod") or _kovetkezo_uf_kod(lista))
        talalat.update({"ugyfelkod": uf_kod, "nev": str(u_adat.get("nev", "")).strip(), "irsz": irsz, "varos": varos, "utca": utca, "cim": teljes_cim, "telefon": str(u_adat.get("tel", "")).strip(), "email": str(u_adat.get("email", "")).strip(), "adoszam": str(u_adat.get("adoszam", "")).strip()})
    else:
        uf_kod = keresett_kod if keresett_kod.startswith("UF-") else _kovetkezo_uf_kod(lista)
        lista.append({"id": datetime.now().strftime("%Y%m%d%H%M%S"), "ugyfelkod": uf_kod, "nev": str(u_adat.get("nev", "")).strip(), "irsz": irsz, "varos": varos, "utca": utca, "cim": teljes_cim, "telefon": str(u_adat.get("tel", "")).strip(), "email": str(u_adat.get("email", "")).strip(), "adoszam": str(u_adat.get("adoszam", "")).strip()})
    lista.sort(key=_magyar_abc_kulcs)
    km.ugyfelek_ment_lista(sb, lista)

    fiokok = _sb_get_json("rendszer/ugyfel_fiokok.json", {})
    if not isinstance(fiokok, dict):
        fiokok = {}
    regi_f = fiokok.get(uf_kod, {})
    j_hash = _jelszo_hash(jelszo_nyers) if jelszo_nyers.strip() else regi_f.get("jelszo_hash", "")
    fiokok[uf_kod] = {"ugyfelkod": uf_kod, "nev": str(u_adat.get("nev", "")).strip(), "irsz": irsz, "varos": varos, "utca": utca, "tel": str(u_adat.get("tel", "")).strip(), "email": str(u_adat.get("email", "")).strip(), "adoszam": str(u_adat.get("adoszam", "")).strip(), "jelszo_hash": j_hash}
    _sb_put_json("rendszer/ugyfel_fiokok.json", fiokok)
    return uf_kod, j_hash

qp = st.query_params
stored_uk = str(qp.get("uk", "")).strip().upper()
stored_tk = str(qp.get("tk", "")).strip()

components.html("""
<script>
const p = new URLSearchParams(window.parent.location.search);
const uk = p.get('uk');
const tk = p.get('tk');
if (uk && tk) {
    localStorage.setItem('cl_aquapipe_uk', uk);
    localStorage.setItem('cl_aquapipe_tk', tk);
} else {
    const luk = localStorage.getItem('cl_aquapipe_uk');
    const ltk = localStorage.getItem('cl_aquapipe_tk');
    if (luk && ltk && !p.get('kijelentkezve')) {
        p.set('uk', luk);
        p.set('tk', ltk);
        window.parent.location.search = p.toString();
    }
}
</script>
""", height=0)

fiokok = _sb_get_json("rendszer/ugyfel_fiokok.json", {})
if not isinstance(fiokok, dict):
    fiokok = {}

if "ugyfel_profil" not in st.session_state:
    st.session_state["ugyfel_profil"] = {}
if "ugy_oldal" not in st.session_state:
    st.session_state["ugy_oldal"] = "fooldal"

if stored_uk and stored_tk and not st.session_state["ugyfel_profil"]:
    f_adat = fiokok.get(stored_uk)
    if f_adat and f_adat.get("jelszo_hash") == stored_tk:
        st.session_state["ugyfel_profil"] = f_adat

prof = km.profil_betolt(sb)
st.markdown(f"<div class='kartya' style='text-align:center;'><h2 style='color:#D4AF37;margin:0;'>🚨 {prof.get('cegnev', 'CL-AquaPipe')} — SOS Ügyfélportál</h2></div>", unsafe_allow_html=True)

aktiv_f = st.session_state.get("ugyfel_profil", {})

# 1. TELEPITES UTANI ELSO BELEPES / REGISZTRACIO
if not aktiv_f:
    st.subheader("👋 Üdvözöljük! Első belépés és Adatmentés")
    st.info("Adja meg adatait és egy belépési jelszót egyszer — az eszköz elmenti, így legközelebb már közvetlenül a kárbejelentő nyílik meg!")
    t_uj, t_belepes = st.tabs(["🆕 Új ügyfél regisztráció", "🔓 Belépés meglévő Ügyfélkóddal"])
    with t_uj:
        c1, c2 = st.columns(2)
        r_nev = c1.text_input("Teljes név / Cégnév *:", key="reg_nev")
        r_tel = c2.text_input("Telefonszám *:", key="reg_tel")
        c3, c4, c5 = st.columns([1, 1.5, 2.5])
        r_irsz = c3.text_input("Irányítószám *:", key="reg_irsz")
        r_varos = c4.text_input("Város *:", key="reg_varos")
        r_utca = c5.text_input("Utca, házszám *:", key="reg_utca")
        c6, c7 = st.columns(2)
        r_email = c6.text_input("E-mail cím:", key="reg_email")
        r_ado = c7.text_input("Adószám (opcionális):", key="reg_ado")
        r_jel = st.text_input("🔒 Belépési jelszó választása *:", type="password", key="reg_pw")
        if st.button("✅ Adatok mentése és Belépés", type="primary", use_container_width=True, key="btn_reg_ment"):
            if not r_nev.strip() or not r_tel.strip() or not r_varos.strip() or not r_utca.strip() or not r_jel.strip():
                st.error("⚠️ Kérjük, töltse ki az összes csillagozott (*) mezőt és adjon meg egy jelszót!")
            else:
                u_uj = {"nev": r_nev.strip(), "tel": r_tel.strip(), "irsz": r_irsz.strip(), "varos": r_varos.strip(), "utca": r_utca.strip(), "email": r_email.strip(), "adoszam": r_ado.strip()}
                uf_kod, j_h = _torzs_es_fiok_ment(u_uj, r_jel)
                u_uj["ugyfelkod"] = uf_kod
                u_uj["jelszo_hash"] = j_h
                st.session_state["ugyfel_profil"] = u_uj
                st.query_params["uk"] = uf_kod
                st.query_params["tk"] = j_h
                cf = _sb_get_json("rendszer/sos_ertesites_config.json", {"ugyfel_app_url": ""})
                _push_kuld(f"cl_aquapipe_ugyfel_{uf_kod}", f"CL-AquaPipe Ügyfélkódod: {uf_kod}", f"Sikeres regisztráció! Ügyfélkódod: {uf_kod}. Adataidat elmentettük.", cf.get("ugyfel_app_url", ""))
                st.rerun()
    with t_belepes:
        in_k = st.text_input("Ügyfélkód (pl. UF-0001):", key="in_uk_b").strip().upper()
        in_j = st.text_input("Jelszó:", type="password", key="in_pw_b")
        if st.button("🔓 Belépés az eszközre", type="primary", use_container_width=True, key="btn_in_b"):
            ft = fiokok.get(in_k)
            if ft and ft.get("jelszo_hash") == _jelszo_hash(in_j):
                st.session_state["ugyfel_profil"] = ft
                st.query_params["uk"] = in_k
                st.query_params["tk"] = ft["jelszo_hash"]
                st.rerun()
            else:
                st.error("⚠️ Hibás ügyfélkód vagy jelszó!")
    st.stop()

# ESZKOZENGEDELYEK (Kamera, Galeria, Ertesitesek)
components.html("""
<script>
if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia && !sessionStorage.getItem('cam_asked')) {
    sessionStorage.setItem('cam_asked', '1');
    navigator.mediaDevices.getUserMedia({ video: true }).then(s => s.getTracks().forEach(t => t.stop())).catch(() => {});
}
if ('Notification' in window && Notification.permission === 'default') {
    Notification.requestPermission();
}
</script>
""", height=0)

# 2. KEZDOLAP: KIZAROLAG A KET KERT CSEMPE
if st.session_state["ugy_oldal"] == "fooldal":
    st.caption(f"👤 **{aktiv_f.get('nev')}** | Ügyfélkód: **`{aktiv_f.get('ugyfelkod')}`** | {aktiv_f.get('irsz')} {aktiv_f.get('varos')}, {aktiv_f.get('utca')}")
    if st.button("🚨 SOS Kárbejelentő", type="primary", use_container_width=True, key="csempe_sos_kar"):
        most = datetime.now().strftime("%Y.%m.%d. %H:%M")
        st.session_state["ugy_su"] = {
            "lepes": 0, "rogzitett_oldalak": {0, 1, 2, 3, 4},
            "bejelentes": most, "kierkezes": most, "ingatlan": "Családi ház",
            "ugyfel": {"ugyfelkod": aktiv_f.get("ugyfelkod", ""), "nev": aktiv_f.get("nev", ""), "irsz": aktiv_f.get("irsz", ""), "varos": aktiv_f.get("varos", ""), "utca": aktiv_f.get("utca", ""), "tel": aktiv_f.get("tel", ""), "email": aktiv_f.get("email", ""), "adoszam": aktiv_f.get("adoszam", "")},
            "ugyfel_extra": {}, "hibak": {}, "tetelek": [], "fizetes": "Helyszíni egyeztetés szerint", "megjegyzes": "", "fotok": []
        }
        st.session_state["ugy_oldal"] = "sos_varazslo"
        st.rerun()
    if st.button("📂 Korábbi dokumentumok", type="secondary", use_container_width=True, key="csempe_korabbi_dok"):
        st.session_state["ugy_oldal"] = "korabbi_dok"
        st.rerun()
    st.stop()

# 3. NEZET: 1:1 SOS VARAZSLO (Pontosan a kozponti program varazsloja)
if st.session_state["ugy_oldal"] == "sos_varazslo":
    if st.button("⬅️ Vissza a Kezdőlapra", use_container_width=True, key="vissza_var"):
        st.session_state["ugy_oldal"] = "fooldal"
        st.rerun()
    su = st.session_state["ugy_su"]
    sbv.render_sos_lepesek_1_4(su, sb, km)
    st.markdown("---")
    st.subheader("📷 Élő Kamera Fotó (helyszíni felvétel)")
    cam_f = st.camera_input("Készíts élő fotót a kamerával:", key="var_cam_in")
    if cam_f is not None and st.button("➕ Kamera fotó csatolása a munkalaphoz", use_container_width=True, key="add_cam_btn"):
        su.setdefault("fotok", []).append({"nev": f"Kamera_{datetime.now().strftime('%H%M%S')}.jpg", "bytes": cam_f.getvalue()})
        st.success("✅ Kamera fotó csatolva a munkalaphoz!")

    if st.button("🚨 SOS MUNKALAP VÉGLEGESÍTÉSE ÉS KÜLDÉSE A KÖZPONTBA", type="primary", use_container_width=True, key="kuldes_var_veg"):
        with st.spinner("Hivatalos SOS Munkalap PDF készítése és küldése..."):
            bej_ido = su.get("bejelentes") or datetime.now().strftime("%Y.%m.%d. %H:%M")
            ma_str = datetime.now().strftime("%Y.%m.%d.")
            bid = datetime.now().strftime("%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:4]
            ukod = aktiv_f.get("ugyfelkod", "")
            alapdij = int(prof.get("sos_alapdij", 25000))
            if not su.get("tetelek"):
                su["tetelek"] = [{"Megnevezés": "SOS sürgősségi kiszállás és hibaelhárítás", "Mennyiség": 1, "Egység": "alkalom", "Egységár": alapdij, "Összesen": alapdij}]
            ssz_elo = f"SOS-{ukod}-{datetime.now().strftime('%H%M%S')}"
            cs_adat = sbv.osszeallit_sos_cs_adat(su, prof, ssz_elo, ma_str, km, dok)
            pdf_bytes = None
            for d_elem in cs_adat.get("dokumentumok", []):
                if d_elem.get("bytes"):
                    pdf_bytes = d_elem["bytes"]
                    break
            if not pdf_bytes and hasattr(dok, "sos_munkalap_pdf"):
                pdf_bytes = dok.sos_munkalap_pdf(prof, ssz_elo, ma_str, bej_ido, bej_ido, su.get("ingatlan", "Családi ház"), su["ugyfel"], su.get("hibak", {}), su["tetelek"], su.get("fizetes", ""), su.get("megjegyzes", ""), su.get("fotok", []))

            fotok_tar = []
            for idx_f, fk in enumerate(su.get("fotok", [])):
                fb = fk.get("bytes")
                if fb:
                    ut_f = f"sos_bejovo/{bid}/foto_{idx_f+1}.jpg"
                    _sb_put_bytes(ut_f, fb, "image/jpeg")
                    fotok_tar.append({"nev": fk.get("nev", f"Fotó {idx_f+1}"), "utvonal": ut_f})

            al_ut = ""
            if os.path.exists("ugyfel_alairas_akt.png"):
                al_b = open("ugyfel_alairas_akt.png", "rb").read()
                al_ut = f"sos_bejovo/{bid}/alairas.png"
                _sb_put_bytes(al_ut, al_b, "image/png")

            pdf_ut = ""
            if pdf_bytes:
                pdf_ut = f"sos_bejovo/{bid}/SOS_Munkalap_{ukod}.pdf"
                _sb_put_bytes(pdf_ut, pdf_bytes, "application/pdf")

            csomag = {"bejovo_id": bid, "bejelentes": bej_ido, "ingatlan": su.get("ingatlan", "Családi ház"), "ugyfel": su["ugyfel"], "hibak": su.get("hibak", {}), "megjegyzes": su.get("megjegyzes", ""), "fotok": fotok_tar, "alairas_utvonal": al_ut, "pdf_utvonal": pdf_ut, "olvasva": False, "iktatva": False}
            _sb_put_json(f"sos_bejovo/{bid}/adatcsomag.json", csomag)

            idx = _sb_get_json("rendszer/sos_bejovo_index.json", [])
            if not isinstance(idx, list):
                idx = []
            idx.insert(0, {"bejovo_id": bid, "ugyfel_kod": ukod, "nev": aktiv_f.get("nev", ""), "cim": f"{aktiv_f.get('irsz')} {aktiv_f.get('varos')}, {aktiv_f.get('utca')}", "bejelentes": bej_ido, "olvasva": False, "iktatva": False, "torzs_szinkronizalt": True})
            _sb_put_json("rendszer/sos_bejovo_index.json", idx)

            cf = _sb_get_json("rendszer/sos_ertesites_config.json", {"ntfy_csatorna": "cl_aquapipe_sos_kozpont_2026", "kozpont_app_url": ""})
            kp_url = cf.get("kozpont_app_url", "").strip()
            if kp_url:
                sep = "&" if "?" in kp_url else "?"
                kp_url = f"{kp_url}{sep}sos_ert=1&sos_id={bid}"
            _push_kuld(cf.get("ntfy_csatorna", "cl_aquapipe_sos_kozpont_2026"), f"ÚJ SOS: {aktiv_f.get('nev')} ({ukod})", f"{aktiv_f.get('varos')}, {aktiv_f.get('utca')} | {su.get('megjegyzes', '')[:80]}", kp_url)
            st.session_state["ugy_oldal"] = "korabbi_dok"
            st.rerun()
    st.stop()

# 4. NEZET: KORABBI DOKUMENTUMOK (PDF oldalnezettel, Mentes eszkozre, Chat ablakkal es Torlessel)
if st.session_state["ugy_oldal"] == "korabbi_dok":
    st.subheader("📂 Korábbi dokumentumok és Kárbejelentők")
    if st.button("⬅️ Vissza a Kezdőlapra", use_container_width=True, key="vissza_kdok"):
        st.session_state["ugy_oldal"] = "fooldal"
        st.rerun()

    idx = _sb_get_json("rendszer/sos_bejovo_index.json", [])
    sajat_lista = [x for x in (idx if isinstance(idx, list) else []) if str(x.get("ugyfel_kod", "")).upper() == str(aktiv_f.get("ugyfelkod", "")).upper()]
    if not sajat_lista:
        st.info("📭 Még nincs elmentett korábbi kárbejelentője.")
        st.stop()

    for sor in sajat_lista:
        bid = sor.get("bejovo_id")
        csomag = _sb_get_json(f"sos_bejovo/{bid}/adatcsomag.json", None)
        if not csomag:
            continue
        with st.expander(f"📄 SOS Munkalap — {csomag.get('bejelentes', '')} ({csomag.get('ingatlan', '')})", expanded=True):
            if csomag.get("megjegyzes"):
                st.write(f"**Leírás:** {csomag.get('megjegyzes')}")
            pb = _sb_get_bytes(csomag.get("pdf_utvonal", "")) if csomag.get("pdf_utvonal") else None

            g1, g2, g3 = st.columns(3)
            if g1.button("👁️ PDF oldalnézet", use_container_width=True, key=f"prev_{bid}"):
                st.session_state[f"show_pdf_{bid}"] = not st.session_state.get(f"show_pdf_{bid}", False)
            if pb:
                g2.download_button("💾 Mentés eszközre", data=pb, file_name=f"SOS_Munkalap_{bid}.pdf", mime="application/pdf", use_container_width=True, key=f"save_{bid}")
            if g3.button("🗑️ Törlés", use_container_width=True, key=f"del_{bid}"):
                torl = [f"sos_bejovo/{bid}/adatcsomag.json", f"sos_bejovo/{bid}/chat.json"]
                if csomag.get("pdf_utvonal"): torl.append(csomag["pdf_utvonal"])
                if csomag.get("alairas_utvonal"): torl.append(csomag["alairas_utvonal"])
                for fk in csomag.get("fotok", []):
                    if fk.get("utvonal"): torl.append(fk["utvonal"])
                _sb_del_files(torl)
                idx = [x for x in idx if x.get("bejovo_id") != bid]
                _sb_put_json("rendszer/sos_bejovo_index.json", idx)
                st.rerun()

            if st.session_state.get(f"show_pdf_{bid}") and pb:
                b64_pdf = base64.b64encode(pb).decode("ascii")
                components.html(f'<iframe src="data:application/pdf;base64,{b64_pdf}" width="100%" height="520" style="border:2px solid #D4AF37;border-radius:8px;"></iframe>', height=530)

            st.markdown("**💬 Párbeszéd / Élő Chat a szerelővel:**")
            chat_lista = _sb_get_json(f"sos_bejovo/{bid}/chat.json", [])
            for m in (chat_lista if isinstance(chat_lista, list) else []):
                if m.get("kuldo") == "szerelo":
                    st.info(f"🔧 **CL-AquaPipe Szerelő ({m.get('ido', '')}):** {m.get('szoveg', '')}")
                else:
                    st.warning(f"👤 **Ön ({m.get('ido', '')}):** {m.get('szoveg', '')}")
            c_in, c_snd = st.columns([3, 1])
            uj_u = c_in.text_input("Üzenet írása...", key=f"uch_{bid}", label_visibility="collapsed")
            if c_snd.button("📤 Küldés", use_container_width=True, key=f"usnd_{bid}") and uj_u.strip():
                chat_lista.append({"kuldo": "ugyfel", "ido": datetime.now().strftime("%H:%M"), "szoveg": uj_u.strip()})
                _sb_put_json(f"sos_bejovo/{bid}/chat.json", chat_lista)
                cf = _sb_get_json("rendszer/sos_ertesites_config.json", {"ntfy_csatorna": "cl_aquapipe_sos_kozpont_2026", "kozpont_app_url": ""})
                kp_url = cf.get("kozpont_app_url", "").strip()
                if kp_url:
                    sep = "&" if "?" in kp_url else "?"
                    kp_url = f"{kp_url}{sep}sos_ert=1&sos_id={bid}"
                _push_kuld(cf.get("ntfy_csatorna", "cl_aquapipe_sos_kozpont_2026"), f"Ügyfél üzenet ({aktiv_f.get('nev')})", uj_u.strip(), kp_url)
                st.rerun()
