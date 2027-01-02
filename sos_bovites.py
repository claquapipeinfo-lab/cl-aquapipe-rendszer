import magyar_cim_motor as mcm
import kiszallas_kozponti as kk
import json, os, streamlit as st
FAJL = "sos_opciok.json"
ALAP_SOS_OPCIOK = {
    "ingatlan": ["Családi ház", "Társasházi lakás", "Üzlethelyiség / Iroda", "Ipari / Telephely"],
    "fizetes": ["Készpénz", "Azonnali átutalás", "Bankkártya / POS", "Átutalás (8 nap)"],
    "hibak_viz": [["csotores_fal", "Csőtörés falban / aljzatban", False], ["flexibilis_cso", "Flexibilis bekötőcső szakadás", False], ["elzaro_hiba", "Főelzáró / sarokszelep hiba", False], ["bojler_folyas", "Bojler / tároló meghibásodás", False], ["futes_szivargas", "Fűtési rendszer / kazán szivárgás", False], ["fagykar", "Fagykár miatti vezetéksérülés", False]],
    "hibak_dugulas": [["dugulas_mosogato", "Mosogató / padlóösszefolyó dugulás", False], ["dugulas_wc", "WC / főstrang dugulás", False], ["gepi_spiral", "Gépi spirálos duguláselhárítás", False], ["magasnyomasu", "Magasnyomású (WOMA) mosatás", False], ["elontes_elharitas", "Elöntés / vízmentesítés elvégezve", False]],
    "hibak_karmentes": [["azonnali_elzaras", "Azonnali elzárás & nyomásmentesítés", True], ["szakaszolas", "Hibás szakasz kizárása / szakaszolás", False], ["ideiglenes", "Ideiglenes kármentő javítás", True], ["vegleges_javitas", "Végleges műszaki helyreállítás", True], ["nyomasproba_ok", "Üzemi nyomáspróba megfelelt", True], ["biztosito_dok", "Lakásbiztosítói kárrendezési igazolás", True]]
}
def opciok_betolt():
    adat = json.loads(json.dumps(ALAP_SOS_OPCIOK))
    if os.path.exists(FAJL):
        try:
            with open(FAJL, encoding="utf-8") as f: mentett = json.load(f)
            for k, v in mentett.items(): adat[k] = v
        except Exception: pass
    return adat
def opciok_ment(adat):
    with open(FAJL, "w", encoding="utf-8") as f: json.dump(adat, f, ensure_ascii=False, indent=2)
def sos_valaszto(cim, kategoria, aktualis_val, key_pref):
    op_adat = opciok_betolt()
    lista = list(op_adat.get(kategoria, []))
    if aktualis_val and aktualis_val not in lista: lista = [aktualis_val] + lista
    if not lista: lista = ["-"]
    idx = lista.index(aktualis_val) if aktualis_val in lista else 0
    val = st.selectbox(cim, lista, index=idx, key=f"{key_pref}_sel")
    c_a, c_b, c_c = st.columns([2.6, 1.2, 1.2])
    uj_op = c_a.text_input("Új opció:", key=f"{key_pref}_uj_in", label_visibility="collapsed", placeholder="Új opció hozzáadása...")
    if c_b.button("➕ Hozzáadás", key=f"{key_pref}_add", use_container_width=True) and uj_op.strip():
        if uj_op.strip() not in op_adat[kategoria]:
            op_adat[kategoria].append(uj_op.strip())
            opciok_ment(op_adat)
        st.rerun()
    if c_c.button("🗑️ Törlés", key=f"{key_pref}_del", use_container_width=True):
        if val in op_adat[kategoria] and len(op_adat[kategoria]) > 1:
            op_adat[kategoria].remove(val)
            opciok_ment(op_adat)
            st.rerun()
    return val
def sos_ugyfel_extra_cellak(su):
    if "ugyfel_extra" not in su: su["ugyfel_extra"] = []
    st.markdown("**➕ Egyedi ügyfél / helyszíni adatcellák**")
    for idx, cella in enumerate(list(su["ugyfel_extra"])):
        ec1, ec2, ec3 = st.columns([1.8, 3.2, 0.6])
        cella["cimke"] = ec1.text_input("Mező neve", value=cella.get("cimke", ""), key=f"sue_k_{idx}", label_visibility="collapsed", placeholder="pl. Biztosító / Kötvényszám")
        cella["ertek"] = ec2.text_input("Mező értéke", value=cella.get("ertek", ""), key=f"sue_v_{idx}", label_visibility="collapsed", placeholder="pl. Allianz - 12345678")
        if ec3.button("🗑️", key=f"sue_del_{idx}"):
            su["ugyfel_extra"].pop(idx); st.rerun()
    ac1, ac2 = st.columns([3.5, 1.5])
    uj_cimke = ac1.text_input("Új adatcella:", key="sue_uj_cimke", label_visibility="collapsed", placeholder="Új adatcella neve (pl. Helyrajzi szám, Kapukód)...")
    if ac2.button("➕ Adatcella hozzáadása", key="sue_add_btn", use_container_width=True):
        su["ugyfel_extra"].append({"cimke": uj_cimke.strip() if uj_cimke.strip() else "Egyéb adat", "ertek": ""}); st.rerun()
def sos_pipa_csoport(su, cim, kategoria, key_pref):
    st.markdown(f"**{cim}**")
    hb = su["hibak"]
    op_adat = opciok_betolt()
    lista = op_adat.get(kategoria, [])
    for idx, elem in enumerate(list(lista)):
        kulcs, felirat, alap_ertek = elem[0], elem[1], elem[2]
        pc1, pc2 = st.columns([5.2, 0.8])
        hb[kulcs] = pc1.checkbox(felirat, value=hb.get(kulcs, alap_ertek), key=f"{key_pref}_cb_{kulcs}")
        if pc2.button("🗑️", key=f"{key_pref}_del_{idx}"):
            op_adat[kategoria].pop(idx); opciok_ment(op_adat); hb.pop(kulcs, None); st.rerun()
    nc1, nc2 = st.columns([4.2, 1.8])
    uj_sz = nc1.text_input("Új jelölőnégyzet:", key=f"{key_pref}_uj_txt", label_visibility="collapsed", placeholder="Új opció hozzáadása...")
    if nc2.button("➕ Hozzáadás", key=f"{key_pref}_uj_btn", use_container_width=True) and uj_sz.strip():
        uj_k = f"egyedi_{key_pref}_{len(lista)+1}_{abs(hash(uj_sz.strip())) % 10000}"
        op_adat[kategoria].append([uj_k, uj_sz.strip(), True]); opciok_ment(op_adat); hb[uj_k] = True; st.rerun()
def sos_osszes_hiba_cimke():
    op_adat = opciok_betolt()
    return [(e[0], e[1]) for kat in ("hibak_viz", "hibak_dugulas", "hibak_karmentes") for e in op_adat.get(kat, [])]
def sos_nav_gombok(su, oldal_idx, kov_idx, kihagy_callback=None):
    st.markdown("---")
    mj_k = f"sos_megj_{oldal_idx}"
    su.setdefault("oldal_megj", {})[mj_k] = st.text_area("Megjegyzés ehhez az oldalhoz (opcionális):", value=su.get("oldal_megj", {}).get(mj_k, ""), height=70, key=f"ta_{mj_k}")
    if isinstance(su.get("rogzitett_oldalak"), set): su["rogzitett_oldalak"] = list(su["rogzitett_oldalak"])
    rog_l = su.setdefault("rogzitett_oldalak", [0, 1, 2, 3, 4])
    g1, g2, g3 = st.columns(3)
    if g1.button("💾 Oldal mentése", key=f"sos_ment_{oldal_idx}", use_container_width=True):
        if oldal_idx == 0 and not str(su.get("ugyfel", {}).get("nev", "")).strip():
            st.error("⚠️ A Bejelentő / Megrendelő neve kötelező!"); return
        if oldal_idx not in rog_l: rog_l.append(oldal_idx)
        try:
            import kozos_motor as _km_s
            if hasattr(_km_s, "auto_torzs_ugyfel_mentes_teljes") and isinstance(su.get("ugyfel"), dict):
                _km_s.auto_torzs_ugyfel_mentes_teljes(su["ugyfel"], "SOS Munkalap")
        except Exception: pass
        st.success(f"✅ {oldal_idx + 1}. oldal adatai mentve a munkalapba!")
    if kov_idx is not None:
        if g2.button("➡️ Tovább", key=f"sos_tovabb_{oldal_idx}", type="primary", use_container_width=True):
            if oldal_idx == 0 and not str(su.get("ugyfel", {}).get("nev", "")).strip():
                st.error("⚠️ A Bejelentő / Megrendelő neve kötelező!"); return
            if oldal_idx not in rog_l: rog_l.append(oldal_idx)
            try:
                import kozos_motor as _km_s
                if hasattr(_km_s, "auto_torzs_ugyfel_mentes_teljes") and isinstance(su.get("ugyfel"), dict):
                    _km_s.auto_torzs_ugyfel_mentes_teljes(su["ugyfel"], "SOS Munkalap")
            except Exception: pass
            su["lepes"] = kov_idx; st.rerun()
        if g3.button("⏭️ Tovább mentés nélkül", key=f"sos_kihagy_{oldal_idx}", use_container_width=True):
            if oldal_idx in rog_l: rog_l.remove(oldal_idx)
            if kihagy_callback: kihagy_callback()
            su["lepes"] = kov_idx; st.rerun()

def render_sos_lepesek_1_4(su, sb, km):
    if "rogzitett_oldalak" not in su: su["rogzitett_oldalak"] = {0, 1, 2, 3, 4}
    if su["lepes"] == 0:
        st.subheader("1. Bejelentés, Kiérkezés és Ügyfél Adatai")
        t1, t2 = st.columns(2)
        su["bejelentes"] = t1.text_input("Bejelentés időpontja:", value=su["bejelentes"])
        su["kierkezes"] = t2.text_input("Helyszínre kiérkezés:", value=su["kierkezes"])
        su["ingatlan"] = sos_valaszto("Ingatlan típusa:", "ingatlan", su.get("ingatlan", "Családi ház"), "sos_ing")
        u_lista = km.ugyfelek_betolt(sb)
        u_op = ["-- Új / Alkalmi bejelentő --"] + [f"{x.get('nev','')} ({x.get('cim','')})" for x in u_lista]
        val_u = st.selectbox("Ügyfél kiválasztása Törzsadatbázisból:", u_op)
        if val_u != "-- Új / Alkalmi bejelentő --":
            kiv = dict(u_lista[u_op.index(val_u) - 1])
            su["ugyfel"] = {"nev": kiv.get("nev",""), "irsz": kiv.get("irsz",""), "varos": kiv.get("varos",""), "utca": kiv.get("utca",""), "tel": kiv.get("tel") or kiv.get("telefon",""), "email": kiv.get("email",""), "adoszam": kiv.get("adoszam","")}
        u = su["ugyfel"]
        u["nev"] = st.text_input("Bejelentő / Megrendelő neve *:", value=u.get("nev",""))
        _sos_mv = kk.munkavegzes_helyszine_mezok(u, "sos_bovites_1")
        if _sos_mv: su["munkavegzes_helye"] = _sos_mv; u["munkavegzes_helye"] = _sos_mv
        c4, c5, c6 = st.columns(3)
        u["tel"] = c4.text_input("Telefonszám:", value=u.get("tel",""))
        u["email"] = c5.text_input("E-mail cím:", value=u.get("email",""))
        u["adoszam"] = c6.text_input("Adószám (ha céges):", value=u.get("adoszam",""))
        sos_ugyfel_extra_cellak(su)
        sos_nav_gombok(su, 0, 1)
        return True
    elif su["lepes"] == 1:
        st.subheader("2. Észlelt SOS Hiba és Elvégzett Kármentési Beavatkozások")
        hc1, hc2, hc3 = st.columns(3)
        with hc1: sos_pipa_csoport(su, "💧 Víz- és Csőtörés hibák", "hibak_viz", "hv")
        with hc2: sos_pipa_csoport(su, "🌀 Dugulás és Vízmentesítés", "hibak_dugulas", "hd")
        with hc3: sos_pipa_csoport(su, "🛡️ Kármentés & Biztosítói státusz", "hibak_karmentes", "hk")
        su["megjegyzes"] = st.text_area("Helyszíni hibaok, kárkiterjedés és elvégzett beavatkozás részletes leírása:", value=su.get("megjegyzes",""), height=120)
        sos_nav_gombok(su, 1, 2)
        return True
    elif su["lepes"] == 2:
        st.subheader("3. Kármentési és Javítási Tételek & Élő Anyagár-kereső")
        import arazas_motor as am
        import importlib as _il_tp, terkep_es_penzugy as tp; exec(open("terkep_es_penzugy.py",encoding="utf-8").read(), tp.__dict__)
        with st.expander("⚙️ Központi SOS Munkadíjak, Anyagok & Kiszállás (Automatikus SOS díjszabás)", expanded=True):
            s_tab1, s_tab2, s_tab3 = st.tabs(["🛠️ SOS Munkadíjak & Óradíj", "📦 Anyagok (Árréssel)", "🚚 SOS Kiszállás (Km)"])
            with s_tab1:
                md_sos = am.varazslo_munkadijak_lekerdez(sos_mod=True)
                if md_sos:
                    op_s = [f"[{x['kategoria']}] {x['nev']} — {int(x['egysegar']):,} Ft / {x['egyseg']}".replace(",", " ") for x in md_sos]
                    val_s = st.selectbox("Válassz SOS eljárást / rezsióradíjat:", op_s, key="sos_md_sel")
                    sc1, sc2 = st.columns([1, 2])
                    menny_s = sc1.number_input("Menny. / Óra:", min_value=0.1, value=1.0, step=0.5, key="sos_md_menny")
                    if sc2.button("➕ SOS Munkadíj hozzáadása", type="primary", key="sos_md_add"):
                        kiv = md_sos[op_s.index(val_s)]
                        ear = int(kiv["egysegar"])
                        su["tetelek"].append({"Megnevezés": kiv["nev"], "Mennyiség": menny_s, "Egység": kiv["egyseg"], "Egységár": ear, "Összesen": int(round(menny_s * ear))}); st.rerun()
            with s_tab2:
                ker_s = st.text_input("Anyag keresése:", key="sos_mat_ker")
                tal_s = am.varazslo_anyagok_lekerdez(ker_s)
                if tal_s:
                    op_a = [f"{x['nev']} — {int(x['eladasi_netto_ar']):,} Ft / {x['egyseg']}".replace(",", " ") for x in tal_s]
                    _rk_map = {}
                    try:
                        import sqlite3 as _sq
                        try:
                            import raktar_felho_szinkron as _rfs_s
                            if not os.path.exists(os.path.join('Helyi_Adatbazis', 'epuletgepeszet_raktar.db')):
                                _rfs_s.raktar_le_felhobol()
                        except Exception:
                            pass
                        _rkp = os.path.join('Helyi_Adatbazis', 'epuletgepeszet_raktar.db')
                        if os.path.exists(_rkp):
                            _c = _sq.connect(_rkp)
                            _rk_map = {str(r[0]).lower(): float(r[1] or 0) for r in _c.execute('SELECT megnevezes, SUM(keszlet) FROM raktar_tetelek GROUP BY megnevezes').fetchall()}
                            _c.close()
                    except Exception:
                        pass
                    def _rk_jel(sor_txt):
                        nv = sor_txt.split(' — ', 1)[0].strip().lower()
                        db = _rk_map.get(nv, 0)
                        if db > 0:
                            return f'{sor_txt}  [✅ Raktár: {int(db) if db.is_integer() else db}]'
                        return f'{sor_txt}  [⚠️ Raktár: 0]'
                    val_a_megj = st.selectbox("Válassz anyagot:", [_rk_jel(x) for x in op_a], key="sos_mat_sel")
                    val_a = val_a_megj.split('  [', 1)[0]
                    ac1, ac2 = st.columns([1, 2])
                    menny_a = ac1.number_input("Mennyiség:", min_value=0.1, value=1.0, step=0.5, key="sos_mat_menny")
                    if ac2.button("➕ Anyag hozzáadása", type="primary", key="sos_mat_add"):
                        kiv = tal_s[op_a.index(val_a)]
                        ear = int(kiv["eladasi_netto_ar"])
                        su["tetelek"].append({"Megnevezés": kiv["nev"], "Mennyiség": menny_a, "Egység": kiv["egyseg"], "Egységár": ear, "Összesen": int(round(menny_a * ear))}); st.rerun()
            with s_tab3: 
                u = su.get("ugyfel", {}) 
                cel = (kk.cim_osszeallit_6(u, csak_terkep=True) or su.get("munkavegzes_helye", "").strip() or kk.aktiv_erkezesi_cim() or f"{u.get('irsz','')} {u.get('varos','')}, {u.get('utca','')}".strip(", ")).strip() 
                sz_akt = float(am.dijszabas_lekerdez().get("sos_szorzo") or 0.0) 
                st.caption(f"Célállomás: **{cel or 'Nincs megadva ügyfélcím'}** (Kiindulás: székhely | SOS szorzó: **{sz_akt:g}x**)") 
                sck1, sck2 = st.columns([1, 2]) 
                sos_kezi_km = sck1.number_input("Kézi km felülírás (0 = automatikus):", min_value=0.0, value=0.0, step=1.0, key="sos_kezi_km_inp") 
                if sck2.button("SOS Kiszállási díj kiszámítása és hozzáadása", type="primary", key="sos_km_btn"): 
                    res = tp.szekhely_kiszallas_kalkulacio(cel, sos_mod=True, manualis_km=sos_kezi_km if sos_kezi_km > 0 else None) 
                    if res.get("sikeres"): 
                        dij = int(res.get("osszeg_netto", 0)) 
                        if dij <= 0: 
                            res0 = tp.szekhely_kiszallas_kalkulacio(cel, sos_mod=False, manualis_km=sos_kezi_km if sos_kezi_km > 0 else None) 
                            dij = int(res0.get("osszeg_netto", 0)) 
                        cel_kiir = cel or kk.aktiv_erkezesi_cim() or "Helyszín" 
                        su["tetelek"].append({"Megnevezés": f"SOS Kiszállási díj ({res['szekhely']} -> {cel_kiir}, {res['egyszeri_km']} km)", "Mennyiség": 1, "Egység": "alkalom", "Egységár": dij, "Összesen": dij}) 
                        st.rerun() 
                    else: 
                        st.error(f"Hiba: {res.get('hiba', 'Sikertelen távolságszámítás')}") 
        for idx, t in enumerate(su["tetelek"]):
            tc1, tc2, tc3, tc4, tc5 = st.columns([3.2, 0.8, 0.8, 1.2, 0.5])
            t["Megnevezés"] = tc1.text_input("Tétel megnevezése", value=t.get("Megnevezés",""), key=f"sm_{idx}")
            menny = tc2.number_input("Menny.", value=float(km.szam_tisztit(t.get("Mennyiség",1)) or 1), min_value=0.1, key=f"sq_{idx}")
            t["Egység"] = tc3.text_input("Egység", value=t.get("Egység","db"), key=f"se_{idx}")
            ear = tc4.number_input("Egységár (Ft)", value=float(km.szam_tisztit(t.get("Egységár",0))), min_value=0.0, step=500.0, key=f"sa_{idx}")
            t["Mennyiség"] = int(menny) if menny == int(menny) else menny
            t["Egységár"] = int(ear)
            t["Összesen"] = int(round(menny * ear))
            if tc5.button("🗑️", key=f"sdel_{idx}") and len(su["tetelek"]) > 0:
                su["tetelek"].pop(idx); st.rerun()
        if st.button("➕ Új tétel sor hozzáadása", key="sos_uj_tetel"):
            su["tetelek"].append({"Megnevezés": "Szerelési segédanyag / idom", "Mennyiség": 1, "Egység": "db", "Egységár": 5000, "Összesen": 5000}); st.rerun()
        su["fizetes"] = sos_valaszto("Fizetési mód:", "fizetes", su.get("fizetes", "Készpénz"), "sos_fiz")
        sos_nav_gombok(su, 2, 3)
        return True
    elif su["lepes"] == 3:
        st.subheader("4. Helyszíni Fotódokumentáció")
        fg1, fg2 = st.columns(2)
        if fg1.button("📁 Képek feltöltése az eszközről", type="primary", use_container_width=True, key="s_up_btn"):
            import tkinter as tk; from tkinter import filedialog
            rt = tk.Tk(); rt.withdraw(); rt.wm_attributes("-topmost", 1)
            fajlok = filedialog.askopenfilenames(title="Válassz képeket", filetypes=[("Képfájlok", "*.jpg *.jpeg *.png *.webp")])
            rt.destroy()
            for utv in fajlok: su["fotok"].append({"nev": os.path.splitext(os.path.basename(utv))[0], "bytes": open(utv, "rb").read()})
            if fajlok: st.rerun()
        if fg2.button("📸 Kamera megnyitása", use_container_width=True, key="s_cam_btn"):
            st.session_state["s_cam_aktiv"] = not st.session_state.get("s_cam_aktiv", False); st.rerun()
        if st.session_state.get("s_cam_aktiv"):
            if "s_cam_idx" not in st.session_state: st.session_state["s_cam_idx"] = 0
            kam_s = st.camera_input("📸 Kamera felvétel:", key=f"skam_{st.session_state['s_cam_idx']}")
            if kam_s:
                su["fotok"].append({"nev": f"SOS_karhelyszin_{len(su['fotok'])+1}", "bytes": kam_s.getvalue()})
                st.session_state["s_cam_idx"] += 1; st.rerun()
        for idx, fk in enumerate(list(su["fotok"])):
            c1, c2, c3 = st.columns([1.2, 3.8, 0.6])
            c1.image(fk["bytes"], use_container_width=True)
            fk["nev"] = c2.text_input("Fotó neve:", value=fk["nev"], key=f"sf_n_{idx}")
            if c3.button("🗑️", key=f"sf_d_{idx}"): su["fotok"].pop(idx); st.rerun()
        sos_nav_gombok(su, 3, 4, kihagy_callback=lambda: su["fotok"].clear())
        return True
    return False
def osszeallit_sos_cs_adat(su, prof_snap, ssz_elo, ma_str, km, dok):
    rog_s = su.get("rogzitett_oldalak", {0, 1, 2, 3, 4})
    u = su["ugyfel"] if 0 in rog_s else {"nev":"","irsz":"","varos":"","utca":"","tel":"","email":"","adoszam":""}
    tf = su["tetelek"] if 2 in rog_s else []
    tt = [{"Megnevezés": x.get("Megnevezés",""), "Mennyiség": km.szam_tisztit(x.get("Mennyiség",1)) or 1, "Egység": x.get("Egység","db"), "Egységár": km.szam_tisztit(x.get("Egységár",0)), "Összesen": km.szam_tisztit(x.get("Összesen",0))} for x in tf]
    veg = sum(km.szam_tisztit(x["Összesen"]) for x in tt)
    hb = su["hibak"] if 1 in rog_s else {}
    jl = [dok.jelolonegyzet(hb.get(k, False), fel) for k, fel in sos_osszes_hiba_cimke() if hb.get(k, False)]
    hblokk = chr(10).join(jl) if jl else "Helyszíni sürgősségi hibaelhárítás és kármentés."
    eu = [f"{c.get('cimke','')}: {c.get('ertek','')}" for c in su.get("ugyfel_extra", []) if c.get("ertek", "").strip()] if 0 in rog_s else []
    eblokk = (chr(10) + chr(10) + "EGYÉB ÜGYFÉL / HELYSZÍNI ADATOK:" + chr(10) + chr(10).join("* " + s for s in eu)) if eu else ""
    mblokk = su.get("megjegyzes", "") if 1 in rog_s else ""
    lab = f"Jelen dokumentum a(z) {su['javito_forras']} sorszámú sztornózott SOS munkalap helyett kiállított hivatalos javító dokumentum." if su.get("javito_forras") else "A dokumentum lakásbiztosítói kárrendezéshez hivatalos igazolásként felhasználható."
    return {"dok_cim": "SOS Hibaelhárítási & Kármentési Munkalap", "munkavegzes_helye": km.munkavegzes_cim_kinyer(u, su.get("munkavegzes_helye", "")), "sorszam": ssz_elo, "datum": ma_str, "hivatkozas_fejlec": f"Bejelentés: {su['bejelentes']} | Kiérkezés: {su['kierkezes']} | Ingatlan: {su['ingatlan']}" if 0 in rog_s else "", "labjegyzet": lab, "profil_pillanatkep": prof_snap, "szakma_blokk": km.profil_szoveges_blokk(prof_snap), "ugyfel_nev": u.get("nev",""), "ugyfel_cim": f"{u.get('irsz','')} {u.get('varos','')}, {u.get('utca','')}".strip(", "), "munkavegzes_helye": km.munkavegzes_cim_kinyer(u, su.get("munkavegzes_helye", "")), "ugyfel_tel": u.get("tel",""), "ugyfel_email": u.get("email",""), "ugyfel_adoszam": u.get("adoszam",""), "fizetes": su.get("fizetes","Készpénz") if 2 in rog_s else "Készpénz", "tetelek": tt, "vegosszeg": f"{veg:,}".replace(","," "), "torzs_szoveg": "ELVÉGZETT SOS BEAVATKOZÁSOK ÉS KÁRMENTÉS:" + chr(10) + hblokk + chr(10) + chr(10) + "HELYSZÍNI MŰSZAKI LEÍRÁS:" + chr(10) + mblokk + eblokk, "ugyfel_alairas": "ugyfel_alairas_akt.png" if (4 in rog_s and os.path.exists("ugyfel_alairas_akt.png")) else "", "vallalkozo_alairas": "vallalkozo_alairas.png" if os.path.exists("vallalkozo_alairas.png") else ""}
