import os, io, json, uuid, base64, hashlib, urllib.request
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
import kozos_motor as km
import dokumentumok as dok

st.set_page_config(page_title="CL-AquaPipe SOS Ügyfél Bejelentő", page_icon="🚨", layout="centered")

st.markdown("""
<style>
.stApp { background-color: #0B2545; color: #FFFFFF; }
h1, h2, h3, label, p, span, div { color: #FFFFFF; }
.stTextInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] > div {
    background-color: #FFFFFF !important; color: #0B2545 !important; border: 2px solid #D4AF37 !important; border-radius: 8px !important;
}
.stButton button[kind="primary"] {
    background: linear-gradient(135deg, #D32F2F, #B71C1C) !important; color: #FFFFFF !important; border: 2px solid #FFD54F !important; font-weight: 800 !important; border-radius: 10px !important;
}
.kartya { background: #13315C; border: 2px solid #D4AF37; border-radius: 12px; padding: 14px; margin-bottom: 12px; }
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
        talalat.update({
            "ugyfelkod": uf_kod, "nev": str(u_adat.get("nev", "")).strip(),
            "irsz": irsz, "varos": varos, "utca": utca, "cim": teljes_cim,
            "telefon": str(u_adat.get("tel", "")).strip(),
            "email": str(u_adat.get("email", "")).strip(),
            "adoszam": str(u_adat.get("adoszam", "")).strip()
        })
    else:
        uf_kod = keresett_kod if keresett_kod.startswith("UF-") else _kovetkezo_uf_kod(lista)
        lista.append({
            "id": datetime.now().strftime("%Y%m%d%H%M%S"), "ugyfelkod": uf_kod,
            "nev": str(u_adat.get("nev", "")).strip(), "irsz": irsz, "varos": varos, "utca": utca,
            "cim": teljes_cim, "telefon": str(u_adat.get("tel", "")).strip(),
            "email": str(u_adat.get("email", "")).strip(), "adoszam": str(u_adat.get("adoszam", "")).strip()
        })
    lista.sort(key=_magyar_abc_kulcs)
    km.ugyfelek_ment_lista(sb, lista)

    fiokok = _sb_get_json("rendszer/ugyfel_fiokok.json", {})
    if not isinstance(fiokok, dict):
        fiokok = {}
    regi_f = fiokok.get(uf_kod, {})
    j_hash = _jelszo_hash(jelszo_nyers) if jelszo_nyers.strip() else regi_f.get("jelszo_hash", "")
    fiokok[uf_kod] = {
        "ugyfelkod": uf_kod, "nev": str(u_adat.get("nev", "")).strip(),
        "irsz": irsz, "varos": varos, "utca": utca,
        "tel": str(u_adat.get("tel", "")).strip(), "email": str(u_adat.get("email", "")).strip(),
        "adoszam": str(u_adat.get("adoszam", "")).strip(), "jelszo_hash": j_hash
    }
    _sb_put_json("rendszer/ugyfel_fiokok.json", fiokok)
    return uf_kod

def _general_sos_pdf_ugyfel(u_adat, bej_ido, ingatlan, hibak_dict, megjegyzes, fotok_lista, alairas_bytes):
    prof = km.profil_betolt(sb)
    alapdij = int(prof.get("sos_alapdij", 25000))
    if alairas_bytes:
        try:
            open("ugyfel_alairas_akt.png", "wb").write(alairas_bytes)
        except Exception:
            pass
    tetelek = [{"Megnevezés": "SOS sürgősségi kiszállás és hibaelhárítás (Ügyfél bejelentés)", "Mennyiség": 1, "Egység": "alkalom", "Egységár": alapdij, "Összesen": alapdij}]
    ssz = f"SOS-UB-{datetime.now().strftime('%Y%m%d-%H%M')}"
    ma_str = datetime.now().strftime("%Y.%m.%d.")
    if hasattr(dok, "sos_munkalap_pdf"):
        return dok.sos_munkalap_pdf(prof, ssz, ma_str, bej_ido, bej_ido, ingatlan, u_adat, hibak_dict, tetelek, "Helyszíni egyeztetés szerint", megjegyzes, fotok_lista)
    return None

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

if stored_uk and stored_tk and not st.session_state["ugyfel_profil"]:
    f_adat = fiokok.get(stored_uk)
    if f_adat and f_adat.get("jelszo_hash") == stored_tk:
        st.session_state["ugyfel_profil"] = f_adat

prof = km.profil_betolt(sb)
st.markdown(f"<div class='kartya' style='text-align:center;'><h2 style='color:#D4AF37;margin:0;'>🚨 {prof.get('cegnev', 'CL-AquaPipe')} — SOS Gyorsszolgálat</h2><p style='margin:4px 0 0 0;'>Azonnali hibabejelentés, helyszíni fotó és hivatalos SOS munkalap</p></div>", unsafe_allow_html=True)

aktiv_f = st.session_state.get("ugyfel_profil", {})

with st.expander("🔐 Ügyfélfiók Belépés / Másik eszközről történő betöltés", expanded=(not bool(aktiv_f))):
    if aktiv_f:
        st.success(f"✅ Bejelentkezve: **{aktiv_f.get('nev')}** | Ügyfélkód: **`{aktiv_f.get('ugyfelkod')}`** (Eszközön elmentve)")
        if st.button("🚪 Kijelentkezés erről az eszközről", key="btn_logout_ugy"):
            st.session_state["ugyfel_profil"] = {}
            components.html("<script>localStorage.removeItem('cl_aquapipe_uk');localStorage.removeItem('cl_aquapipe_tk');</script>", height=0)
            st.query_params.clear()
            st.query_params["kijelentkezve"] = "1"
            st.rerun()
    else:
        st.caption("Ha már van Ügyfélkódod és jelszavad, lépj be vele — új ügyfélként csak töltsd ki az űrlapot lent, és automatikusan elkészítjük a fiókodat!")
        lc1, lc2 = st.columns(2)
        in_kod = lc1.text_input("Ügyfélkód (pl. UF-0001):", key="login_uk").strip().upper()
        in_jel = lc2.text_input("Jelszó:", type="password", key="login_pw")
        if st.button("🔓 Adatok betöltése", type="primary", use_container_width=True, key="btn_login_ugy"):
            f_tal = fiokok.get(in_kod)
            if f_tal and f_tal.get("jelszo_hash") == _jelszo_hash(in_jel):
                st.session_state["ugyfel_profil"] = f_tal
                st.query_params["uk"] = in_kod
                st.query_params["tk"] = f_tal["jelszo_hash"]
                st.rerun()
            else:
                st.error("⚠️ Hibás ügyfélkód vagy jelszó!")

st.subheader("1. Ügyfél adatai és Helyszín")
c1, c2 = st.columns(2)
nev = c1.text_input("Teljes név / Cégnév *:", value=aktiv_f.get("nev", ""))
tel = c2.text_input("Telefonszám *:", value=aktiv_f.get("tel", ""))
c3, c4, c5 = st.columns([1, 1.5, 2.5])
irsz = c3.text_input("Irányítószám *:", value=aktiv_f.get("irsz", ""))
varos = c4.text_input("Város *:", value=aktiv_f.get("varos", ""))
utca = c5.text_input("Utca, házszám *:", value=aktiv_f.get("utca", ""))
c6, c7 = st.columns(2)
email = c6.text_input("E-mail cím:", value=aktiv_f.get("email", ""))
adoszam = c7.text_input("Adószám (cég esetén):", value=aktiv_f.get("adoszam", ""))

jelszo_uj = ""
if not aktiv_f:
    jelszo_uj = st.text_input("🔒 Fiók jelszó megadása (hogy legközelebb ne kelljen újra beírnod az adataidat) *:", type="password")

st.subheader("2. Hiba típusa és leírása")
opciok_adat = _sb_get_json("rendszer/sos_opciok_szinkron.json", {})
ing_lista = opciok_adat.get("ingatlan", ["Családi ház", "Társasházi lakás", "Üzlethelyiség / Iroda", "Ipari létesítmény"])
ingatlan = st.selectbox("Ingatlan típusa:", ing_lista)

hibak_val = {}
col_h1, col_h2 = st.columns(2)
hibak_val["vizszereles"] = col_h1.checkbox("💧 Vízszerelés / Csőtörés", value=True)
hibak_val["dugulaselharitas"] = col_h2.checkbox("🚽 Duguláselhárítás", value=False)
hibak_val["karmentesites"] = col_h1.checkbox("🧹 Kármentesítés / Vízszivattyúzás", value=False)
hibak_val["nyomasproba_ok"] = col_h2.checkbox("🔍 Nyomáspróba / Hibahely-keresés", value=False)

for kat_nev, elemek in opciok_adat.items():
    if kat_nev != "ingatlan" and isinstance(elemek, list) and elemek:
        val_extra = st.multiselect(f"{kat_nev.capitalize()}:", elemek, key=f"extra_{kat_nev}")
        for ve in val_extra:
            hibak_val[ve] = True

megjegyzes = st.text_area("Részletes hibaleírás (mi történt, hol folyik a víz, mióta áll fenn?):", height=100)

st.subheader("3. Helyszíni fotó (Kamera vagy Galéria)")
ft1, ft2 = st.tabs(["📷 Élő Kamera (Azonnali fotó)", "🖼️ Galéria / Fájl feltöltése"])
kamera_kep = ft1.camera_input("Készíts fotót a hibáról a telefon kamerájával:")
feltoltott_kepek = ft2.file_uploader("Vagy válassz fotókat a telefonodról:", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)

st.subheader("4. Ügyfél digitális aláírása")
alairas_bytes = None
try:
    from streamlit_drawable_canvas import st_canvas
    vaszon = st_canvas(fill_color="rgba(255,255,255,0)", stroke_width=3, stroke_color="#0B2545", background_color="#FFFFFF", height=140, width=340, drawing_mode="freedraw", key="ugyfel_vaszon")
    if vaszon.image_data is not None:
        img_al = Image.fromarray(vaszon.image_data.astype("uint8"), "RGBA")
        if img_al.getextrema()[3][1] > 0:
            buf_al = io.BytesIO()
            img_al.save(buf_al, format="PNG")
            alairas_bytes = buf_al.getvalue()
except Exception:
    al_up = st.file_uploader("Aláírás képfájl feltöltése (opcionális):", type=["png", "jpg"])
    if al_up:
        alairas_bytes = al_up.read()

if st.button("🚨 SOS BEJELENTÉS ÉS MUNKALAP KÜLDÉSE MOST", type="primary", use_container_width=True):
    if not nev.strip() or not tel.strip() or not varos.strip() or not utca.strip():
        st.error("⚠️ Kérjük, add meg a neved, telefonszámod és a pontos címed!")
    elif not aktiv_f and not jelszo_uj.strip():
        st.error("⚠️ Kérjük, adj meg egy jelszót a fiókodhoz, hogy legközelebb automatikusan betöltődjenek az adataid!")
    else:
        with st.spinner("SOS Munkalap generálása és küldése a központba..."):
            bej_ido = datetime.now().strftime("%Y.%m.%d. %H:%M")
            bid = datetime.now().strftime("%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:4]
            u_adat = {"ugyfelkod": aktiv_f.get("ugyfelkod", ""), "nev": nev.strip(), "irsz": irsz.strip(), "varos": varos.strip(), "utca": utca.strip(), "tel": tel.strip(), "email": email.strip(), "adoszam": adoszam.strip()}
            uj_uf_kod = _torzs_es_fiok_ment(u_adat, jelszo_uj)
            u_adat["ugyfelkod"] = uj_uf_kod

            fotok_obj, fotok_tar = [], []
            if kamera_kep is not None:
                kb = kamera_kep.getvalue()
                ut_k = f"sos_bejovo/{bid}/foto_kamera.jpg"
                _sb_put_bytes(ut_k, kb, "image/jpeg")
                fotok_obj.append({"nev": "Kamera fotó", "bytes": kb})
                fotok_tar.append({"nev": "Kamera fotó", "utvonal": ut_k})
            for idx_f, fk in enumerate(feltoltott_kepek or []):
                fb = fk.read()
                ut_f = f"sos_bejovo/{bid}/foto_{idx_f+1}.jpg"
                _sb_put_bytes(ut_f, fb, "image/jpeg")
                fotok_obj.append({"nev": fk.name, "bytes": fb})
                fotok_tar.append({"nev": fk.name, "utvonal": ut_f})

            al_ut = ""
            if alairas_bytes:
                al_ut = f"sos_bejovo/{bid}/alairas.png"
                _sb_put_bytes(al_ut, alairas_bytes, "image/png")

            pdf_bytes = _general_sos_pdf_ugyfel(u_adat, bej_ido, ingatlan, hibak_val, megjegyzes.strip(), fotok_obj, alairas_bytes)
            pdf_ut = ""
            if pdf_bytes:
                pdf_ut = f"sos_bejovo/{bid}/SOS_Munkalap_{uj_uf_kod}.pdf"
                _sb_put_bytes(pdf_ut, pdf_bytes, "application/pdf")
                st.session_state["utolso_sos_pdf"] = pdf_bytes
                st.session_state["utolso_sos_pdf_nev"] = f"SOS_Munkalap_{uj_uf_kod}_{bid}.pdf"

            csomag = {"bejovo_id": bid, "bejelentes": bej_ido, "ingatlan": ingatlan, "ugyfel": u_adat, "hibak": hibak_val, "megjegyzes": megjegyzes.strip(), "fotok": fotok_tar, "alairas_utvonal": al_ut, "pdf_utvonal": pdf_ut, "olvasva": False, "iktatva": False}
            _sb_put_json(f"sos_bejovo/{bid}/adatcsomag.json", csomag)

            idx = _sb_get_json("rendszer/sos_bejovo_index.json", [])
            if not isinstance(idx, list):
                idx = []
            idx.insert(0, {"bejovo_id": bid, "ugyfel_kod": uj_uf_kod, "nev": nev.strip(), "cim": f"{irsz} {varos}, {utca}".strip(", "), "bejelentes": bej_ido, "olvasva": False, "iktatva": False, "torzs_szinkronizalt": True})
            _sb_put_json("rendszer/sos_bejovo_index.json", idx)

            cf = _sb_get_json("rendszer/sos_ertesites_config.json", {"ntfy_csatorna": "cl_aquapipe_sos_kozpont_2026", "kozpont_app_url": "", "ugyfel_app_url": ""})
            kp_url = cf.get("kozpont_app_url", "").strip()
            if kp_url:
                sep = "&" if "?" in kp_url else "?"
                kp_url = f"{kp_url}{sep}sos_ert=1&sos_id={bid}"
            _push_kuld(cf.get("ntfy_csatorna", "cl_aquapipe_sos_kozpont_2026"), f"ÚJ SOS: {nev.strip()} ({uj_uf_kod})", f"{irsz} {varos}, {utca} | Tel: {tel} | {megjegyzes[:80]}", kp_url)

            ugy_link = cf.get("ugyfel_app_url", "").strip()
            _push_kuld(f"cl_aquapipe_ugyfel_{bid}", f"CL-AquaPipe Ügyfélkódod: {uj_uf_kod}", f"Sikeres rögzítés! Ügyfélkódod: {uj_uf_kod}. Adataidat elmentettük az eszközödön.", ugy_link)

            fiokok_friss = _sb_get_json("rendszer/ugyfel_fiokok.json", {})
            st.session_state["ugyfel_profil"] = fiokok_friss.get(uj_uf_kod, u_adat)
            st.session_state["aktiv_bejovo_id"] = bid
            if fiokok_friss.get(uj_uf_kod, {}).get("jelszo_hash"):
                st.query_params["uk"] = uj_uf_kod
                st.query_params["tk"] = fiokok_friss[uj_uf_kod]["jelszo_hash"]
            st.success(f"✅ Sikeres SOS bejelentés! Ügyfélkódod: **{uj_uf_kod}** (elmentve az eszközödön és a törzsadatbázisban).")

if st.session_state.get("utolso_sos_pdf"):
    st.download_button("📥 Elkészült Hivatalos SOS Munkalap PDF letöltése / mentése", data=st.session_state["utolso_sos_pdf"], file_name=st.session_state.get("utolso_sos_pdf_nev", "SOS_Munkalap.pdf"), mime="application/pdf", type="primary", use_container_width=True)

akt_bid = st.session_state.get("aktiv_bejovo_id") or str(st.query_params.get("bejovo_id", "")).strip()
if akt_bid:
    st.markdown("---")
    st.subheader("💬 Élő kapcsolat a szerelővel")
    chat_lista = _sb_get_json(f"sos_bejovo/{akt_bid}/chat.json", [])
    if not isinstance(chat_lista, list):
        chat_lista = []
    for m in chat_lista:
        if m.get("kuldo") == "szerelo":
            st.info(f"🔧 **CL-AquaPipe Szerelő ({m.get('ido', '')}):** {m.get('szoveg', '')}")
        else:
            st.warning(f"👤 **Te ({m.get('ido', '')}):** {m.get('szoveg', '')}")
    uc1, uc2 = st.columns([3, 1])
    u_uz = uc1.text_input("Üzenet a szerelőnek:", key="ugy_chat_in", label_visibility="collapsed")
    if uc2.button("📤 Küldés", use_container_width=True, key="ugy_chat_send") and u_uz.strip():
        chat_lista.append({"kuldo": "ugyfel", "ido": datetime.now().strftime("%H:%M"), "szoveg": u_uz.strip()})
        _sb_put_json(f"sos_bejovo/{akt_bid}/chat.json", chat_lista)
        cf = _sb_get_json("rendszer/sos_ertesites_config.json", {"ntfy_csatorna": "cl_aquapipe_sos_kozpont_2026", "kozpont_app_url": ""})
        kp_url = cf.get("kozpont_app_url", "").strip()
        if kp_url:
            sep = "&" if "?" in kp_url else "?"
            kp_url = f"{kp_url}{sep}sos_ert=1&sos_id={akt_bid}"
        _push_kuld(cf.get("ntfy_csatorna", "cl_aquapipe_sos_kozpont_2026"), f"Ügyfél üzenet ({nev or 'SOS'})", u_uz.strip(), kp_url)
        st.rerun()
