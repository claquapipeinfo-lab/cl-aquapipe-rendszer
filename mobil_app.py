import os, json, base64, importlib, urllib.request, urllib.parse as _up
from datetime import datetime, date
import streamlit as st
import streamlit.components.v1 as components
import kozos_motor as km
import dokumentumok as dok
import fitz

st.set_page_config(page_title="CL-AquaPipe Mobil", page_icon="logo.png" if os.path.exists("logo.png") else "📱", layout="centered")
_manifest = {"name": "CL-AquaPipe Mobil", "short_name": "CL-AquaPipe", "start_url": ".", "display": "standalone", "background_color": "#0B2545", "theme_color": "#0B2545"}
_m_b64 = base64.b64encode(json.dumps(_manifest).encode("utf-8")).decode("utf-8")
st.markdown('<style>.stApp { background-color: #0B2545 !important; color: #FFFFFF !important; } div[data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"], [data-testid="manage-app-button"], button[data-testid="manage-app-button"], [data-testid="stAppDeployButton"], div[class*="viewerBadge"], div[class*="StatusWidget"], div[class*="_profileContainer"], button[class*="_terminalButton"], a[href*="share.streamlit.io"], footer, #MainMenu, header[data-testid="stHeader"] { display: none !important; visibility: hidden !important; opacity: 0 !important; pointer-events: none !important; } .block-container { padding: calc(env(safe-area-inset-top, 24px) + 0.6rem) 0.8rem 3rem 0.8rem !important; max-width: 760px !important; } .stButton > button, .stDownloadButton > button { background-color: #FFFFFF !important; color: #0B2545 !important; border: 2px solid #D4AF37 !important; border-radius: 10px !important; font-weight: 800 !important; min-height: 46px !important; font-size: 15px !important; } .stButton > button[kind="primary"] { background-color: #D4AF37 !important; color: #0B2545 !important; } input, textarea, select { background-color: #FFFFFF !important; color: #0B2545 !important; font-weight: 600 !important; } label, label p, [data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p, .stApp p, .stApp span, .stApp label, [data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li, div[data-testid="stRadio"] label *, div[data-testid="stCheckbox"] label *, div[data-testid="stExpander"] summary *, button[data-baseweb="tab"] * { color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; } div[data-testid="stRadio"] > div[role="radiogroup"] > label, button[data-baseweb="tab"], div[data-testid="stExpander"] details > summary { background-color: rgba(11, 37, 69, 0.94) !important; border: 1.5px solid #D4AF37 !important; border-radius: 9px !important; } input, textarea, select, .stButton > button *, .stDownloadButton > button *, div[data-baseweb="select"] > div, div[data-baseweb="select"] input, div[data-baseweb="base-input"] input, div[data-baseweb="base-input"] textarea { color: #0B2545 !important; -webkit-text-fill-color: #0B2545 !important; }</style>', unsafe_allow_html=True)
if st.session_state.get("toast_msg"): st.toast(st.session_state.pop("toast_msg"), icon="✅")
def alairo_panel(aria_n, btn_k, state_k):
    h = '<div style="border:2px solid #D4AF37;border-radius:10px;background:#FFF;padding:6px;text-align:center"><canvas id="pad" width="400" height="140" style="width:100%;height:140px;touch-action:none;border-bottom:1px dashed #ccc"></canvas><div style="margin-top:6px;display:flex;gap:8px"><button type="button" onclick="ctx.clearRect(0,0,c.width,c.height)" style="flex:1;padding:8px;border-radius:8px;border:1px solid #0B2545;background:#f0f0f0;font-weight:bold">🗑️ Törlés</button><button type="button" onclick="ment()" style="flex:2;padding:8px;border-radius:8px;border:none;background:#D4AF37;color:#0B2545;font-weight:bold">✍️ Kész, rögzítés</button></div></div><script>var c=document.getElementById("pad"),ctx=c.getContext("2d"),d=false;ctx.lineWidth=3;ctx.lineCap="round";ctx.strokeStyle="#0B2545";function pos(e){var r=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;return{x:(t.clientX-r.left)*(c.width/r.width),y:(t.clientY-r.top)*(c.height/r.height)}}function st(e){e.preventDefault();d=true;var p=pos(e);ctx.beginPath();ctx.moveTo(p.x,p.y)}function mv(e){if(!d)return;e.preventDefault();var p=pos(e);ctx.lineTo(p.x,p.y);ctx.stroke()}function en(){d=false}c.addEventListener("touchstart",st,{passive:false});c.addEventListener("touchmove",mv,{passive:false});c.addEventListener("touchend",en);c.addEventListener("mousedown",st);c.addEventListener("mousemove",mv);c.addEventListener("mouseup",en);function ment(){var u=c.toDataURL("image/png"),ts=window.parent.document.querySelectorAll("textarea");for(var i=0;i<ts.length;i++)if(ts[i].getAttribute("aria-label")==="ARIA_PLACEHOLDER"){ts[i].focus();Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,"value").set.call(ts[i],u);ts[i].dispatchEvent(new Event("input",{bubbles:true}));ts[i].dispatchEvent(new Event("change",{bubbles:true}));break;}setTimeout(function(){var bs=window.parent.document.querySelectorAll("button");for(var j=0;j<bs.length;j++)if(bs[j].innerText.includes("Aláírás rögzítése")){bs[j].click();break;}},250);}</script>'.replace("ARIA_PLACEHOLDER", aria_n)
    components.html(h, height=215)
    st.button("📥 Aláírás rögzítése a PDF-re", key=btn_k)
    b64 = st.text_area(aria_n, height=1, label_visibility="collapsed")
    if b64 and b64.startswith("data:image/png;base64,") and st.session_state.get(state_k) != b64:
        open("ugyfel_alairas_akt.png", "wb").write(base64.b64decode(b64.split(",")[1]))
        st.session_state[state_k] = b64; st.session_state["toast_msg"] = "Aláírás rögzítve a dokumentumra!"; st.rerun()
    if os.path.exists("ugyfel_alairas_akt.png"): st.success("✅ Aláírás rögzítve!")
if "mob_init_sync" not in st.session_state:
    for _cf in ["vallalkozoi_profil.json", "dokumentum_csomagok.json", "ugyfelek_helyi.json", "naptar_adatok.json", "raktar_keszlet.json", "szerzodes_opciok.json", "ajanlat_opciok.json", "sos_opciok.json"]:
        if os.path.exists(_cf): os.remove(_cf)
    st.session_state["mob_init_sync"] = True
sb = km.get_sb()
if "profil" not in st.session_state:
    st.session_state["profil"] = km.profil_betolt(sb)
profil = st.session_state["profil"]
if "aktiv_oldal" not in st.session_state:
    st.session_state["aktiv_oldal"] = "fooldal"
if "mob_kosar" not in st.session_state:
    st.session_state["mob_kosar"] = []

st.markdown(f"<div style='text-align:center;padding:8px;border-bottom:2px solid #D4AF37;margin-bottom:10px;'><h3 style='color:#D4AF37;margin:0;'>📱 {profil.get('cegnev', 'CL-AquaPipe')}</h3><div style='color:#FFFFFF;font-size:12px;'>Mobil Terepi Központ (PC ↔ Mobil Élő Szinkron)</div></div>", unsafe_allow_html=True)
if "admin_sema" not in st.session_state: st.session_state["admin_sema"] = km.admin_sema_betolt(sb)
_adm = st.session_state["admin_sema"]
def _lbl(k, alap): return _adm.get("cimkek", {}).get(k, alap)
c_s1, c_s2, c_s3 = st.columns(3)
if c_s1.button(_lbl("btn_fomenu", "🏠 Főmenü"), use_container_width=True):
    st.session_state["aktiv_oldal"] = "fooldal"; st.rerun()
if c_s2.button(_lbl("btn_szinkron", "🔄 Szinkron"), use_container_width=True):
    for f in ["vallalkozoi_profil.json", "dokumentum_csomagok.json", "ugyfelek_helyi.json", "naptar_adatok.json", "raktar_keszlet.json", "szerzodes_opciok.json", "admin_beallitasok.json"]:
        if os.path.exists(f): os.remove(f)
    st.session_state["profil"] = km.profil_betolt(sb); st.session_state["admin_sema"] = km.admin_sema_betolt(sb)
    st.session_state["toast_msg"] = "A mentés és a szinkronizálás kész!"; st.rerun()
if c_s3.button("⚙️ Admin", use_container_width=True):
    st.session_state["admin_panel_nyitva"] = not st.session_state.get("admin_panel_nyitva", False); st.rerun()
if st.session_state.get("admin_panel_nyitva"):
    with st.container(border=True):
        st.markdown("### ⚙️ Adminisztrátori Szerkesztő Felület")
        if not st.session_state.get("admin_auth"):
            ap = st.text_input("Admin PIN-kód:", type="password", key="adm_pin_in")
            if st.button("🔓 Feloldás", key="adm_unlock"):
                if km.pin_ellenoriz(ap, _adm): st.session_state["admin_auth"] = True; st.rerun()
                else: st.error("Hibás PIN-kód!")
        else:
            at1, at2, at3, at4, at5 = st.tabs(["✏️ Címkék", "📸 Fotó Sablonok", "📋 Opciók", "🔐 PIN és Biztonság", "🧾 Számlázz.hu API"])
            with at1:
                ck_map = {"btn_fomenu": "Főmenü gomb", "btn_szinkron": "Szinkron gomb", "m3_cim": "Fotók fül címe"}
                vk = st.selectbox("Elem:", list(ck_map.keys()), format_func=lambda x: ck_map[x])
                uj_v = st.text_input("Új felirat:", value=_adm.get("cimkek", {}).get(vk, ""))
                if st.button("💾 Mentés", key="adm_save_lbl", type="primary"):
                    _adm.setdefault("cimkek", {})[vk] = uj_v.strip()
                    km.admin_sema_ment(sb, _adm); st.session_state["toast_msg"] = "Felirat mentése kész!"; st.rerun()
            with at2:
                st.write("Sablonok:", ", ".join(_adm.get("foto_sablonok", [])))
                uj_fs = st.text_input("Új fotó sablon:", key="adm_new_fs")
                if st.button("➕ Hozzáadás", key="adm_add_fs", type="primary") and uj_fs.strip():
                    if uj_fs.strip() not in _adm.setdefault("foto_sablonok", []): _adm["foto_sablonok"].append(uj_fs.strip())
                    km.admin_sema_ment(sb, _adm); st.session_state["toast_msg"] = "Fotó sablon mentése kész!"; st.rerun()
            with at3:
                of_map = {"ajanlat_opciok.json": "Fődokumentum", "sos_opciok.json": "SOS", "szerzodes_opciok.json": "Szerződés"}
                vof = st.selectbox("Modul:", list(of_map.keys()), format_func=lambda x: of_map[x])
                op_d = km.opcio_fajl_betolt(sb, vof)
                if op_d:
                    vkat = st.selectbox("Kategória:", list(op_d.keys()))
                    uj_op = st.text_input("Új opció:", key="adm_new_op")
                    if st.button("➕ Opció mentése", key="adm_add_op", type="primary") and uj_op.strip():
                        if isinstance(op_d.get(vkat), list) and uj_op.strip() not in op_d[vkat]:
                            op_d[vkat].append(uj_op.strip()); km.opcio_fajl_ment(sb, vof, op_d)
                            st.session_state["toast_msg"] = "Új opció mentése kész!"; st.rerun()
            with at4:
                st.markdown("#### 🔐 PIN-kód módosítása (SHA-256 titkosítással)")
                p_regi = st.text_input("Jelenlegi PIN-kód:", type="password", key="adm_p_regi")
                p_uj1 = st.text_input("Új PIN-kód (min. 4 számjegy):", type="password", key="adm_p_uj1")
                p_uj2 = st.text_input("Új PIN-kód megerősítése:", type="password", key="adm_p_uj2")
                if st.button("🔐 PIN-kód frissítése", key="adm_save_pin", type="primary"):
                    if p_uj1 != p_uj2: st.error("A két új PIN-kód nem egyezik!")
                    else:
                        ok, msg = km.pin_modosit(sb, _adm, p_regi, p_uj1)
                        if ok: st.session_state["toast_msg"] = msg; st.rerun()
                        else: st.error(msg)
            with at5:
                st.markdown("#### 🧾 Számlázz.hu Számla Agent API előkészítés")
                sz_akt = st.checkbox("Számlázz.hu e-számla modul engedélyezése", value=bool(_adm.get("szamlazz_aktiv", False)), key="adm_sz_akt")
                sz_kulcs = st.text_input("Számla Agent API kulcs (opcionális — st.secrets-ből is olvasható):", value=_adm.get("szamlazz_agent_kulcs", ""), type="password", key="adm_sz_key")
                if st.button("💾 Számlázz.hu beállítások mentése", key="adm_save_sz", type="primary"):
                    _adm["szamlazz_aktiv"] = sz_akt
                    _adm["szamlazz_agent_kulcs"] = sz_kulcs.strip()
                    km.admin_sema_ment(sb, _adm); st.session_state["toast_msg"] = "Számlázz.hu API beállítások mentve!"; st.rerun()

if c_s2.button("🔄 Szinkron (PC ↔ Mobil)", use_container_width=True):
    for f in ["vallalkozoi_profil.json", "dokumentum_csomagok.json", "ugyfelek_helyi.json", "naptar_adatok.json", "raktar_keszlet.json", "szerzodes_opciok.json"]:
        if os.path.exists(f): os.remove(f)
    st.session_state["profil"] = km.profil_betolt(sb)
    st.session_state["toast_msg"] = "A mentés és a szinkronizálás kész!"
    st.rerun()

if st.session_state["aktiv_oldal"] == "uj_szerzodes":
    import szerzodes_varazslo as szv_m
    importlib.reload(szv_m)
    szv_m.render_vallalkozasi_szerzodes_varazslo(sb)
    st.stop()

elif st.session_state["aktiv_oldal"] == "uj_projekt":
    if "proj_uj" not in st.session_state:
        st.session_state["proj_uj"] = {"lepes": 0, "dok_tipus": "Tételes Árajánlat", "javito_forras": "", "ugyfel": {"nev": "", "irsz": "", "varos": "", "utca": "", "tel": "", "email": "", "adoszam": ""}, "tetelek": [], "fizetes": "Átutalás (8 nap)", "zaradekok": list(profil.get("szakmak", {}).keys()) if isinstance(profil.get("szakmak"), dict) else list(profil.get("szakmak", [])), "pipak": {"garancia": True, "helyszin_tiszta": True, "anyag_eloleg": False, "utemterv": True}, "megjegyzes": "", "fotok_elotte": []}
    pu = st.session_state["proj_uj"]
    if st.button("❌ Fődokumentum Varázsló bezárása", use_container_width=True):
        del st.session_state["proj_uj"]; st.session_state["aktiv_oldal"] = "fooldal"; st.rerun()
    import varazslo_bovites as vb
    importlib.reload(vb)
    LEPESEK = ["1. Ügyfél", "2. Műszaki", "3. Tételek", "4. Záradék", "5. Fotók", "6. Aláírás"]
    lc1, lc2 = st.columns(3), st.columns(3)
    for li, ln in enumerate(LEPESEK):
        col_t = lc1[li] if li < 3 else lc2[li - 3]
        if col_t.button(f"🟡 {ln}" if li == pu["lepes"] else ln, key=f"mpl_{li}", use_container_width=True):
            pu["lepes"] = li; st.rerun()
    if vb.render_elso_negy_oldal(sb, pu): pass
    elif vb.render_masodik_oldal(pu): pass
    elif vb.render_harmadik_negyedik_otodik(pu): pass
    elif pu["lepes"] == 5:
        st.subheader("6. Digitális Aláírás, PDF & Mentés")
        alairo_panel("MP_AL", "mp_al_btn", "mp_ut_al")
        st.button("📥 Aláírás rögzítése a PDF-re", key="mp_al_btn")
        if al_b64 and al_b64.startswith("data:image/png;base64,") and st.session_state.get("mp_ut_al") != al_b64:
            open("ugyfel_alairas_akt.png", "wb").write(base64.b64decode(al_b64.split(",")[1]))
            st.session_state["mp_ut_al"] = al_b64; st.session_state["toast_msg"] = "Aláírás rögzítve a dokumentumra!"; st.rerun()
        if os.path.exists("ugyfel_alairas_akt.png"): st.success("✅ Aláírás rögzítve!")
        u = pu["ugyfel"]
        prof_snap = json.loads(json.dumps(profil))
        ssz_elo = pu.get("elozetes_ssz") or km.uj_csomag_sorszam(sb, "PROJEKT")
        pu["elozetes_ssz"] = ssz_elo
        ma_str = datetime.now().strftime("%Y.%m.%d.")
        veg = sum(km.szam_tisztit(x["Összesen"]) for x in pu["tetelek"])
        cs_adat = vb.osszeallit_cs_adat(pu, u, prof_snap, ssz_elo, ma_str, veg)
        pdf_bytes = dok.general_hivatalos_dokumentum(cs_adat).getvalue()
        if st.button("👁️ PDF Előnézet", use_container_width=True):
            dv = fitz.open(stream=pdf_bytes, filetype="pdf")
            for pi in range(len(dv)): st.image(dv.load_page(pi).get_pixmap(dpi=160).tobytes("png"), use_container_width=True)
            dv.close()
        if st.button("💾 PROJEKT MENTÉSE A FELHŐBE", type="primary", use_container_width=True):
            pdf_nev = f"{ssz_elo}_{km.biztonsagos_nev(pu['dok_tipus'])}.pdf"
            sb.storage.from_(km.BUCKET_NEV).upload(f"csomagok/{ssz_elo}/{pdf_nev}", pdf_bytes, {"content-type": "application/pdf", "x-upsert": "true"})
            elotte_lista, dok_lista = [], [{"cim": pu["dok_tipus"], "fajlnev": pdf_nev, "utvonal": f"csomagok/{ssz_elo}/{pdf_nev}", "datum": ma_str}]
            for fi, fk in enumerate(pu["fotok_elotte"]):
                fp = f"csomagok/{ssz_elo}/elotte/{fi+1}_{km.biztonsagos_nev(fk['nev'])}.jpg"
                sb.storage.from_(km.BUCKET_NEV).upload(fp, fk["bytes"], {"content-type": "image/jpeg", "x-upsert": "true"})
                elotte_lista.append({"nev": fk["nev"], "utvonal": fp})
            if pu["fotok_elotte"]:
                fpb = dok.general_fotodokumentacio_pdf(cs_adat, pu["fotok_elotte"], "ELŐTTE ÁLLAPOT").getvalue()
                fpn = f"{ssz_elo}_Elotte_Fotodokumentacio.pdf"
                sb.storage.from_(km.BUCKET_NEV).upload(f"csomagok/{ssz_elo}/{fpn}", fpb, {"content-type": "application/pdf", "x-upsert": "true"})
                dok_lista.append({"cim": "Előtte Fotódokumentáció (PDF)", "fajlnev": fpn, "utvonal": f"csomagok/{ssz_elo}/{fpn}", "datum": ma_str})
            km.csomag_hozzaad_vagy_frissit(sb, {"sorszam": ssz_elo, "kategoria": "PROJEKT", "dok_tipus": pu["dok_tipus"], "datum": ma_str, "statusz": "AKTÍV", "javito_forras": pu["javito_forras"], "ugyfel": u, "vegosszeg": veg, "profil_pillanatkep": prof_snap, "dokumentumok": dok_lista, "fotok_elotte": elotte_lista, "fotok_kozben": [], "fotok_utana": []})
            del st.session_state["proj_uj"]; st.session_state["toast_msg"] = f"Mentés és rögzítés kész! ({ssz_elo})"; st.success(f"✅ Mentve: {ssz_elo}"); st.session_state["aktiv_oldal"] = "fooldal"; st.rerun()
    st.stop()
elif st.session_state["aktiv_oldal"] == "sos_munka":
    if "sos_uj" not in st.session_state:
        st.session_state["sos_uj"] = {"lepes": 0, "javito_forras": "", "bejelentes": datetime.now().strftime("%Y.%m.%d. %H:%M"), "kierkezes": datetime.now().strftime("%Y.%m.%d. %H:%M"), "ingatlan": "Családi ház", "ugyfel": {"nev": "", "irsz": "", "varos": "", "utca": "", "tel": "", "email": "", "adoszam": ""}, "hibak": {"csotores_fal": False, "flexibilis_cso": False, "elzaro_hiba": False, "bojler_folyas": False, "futes_szivargas": False, "fagykar": False, "dugulas_mosogato": False, "dugulas_wc": False, "gepi_spiral": False, "magasnyomasu": False, "elontes_elharitas": False, "azonnali_elzaras": True, "szakaszolas": False, "ideiglenes": False, "vegleges_javitas": True, "nyomasproba_ok": True, "biztosito_dok": True}, "tetelek": [{"Megnevezés": "SOS sürgősségi kiszállási és hibafeltárási díj", "Mennyiség": 1, "Egység": "alkalom", "Egységár": 18000, "Összesen": 18000}, {"Megnevezés": "Azonnali elzárás, kármentés és csőszakasz-javítás", "Mennyiség": 1, "Egység": "db", "Egységár": 32000, "Összesen": 32000}], "fizetes": "Készpénz", "megjegyzes": "", "fotok": []}
    su = st.session_state["sos_uj"]
    if st.button("❌ SOS Varázsló bezárása", use_container_width=True):
        del st.session_state["sos_uj"]; st.session_state["aktiv_oldal"] = "fooldal"; st.rerun()
    import sos_bovites as sbov
    importlib.reload(sbov)
    sc1, sc2 = st.columns(3), st.columns(2)
    for si, sn in enumerate(["1. Helyszín", "2. Hiba", "3. Díj", "4. Fotók", "5. Aláírás"]):
        ct = sc1[si] if si < 3 else sc2[si - 3]
        if ct.button(sn, type="primary" if su["lepes"] == si else "secondary", key=f"msl_{si}", use_container_width=True):
            su["lepes"] = si; st.rerun()
    if sbov.render_sos_lepesek_1_4(su, sb, km): pass
    elif su["lepes"] == 4:
        st.subheader("5. SOS Aláírás & Felhőmentés")
        alairo_panel("MS_AL", "ms_al_btn", "ms_ut_al")
        prof_snap = dict(profil); u = su["ugyfel"]
        ssz_elo = su.get("elozetes_ssz") or km.uj_csomag_sorszam(sb, "SOS")
        su["elozetes_ssz"] = ssz_elo; ma_str = datetime.now().strftime("%Y.%m.%d.")
        cs_adat = sbov.osszeallit_sos_cs_adat(su, prof_snap, ssz_elo, ma_str, km, dok)
        veg = km.szam_tisztit(cs_adat.get("vegosszeg", 0))
        pdf_bytes = dok.general_hivatalos_dokumentum(cs_adat).getvalue()
        if st.button("👁️ SOS PDF Előnézet", use_container_width=True):
            dv = fitz.open(stream=pdf_bytes, filetype="pdf")
            for pi in range(len(dv)): st.image(dv.load_page(pi).get_pixmap(dpi=160).tobytes("png"), use_container_width=True)
            dv.close()
        if st.button("💾 SOS CSOMAG MENTÉSE", type="primary", use_container_width=True):
            if not u.get("nev", "").strip(): st.error("⚠️ Add meg a megrendelő nevét az 1. lépésben!")
            else:
                pdf_nev = f"{ssz_elo}_SOS_Munkalap.pdf"
                sb.storage.from_(km.BUCKET_NEV).upload(f"csomagok/{ssz_elo}/{pdf_nev}", pdf_bytes, {"content-type": "application/pdf", "x-upsert": "true"})
                elotte_lista, dok_lista = [], [{"cim": "SOS Hibaelhárítási Munkalap", "fajlnev": pdf_nev, "utvonal": f"csomagok/{ssz_elo}/{pdf_nev}", "datum": ma_str}]
                for fi, fk in enumerate(su["fotok"]):
                    fp = f"csomagok/{ssz_elo}/elotte/{fi+1}_{km.biztonsagos_nev(fk['nev'])}.jpg"
                    sb.storage.from_(km.BUCKET_NEV).upload(fp, fk["bytes"], {"content-type": "image/jpeg", "x-upsert": "true"})
                    elotte_lista.append({"nev": fk["nev"], "utvonal": fp})
                if su["fotok"]:
                    fpb = dok.general_fotodokumentacio_pdf(cs_adat, su["fotok"], "SOS KÁRHELYSZÍN").getvalue()
                    fpn = f"{ssz_elo}_SOS_Fotodokumentacio.pdf"
                    sb.storage.from_(km.BUCKET_NEV).upload(f"csomagok/{ssz_elo}/{fpn}", fpb, {"content-type": "application/pdf", "x-upsert": "true"})
                    dok_lista.append({"cim": "SOS Fotódokumentáció (PDF)", "fajlnev": fpn, "utvonal": f"csomagok/{ssz_elo}/{fpn}", "datum": ma_str})
                km.csomag_hozzaad_vagy_frissit(sb, {"sorszam": ssz_elo, "kategoria": "SOS", "dok_tipus": "SOS Hibaelhárítási Munkalap", "datum": ma_str, "statusz": "AKTÍV", "javito_forras": su.get("javito_forras", ""), "ugyfel": u, "vegosszeg": veg, "profil_pillanatkep": prof_snap, "dokumentumok": dok_lista, "fotok_elotte": elotte_lista, "fotok_kozben": [], "fotok_utana": []})
                del st.session_state["sos_uj"]; st.session_state["toast_msg"] = f"SOS mentés és rögzítés kész! ({ssz_elo})"; st.success(f"✅ SOS mentve: {ssz_elo}"); st.session_state["aktiv_oldal"] = "fooldal"; st.rerun()
    st.stop()

m1, m2, m3, m4, m5, m6 = st.tabs(["🏠 Varázslók", "📂 Dossziék", "📸 Fotók", "📦 Raktár", "📅 Naptár", "🗺️ Ügyfelek"])
with m1:
    st.subheader("⚡ Új dokumentum indítása")
    if st.button("📄 Új Tételes Árajánlat / Munkalap (6 lépés)", type="primary", use_container_width=True):
        if os.path.exists("ugyfel_alairas_akt.png"): os.remove("ugyfel_alairas_akt.png")
        st.session_state["aktiv_oldal"] = "uj_projekt"; st.rerun()
    if st.button("📜 Új Vállalkozási Szerződés (Ptk. 6:238. §)", type="primary", use_container_width=True):
        if os.path.exists("ugyfel_alairas_akt.png"): os.remove("ugyfel_alairas_akt.png")
        st.session_state["aktiv_oldal"] = "uj_szerzodes"; st.rerun()
    if st.button("🚨 Új SOS Hibaelhárítási Munkalap (5 lépés)", type="primary", use_container_width=True):
        if os.path.exists("ugyfel_alairas_akt.png"): os.remove("ugyfel_alairas_akt.png")
        st.session_state["aktiv_oldal"] = "sos_munka"; st.rerun()
with m2:
    st.subheader("📂 Dossziék & Szerződés Ajánlatból")
    cs_all = km.csomagok_betolt(sb)
    keres_d = st.text_input("🔍 Keresés név vagy sorszám alapján:", placeholder="Pl. PROJ-2026 vagy Kovács")
    szurt_cs = [c for c in cs_all if keres_d.lower() in f"{c.get('sorszam','')} {c.get('ugyfel',{}).get('nev','')}".lower()] if keres_d.strip() else cs_all[:20]
    for cs in szurt_cs:
        ssz = cs.get("sorszam", ""); u_c = cs.get("ugyfel", {})
        with st.expander(f"{'🚨' if cs.get('kategoria')=='SOS' else '📁'} {ssz} — {u_c.get('nev', '')} ({cs.get('datum', '')})"):
            if st.button("📸 Utólagos fotó hozzáadása (Utána / Egyedi felirat)", key=f"m_ft_{ssz}", use_container_width=True):
                st.session_state["foto_cel_ssz"] = ssz; st.session_state["toast_msg"] = f"Válaszd a Fotók fület! Kijelölve: {ssz}"; st.rerun()
            if st.button("📜 Vállalkozási Szerződés készítése ebből", key=f"m_sz_{ssz}", type="primary", use_container_width=True):
                import szerzodes_varazslo as szv_m
                a_s, m_s, _ = szv_m.ajanlat_osszegek_kinyer(cs); op_i = szv_m.opciok_betolt()
                if os.path.exists("ugyfel_alairas_akt.png"): os.remove("ugyfel_alairas_akt.png")
                st.session_state["szerz_uj"] = {"lepes": 0, "alap_ajanlat_ssz": ssz, "alap_ajanlat_datum": cs.get("datum", ""), "csatolva_csomaghoz": ssz, "elozetes_ssz": f"{ssz}-SZERZ", "ugyfel": dict(u_c), "munkavegzes_helye": "", "munka_targya": "Épületgépészeti / vízszerelési kivitelezési munkák elvégzése", "kezdes_datum": datetime.now().strftime("%Y.%m.%d."), "befejezes_datum": datetime.now().strftime("%Y.%m.%d."), "anyag_koltseg": a_s, "munkadij_koltseg": m_s, "afa_jelleg": "Bruttó / ÁFA-törvény szerint", "fizetesi_utem": "40% anyagelőleg munkakezdéskor, 60% végszámla műszaki átadáskor", "fizetesi_mod": "Átutalás (8 nap)", "jotallas_ido": "12 hónap (181/2003. Korm. rend. szerint)", "pipak": {k: {x: True for x in v} for k, v in op_i.items()}, "rogzitett": {0, 1, 2, 3}, "oldal_megj": {}}
                st.session_state["aktiv_oldal"] = "uj_szerzodes"; st.rerun()
            for dk in cs.get("dokumentumok", []):
                if st.button(f"📄 Letöltés: {dk.get('fajlnev')}", key=f"mdl_{ssz}_{dk.get('fajlnev')}", use_container_width=True):
                    pb = sb.storage.from_(km.BUCKET_NEV).download(dk["utvonal"])
                    st.download_button("⬇️ PDF megnyitása", data=pb, file_name=dk["fajlnev"], mime="application/pdf", key=f"mdlb_{ssz}_{dk.get('fajlnev')}", use_container_width=True)
with m3:
    st.subheader(_lbl("m3_cim", "📸 Helyszíni és Utólagos Fotók Feltöltése"))
    cs_f = km.csomagok_betolt(sb)
    if not cs_f: st.info("Előbb hozz létre egy csomagot!")
    else:
        op_lista = [f"{c['sorszam']} — {c.get('ugyfel', {}).get('nev', '')}" for c in cs_f]
        def_idx = next((i for i, c in enumerate(cs_f) if c.get("sorszam") == st.session_state.get("foto_cel_ssz")), 0)
        vp = st.selectbox("1. Csomag (SOS vagy Ajánlat):", op_lista, index=def_idx)
        kc = cs_f[op_lista.index(vp)]
        sablonok = _adm.get("foto_sablonok", ["Előtte állapot", "Közben (feltárás)", "Utána (helyreállítva)"])
        vf = st.selectbox("2. Fázis / Sablon:", sablonok)
        egyedi_felirat = st.text_input("3. Saját egyedi felirat a képek alá (opcionális):", placeholder="Pl. Utána - Cserélt csőszakasz nyomáspróbázva")
        vegso_cimke = egyedi_felirat.strip() if egyedi_felirat.strip() else vf
        mn = "".join(ch if ch.isalnum() else "_" for ch in vegso_cimke.lower())[:24].strip("_") or "utolagos"
        kn = "fotok_elotte" if "előtte" in vegso_cimke.lower() else ("fotok_kozben" if "közben" in vegso_cimke.lower() else "fotok_utana")
        fts = st.file_uploader("4. Fotók kiválasztása vagy fotózás:", type=["jpg", "jpeg", "png"], accept_multiple_files=True)
        if fts and st.button("📤 FOTÓK ÉS PDF MENTÉSE A CSOMAGBA", type="primary", use_container_width=True):
            fpl = []
            for idx, uf in enumerate(fts):
                ob, _ = km.kep_optimalizal(uf.getvalue())
                fn = f"{mn}_{datetime.now().strftime('%H%M%S')}_{idx+1}.jpg"
                fu = f"csomagok/{kc['sorszam']}/{mn}/{fn}"
                sb.storage.from_(km.BUCKET_NEV).upload(fu, ob, {"content-type": "image/jpeg", "x-upsert": "true"})
                kc.setdefault(kn, []).append({"nev": fn, "felirat": vegso_cimke, "utvonal": fu})
                fpl.append({"nev": f"{vegso_cimke} ({idx+1})", "bytes": ob})
            fpb = dok.general_fotodokumentacio_pdf({"sorszam": kc["sorszam"], "datum": datetime.now().strftime("%Y.%m.%d."), "ugyfel": kc.get("ugyfel", {}), "helyszin": kc.get("helyszin", ""), "fotok": fpl})
            fpn = f"{kc['sorszam']}_Foto_{mn}_{datetime.now().strftime('%H%M')}.pdf"; fpu = f"csomagok/{kc['sorszam']}/{fpn}"
            sb.storage.from_(km.BUCKET_NEV).upload(fpu, fpb, {"content-type": "application/pdf", "x-upsert": "true"})
            kc.setdefault("dokumentumok", []).append({"cim": f"Fotódokumentáció: {vegso_cimke}", "fajlnev": fpn, "utvonal": fpu})
            km.csomag_hozzaad_vagy_frissit(sb, kc); st.toast(f"Mentés kész! ({vegso_cimke})", icon="✅"); st.success(f"✅ {vegso_cimke} fotók + PDF mentve!")
with m4:
    st.subheader("📦 Szervizautó Raktár")
    rl = km.raktar_betolt(sb)
    for ir, rk in enumerate(rl):
        ma, mm = float(rk.get("mennyiseg", 0)), float(rk.get("min_keszlet", 2))
        with st.expander(f"{'🔴' if ma <= mm else '🟢'} {rk.get('nev', '')} — {ma} {rk.get('egyseg', 'db')}"):
            um = st.number_input("Készlet:", min_value=0.0, value=ma, step=1.0, key=f"mrk_{ir}")
            if st.button("💾 Mentés", key=f"mrks_{ir}", use_container_width=True):
                rl[ir]["mennyiseg"] = um; km.raktar_ment(sb, rl); st.session_state["toast_msg"] = "Raktárkészlet mentése kész!"; st.rerun()
with m5:
    naptar = km.naptar_betolt(sb); ma_s = str(date.today())
    st.subheader(f"📅 Munkák ({ma_s})")
    akt = [x for x in sorted(naptar, key=lambda k: k.get("datum", "")) if x.get("datum", "") >= ma_s]
    if not akt: st.info("🟢 Nincs közelgő feladat.")
    for ev in akt[:12]:
        st.info(f"**{ev.get('datum')} | {ev.get('idosav')}** — **{ev.get('ugyfel')}**: {ev.get('feladat')}")
        ti = km.tel_nemzetkozi(ev.get("telefon", ""))
        nv = f"https://google.com&destination={_up.quote(ev.get('cim', ev.get('feladat', '')))}&travelmode=driving"
        if ti:
            sz = km.ertesito_szoveg("indulas", ev.get("ugyfel", ""), ev.get("cim", ""), ev.get("idosav", ""), profil.get("cegnev", "CL-AquaPipe"), profil.get("telefon", "+36 30 657 5044"))
            wa, sm = f"https://wa.me{ti}?text={_up.quote(sz)}", f"sms:+{ti}?body={_up.quote(sz)}"
            st.markdown(f"<div style='display:flex;gap:6px;margin-bottom:10px;'><a href='{wa}' target='_blank' style='flex:1;text-align:center;background:#25D366;color:#FFF;padding:9px;border-radius:9px;font-weight:800;text-decoration:none;'>💬 WhatsApp</a><a href='{sm}' target='_blank' style='flex:1;text-align:center;background:#D4AF37;color:#0B2545;padding:9px;border-radius:9px;font-weight:800;text-decoration:none;'>✉️ SMS</a><a href='{nv}' target='_blank' style='flex:1;text-align:center;background:#1E88E5;color:#FFF;padding:9px;border-radius:9px;font-weight:800;text-decoration:none;'>🗺️ Útvonal</a></div>", unsafe_allow_html=True)
    ud = str(st.date_input("Dátum:", value=date.today(), key="mcd")); ui = st.selectbox("Idősáv:", [f"{h:02d}:00–{h+1:02d}:00" for h in range(23)], index=8); uu = st.text_input("Ügyfél:"); uf = st.text_input("Feladat:")
    if st.button("💾 NAPTÁR MENTÉS", type="primary", use_container_width=True) and (uu.strip() or uf.strip()):
        naptar.append({"id": datetime.now().strftime("%Y%m%d%H%M%S"), "datum": ud, "idosav": ui, "ugyfel": uu.strip() or "Ügyfél", "feladat": uf.strip(), "statusz": "Tervezett", "zarolt": False})
        km.naptar_ment(sb, naptar); st.session_state["toast_msg"] = "Naptárbejegyzés mentése kész!"; st.rerun()
with m6:
    st.subheader("👥 Ügyfelek & Navigáció")
    for u in km.ugyfelek_betolt(sb):
        tl, cm = u.get("telefon") or u.get("tel", ""), u.get("cim", "")
        nu = f"https://google.com&destination={_up.quote(cm)}&travelmode=driving"
        ui = km.tel_nemzetkozi(tl); um = km.ertesito_szoveg("indulas", u.get("nev", ""), cm, "egyeztetés szerint", profil.get("cegnev", "CL-AquaPipe"), profil.get("telefon", "+36 30 657 5044"))
        uw = f"https://wa.me{ui}?text={_up.quote(um)}" if ui else "#"; us = f"sms:+{ui}?body={_up.quote(um)}" if ui else "#"
        st.markdown(f"<div style='background:#FFF;color:#0B2545;border:2px solid #D4AF37;border-radius:10px;padding:10px;margin-bottom:8px;'><b>{u.get('nev')}</b><br>📍 {cm}<br>📞 <a href='tel:{tl}' style='color:#0B2545;font-weight:800;'>{tl}</a> | 🗺️ <a href='{nu}' target='_blank' style='color:#B8860B;font-weight:800;'>Útvonal</a><div style='display:flex;gap:8px;margin-top:8px;'><a href='{uw}' target='_blank' style='flex:1;text-align:center;background:#25D366;color:#FFF;padding:8px;border-radius:8px;font-weight:800;text-decoration:none;'>💬 WhatsApp</a><a href='{us}' target='_blank' style='flex:1;text-align:center;background:#0B2545;color:#D4AF37;padding:8px;border-radius:8px;font-weight:800;text-decoration:none;'>✉️ SMS</a></div></div>", unsafe_allow_html=True)

try:
    import bovitmeny_fogado as _bf
    _bf.csatlakozasi_pont("MOBIL_FOOLDAL", sb)
except Exception:
    pass
