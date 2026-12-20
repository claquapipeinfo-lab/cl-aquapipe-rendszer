import os, json, time, uuid, random, sqlite3, urllib.request, urllib.parse
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components
import kozos_motor as km
import dokumentumok as dok
import sos_bovites as sbov

CEL_HELYEK = ["MINDEN"]

def _sb_get_json(sb, utv, alap=None):
    try:
        b = sb.storage.from_(km.BUCKET_NEV).download(utv)
        if b:
            return json.loads(b.decode("utf-8"))
    except Exception:
        pass
    return alap

def _sb_put_json(sb, utv, adat):
    raw = json.dumps(adat, ensure_ascii=False, indent=2).encode("utf-8")
    try:
        sb.storage.from_(km.BUCKET_NEV).upload(utv, raw, {"content-type": "application/json", "x-upsert": "true"})
    except Exception:
        req = urllib.request.Request(f"{sb.supabase_url}/storage/v1/object/{km.BUCKET_NEV}/{utv}", data=raw, method="POST")
        req.add_header("Authorization", f"Bearer {sb.supabase_key}")
        req.add_header("apikey", sb.supabase_key)
        req.add_header("Content-Type", "application/json")
        req.add_header("x-upsert", "true")
        with urllib.request.urlopen(req, timeout=25) as r:
            r.read()

def _sb_del_file(sb, utv):
    if not utv:
        return
    try:
        sb.storage.from_(km.BUCKET_NEV).remove([utv])
    except Exception:
        pass

def _sb_get_bytes(sb, utv):
    try:
        return sb.storage.from_(km.BUCKET_NEV).download(utv)
    except Exception:
        return None

def _push_kuld(csatorna, cim, uzenet, link=""):
    csat = str(csatorna or "").strip().strip("/")
    if not csat:
        return False
    try:
        req = urllib.request.Request("https://" + "ntfy.sh/" + csat, data=uzenet.encode("utf-8"), method="POST")
        req.add_header("Title", cim.encode("latin-1", "ignore").decode("latin-1") or "CL-AquaPipe SOS")
        req.add_header("Priority", "urgent")
        req.add_header("Tags", "rotating_light,wrench")
        if link:
            req.add_header("Click", link)
        with urllib.request.urlopen(req, timeout=10) as r:
            r.read()
        return True
    except Exception:
        return False

def _hangjelzes():
    components.html("<script>try{var ctx=new(window.AudioContext||window.webkitAudioContext)();var o=ctx.createOscillator();var g=ctx.createGain();o.type='triangle';o.frequency.setValueAtTime(987,ctx.currentTime);o.frequency.setValueAtTime(1318,ctx.currentTime+0.14);g.gain.setValueAtTime(0.32,ctx.currentTime);o.connect(g);g.connect(ctx.destination);o.start();o.stop(ctx.currentTime+0.42);}catch(e){}</script>", height=0)

def _ugyfel_torzsbe_rogzit(sb, u, ingatlan=""):
    nev = str(u.get("nev", "")).strip()
    tel = str(u.get("tel", "")).strip()
    if not nev:
        return ""
    torzs = _sb_get_json(sb, "rendszer/ugyfel_torzs.json", [])
    if not isinstance(torzs, list):
        torzs = []
    meglevo = next((x for x in torzs if (tel and str(x.get("tel", "")).strip() == tel) or str(x.get("nev", "")).strip().lower() == nev.lower()), None)
    if meglevo:
        if not meglevo.get("ugyfel_kod"):
            meglevo["ugyfel_kod"] = f"AQ-{random.randint(1000, 9999)}"
        for k_mezo in ("cim", "email", "adoszam"):
            if u.get(k_mezo):
                meglevo[k_mezo] = u[k_mezo]
        if ingatlan:
            meglevo["ingatlan"] = ingatlan
        kod = meglevo["ugyfel_kod"]
    else:
        kod = str(u.get("ugyfel_kod", "")).strip() or f"AQ-{random.randint(1000, 9999)}"
        torzs.append({"ugyfel_kod": kod, "nev": nev, "irsz": u.get("irsz", ""), "varos": u.get("varos", ""), "utca": u.get("utca", ""), "cim": u.get("cim", ""), "tel": tel, "email": u.get("email", ""), "adoszam": u.get("adoszam", ""), "ingatlan": ingatlan or "Családi ház", "letrehozva": datetime.now().strftime("%Y.%m.%d.")})
    _sb_put_json(sb, "rendszer/ugyfel_torzs.json", torzs)
    try:
        conn = sqlite3.connect("cl_aquapipe.db", check_same_thread=False)
        cur = conn.cursor()
        cur.execute("SELECT id FROM ugyfelek WHERE nev = ? OR (telefon != '' AND telefon = ?)", (nev, tel))
        if not cur.fetchone():
            cur.execute("INSERT INTO ugyfelek (nev, cim, telefon, email, adoszam, ingatlan, megjegyzes, letrehozva) VALUES (?,?,?,?,?,?,?,?)",
                        (nev, u.get("cim", ""), tel, u.get("email", ""), u.get("adoszam", ""), ingatlan or "Családi ház", f"SOS Ügyfélkód: {kod}", datetime.now().strftime("%Y.%m.%d.")))
            conn.commit()
        conn.close()
    except Exception:
        pass
    return kod

def _opciok_szinkron_betolt(sb):
    alap = sbov.opciok_betolt()
    felho_op = _sb_get_json(sb, "rendszer/sos_ugyfel_opciok.json", None)
    if isinstance(felho_op, dict):
        for k, v in felho_op.items():
            alap[k] = v
    if "alapdij" not in alap:
        alap["alapdij"] = 18000
    return alap

def oldal_bovites(hely_id, sb=None):
    if sb is None:
        sb = km.get_sb()
    qp = st.query_params
    if "sos_ert" in qp and qp["sos_ert"]:
        st.session_state["kiv_sos_bejovo"] = str(qp["sos_ert"]).strip()
        st.session_state["sos_kp_nyitva"] = True
    if "sos_chat" in qp and qp["sos_chat"]:
        st.session_state["kiv_sos_chat"] = str(qp["sos_chat"]).strip()
        st.session_state["sos_kp_nyitva"] = True

    idx = _sb_get_json(sb, "rendszer/sos_bejovo_index.json", [])
    uj_db = sum(1 for x in idx if not x.get("iktatva"))
    if st.session_state.get("kp_utolso_idx_db") is not None and len(idx) > st.session_state["kp_utolso_idx_db"]:
        _hangjelzes()
        st.toast("🚨 ÚJ SOS HIBABEJELENTÉS ÉRKEZETT!", icon="🚨")
        st.error("🚨 FIGYELEM: ÚJ SOS HIBABEJELENTÉS ÉRKEZETT! Nyisd meg az SOS Bejövő Központot!")
    st.session_state["kp_utolso_idx_db"] = len(idx)

    cimke = f"🚨 SOS Bejövő Központ ({uj_db} új)" if uj_db else "🚨 SOS Bejövő Központ & Ügyfél Chat"
    with st.sidebar:
        st.markdown("---")
        if st.button(cimke, type="primary" if uj_db else "secondary", use_container_width=True, key="btn_sos_kp_open"):
            st.session_state["sos_kp_nyitva"] = not st.session_state.get("sos_kp_nyitva", False)
            st.rerun()

    if not st.session_state.get("sos_kp_nyitva", False):
        return

    rb = _sb_get_json(sb, "rendszer/sos_kozpont_beallitas.json", {})
    m_csat = rb.get("mester_csatorna", "cl_aquapipe_sos_kozpont_2026")
    op_adat = _opciok_szinkron_betolt(sb)

    with st.container(border=True):
        h1, h2 = st.columns([5, 1])
        h1.markdown("### 🚨 CL-AquaPipe — Központi SOS Bejövő & Ügyfél Kommunikáció")
        if h2.button("✖ Bezárás", use_container_width=True, key="btn_sos_kp_close"):
            st.session_state["sos_kp_nyitva"] = False
            st.rerun()

        with st.expander("⚙️ Lezárt képernyős telefonos értesítések és linkek beállítása", expanded=False):
            c_m1, c_m2, c_m3 = st.columns(3)
            m_csat_in = c_m1.text_input("Saját ntfy csatornád neve:", value=m_csat, key="kp_ntfy_csat")
            u_url = c_m2.text_input("Ügyfél SOS App webcíme (URL):", value=rb.get("ugyfel_url", "https://streamlit.app"), key="kp_u_url")
            m_url = c_m3.text_input("Központi Mobil App webcíme (URL):", value=rb.get("mobil_url", "https://streamlit.app"), key="kp_m_url")
            st.caption(f"📱 Telefonodon az ingyenes **ntfy** appban iratkozz fel erre a csatornára: **`{m_csat_in.strip()}`**")
            cb1, cb2 = st.columns(2)
            if cb1.button("💾 Értesítési beállítások mentése", use_container_width=True, key="kp_save_cfg"):
                _sb_put_json(sb, "rendszer/sos_kozpont_beallitas.json", {"mester_csatorna": m_csat_in.strip(), "ugyfel_url": u_url.strip().rstrip("/"), "mobil_url": m_url.strip().rstrip("/")})
                st.success("✅ Beállítások elmentve!")
                st.rerun()
            if cb2.button("🔔 Teszt Push Értesítés Küldése a Telefonomra", use_container_width=True, key="kp_test_push"):
                ok = _push_kuld(m_csat_in.strip(), "CL-AquaPipe SOS Teszt", "Sikeres kapcsolat! Lezart kepernyon is mukodik a riasztas.", m_url.strip())
                if ok:
                    st.success("✅ Teszt értesítés elküldve! Ellenőrizd a telefonodat!")
                else:
                    st.error("⚠️ Nem sikerült elküldeni az értesítést!")

        t_bej, t_chat, t_opt = st.tabs([f"📥 Beérkező Bejelentések ({len(idx)})", "💬 Privát Ügyfél Üzenetváltás", "🛠️ Ügyfél App Opciók Szerkesztése"])

        with t_bej:
            if not idx:
                st.info("Jelenleg nincs beérkezett ügyfél SOS hibabejelentés.")
            else:
                opciok_map = {f"{'✅ IKTATVA' if x.get('iktatva') else '🔴 ÚJ'} | {x.get('datum','')} — {x.get('ugyfel_nev','')} ({x.get('cim','')}) [{x.get('bejovo_id','')}]": x.get("bejovo_id") for x in idx}
                alap_cimke = next((k for k, v in opciok_map.items() if v == st.session_state.get("kiv_sos_bejovo")), list(opciok_map.keys())[0])
                val_cimke = st.selectbox("Válassz bejelentést:", list(opciok_map.keys()), index=list(opciok_map.keys()).index(alap_cimke), key="kp_sel_bej")
                bid = opciok_map[val_cimke]
                csomag = _sb_get_json(sb, f"sos_bejovo/{bid}/adatcsomag.json", None)
                if csomag:
                    u = csomag.get("ugyfel", {})
                    teljes_cim = u.get("cim", "").strip()
                    ukod = u.get("ugyfel_kod", "")
                    if not ukod and u.get("nev"):
                        ukod = _ugyfel_torzsbe_rogzit(sb, u, csomag.get("ingatlan", ""))
                        u["ugyfel_kod"] = ukod
                        csomag["ugyfel"] = u
                        _sb_put_json(sb, f"sos_bejovo/{bid}/adatcsomag.json", csomag)

                    st.markdown(f"**Bejelentő:** {u.get('nev','')} (`Ügyfélkód: {ukod or 'Nincs'}`) | **Tel:** `{u.get('tel','')}` | **E-mail:** `{u.get('email','-')}` | **Adószám:** `{u.get('adoszam','-')}`")
                    st.markdown(f"**Helyszín:** {teljes_cim} | **Ingatlan:** {csomag.get('ingatlan','')} | **Bejelentés ideje:** {csomag.get('bejelentes','')}")

                    if teljes_cim:
                        maps_url = "https://google.com" + urllib.parse.quote(teljes_cim) + "&travelmode=driving"
                        st.link_button("🗺️ Útvonaltervezés indítása az aktuális helyemtől (Google Maps)", maps_url, type="primary", use_container_width=True)

                    with st.expander("📄 Beküldött Teljes Hibabejelentő Adatlap & Aláírás Megtekintése", expanded=True):
                        hibak_dict = csomag.get("hibak", {})
                        jelolt_hibak = [fel for k_h, fel in sbov.sos_osszes_hiba_cimke() if hibak_dict.get(k_h, False)]
                        if jelolt_hibak:
                            st.markdown("**Bejelölt hibatípusok:**")
                            for jh in jelolt_hibak:
                                st.markdown(f"- ☑️ {jh}")
                        else:
                            st.markdown("**Bejelölt hibatípusok:** Általános sürgősségi hibaelhárítás")
                        if csomag.get("megjegyzes"):
                            st.info("📝 **Ügyfél részletes leírása:**\n\n" + str(csomag.get("megjegyzes")))
                        if csomag.get("alairas_utvonal"):
                            ab = _sb_get_bytes(sb, csomag["alairas_utvonal"])
                            if ab:
                                st.markdown("**Megrendelő digitális aláírása:**")
                                st.image(ab, width=280)

                    fotok = csomag.get("fotok", [])
                    if fotok:
                        st.markdown(f"**📸 Csatolt helyszíni fotók ({len(fotok)} db):**")
                        fcols = st.columns(min(len(fotok), 4))
                        for i, fk in enumerate(fotok):
                            fb = _sb_get_bytes(sb, fk.get("utvonal", ""))
                            if fb:
                                fcols[i % 4].image(fb, caption=fk.get("nev", f"Fotó {i+1}"), use_container_width=True)

                    jl = [dok.jelolonegyzet(csomag.get("hibak", {}).get(k_h, False), fel) for k_h, fel in sbov.sos_osszes_hiba_cimke() if csomag.get("hibak", {}).get(k_h, False)]
                    alapdij = int(op_adat.get("alapdij", 18000))
                    alapdij_str = f"{alapdij:,}".replace(",", " ")

                    b_ml, b_aj, b_ch, b_del = st.columns(4)
                    if b_ml.button("🛠️ Munkalap Generálás & Iktatás", type="primary", use_container_width=True, key=f"kp_ml_{bid}"):
                        prof = km.profil_betolt(sb)
                        ss = km.kovetkezo_sorszam(sb, "SOS")
                        ma = datetime.now().strftime("%Y.%m.%d.")
                        al_f = ""
                        if csomag.get("alairas_utvonal"):
                            ab = _sb_get_bytes(sb, csomag["alairas_utvonal"])
                            if ab:
                                al_f = f"tmp_al_{bid}.png"
                                open(al_f, "wb").write(ab)
                        va_f = "vallalkozo_alairas.png" if os.path.exists("vallalkozo_alairas.png") else ""
                        adat_pdf = {"dok_cim": "SOS Hibaelhárítási Munkalap", "sorszam": ss, "datum": ma, "hivatkozas_fejlec": f"Bejelentés: {bid} | Ügyfélkód: {ukod}", "labjegyzet": "Ügyfél SOS bejelentés alapján iktatott munkalap.", "profil_pillanatkep": prof, "szakma_blokk": km.profil_szoveges_blokk(prof), "ugyfel_nev": u.get("nev", ""), "ugyfel_cim": teljes_cim, "ugyfel_tel": u.get("tel", ""), "ugyfel_email": u.get("email", ""), "ugyfel_adoszam": u.get("adoszam", ""), "fizetes": "Helyszíni egyeztetés szerint", "tetelek": [{"Megnevezés": "SOS sürgősségi kiszállás és hibaelhárítás", "Mennyiség": 1, "Egység": "alkalom", "Egységár": alapdij, "Összesen": alapdij}], "vegosszeg": alapdij_str, "torzs_szoveg": "BEJELENTETT HIBÁK:\n" + ("\n".join(jl) if jl else "Sürgős hibaelhárítás") + f"\n\nLEÍRÁS:\n{csomag.get('megjegyzes','')}", "ugyfel_alairas": al_f, "vallalkozo_alairas": va_f}
                        pbytes = dok.general_hivatalos_dokumentum(adat_pdf).getvalue()
                        if al_f and os.path.exists(al_f):
                            os.remove(al_f)
                        km.iktatas_mentese(sb, "SOS Munkalap", ss, ma, u.get("nev", ""), teljes_cim, u.get("tel", ""), u.get("email", ""), f"{alapdij_str} Ft", adat_pdf, pbytes, [])
                        _ugyfel_torzsbe_rogzit(sb, u, csomag.get("ingatlan", ""))
                        csomag["iktatva"] = True
                        csomag["sorszam"] = ss
                        _sb_put_json(sb, f"sos_bejovo/{bid}/adatcsomag.json", csomag)
                        for it in idx:
                            if it.get("bejovo_id") == bid:
                                it["iktatva"] = True
                        _sb_put_json(sb, "rendszer/sos_bejovo_index.json", idx)
                        st.session_state[f"kesz_pdf_{bid}"] = (f"{ss}_SOS_Munkalap.pdf", pbytes)
                        st.success(f"✅ Munkalap iktatva ({ss})!")

                    if b_aj.button("📋 Árajánlat Generálás & Iktatás", use_container_width=True, key=f"kp_aj_{bid}"):
                        prof = km.profil_betolt(sb)
                        ss = km.kovetkezo_sorszam(sb, "AJ")
                        ma = datetime.now().strftime("%Y.%m.%d.")
                        va_f = "vallalkozo_alairas.png" if os.path.exists("vallalkozo_alairas.png") else ""
                        adat_pdf = {"dok_cim": "Helyszíni Felmérés & Árajánlat", "sorszam": ss, "datum": ma, "hivatkozas_fejlec": f"SOS Bejelentés: {bid} | Ügyfélkód: {ukod}", "labjegyzet": "Az ajánlat 15 napig érvényes.", "profil_pillanatkep": prof, "szakma_blokk": km.profil_szoveges_blokk(prof), "ugyfel_nev": u.get("nev", ""), "ugyfel_cim": teljes_cim, "ugyfel_tel": u.get("tel", ""), "ugyfel_email": u.get("email", ""), "ugyfel_adoszam": u.get("adoszam", ""), "fizetes": "Átutalás / Készpénz", "tetelek": [{"Megnevezés": "SOS kiszállás, műszeres diagnosztika és javítás", "Mennyiség": 1, "Egység": "alkalom", "Egységár": 25000, "Összesen": 25000}], "vegosszeg": "25 000", "torzs_szoveg": "BEJELENTETT HIBÁK:\n" + ("\n".join(jl) if jl else "Sürgős hibaelhárítás") + f"\n\nÜGYFÉL ÁLTAL JELZETT PROBLÉMA:\n{csomag.get('megjegyzes','')}", "ugyfel_alairas": "", "vallalkozo_alairas": va_f}
                        pbytes = dok.general_hivatalos_dokumentum(adat_pdf).getvalue()
                        km.iktatas_mentese(sb, "Árajánlat", ss, ma, u.get("nev", ""), teljes_cim, u.get("tel", ""), u.get("email", ""), "25 000 Ft", adat_pdf, pbytes, [])
                        _ugyfel_torzsbe_rogzit(sb, u, csomag.get("ingatlan", ""))
                        st.session_state[f"kesz_pdf_{bid}"] = (f"{ss}_Arajanlat.pdf", pbytes)
                        st.success(f"✅ Árajánlat iktatva ({ss})!")

                    if b_ch.button("💬 Megnyitás a Privát Chatben", use_container_width=True, key=f"kp_goch_{bid}"):
                        st.session_state["kiv_sos_chat"] = bid
                        st.rerun()

                    if b_del.button("🗑️ Bejelentés Törlése", use_container_width=True, key=f"kp_del_{bid}"):
                        for fk in csomag.get("fotok", []):
                            _sb_del_file(sb, fk.get("utvonal", ""))
                        _sb_del_file(sb, csomag.get("alairas_utvonal", ""))
                        _sb_del_file(sb, f"sos_bejovo/{bid}/adatcsomag.json")
                        _sb_del_file(sb, f"sos_chat/{bid}.json")
                        uj_idx = [x for x in idx if x.get("bejovo_id") != bid]
                        _sb_put_json(sb, "rendszer/sos_bejovo_index.json", uj_idx)
                        st.success("🗑️ A hibabejelentés véglegesen törölve!")
                        st.rerun()

                    if f"kesz_pdf_{bid}" in st.session_state:
                        fn_dl, b_dl = st.session_state[f"kesz_pdf_{bid}"]
                        st.download_button(f"📥 Elkészült PDF letöltése ({fn_dl})", data=b_dl, file_name=fn_dl, mime="application/pdf", use_container_width=True, key=f"dl_gen_{bid}")

        with t_chat:
            if not idx:
                st.info("Még nincs aktív ügyfél chat szoba.")
            else:
                szobak = {f"{x.get('ugyfel_nev','')} — {x.get('cim','')} [{x.get('bejovo_id','')}]": x.get("bejovo_id") for x in idx}
                alap_k = next((k for k, v in szobak.items() if v == st.session_state.get("kiv_sos_chat")), list(szobak.keys())[0])
                val_sz = st.selectbox("Ügyfél beszélgetés kiválasztása:", list(szobak.keys()), index=list(szobak.keys()).index(alap_k), key="kp_ch_sel")
                szid = szobak[val_sz]
                chat_utv = f"sos_chat/{szid}.json"

                @st.fragment(run_every=4)
                def _kp_elo_chat_ablak():
                    cadat = _sb_get_json(sb, chat_utv, None)
                    if not cadat:
                        st.warning("A chat szoba még nem jött létre.")
                        return
                    if rb.get("ugyfel_url"):
                        st.caption(f"🔗 Ügyfél közvetlen chat linkje: `{rb['ugyfel_url']}?szoba={szid}`")
                    uzk = cadat.get("uzenetek", [])
                    udb = len([u for u in uzk if u.get("kuldo") == "ugyfel"])
                    if st.session_state.get(f"kp_udb_{szid}") is not None and udb > st.session_state[f"kp_udb_{szid}"]:
                        _hangjelzes()
                        st.toast("🔔 Új ügyfél üzenet érkezett!", icon="💬")
                    st.session_state[f"kp_udb_{szid}"] = udb
                    with st.container(border=True):
                        if not uzk:
                            st.caption("Még nincs üzenet a beszélgetésben.")
                        for u in uzk:
                            who = "👤 Ügyfél" if u.get("kuldo") == "ugyfel" else "🛠️ Te (CL-AquaPipe)"
                            st.markdown(f"**{who}** ({u.get('ido','')}): {u.get('szoveg','')}")

                _kp_elo_chat_ablak()
                ci, cb, cf = st.columns([4, 1.2, 1.2])
                valasz = ci.text_input("Válasz az ügyfélnek:", key=f"kp_in_{szid}", label_visibility="collapsed", placeholder="Írd ide a válaszodat...")
                if cb.button("📤 Küldés", type="primary", use_container_width=True, key=f"kp_send_{szid}") and valasz.strip():
                    cadat = _sb_get_json(sb, chat_utv, {"uzenetek": []})
                    uzk = cadat.get("uzenetek", [])
                    uzk.append({"kuldo": "mester", "szoveg": valasz.strip(), "ido": datetime.now().strftime("%Y.%m.%d. %H:%M:%S")})
                    cadat["uzenetek"] = uzk
                    cadat["olvasatlan_mester"] = False
                    _sb_put_json(sb, chat_utv, cadat)
                    ulink = f"{rb['ugyfel_url']}?szoba={szid}" if rb.get("ugyfel_url") else ""
                    _push_kuld(cadat.get("ugyfel_csatorna", f"cl_aq_u_{szid.lower()}"), "CL-AquaPipe SOS Valasz", valasz.strip()[:180], ulink)
                    st.rerun()
                if cf.button("🔄 Frissítés", use_container_width=True, key=f"kp_ref_{szid}"):
                    st.rerun()

        with t_opt:
            st.markdown("Itt módosíthatod az **Ügyfél SOS Applikációban** megjelenő választható opciókat és alapdíjat.")
            uj_alapdij = st.number_input("SOS kiszállási és hibafeltárási alapdíj (Ft):", min_value=0, step=1000, value=int(op_adat.get("alapdij", 18000)), key="opt_alapdij")
            ing_txt = st.text_area("Ingatlantípusok (soronként egy):", value="\n".join(op_adat.get("ingatlan", [])), height=110, key="opt_ing")
            oc1, oc2, oc3 = st.columns(3)
            viz_txt = oc1.text_area("Vízszerelési hibák (soronként egy):", value="\n".join([x[1] for x in op_adat.get("hibak_viz", [])]), height=160, key="opt_viz")
            dug_txt = oc2.text_area("Duguláselhárítási hibák (soronként egy):", value="\n".join([x[1] for x in op_adat.get("hibak_dugulas", [])]), height=160, key="opt_dug")
            kar_txt = oc3.text_area("Kármentesítési opciók (soronként egy):", value="\n".join([x[1] for x in op_adat.get("hibak_karmentes", [])]), height=160, key="opt_kar")
            if st.button("💾 Ügyfél Applikáció Opciók Mentése & Szinkronizálása", type="primary", use_container_width=True, key="opt_save_btn"):
                def _lista_epites(szoveg, prefix):
                    sorok = [s.strip() for s in szoveg.splitlines() if s.strip()]
                    return [[f"{prefix}_{i+1}", s, False] for i, s in enumerate(sorok)]
                uj_op = {"alapdij": int(uj_alapdij), "ingatlan": [s.strip() for s in ing_txt.splitlines() if s.strip()] or ["Családi ház"], "fizetes": op_adat.get("fizetes", ["Készpénz", "Azonnali átutalás"]), "hibak_viz": _lista_epites(viz_txt, "viz"), "hibak_dugulas": _lista_epites(dug_txt, "dug"), "hibak_karmentes": _lista_epites(kar_txt, "kar")}
                sbov.opciok_ment(uj_op)
                _sb_put_json(sb, "rendszer/sos_ugyfel_opciok.json", uj_op)
                st.success("✅ Az ügyfél applikáció opciói sikeresen mentve!")
                st.rerun()
