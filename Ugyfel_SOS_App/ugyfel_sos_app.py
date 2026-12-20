import os, json, time, uuid, random, base64, urllib.request, urllib.parse
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components
import kozos_motor as km
import dokumentumok as dok
import sos_bovites as sbov

st.set_page_config(page_title="CL-AquaPipe SOS Gyorsszerviz", page_icon="🚨", layout="wide", initial_sidebar_state="collapsed")
sb = km.get_sb()
_bg_css = ""
if os.path.exists("logo.png"):
    _bg_b64 = base64.b64encode(open("logo.png", "rb").read()).decode("ascii")
    _bg_css = f'background-image: linear-gradient(rgba(11, 37, 69, 0.78), rgba(11, 37, 69, 0.85)), url("data:image/png;base64,{_bg_b64}") !important; background-size: contain !important; background-position: center center !important; background-repeat: no-repeat !important; background-attachment: fixed !important;'

st.markdown(f"""<style>
header, footer, #MainMenu, [data-testid="stToolbar"] {{ display: none !important; }}
.stApp {{ background-color: #0B2545 !important; {_bg_css} color: #FFFFFF !important; }}
.kartya-doboz {{ background: rgba(11, 37, 69, 0.90) !important; border: 2px solid #D4AF37 !important; border-radius: 14px !important; padding: 16px !important; margin-bottom: 12px !important; }}
label, label p, [data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p, div[data-testid="stCheckbox"] label, div[data-testid="stCheckbox"] label p, div[data-testid="stExpander"] summary, div[data-testid="stExpander"] summary p {{ color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }}
.stButton > button {{ background-color: #FFFFFF !important; color: #0B2545 !important; -webkit-text-fill-color: #0B2545 !important; border: 2px solid #D4AF37 !important; border-radius: 12px !important; font-weight: 800 !important; }}
.stButton > button[kind="primary"] {{ background-color: #D4AF37 !important; color: #0B2545 !important; }}
input, textarea, select {{ background-color: #FFFFFF !important; color: #0B2545 !important; -webkit-text-fill-color: #0B2545 !important; }}
.chat-sor-ugyfel {{ display: flex; justify-content: flex-end; margin: 8px 0; }}
.chat-bub-ugyfel {{ background: #D4AF37; color: #0B2545; padding: 10px 14px; border-radius: 16px 16px 2px 16px; max-width: 78%; font-weight: 600; }}
.chat-sor-mester {{ display: flex; justify-content: flex-start; margin: 8px 0; }}
.chat-bub-mester {{ background: #FFFFFF; color: #0B2545; border: 2px solid #D4AF37; padding: 10px 14px; border-radius: 16px 16px 16px 2px; max-width: 78%; font-weight: 600; }}
.chat-ido {{ font-size: 11px; opacity: 0.75; margin-top: 4px; display: block; }}
</style>""", unsafe_allow_html=True)

def _sb_get_json(utv, alap=None):
    try:
        b = sb.storage.from_(km.BUCKET_NEV).download(utv)
        if b:
            return json.loads(b.decode("utf-8"))
    except Exception:
        pass
    return alap

def _sb_put_bytes(utv, raw, mime):
    try:
        sb.storage.from_(km.BUCKET_NEV).upload(utv, raw, {"content-type": mime, "x-upsert": "true"})
    except Exception:
        req = urllib.request.Request(f"{sb.supabase_url}/storage/v1/object/{km.BUCKET_NEV}/{utv}", data=raw, method="POST")
        req.add_header("Authorization", f"Bearer {sb.supabase_key}")
        req.add_header("apikey", sb.supabase_key)
        req.add_header("Content-Type", mime)
        req.add_header("x-upsert", "true")
        with urllib.request.urlopen(req, timeout=25) as r:
            r.read()

def _sb_put_json(utv, adat):
    _sb_put_bytes(utv, json.dumps(adat, ensure_ascii=False, indent=2).encode("utf-8"), "application/json")

def _push_kuld(csatorna, cim, uzenet, link=""):
    csat = str(csatorna or "").strip().strip("/")
    if not csat:
        return
    try:
        req = urllib.request.Request("https://" + "ntfy.sh/" + csat, data=uzenet.encode("utf-8"), method="POST")
        req.add_header("Title", cim.encode("latin-1", "ignore").decode("latin-1") or "CL-AquaPipe SOS")
        req.add_header("Priority", "urgent")
        req.add_header("Tags", "rotating_light,wrench")
        if link:
            req.add_header("Click", link)
        with urllib.request.urlopen(req, timeout=10) as r:
            r.read()
    except Exception:
        pass

def _hangjelzes():
    components.html("<script>try{var ctx=new(window.AudioContext||window.webkitAudioContext)();var o=ctx.createOscillator();var g=ctx.createGain();o.type='sine';o.frequency.setValueAtTime(880,ctx.currentTime);o.frequency.setValueAtTime(1174,ctx.currentTime+0.15);g.gain.setValueAtTime(0.30,ctx.currentTime);o.connect(g);g.connect(ctx.destination);o.start();o.stop(ctx.currentTime+0.40);}catch(e){}</script>", height=0)

def _opciok_betolt_felho():
    alap = sbov.opciok_betolt()
    felho_op = _sb_get_json("rendszer/sos_ugyfel_opciok.json", None)
    if isinstance(felho_op, dict):
        for k, v in felho_op.items():
            alap[k] = v
    if "alapdij" not in alap:
        alap["alapdij"] = 18000
    return alap

prof = km.profil_betolt(sb)
ceg_nev = prof.get("cegnev") or "CL-AquaPipe SOS Gyorsszerviz"
ceg_tel = prof.get("telefon") or "+36 30 657 5044"
qp = st.query_params
if "szoba" in qp and qp["szoba"]:
    st.session_state["aktiv_szoba"] = str(qp["szoba"]).strip()
    st.session_state["nezet"] = "chat"
if "nezet" not in st.session_state:
    st.session_state["nezet"] = "urlap"

st.markdown(f"<div class='kartya-doboz' style='text-align:center;'><h2 style='color:#D4AF37;margin:0;'>🚨 {ceg_nev} — 0–24 SOS Hibabejelentő</h2><p style='margin:4px 0 0 0;font-size:14px;'>Azonnali hibafelvétel, PDF igazolás és privát kapcsolat | 📞 {ceg_tel}</p></div>", unsafe_allow_html=True)

with st.expander("📲 Alkalmazás telepítése a telefonod kezdőképernyőjére (Ingyenes, 5 mp)", expanded=False):
    st.markdown("**Android (Chrome):** Koppints a jobb felső sarokban a **⋮ (3 pont)** menüre → **Alkalmazás telepítése** vagy **Hozzáadás a kezdőképernyőhöz**.\n\n**iPhone (Safari):** Koppints alul a **Megosztás (nyíl felfelé)** ikonra → **Főképernyőhöz adás**.")

nav1, nav2 = st.columns(2)
if nav1.button("🚨 Új SOS Hibabejelentés", type="primary" if st.session_state["nezet"] == "urlap" else "secondary", use_container_width=True):
    st.session_state["nezet"] = "urlap"
    st.rerun()
if nav2.button("💬 Privát Üzenetváltás (Folytatás)", type="primary" if st.session_state["nezet"] == "chat" else "secondary", use_container_width=True):
    st.session_state["nezet"] = "chat"
    st.rerun()

if st.session_state["nezet"] == "chat":
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>💬 Privát Közvetlen Üzenetváltás a Szerelővel</h3></div>", unsafe_allow_html=True)
    if st.session_state.get("utolso_ugyfel_kod"):
        st.success(f"🔑 **Saját regisztrált Ügyfélkódod:** `{st.session_state['utolso_ugyfel_kod']}` — Jegyezd fel! Következő alkalommal ezzel a kóddal 1 kattintással automatikusan kitöltődnek az adataid.")
    szoba_id = st.session_state.get("aktiv_szoba", "")
    be_kod = st.text_input("Privát bejelentési azonosítókódod:", value=szoba_id, placeholder="pl. SOS-20261220-1234-AB12")
    if be_kod.strip() != szoba_id:
        st.session_state["aktiv_szoba"] = be_kod.strip()
        szoba_id = be_kod.strip()
    if not szoba_id:
        st.info("Add meg a bejelentéskor kapott egyedi azonosítódat a privát beszélgetés megnyitásához!")
    else:
        chat_utv = f"sos_chat/{szoba_id}.json"
        adat = _sb_get_json(chat_utv, None)
        if not adat:
            st.warning("⚠️ Nem található aktív privát csatorna ezzel az azonosítóval.")
        else:
            ugyfel_csatorna = adat.get("ugyfel_csatorna", f"cl_aq_u_{szoba_id.lower()}")
            with st.expander("🔔 Lezárt képernyős értesítés és hangjelzés bekapcsolása telefonon", expanded=False):
                st.write(f"1. Telepítsd az ingyenes **ntfy** alkalmazást a telefonodra.\n2. Iratkozz fel erre a saját, titkos privát csatornádra: **`{ugyfel_csatorna}`**")
            st.markdown(f"<div class='kartya-doboz' style='padding:10px 14px;'><b>Bejelentő:</b> {adat.get('ugyfel_nev', '')} | <b>Helyszín:</b> {adat.get('cim', '')} | <b>Azonosító:</b> <code>{szoba_id}</code></div>", unsafe_allow_html=True)

            @st.fragment(run_every=4)
            def _ugyfel_elo_chat_ablak():
                friss_adat = _sb_get_json(chat_utv, adat)
                uzenetek = friss_adat.get("uzenetek", [])
                mester_db = len([u for u in uzenetek if u.get("kuldo") == "mester"])
                if st.session_state.get(f"utolso_mdb_{szoba_id}") is not None and mester_db > st.session_state[f"utolso_mdb_{szoba_id}"]:
                    _hangjelzes()
                    st.toast("🔔 Új üzenet érkezett a szerelőtől!", icon="💬")
                st.session_state[f"utolso_mdb_{szoba_id}"] = mester_db
                html_lista = []
                for u in uzenetek:
                    ido = u.get("ido", "")
                    szov = str(u.get("szoveg", "")).replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")
                    if u.get("kuldo") == "ugyfel":
                        html_lista.append(f"<div class='chat-sor-ugyfel'><div class='chat-bub-ugyfel'>{szov}<span class='chat-ido'>Te • {ido}</span></div></div>")
                    else:
                        html_lista.append(f"<div class='chat-sor-mester'><div class='chat-bub-mester'><b>🛠️ {ceg_nev}:</b><br>{szov}<span class='chat-ido'>{ido}</span></div></div>")
                st.markdown("<div class='kartya-doboz' style='max-height:420px;overflow-y:auto;'>" + ("".join(html_lista) if html_lista else "Még nincs üzenet.") + "</div>", unsafe_allow_html=True)

            _ugyfel_elo_chat_ablak()
            c_inp, c_btn, c_fr = st.columns([4, 1.2, 1.2])
            uj_uz = c_inp.text_input("Üzenet:", key=f"u_chat_in_{szoba_id}", label_visibility="collapsed", placeholder="Írd ide az üzenetedet...")
            if c_btn.button("📤 Küldés", type="primary", use_container_width=True, key=f"u_chat_send_{szoba_id}") and uj_uz.strip():
                friss_adat = _sb_get_json(chat_utv, adat)
                uzenetek = friss_adat.get("uzenetek", [])
                uzenetek.append({"kuldo": "ugyfel", "szoveg": uj_uz.strip(), "ido": datetime.now().strftime("%Y.%m.%d. %H:%M:%S")})
                friss_adat["uzenetek"] = uzenetek
                friss_adat["olvasatlan_mester"] = True
                _sb_put_json(chat_utv, friss_adat)
                rb = _sb_get_json("rendszer/sos_kozpont_beallitas.json", {})
                murl = rb.get("mobil_url", "")
                _push_kuld(rb.get("mester_csatorna", "cl_aquapipe_sos_kozpont_2026"), f"Uj uzenet: {friss_adat.get('ugyfel_nev', 'Ugyfel')}", uj_uz.strip()[:180], f"{murl}?sos_chat={szoba_id}" if murl else "")
                st.rerun()
            if c_fr.button("🔄 Frissítés", use_container_width=True, key=f"u_chat_ref_{szoba_id}"):
                st.rerun()

elif st.session_state["nezet"] == "urlap":
    if "ugyfel_sos" not in st.session_state:
        st.session_state["ugyfel_sos"] = {"bejelentes": datetime.now().strftime("%Y.%m.%d. %H:%M"), "ingatlan": "Családi ház", "ugyfel": {"ugyfel_kod": "", "nev": "", "irsz": "", "varos": "", "utca": "", "tel": "", "email": "", "adoszam": ""}, "hibak": {}, "megjegyzes": "", "fotok": [], "alairas_b64": ""}
    us = st.session_state["ugyfel_sos"]
    op_adat = _opciok_betolt_felho()

    with st.container(border=True):
        st.markdown("#### 🔑 Regisztrált ügyfelünk vagy? Töltsd ki adataidat 1 kattintással!")
        kc1, kc2 = st.columns([3, 1.5])
        be_ukod = kc1.text_input("Add meg az Ügyfélkódodat:", value=us["ugyfel"].get("ugyfel_kod", ""), key="u_kod_keres", label_visibility="collapsed", placeholder="Ügyfélkódod (pl. AQ-4821)...")
        if kc2.button("⚡ Adataim betöltése", use_container_width=True, key="u_kod_betolt_btn"):
            torzs = _sb_get_json("rendszer/ugyfel_torzs.json", [])
            talalat = next((x for x in torzs if str(x.get("ugyfel_kod", "")).strip().upper() == be_ukod.strip().upper() and be_ukod.strip()), None)
            if talalat:
                for k_m in ("ugyfel_kod", "nev", "irsz", "varos", "utca", "tel", "email", "adoszam"):
                    us["ugyfel"][k_m] = talalat.get(k_m, "")
                if talalat.get("ingatlan"):
                    us["ingatlan"] = talalat["ingatlan"]
                st.success(f"✅ Üdvözlünk újra, {talalat.get('nev', '')}! Adataid sikeresen betöltve.")
                st.rerun()
            else:
                st.warning("⚠️ Nem található ügyfél ezzel a kóddal. Töltsd ki az űrlapot, és beküldéskor megkapod az új Ügyfélkódodat!")

    st.markdown("<div class='kartya-doboz'><h4 style='color:#D4AF37;margin:0;'>1. Bejelentő és Helyszín Adatai</h4></div>", unsafe_allow_html=True)
    ing_lista = op_adat.get("ingatlan", ["Családi ház", "Társasházi lakás", "Üzlethelyiség / Iroda", "Ipari / Telephely"])
    alap_ing_idx = ing_lista.index(us["ingatlan"]) if us["ingatlan"] in ing_lista else 0
    us["ingatlan"] = st.selectbox("Ingatlan típusa:", ing_lista, index=alap_ing_idx)
    u = us["ugyfel"]
    u["nev"] = st.text_input("Bejelentő / Megrendelő teljes neve *:", value=u["nev"])
    c1, c2, c3 = st.columns([0.8, 1.2, 2])
    u["irsz"] = c1.text_input("Irányítószám *:", value=u["irsz"], max_chars=4)
    if len(u["irsz"].strip()) == 4 and not u["varos"].strip():
        try:
            import iranyitoszamok as irsz_mod
            u["varos"] = irsz_mod.varos_keres(u["irsz"].strip()) or ""
        except Exception:
            pass
    u["varos"] = c2.text_input("Város *:", value=u["varos"])
    u["utca"] = c3.text_input("Utca, házszám, emelet/ajtó *:", value=u["utca"])
    c4, c5, c6 = st.columns(3)
    u["tel"] = c4.text_input("Telefonszám *:", value=u["tel"])
    u["email"] = c5.text_input("E-mail cím:", value=u["email"])
    u["adoszam"] = c6.text_input("Adószám (céges esetén):", value=u["adoszam"])

    st.markdown("<div class='kartya-doboz'><h4 style='color:#D4AF37;margin:0;'>2. Észlelt Hiba Kiválasztása és Leírása</h4></div>", unsafe_allow_html=True)
    hc1, hc2, hc3 = st.columns(3)
    with hc1:
        for k_h, fel, _ in op_adat.get("hibak_viz", []):
            us["hibak"][k_h] = st.checkbox(fel, value=us["hibak"].get(k_h, False), key=f"u_hv_{k_h}")
    with hc2:
        for k_h, fel, _ in op_adat.get("hibak_dugulas", []):
            us["hibak"][k_h] = st.checkbox(fel, value=us["hibak"].get(k_h, False), key=f"u_hd_{k_h}")
    with hc3:
        for k_h, fel, _ in op_adat.get("hibak_karmentes", []):
            us["hibak"][k_h] = st.checkbox(fel, value=us["hibak"].get(k_h, False), key=f"u_hk_{k_h}")
    us["megjegyzes"] = st.text_area("Hiba részletes leírása:", value=us["megjegyzes"], height=100)

    f_feltolt = st.file_uploader("📸 Helyszíni fotók csatolása:", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True, key="u_foto_up")
    if f_feltolt:
        us["fotok"] = [{"nev": os.path.splitext(f.name)[0], "bytes": f.getvalue()} for f in f_feltolt]
    if us["fotok"]:
        fcols = st.columns(min(len(us["fotok"]), 4))
        for i, fk in enumerate(us["fotok"]):
            fcols[i % 4].image(fk["bytes"], caption=fk["nev"], use_container_width=True)

    st.markdown("<div class='kartya-doboz'><h4 style='color:#D4AF37;margin:0;'>3. Megrendelői Digitális Aláírás</h4></div>", unsafe_allow_html=True)
    components.html("<div style='border:2px solid #D4AF37;border-radius:10px;background:#FFF;padding:6px;'><canvas id='u_pad' width='500' height='140' style='width:100%;height:140px;touch-action:none;'></canvas><button type='button' onclick=\"var d=document.getElementById('u_pad').toDataURL('image/png');var t=window.parent.document.querySelectorAll('textarea');for(var i=0;i<t.length;i++)if(t[i].getAttribute('aria-label')==='U_AL'){t[i].focus();Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set.call(t[i],d);t[i].dispatchEvent(new Event('input',{bubbles:true}));t[i].dispatchEvent(new Event('change',{bubbles:true}));t[i].blur();break;}setTimeout(function(){var bs=window.parent.document.querySelectorAll('button');for(var j=0;j<bs.length;j++)if(bs[j].innerText.includes('Aláírás rögzítése')){bs[j].click();break;}},250);\" style='width:100%;padding:10px;background:#0B2545;color:#D4AF37;font-weight:bold;border:none;border-radius:8px;cursor:pointer;'>✍️ Aláírás véglegesítése</button></div><script>var c=document.getElementById('u_pad'),x=c.getContext('2d'),r=false;x.lineWidth=3;c.ontouchstart=c.onmousedown=e=>{e.preventDefault();r=true;var b=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;x.beginPath();x.moveTo((t.clientX-b.left)*(c.width/b.width),(t.clientY-b.top)*(c.height/b.height));};c.ontouchmove=c.onmousemove=e=>{if(!r)return;e.preventDefault();var b=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;x.lineTo((t.clientX-b.left)*(c.width/b.width),(t.clientY-b.top)*(c.height/b.height));x.stroke();};c.ontouchend=c.onmouseup=()=>r=false;</script>", height=205)
    st.button("📥 Aláírás rögzítése", key="u_al_btn")
    al_b64 = st.text_area("U_AL", height=1, label_visibility="collapsed")
    if al_b64 and al_b64.startswith("data:image/png;base64,") and us.get("alairas_b64") != al_b64:
        open("ugyfel_alairas_akt.png", "wb").write(base64.b64decode(al_b64.split(",")[1]))
        us["alairas_b64"] = al_b64
        st.rerun()
    if os.path.exists("ugyfel_alairas_akt.png"):
        st.success("✅ Aláírás rögzítve!")

    ma_str = datetime.now().strftime("%Y.%m.%d.")
    osszes_cimke = [(k_h, fel) for kat in ("hibak_viz", "hibak_dugulas", "hibak_karmentes") for k_h, fel, _ in op_adat.get(kat, [])]
    jl = [dok.jelolonegyzet(us["hibak"].get(k_h, False), fel) for k_h, fel in osszes_cimke if us["hibak"].get(k_h, False)]
    hblokk = "\n".join(jl) if jl else "Ügyfél által bejelentett sürgősségi hibaelhárítás."
    alapdij = int(op_adat.get("alapdij", 18000))
    alapdij_str = f"{alapdij:,}".replace(",", " ")

    cs_adat_pdf = {"dok_cim": "SOS Hibabejelentő Adatlap", "sorszam": f"BEJ-{datetime.now().strftime('%Y%m%d-%H%M')}", "datum": ma_str, "hivatkozas_fejlec": f"Bejelentés: {us['bejelentes']} | Ingatlan: {us['ingatlan']}", "labjegyzet": "Ügyfél által beküldött hivatalos SOS adatcsomag.", "profil_pillanatkep": prof, "szakma_blokk": km.profil_szoveges_blokk(prof), "ugyfel_nev": u["nev"], "ugyfel_cim": f"{u['irsz']} {u['varos']}, {u['utca']}".strip(", "), "ugyfel_tel": u["tel"], "ugyfel_email": u["email"], "ugyfel_adoszam": u["adoszam"], "fizetes": "Helyszíni egyeztetés szerint", "tetelek": [{"Megnevezés": "SOS sürgősségi kiszállás és hibafeltárás", "Mennyiség": 1, "Egység": "alkalom", "Egységár": alapdij, "Összesen": alapdij}], "vegosszeg": alapdij_str, "torzs_szoveg": f"BEJELENTETT SOS HIBÁK:\n{hblokk}\n\nLEÍRÁS:\n{us['megjegyzes']}", "ugyfel_alairas": "ugyfel_alairas_akt.png" if os.path.exists("ugyfel_alairas_akt.png") else "", "vallalkozo_alairas": ""}
    pdf_bytes = dok.general_hivatalos_dokumentum(cs_adat_pdf).getvalue()
    st.markdown("---")
    b_ment, b_kuld = st.columns(2)
    b_ment.download_button("💾 MENTÉS (PDF letöltése az eszközömre)", data=pdf_bytes, file_name=f"CL-AquaPipe_SOS_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf", mime="application/pdf", use_container_width=True)
    if b_kuld.button("🚨 KÜLDÉS A SZERELŐNEK MOST", type="primary", use_container_width=True):
        if not u["nev"].strip() or not u["tel"].strip() or not u["utca"].strip():
            st.error("⚠️ A név, a telefonszám és a pontos cím megadása kötelező!")
        else:
            szoba_id = f"SOS-{datetime.now().strftime('%Y%m%d-%H%M')}-{uuid.uuid4().hex[:4].upper()}"
            teljes_cim = f"{u['irsz'].strip()} {u['varos'].strip()}, {u['utca'].strip()}".strip(", ")
            torzs = _sb_get_json("rendszer/ugyfel_torzs.json", [])
            if not isinstance(torzs, list):
                torzs = []
            meglevo = next((x for x in torzs if (u["tel"].strip() and str(x.get("tel", "")).strip() == u["tel"].strip()) or (u["ugyfel_kod"].strip() and str(x.get("ugyfel_kod", "")).strip().upper() == u["ugyfel_kod"].strip().upper())), None)
            if meglevo:
                ukod = meglevo.get("ugyfel_kod") or f"AQ-{random.randint(1000, 9999)}"
                meglevo.update({"ugyfel_kod": ukod, "nev": u["nev"].strip(), "irsz": u["irsz"].strip(), "varos": u["varos"].strip(), "utca": u["utca"].strip(), "cim": teljes_cim, "tel": u["tel"].strip(), "email": u["email"].strip(), "adoszam": u["adoszam"].strip(), "ingatlan": us["ingatlan"]})
            else:
                ukod = u["ugyfel_kod"].strip().upper() or f"AQ-{random.randint(1000, 9999)}"
                torzs.append({"ugyfel_kod": ukod, "nev": u["nev"].strip(), "irsz": u["irsz"].strip(), "varos": u["varos"].strip(), "utca": u["utca"].strip(), "cim": teljes_cim, "tel": u["tel"].strip(), "email": u["email"].strip(), "adoszam": u["adoszam"].strip(), "ingatlan": us["ingatlan"], "letrehozva": ma_str})
            _sb_put_json("rendszer/ugyfel_torzs.json", torzs)
            u["ugyfel_kod"] = ukod

            foto_utak = []
            for fi, fk in enumerate(us["fotok"]):
                f_ut = f"sos_bejovo/{szoba_id}/foto_{fi+1}_{km.biztonsagos_nev(fk['nev'])}.jpg"
                _sb_put_bytes(f_ut, km.kep_optimalizal(fk["bytes"]), "image/jpeg")
                foto_utak.append({"nev": fk["nev"], "utvonal": f_ut})
            al_ut = ""
            if os.path.exists("ugyfel_alairas_akt.png"):
                al_ut = f"sos_bejovo/{szoba_id}/ugyfel_alairas.png"
                _sb_put_bytes(al_ut, open("ugyfel_alairas_akt.png", "rb").read(), "image/png")

            csomag = {"bejovo_id": szoba_id, "bejelentes": us["bejelentes"], "ingatlan": us["ingatlan"], "ugyfel": {**u, "cim": teljes_cim, "ugyfel_kod": ukod}, "hibak": us["hibak"], "megjegyzes": us["megjegyzes"], "fotok": foto_utak, "alairas_utvonal": al_ut, "iktatva": False}
            _sb_put_json(f"sos_bejovo/{szoba_id}/adatcsomag.json", csomag)

            idx = _sb_get_json("rendszer/sos_bejovo_index.json", [])
            idx.insert(0, {"bejovo_id": szoba_id, "datum": us["bejelentes"], "ugyfel_nev": u["nev"].strip(), "ugyfel_kod": ukod, "cim": teljes_cim, "tel": u["tel"].strip(), "iktatva": False})
            _sb_put_json("rendszer/sos_bejovo_index.json", idx)

            ugyfel_csat = f"cl_aq_u_{szoba_id.lower()}"
            chat_adat = {"szoba_id": szoba_id, "ugyfel_nev": u["nev"].strip(), "ugyfel_kod": ukod, "cim": teljes_cim, "ugyfel_csatorna": ugyfel_csat, "olvasatlan_mester": True, "uzenetek": [{"kuldo": "ugyfel", "szoveg": f"🚨 SOS Hibabejelentés elküldve! Helyszín: {teljes_cim} | Leírás: {us['megjegyzes']}", "ido": datetime.now().strftime("%Y.%m.%d. %H:%M:%S")}]}
            _sb_put_json(f"sos_chat/{szoba_id}.json", chat_adat)

            rb = _sb_get_json("rendszer/sos_kozpont_beallitas.json", {})
            murl = rb.get("mobil_url", "")
            _push_kuld(rb.get("mester_csatorna", "cl_aquapipe_sos_kozpont_2026"), f"UJ SOS: {u['nev'].strip()}", f"Helyszin: {teljes_cim} | Tel: {u['tel'].strip()}", f"{murl}?sos_ert={szoba_id}" if murl else "")

            st.session_state["aktiv_szoba"] = szoba_id
            st.session_state["utolso_ugyfel_kod"] = ukod
            st.session_state["nezet"] = "chat"
            st.success(f"✅ Hibabejelentés sikeresen elküldve! Azonosítód: {szoba_id} | Ügyfélkódod: {ukod}")
            st.rerun()
