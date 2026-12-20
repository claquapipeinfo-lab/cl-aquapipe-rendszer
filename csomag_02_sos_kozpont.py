import os, json, time, urllib.request, urllib.parse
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
        if b: return json.loads(b.decode("utf-8"))
    except Exception: pass
    return alap

def _sb_put_json(sb, utv, adat):
    raw = json.dumps(adat, ensure_ascii=False, indent=2).encode("utf-8")
    try: sb.storage.from_(km.BUCKET_NEV).upload(utv, raw, {"content-type": "application/json", "x-upsert": "true"})
    except Exception:
        req = urllib.request.Request(f"{sb.supabase_url}/storage/v1/object/{km.BUCKET_NEV}/{utv}", data=raw, method="POST")
        req.add_header("Authorization", f"Bearer {sb.supabase_key}"); req.add_header("apikey", sb.supabase_key); req.add_header("Content-Type", "application/json"); req.add_header("x-upsert", "true")
        with urllib.request.urlopen(req, timeout=25) as r: r.read()

def _sb_get_bytes(sb, utv):
    try: return sb.storage.from_(km.BUCKET_NEV).download(utv)
    except Exception: return None

def _push_kuld(csatorna, cim, uzenet, link=""):
    if not csatorna: return
    try:
        req = urllib.request.Request(f"https://ntfy.sh{csatorna}", data=uzenet.encode("utf-8"), method="POST")
        req.add_header("Title", cim.encode("latin-1", "ignore").decode("latin-1") or "CL-AquaPipe SOS")
        req.add_header("Priority", "urgent"); req.add_header("Tags", "wrench,speech_balloon")
        if link: req.add_header("Click", link)
        urllib.request.urlopen(req, timeout=8)
    except Exception: pass

def _hangjelzes():
    components.html("<script>try{var ctx=new(window.AudioContext||window.webkitAudioContext)();var o=ctx.createOscillator();var g=ctx.createGain();o.type='triangle';o.frequency.setValueAtTime(987,ctx.currentTime);o.frequency.setValueAtTime(1318,ctx.currentTime+0.14);g.gain.setValueAtTime(0.28,ctx.currentTime);o.connect(g);g.connect(ctx.destination);o.start();o.stop(ctx.currentTime+0.35);}catch(e){}</script>", height=0)

def oldal_bovites(hely_id, sb=None):
    if sb is None: sb = km.get_sb()
    qp = st.query_params
    if "sos_ert" in qp and qp["sos_ert"]: st.session_state["kiv_sos_bejovo"] = str(qp["sos_ert"]).strip(); st.session_state["sos_kp_nyitva"] = True
    if "sos_chat" in qp and qp["sos_chat"]: st.session_state["kiv_sos_chat"] = str(qp["sos_chat"]).strip(); st.session_state["sos_kp_nyitva"] = True
    idx = _sb_get_json(sb, "rendszer/sos_bejovo_index.json", [])
    uj_db = sum(1 for x in idx if not x.get("iktatva"))
    cimke = f"🚨 SOS Bejövő Központ ({uj_db} új)" if uj_db else "🚨 SOS Bejövő Központ & Ügyfél Chat"
    with st.sidebar:
        st.markdown("---")
        if st.button(cimke, type="primary" if uj_db else "secondary", use_container_width=True, key="btn_sos_kp_open"):
            st.session_state["sos_kp_nyitva"] = not st.session_state.get("sos_kp_nyitva", False); st.rerun()
    if hely_id != "MOBIL_SOS_FUL" and not st.session_state.get("sos_kp_nyitva", False) and not uj_db: return
    with st.expander(f"🚨 SOS BEJÖVŐ BEJELENTÉSEK ÉS PRIVÁT ÜGYFÉL CHAT ({uj_db} kezeletlen)", expanded=(hely_id == "MOBIL_SOS_FUL") or st.session_state.get("sos_kp_nyitva", False) or uj_db > 0):
        rb = _sb_get_json(sb, "rendszer/sos_kozpont_beallitas.json", {"mester_csatorna": "cl_aquapipe_sos_kozpont_2026", "ugyfel_url": "", "mobil_url": ""})
        with st.expander("⚙️ Lezárt képernyős telefonos értesítések és linkek beállítása", expanded=not bool(rb.get("ugyfel_url"))):
            c_m1, c_m2, c_m3 = st.columns(3)
            m_csat = c_m1.text_input("Saját ntfy csatornád neve:", value=rb.get("mester_csatorna", "cl_aquapipe_sos_kozpont_2026"), key="kp_m_csat")
            u_url = c_m2.text_input("Ügyfél SOS App webcíme (URL):", value=rb.get("ugyfel_url", ""), placeholder="https://streamlit.app", key="kp_u_url")
            m_url = c_m3.text_input("Központi Mobil App webcíme (URL):", value=rb.get("mobil_url", ""), placeholder="https://streamlit.app", key="kp_m_url")
            st.caption(f"📱 Telefonodon telepítsd az ingyenes **ntfy** appot és iratkozz fel erre a csatornára: **`{m_csat}`** — így lezárt képernyőn is hanggal jelez minden új bejelentés és üzenet!")
            if st.button("💾 Értesítési beállítások mentése", key="kp_save_cfg"):
                _sb_put_json(sb, "rendszer/sos_kozpont_beallitas.json", {"mester_csatorna": m_csat.strip(), "ugyfel_url": u_url.strip().rstrip("/"), "mobil_url": m_url.strip().rstrip("/")})
                st.success("✅ Beállítások elmentve!"); st.rerun()
        t_bej, t_chat = st.tabs([f"📥 Beérkező Bejelentések ({len(idx)})", "💬 Privát Ügyfél Üzenetváltás"])
        with t_bej:
            if not idx: st.info("Jelenleg nincs beérkezett ügyfél SOS bejelentés.")
            else:
                opciok = {f"{'🔴 ÚJ' if not x.get('iktatva') else '✅ IKTATVA'} | {x.get('datum','')} — {x.get('ugyfel_nev','')} ({x.get('cim','')}) [{x.get('bejovo_id','')}]": x.get("bejovo_id") for x in idx}
                val_cimke = st.selectbox("Válassz bejelentést:", list(opciok.keys()), key="kp_bej_sel")
                bid = opciok[val_cimke]
                csomag = _sb_get_json(sb, f"sos_bejovo/{bid}/adatcsomag.json", None)
                if csomag:
                    u = csomag.get("ugyfel", {})
                    st.markdown(f"**Bejelentő:** {u.get('nev','')} | **Tel:** `{u.get('tel','')}` | **Cím:** {u.get('cim','')} | **Ingatlan:** {csomag.get('ingatlan','')}")
                    if csomag.get("megjegyzes"): st.info(f"📝 Leírás: {csomag.get('megjegyzes')}")
                    fotok = csomag.get("fotok", [])
                    if fotok:
                        fcols = st.columns(min(len(fotok), 4))
                        for i, fk in enumerate(fotok):
                            fb = _sb_get_bytes(sb, fk.get("utvonal", ""))
                            if fb: fcols[i % 4].image(fb, caption=fk.get("nev", f"Fotó {i+1}"), use_container_width=True)
                    b_ml, b_aj, b_ch = st.columns(3)
                    if b_ml.button("🛠️ Munkalap Generálás & Iktatás", type="primary", use_container_width=True, key=f"kp_ml_{bid}"):
                        prof = km.profil_betolt(sb); ss = km.kovetkezo_sorszam(sb, "ML"); ma = datetime.now().strftime("%Y.%m.%d.")
                        jl = [dok.jelolonegyzet(csomag.get("hibak", {}).get(k, False), fel) for k, fel in sbov.sos_osszes_hiba_cimke() if csomag.get("hibak", {}).get(k, False)]
                        al_f = ""
                        if csomag.get("alairas_utvonal"):
                            ab = _sb_get_bytes(sb, csomag["alairas_utvonal"])
                            if ab: al_f = f"tmp_al_{bid}.png"; open(al_f, "wb").write(ab)
                        va_f = "vallalkozo_alairas.png" if os.path.exists("vallalkozo_alairas.png") else ""
                        adat_pdf = {"dok_cim": "SOS Hibaelhárítási Munkalap", "sorszam": ss, "datum": ma, "hivatkozas_fejlec": f"Bejelentés: {bid} | Ingatlan: {csomag.get('ingatlan','')}", "labjegyzet": "Ügyfél SOS bejelentés alapján iktatott munkalap.", "profil_pillanatkep": prof, "szakma_blokk": km.profil_szoveges_blokk(prof), "ugyfel_nev": u.get("nev",""), "ugyfel_cim": u.get("cim",""), "ugyfel_tel": u.get("tel",""), "ugyfel_email": u.get("email",""), "ugyfel_adoszam": u.get("adoszam",""), "fizetes": "Helyszíni egyeztetés szerint", "tetelek": [{"Megnevezés": "SOS sürgősségi kiszállás és hibaelhárítás", "Mennyiség": 1, "Egység": "alkalom", "Egységár": 18000, "Összesen": 18000}], "vegosszeg": "18 000", "torzs_szoveg": "BEJELENTETT HIBÁK:\n" + ("\n".join(jl) if jl else "Sürgős hibaelhárítás") + f"\n\nLEÍRÁS:\n{csomag.get('megjegyzes','')}", "ugyfel_alairas": al_f, "vallalkozo_alairas": va_f}
                        pbytes = dok.general_hivatalos_dokumentum(adat_pdf).getvalue()
                        if al_f and os.path.exists(al_f): os.remove(al_f)
                        km.iktatas_mentese(sb, "SOS Munkalap", ss, ma, u.get("nev",""), u.get("cim",""), u.get("tel",""), u.get("email",""), "18 000 Ft", adat_pdf, pbytes, [])
                        csomag["iktatva"] = True; csomag["sorszam"] = ss; _sb_put_json(f"sos_bejovo/{bid}/adatcsomag.json", csomag)
                        for it in idx:
                            if it.get("bejovo_id") == bid: it["iktatva"] = True
                        _sb_put_json(sb, "rendszer/sos_bejovo_index.json", idx)
                        st.success(f"✅ Iktatva a Központi Irattárba ({ss})!"); st.rerun()
                    if b_aj.button("📋 Árajánlat Generálás & Iktatás", use_container_width=True, key=f"kp_aj_{bid}"):
                        prof = km.profil_betolt(sb); ss = km.kovetkezo_sorszam(sb, "AJ"); ma = datetime.now().strftime("%Y.%m.%d.")
                        va_f = "vallalkozo_alairas.png" if os.path.exists("vallalkozo_alairas.png") else ""
                        adat_pdf = {"dok_cim": "Helyszíni Felmérés & Árajánlat", "sorszam": ss, "datum": ma, "hivatkozas_fejlec": f"SOS Bejelentés: {bid}", "labjegyzet": "Az ajánlat 15 napig érvényes.", "profil_pillanatkep": prof, "szakma_blokk": km.profil_szoveges_blokk(prof), "ugyfel_nev": u.get("nev",""), "ugyfel_cim": u.get("cim",""), "ugyfel_tel": u.get("tel",""), "ugyfel_email": u.get("email",""), "ugyfel_adoszam": u.get("adoszam",""), "fizetes": "Átutalás / Készpénz", "tetelek": [{"Megnevezés": "SOS kiszállás, műszeres diagnosztika és javítás", "Mennyiség": 1, "Egység": "alkalom", "Egységár": 25000, "Összesen": 25000}], "vegosszeg": "25 000", "torzs_szoveg": f"ÜGYFÉL ÁLTAL JELZETT PROBLÉMA:\n{csomag.get('megjegyzes','')}", "ugyfel_alairas": "", "vallalkozo_alairas": va_f}
                        pbytes = dok.general_hivatalos_dokumentum(adat_pdf).getvalue()
                        km.iktatas_mentese(sb, "Árajánlat", ss, ma, u.get("nev",""), u.get("cim",""), u.get("tel",""), u.get("email",""), "25 000 Ft", adat_pdf, pbytes, [])
                        st.success(f"✅ Árajánlat iktatva ({ss})!"); st.rerun()
                    if b_ch.button("💬 Megnyitás a Privát Chatben", use_container_width=True, key=f"kp_goch_{bid}"):
                        st.session_state["kiv_sos_chat"] = bid; st.rerun()
        with t_chat:
            if not idx: st.info("Még nincs aktív ügyfél chat szoba.")
            else:
                szobak = {f"{x.get('ugyfel_nev','')} — {x.get('cim','')} [{x.get('bejovo_id','')}]": x.get("bejovo_id") for x in idx}
                alap_k = next((k for k, v in szobak.items() if v == st.session_state.get("kiv_sos_chat")), list(szobak.keys())[0])
                val_sz = st.selectbox("Ügyfél beszélgetés kiválasztása:", list(szobak.keys()), index=list(szobak.keys()).index(alap_k), key="kp_ch_sel")
                szid = szobak[val_sz]; chat_utv = f"sos_chat/{szid}.json"; cadat = _sb_get_json(sb, chat_utv, None)
                if cadat:
                    if rb.get("ugyfel_url"): st.caption(f"🔗 Ügyfél közvetlen chat linkje: `{rb['ugyfel_url']}?szoba={szid}`")
                    uzk = cadat.get("uzenetek", [])
                    udb = len([u for u in uzk if u.get("kuldo") == "ugyfel"])
                    if st.session_state.get(f"kp_udb_{szid}") is not None and udb > st.session_state[f"kp_udb_{szid}"]:
                        _hangjelzes(); st.toast("🔔 Új ügyfél üzenet érkezett!", icon="💬")
                    st.session_state[f"kp_udb_{szid}"] = udb
                    for u in uzk:
                        who = "👤 Ügyfél" if u.get("kuldo") == "ugyfel" else "🛠️ Te (CL-AquaPipe)"
                        st.markdown(f"**{who}** ({u.get('ido','')}): {u.get('szoveg','')}")
                    ci, cb, cf = st.columns([4, 1.2, 1.2])
                    valasz = ci.text_input("Válasz az ügyfélnek:", key=f"kp_in_{szid}", label_visibility="collapsed", placeholder="Írd ide a válaszodat...")
                    if cb.button("📤 Küldés", type="primary", use_container_width=True, key=f"kp_send_{szid}") and valasz.strip():
                        uzk.append({"kuldo": "mester", "szoveg": valasz.strip(), "ido": datetime.now().strftime("%Y.%m.%d. %H:%M:%S")})
                        cadat["uzenetek"] = uzk; cadat["olvasatlan_mester"] = False; _sb_put_json(sb, chat_utv, cadat)
                        ulink = f"{rb['ugyfel_url']}?szoba={szid}" if rb.get("ugyfel_url") else ""
                        _push_kuld(cadat.get("ugyfel_csatorna", f"cl_aq_u_{szid.lower()}"), "CL-AquaPipe SOS Valasz", valasz.strip()[:180], ulink)
                        st.rerun()
                    if cf.button("🔄 Frissítés", use_container_width=True, key=f"kp_ref_{szid}"): st.rerun()
                    if st.checkbox("⚡ Élő chat figyelés (5 mp)", value=False, key=f"kp_auto_{szid}"): time.sleep(5); st.rerun()
