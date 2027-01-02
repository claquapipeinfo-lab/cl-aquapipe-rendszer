import magyar_cim_motor as mcm
import kiszallas_kozponti as kk
import os, json, base64, re, time
from datetime import datetime, timedelta
import streamlit as st
import streamlit.components.v1 as components
import fitz, httpx
import kozos_motor as km
import iranyitoszamok as irsz_mod
import dokumentumok as dok

OPCIO_FAJL = "szerzodes_opciok.json"

def opciok_betolt():
    if os.path.exists(OPCIO_FAJL):
        try: return json.load(open(OPCIO_FAJL, encoding="utf-8"))
        except Exception: pass
    return {"munkaterulet": [], "penzugyi": [], "garancia": []}

def opciok_ment(adat):
    open(OPCIO_FAJL, "w", encoding="utf-8").write(json.dumps(adat, ensure_ascii=False, indent=2))

def ajanlat_osszegek_kinyer(cs):
    anyag_sum, munka_sum = 0, 0
    for t in cs.get("tetelek", []):
        oss = int(km.szam_tisztit(t.get("Összesen", 0)))
        if "anyag" in str(t.get("Típus", "")).lower(): anyag_sum += oss
        else: munka_sum += oss
    veg = int(km.szam_tisztit(cs.get("vegosszeg", 0)))
    if anyag_sum + munka_sum == 0 and veg > 0: munka_sum = veg
    elif veg > 0 and anyag_sum + munka_sum != veg: veg = anyag_sum + munka_sum
    return anyag_sum, munka_sum, veg
def nav_gombok(szv, oldal_idx, kov_idx, kihagy_cb=None):
    st.markdown("---")
    mj_k = f"szv_megj_{oldal_idx}"
    szv.setdefault("oldal_megj", {})[mj_k] = st.text_area("Kiegészítő megjegyzés:", value=szv.get("oldal_megj", {}).get(mj_k, ""), height=70, key=f"ta_{mj_k}")
    if isinstance(szv.get("rogzitett"), set): szv["rogzitett"] = list(szv["rogzitett"])
    rog_l = szv.setdefault("rogzitett", [0, 1, 2, 3, 4])
    c1, c2, c3 = st.columns(3)
    if c1.button("💾 Oldal mentése / Rögzítés", type="primary", use_container_width=True, key=f"szv_rog_{oldal_idx}"):
        if oldal_idx == 0 and not str(szv.get("ugyfel", {}).get("nev", "")).strip():
            st.error("⚠️ A Megrendelő neve kötelező!"); return
        if oldal_idx not in rog_l: rog_l.append(oldal_idx)
        if hasattr(km, "auto_torzs_ugyfel_mentes_teljes") and isinstance(szv.get("ugyfel"), dict):
            km.auto_torzs_ugyfel_mentes_teljes(szv["ugyfel"], "Vállalkozási Szerződés")
        st.success("✅ Oldal adatai rögzítve!")
    if kov_idx is not None:
        if c2.button("➡️ Tovább", use_container_width=True, key=f"szv_tov_{oldal_idx}"):
            if oldal_idx == 0 and not str(szv.get("ugyfel", {}).get("nev", "")).strip():
                st.error("⚠️ A Megrendelő neve kötelező!"); return
            if oldal_idx not in rog_l: rog_l.append(oldal_idx)
            if hasattr(km, "auto_torzs_ugyfel_mentes_teljes") and isinstance(szv.get("ugyfel"), dict):
                km.auto_torzs_ugyfel_mentes_teljes(szv["ugyfel"], "Vállalkozási Szerződés")
            szv["lepes"] = kov_idx; st.rerun()
        if c3.button("⏭️ Tovább mentés nélkül", use_container_width=True, key=f"szv_kih_{oldal_idx}"):
            if oldal_idx in rog_l: rog_l.remove(oldal_idx)
            if kihagy_cb: kihagy_cb()
            szv["lepes"] = kov_idx; st.rerun()

def szerkesztheto_szekcio(szv, cim, kat, kpref):
    st.markdown(f"**{cim}**")
    op = opciok_betolt(); lista = op.get(kat, []); kij = szv.setdefault("pipak", {}).setdefault(kat, {})
    for idx, szov in enumerate(list(lista)):
        c1, c2 = st.columns([6.2, 0.6])
        kij[szov] = c1.checkbox(f"[ X ] {szov}", value=kij.get(szov, True), key=f"{kpref}_cb_{idx}")
        if c2.button("❌", key=f"{kpref}_del_{idx}", help="Opció végleges törlése"):
            op[kat].pop(idx); opciok_ment(op); kij.pop(szov, None); st.rerun()
    ac1, ac2 = st.columns([5.2, 1.6])
    uj_sz = ac1.text_input("Új pont:", key=f"{kpref}_uj_inp", label_visibility="collapsed", placeholder="Írj be egy új szerződéses kikötést...")
    if ac2.button("➕ Új opció", key=f"{kpref}_uj_btn", use_container_width=True) and uj_sz.strip():
        if uj_sz.strip() not in op[kat]: op[kat].append(uj_sz.strip()); opciok_ment(op)
        kij[uj_sz.strip()] = True; st.rerun()
def osszeallit_szerzodes_adat(szv, prof_snap, ssz_elo, ma_str):
    n = chr(10)
    p = chr(124)
    bs = chr(10)
    u = szv["ugyfel"]
    ugyfel_cim = f"{u.get('irsz', '')} {u.get('varos', '')}, {u.get('utca', '')}".strip(", ")
    mv_hely = km.munkavegzes_cim_kinyer(u, szv.get("munkavegzes_helye", "")) or ugyfel_cim
    alap_ssz, alap_dat = szv.get("alap_ajanlat_ssz", "").strip(), szv.get("alap_ajanlat_datum", "").strip()
    hiv_str = f"Alapdokumentum (Árajánlat) sorszáma: {alap_ssz}" + (f" (Kelt: {alap_dat})" if alap_dat else "") if alap_ssz else "Önálló Vállalkozási Szerződés"
    op, rog, blokkok = opciok_betolt(), szv.get("rogzitett", set()), []
    targy = szv.get("munka_targya", "").strip() or "Épületgépészeti / vízszerelési kivitelezési munkák elvégzése"
    blokkok.append(f"1. A SZERZŐDÉS TÁRGYA ÉS A MUNKAVÉGZÉS HELYSZÍNE{bs}Felek rögzítik, hogy Vállalkozó elvállalja a(z) {alap_ssz or 'felek által egyeztetett'} számú árajánlatban meghatározott műszaki tartalom szakszerű kivitelezését.{bs}- Kivitelezés tárgya: {targy}{bs}- Munkavégzés pontos helyszíne: {mv_hely}")
    if 1 in rog or any(szv.get("pipak", {}).get("munkaterulet", {}).values()):
        s2 = ["2. HATÁRIDŐK ÉS MUNKATERÜLET-ÁTADÁSI FELTÉTELEK", f"- Tervezett munkakezdés: {szv.get('kezdes_datum', '')}  {p}  Várható befejezés: {szv.get('befejezes_datum', '')}"]
        s2 += [f"[ X ] {x}" for x in op.get("munkaterulet", []) if szv.get("pipak", {}).get("munkaterulet", {}).get(x, False)]
        if szv.get("oldal_megj", {}).get("szv_megj_1", "").strip(): s2.append(f"Megjegyzés: {szv['oldal_megj']['szv_megj_1'].strip()}")
        blokkok.append(n.join(s2))
    anyag_ar, munka_ar = int(km.szam_tisztit(szv.get("anyag_koltseg", 0))), int(km.szam_tisztit(szv.get("munkadij_koltseg", 0)))
    s3 = ["3. VÁLLALKOZÓI DÍJ, FIZETÉSI ÜTEMEZÉS ÉS ELSZÁMOLÁS", f"A(z) {alap_ssz or 'alap'} sorszámú árajánlat alapján a kivitelezés összesített vállalkozói díja:", f"- Anyagköltség összesen: {anyag_ar:,} Ft".replace(",", " "), f"- Kivitelezési / Munkadíj összesen: {munka_ar:,} Ft".replace(",", " "), f"- VÁLLALKOZÓI DÍJ MINDÖSSZESEN: {(anyag_ar+munka_ar):,} Ft ({szv.get('afa_jelleg', 'ÁFA-törvény szerint')})".replace(",", " "), f"- Fizetési mód és ütemezés: {szv.get('fizetesi_utem', '')} ({szv.get('fizetesi_mod', 'Átutalás 8 nap')})"]
    if 2 in rog or any(szv.get("pipak", {}).get("penzugyi", {}).values()):
        s3 += [f"[ X ] {x}" for x in op.get("penzugyi", []) if szv.get("pipak", {}).get("penzugyi", {}).get(x, False)]
        if szv.get("oldal_megj", {}).get("szv_megj_2", "").strip(): s3.append(f"Megjegyzés: {szv['oldal_megj']['szv_megj_2'].strip()}")
    blokkok.append(n.join(s3))
    if 3 in rog or any(szv.get("pipak", {}).get("garancia", {}).values()):
        s4 = ["4. GARANCIA, KELLÉKSZAVATOSSÁG ÉS JOGI TÁJÉKOZTATÁS (Ptk. 6:238. §)", f"- Vállalt jótállás időtartama: {szv.get('jotallas_ido', '12 hónap (181/2003. Korm. rend. szerint)')}"]
        s4 += [f"[ X ] {x}" for x in op.get("garancia", []) if szv.get("pipak", {}).get("garancia", {}).get(x, False)]
        if szv.get("oldal_megj", {}).get("szv_megj_3", "").strip(): s4.append(f"Megjegyzés: {szv['oldal_megj']['szv_megj_3'].strip()}")
        blokkok.append(n.join(s4))
    blokkok.append(f"5. ZÁRÓ RENDELKEZÉSEK{bs}Jelen szerződésben nem szabályozott kérdésekben a Polgári Törvénykönyvről szóló 2013. évi V. törvény (Ptk.) vállalkozási szerződésre vonatkozó rendelkezései irányadók. Felek a szerződést elolvasás és értelmezés után, mint akaratukkal mindenben megegyezőt jóváhagyólag írják alá.")
    return {"dok_cim": "VÁLLALKOZÁSI SZERZŐDÉS (Ptk. 6:238. §)", "sorszam": ssz_elo, "datum": ma_str, "hivatkozas_fejlec": hiv_str, "ajanlat_targy": f"Szerződés tárgya: {targy}", "profil_pillanatkep": prof_snap, "ugyfel_nev": u.get("nev", ""), "ugyfel_cim": ugyfel_cim, "ugyfel_adoszam": u.get("adoszam", "-") or "-", "ugyfel_tel": u.get("tel", ""), "ugyfel_email": u.get("email", ""), "munkavegzes_helye": mv_hely, "torzs_szoveg": (bs+bs).join(blokkok), "ugyfel_alairas": "ugyfel_alairas_akt.png" if os.path.exists("ugyfel_alairas_akt.png") else "", "vallalkozo_alairas": "vallalkozo_alairas.png" if os.path.exists("vallalkozo_alairas.png") else ""}
def render_vallalkozasi_szerzodes_varazslo(sb):
    if "szv_uj" in st.session_state and isinstance(st.session_state["szv_uj"], dict) and st.session_state["szv_uj"].get("lepes") in (1, 2):
        import raktar_kozponti as _rk_szv
        _rk_szv.varazslo_raktar_beilleszto(st.session_state["szv_uj"].setdefault("tetelek", []), str(st.session_state["szv_uj"].get("sorszam", "SZV")), "szv_raktar")
    if "szerz_uj" not in st.session_state:
        if os.path.exists("ugyfel_alairas_akt.png"): os.remove("ugyfel_alairas_akt.png")
        op_init = opciok_betolt()
        st.session_state["szerz_uj"] = {"lepes": 0, "alap_ajanlat_ssz": "", "alap_ajanlat_datum": "", "csatolva_csomaghoz": "", "elozetes_ssz": "", "ugyfel": {"nev": "", "irsz": "", "varos": "", "utca": "", "tel": "", "email": "", "adoszam": ""}, "munkavegzes_helye": "", "munka_targya": "Épületgépészeti / vízszerelési kivitelezési munkák elvégzése", "kezdes_datum": datetime.now().strftime("%Y.%m.%d."), "befejezes_datum": (datetime.now() + timedelta(days=5)).strftime("%Y.%m.%d."), "anyag_koltseg": 0, "munkadij_koltseg": 0, "afa_jelleg": "Bruttó / ÁFA-törvény szerint", "fizetesi_utem": "40% anyagelőleg munkakezdéskor, 60% végszámla műszaki átadáskor", "fizetesi_mod": "Átutalás (8 nap)", "jotallas_ido": "12 hónap (181/2003. Korm. rend. szerint)", "pipak": {k: {x: True for x in v} for k, v in op_init.items()}, "rogzitett": {0, 1, 2, 3}, "oldal_megj": {}}
    szv = st.session_state["szerz_uj"]
    c_t1, c_t2 = st.columns([4, 1])
    hiv_jel = f" | Alapdokumentum: <b>{szv['alap_ajanlat_ssz']}</b>" if szv.get("alap_ajanlat_ssz") else ""
    c_t1.markdown(f"<div class='kartya-doboz' style='padding:10px 14px;margin:0;'><b>📜 Vállalkozási Szerződés Alvarázsló (Ptk. 6:238. §)</b>{hiv_jel}</div>", unsafe_allow_html=True)
    if c_t2.button("❌ Bezárás", key="szv_bezar", use_container_width=True):
        cel_cs = szv.get("csatolva_csomaghoz", "")
        del st.session_state["szerz_uj"]
        if cel_cs: st.session_state["nyitott_csomag_ssz"], st.session_state["aktiv_oldal"] = cel_cs, "mentett_dok"
        else: st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()
    LEPESEK = [f"1. Árajánlat & Felek", f"2. Munkaterület & Határidő", f"3. Díj & Fizetési ütem", f"4. Garancia & Jogi", f"5. Aláírás & PDF"]
    l_cols = st.columns(5)
    for li, ln in enumerate(LEPESEK):
        if l_cols[li].button(f"🟡 {ln}" if li == szv["lepes"] else ln, key=f"szvl_{li}", use_container_width=True):
            szv["lepes"] = li; st.rerun()
    with st.container(key=f"szv_step_box_{szv['lepes']}"):
        if szv["lepes"] == 0:
            st.subheader("1. Alapdokumentum (Árajánlat) Hivatkozás, Megrendelő és Munkavégzés Helye")
            ajanlatok = [c for c in km.csomagok_betolt(sb) if "árajánlat" in str(c.get("dok_tipus", "")).lower() or c.get("kategoria") == "PROJEKT"]
            if ajanlatok:
                aj_op = ["-- Önálló szerződés (nincs alap-árajánlat) --"] + [f"{c.get('sorszam')} — {c.get('ugyfel', {}).get('nev', '')} ({km.szam_tisztit(c.get('vegosszeg')):,} Ft)" for c in ajanlatok]
                alap_idx = next((idx_a + 1 for idx_a, c in enumerate(ajanlatok) if c.get("sorszam") == szv.get("alap_ajanlat_ssz")), 0)
                val_aj = st.selectbox("🔗 Kapcsolódó Árajánlat kiválasztása:", aj_op, index=alap_idx, key="szv_aj_sel")
                if val_aj != "-- Önálló szerződés (nincs alap-árajánlat) --" and st.session_state.get("szv_utolso_aj") != val_aj:
                    kiv_cs = ajanlatok[aj_op.index(val_aj) - 1]
                    a_sum, m_sum, _ = ajanlat_osszegek_kinyer(kiv_cs); ku = kiv_cs.get("ugyfel", {})
                    szv["alap_ajanlat_ssz"], szv["alap_ajanlat_datum"], szv["csatolva_csomaghoz"], szv["elozetes_ssz"] = kiv_cs.get("sorszam", ""), kiv_cs.get("datum", ""), kiv_cs.get("sorszam", ""), f"{kiv_cs.get('sorszam', '')}-SZERZ"
                    szv["ugyfel"] = {k: ku.get(k, "") for k in ["nev", "irsz", "varos", "utca", "tel", "email", "adoszam"]}
                    szv["anyag_koltseg"], szv["munkadij_koltseg"] = a_sum, m_sum
                    st.session_state["szv_utolso_aj"] = val_aj; st.rerun()
            u = szv["ugyfel"]
            u["nev"] = st.text_input("Megrendelő / Cégnév *:", value=u.get("nev", ""), key="szv_u_nev")
            ca1, ca2, ca3 = st.columns([1, 1.5, 2.5])
            uj_irsz = ca1.text_input("Irányítószám:", value=u.get("irsz", ""), key="szv_u_irsz")
            if uj_irsz != u.get("irsz", "") and len(uj_irsz.strip()) == 4:
                u["irsz"] = uj_irsz.strip(); tal_v = irsz_mod.telepules_keres(u["irsz"])
                if tal_v: u["varos"] = tal_v; st.rerun()
            u["irsz"], u["varos"], u["utca"] = uj_irsz, ca2.text_input("Település:", value=u.get("varos", ""), key="szv_u_varos"), ca3.text_input("Utca, házszám:", value=u.get("utca", ""), key="szv_u_utca")
        _szv_mv_k = kk.munkavegzes_helyszine_mezok(u, "szerzodes_varazslo_1")
        if _szv_mv_k:
            szv["munkavegzes_helye"] = _szv_mv_k
            u["munkavegzes_helye"] = _szv_mv_k
        _szv_mv_ex = st.text_input("📍 Munkavégzés pontos helyszíne (ha eltér):", value=szv.get("munkavegzes_helye", ""))
        if _szv_mv_ex.strip():
            szv["munkavegzes_helye"] = _szv_mv_ex.strip()
            u["munkavegzes_helye"] = _szv_mv_ex.strip()
            nav_gombok(szv, 0, 1)
        elif szv["lepes"] == 1:
            st.subheader("2. A Szerződés Tárgya, Határidők és Munkaterület-átadás")
            szv["munka_targya"] = st.text_input("Kivitelezési munka tárgya:", value=szv.get("munka_targya", ""), key="szv_targy")
            hd1, hd2 = st.columns(2)
            szv["kezdes_datum"], szv["befejezes_datum"] = hd1.text_input("Tervezett munkakezdés:", value=szv.get("kezdes_datum", ""), key="szv_kezd"), hd2.text_input("Várható befejezés:", value=szv.get("befejezes_datum", ""), key="szv_bef")
            szerkesztheto_szekcio(szv, "Munkaterület-átadási és kivitelezési feltételek:", "munkaterulet", "szv_mt")
            nav_gombok(szv, 1, 2)
        elif szv["lepes"] == 2:
            st.subheader("3. Vállalkozói Díj (Anyag + Kivitelezés) és Fizetési Ütemezés")
            if szv.get("alap_ajanlat_ssz"): st.info(f"🔗 Tűpontos összegimport a(z) **{szv['alap_ajanlat_ssz']}** sorszámú árajánlatból:")
            dc1, dc2, dc3 = st.columns(3)
            szv["anyag_koltseg"] = dc1.number_input("Anyagköltség összesen (Ft):", min_value=0, value=int(km.szam_tisztit(szv.get("anyag_koltseg", 0))), step=1000, key="szv_anyag_ar")
            szv["munkadij_koltseg"] = dc2.number_input("Kivitelezési / Munkadíj összesen (Ft):", min_value=0, value=int(km.szam_tisztit(szv.get("munkadij_koltseg", 0))), step=1000, key="szv_munka_ar")
            dc3.metric("Vállalkozói díj mindösszesen", f"{(int(szv['anyag_koltseg'])+int(szv['munkadij_koltseg'])):,} Ft".replace(",", " "))
            fc1, fc2, fc3 = st.columns([2.4, 1.3, 1.3])
            szv["fizetesi_utem"] = fc1.text_input("Fizetési ütemezés:", value=szv.get("fizetesi_utem", ""), key="szv_fiz_utem")
            szv["fizetesi_mod"] = fc2.selectbox("Fizetési mód:", ["Átutalás (8 nap)", "Készpénz / Azonnali utalás", "Átutalás (15 nap)"], index=0, key="szv_fiz_mod")
            szv["afa_jelleg"] = fc3.selectbox("ÁFA jelleg:", ["Bruttó / ÁFA-törvény szerint", "Nettó + 27% ÁFA", "Alanyi adómentes (AAM)"], index=0, key="szv_afa")
            szerkesztheto_szekcio(szv, "Pénzügyi, elszámolási és pótmunka kikötések:", "penzugyi", "szv_pz")
            nav_gombok(szv, 2, 3)
        elif szv["lepes"] == 3:
            st.subheader("4. Garancia, Kellékszavatosság és Jogi Tájékoztatás (Ptk. 6:238. §)")
            szv["jotallas_ido"] = st.text_input("Vállalt jótállás és szavatosság időtartama:", value=szv.get("jotallas_ido", ""), key="szv_jot")
            szerkesztheto_szekcio(szv, "Garanciális és jogvédelmi kikötések:", "garancia", "szv_gr")
            nav_gombok(szv, 3, 4)
        elif szv["lepes"] == 4:
            st.subheader(f"5. Szerződés Összesítő, Aláírás & PDF Mentés")
            ssz_elo = szv.get("elozetes_ssz") or (f"{szv['alap_ajanlat_ssz']}-SZERZ" if szv.get("alap_ajanlat_ssz") else km.uj_csomag_sorszam(sb, "PROJEKT"))
            szv["elozetes_ssz"] = ssz_elo; ma_str = datetime.now().strftime("%Y.%m.%d."); prof_snap = dict(st.session_state["profil"])
            u = szv["ugyfel"]; veg_d = int(szv.get("anyag_koltseg", 0)) + int(szv.get("munkadij_koltseg", 0))
            st.info(f"📋 **Összesítő — Sorszám:** {ssz_elo} | **Megrendelő:** {u.get('nev', '-')} | **Helyszín:** {szv.get('munkavegzes_helye', '-')} | **Időszak:** {szv.get('kezdes_datum', '-')} – {szv.get('befejezes_datum', '-')} | **Anyag:** {int(szv.get('anyag_koltseg', 0)):,} Ft | **Munkadíj:** {int(szv.get('munkadij_koltseg', 0)):,} Ft | **Mindösszesen:** {veg_d:,} Ft ({szv.get('afa_jelleg', '')})".replace(",", " "))
            with st.expander("✍️ Digitális aláírás felvétele terepen", expanded=True):
                components.html(base64.b64decode("PGRpdiBzdHlsZT0nYm9yZGVyOjJweCBzb2xpZCAjRDRBRjM3O2JvcmRlci1yYWRpdXM6MTBweDtiYWNrZ3JvdW5kOiNGRkY7cGFkZGluZzo4cHg7Jz48Y2FudmFzIGlkPSdzenZfcGFkJyB3aWR0aD0nNTAwJyBoZWlnaHQ9JzE1MCcgc3R5bGU9J3dpZHRoOjEwMCU7aGVpZ2h0OjE1MHB4O3RvdWNoLWFjdGlvbjpub25lO2N1cnNvcjpjcm9zc2hhaXI7Jz48L2NhbnZhcz48ZGl2IHN0eWxlPSdkaXNwbGF5OmZsZXg7Z2FwOjhweDttYXJnaW4tdG9wOjZweDsnPjxidXR0b24gdHlwZT0nYnV0dG9uJyBvbmNsaWNrPSJ2YXIgYz1kb2N1bWVudC5nZXRFbGVtZW50QnlJZCgnc3p2X3BhZCcpO2MuZ2V0Q29udGV4dCgnMmQnKS5jbGVhclJlY3QoMCwwLGMud2lkdGgsYy5oZWlnaHQpOyIgc3R5bGU9J2ZsZXg6MTtwYWRkaW5nOjEwcHg7YmFja2dyb3VuZDojNDU1QTY0O2NvbG9yOiNGRkY7Zm9udC13ZWlnaHQ6Ym9sZDtib3JkZXI6bm9uZTtib3JkZXItcmFkaXVzOjhweDtjdXJzb3I6cG9pbnRlcjsnPlTDtnJsw6lzPC9idXR0b24+PGJ1dHRvbiB0eXBlPSdidXR0b24nIG9uY2xpY2s9InZhciBkPWRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCdzenZfcGFkJykudG9EYXRhVVJMKCdpbWFnZS9wbmcnKTt2YXIgZG9jcz1bZG9jdW1lbnRdO3RyeXtpZih3aW5kb3cucGFyZW50JiZ3aW5kb3cucGFyZW50LmRvY3VtZW50KWRvY3MucHVzaCh3aW5kb3cucGFyZW50LmRvY3VtZW50KTt9Y2F0Y2goZSl7fXRyeXtpZih3aW5kb3cudG9wJiZ3aW5kb3cudG9wLmRvY3VtZW50KWRvY3MucHVzaCh3aW5kb3cudG9wLmRvY3VtZW50KTt9Y2F0Y2goZSl7fWZvcih2YXIgaz0wO2s8ZG9jcy5sZW5ndGg7aysrKXt2YXIgdD1kb2NzW2tdLnF1ZXJ5U2VsZWN0b3JBbGwoJ3RleHRhcmVhJyk7Zm9yKHZhciBpPTA7aTx0Lmxlbmd0aDtpKyspe2lmKHRbaV0uZ2V0QXR0cmlidXRlKCdhcmlhLWxhYmVsJyk9PT0nU1pWX0FMJ3x8KHRbaV0ucGxhY2Vob2xkZXImJnRbaV0ucGxhY2Vob2xkZXIuaW5kZXhPZignU1pWX0FMJykhPT0tMSkpe3RbaV0uZm9jdXMoKTtPYmplY3QuZ2V0T3duUHJvcGVydHlEZXNjcmlwdG9yKHdpbmRvdy5IVE1MVGV4dEFyZWFFbGVtZW50LnByb3RvdHlwZSwndmFsdWUnKS5zZXQuY2FsbCh0W2ldLGQpO3RbaV0uZGlzcGF0Y2hFdmVudChuZXcgRXZlbnQoJ2lucHV0Jyx7YnViYmxlczp0cnVlfSkpO3RbaV0uZGlzcGF0Y2hFdmVudChuZXcgRXZlbnQoJ2NoYW5nZScse2J1YmJsZXM6dHJ1ZX0pKTt0W2ldLmJsdXIoKTt9fXZhciBicz1kb2NzW2tdLnF1ZXJ5U2VsZWN0b3JBbGwoJ2J1dHRvbicpO2Zvcih2YXIgaj0wO2o8YnMubGVuZ3RoO2orKyl7aWYoYnNbal0uaW5uZXJUZXh0JiZic1tqXS5pbm5lclRleHQuaW5kZXhPZignQWzDocOtcsOhcyByw6FoZWx5ZXrDqXNlJykhPT0tMSl7c2V0VGltZW91dCgoZnVuY3Rpb24oYil7cmV0dXJuIGZ1bmN0aW9uKCl7Yi5jbGljaygpO307fSkoYnNbal0pLDE4MCk7fX19IiBzdHlsZT0nZmxleDoyO3BhZGRpbmc6MTBweDtiYWNrZ3JvdW5kOiMwQjI1NDU7Y29sb3I6I0Q0QUYzNztmb250LXdlaWdodDpib2xkO2JvcmRlcjpub25lO2JvcmRlci1yYWRpdXM6OHB4O2N1cnNvcjpwb2ludGVyOyc+TWVncmVuZGVsxZEgYWzDocOtcsOhc8OhbmFrIHLDtmd6w610w6lzZTwvYnV0dG9uPjwvZGl2PjwvZGl2PjxzY3JpcHQ+dmFyIGM9ZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoJ3N6dl9wYWQnKSx4PWMuZ2V0Q29udGV4dCgnMmQnKSxyPWZhbHNlO3gubGluZVdpZHRoPTM7eC5saW5lQ2FwPSdyb3VuZCc7eC5zdHJva2VTdHlsZT0nIzBCMjU0NSc7Yy5vbnRvdWNoc3RhcnQ9Yy5vbm1vdXNlZG93bj1lPT57ZS5wcmV2ZW50RGVmYXVsdCgpO3I9dHJ1ZTt2YXIgYj1jLmdldEJvdW5kaW5nQ2xpZW50UmVjdCgpLHQ9ZS50b3VjaGVzP2UudG91Y2hlc1swXTplO3guYmVnaW5QYXRoKCk7eC5tb3ZlVG8oKHQuY2xpZW50WC1iLmxlZnQpKihjLndpZHRoL2Iud2lkdGgpLCh0LmNsaWVudFktYi50b3ApKihjLmhlaWdodC9iLmhlaWdodCkpO307Yy5vbnRvdWNobW92ZT1jLm9ubW91c2Vtb3ZlPWU9PntpZighcilyZXR1cm47ZS5wcmV2ZW50RGVmYXVsdCgpO3ZhciBiPWMuZ2V0Qm91bmRpbmdDbGllbnRSZWN0KCksdD1lLnRvdWNoZXM/ZS50b3VjaGVzWzBdOmU7eC5saW5lVG8oKHQuY2xpZW50WC1iLmxlZnQpKihjLndpZHRoL2Iud2lkdGgpLCh0LmNsaWVudFktYi50b3ApKihjLmhlaWdodC9iLmhlaWdodCkpO3guc3Ryb2tlKCk7fTtjLm9udG91Y2hlbmQ9Yy5vbm1vdXNldXA9KCk9PnI9ZmFsc2U7PC9zY3JpcHQ+").decode("utf-8"), height=225)
                st.button("📡 Aláírás ráhelyezése a PDF-re", key="szv_al_sync")
                al_b64 = st.text_area("SZV_AL", height=68, placeholder="SZV_AL_DATA", label_visibility="collapsed")
                if al_b64 and al_b64.startswith("data:image/png;base64,") and st.session_state.get("szv_utolso_al") != al_b64:
                    open("ugyfel_alairas_akt.png", "wb").write(base64.b64decode(al_b64.split(",")[1])); st.session_state["szv_utolso_al"] = al_b64; st.rerun()
                up_szv_al = st.file_uploader("Vagy aláíráskép feltöltése (PNG/JPG):", type=["png", "jpg", "jpeg"], key="szv_al_up_file")
                if up_szv_al and st.button("💾 Feltöltött aláírás ráhelyezése", key="szv_al_up_btn"):
                    open("ugyfel_alairas_akt.png", "wb").write(up_szv_al.getvalue()); st.rerun()
                if os.path.exists("ugyfel_alairas_akt.png"):
                    ac1, ac2, ac3 = st.columns([2.2, 1.3, 1])
                    ac1.success("✅ Megrendelő aláírása rögzítve!")
                    ac2.image("ugyfel_alairas_akt.png", width=160)
                    if ac3.button("🗑️ Törlés", key="szv_al_del"): os.remove("ugyfel_alairas_akt.png"); st.session_state["szv_utolso_al"] = ""; st.rerun()
            if hasattr(km, "auto_torzs_ugyfel_mentes_teljes"): km.auto_torzs_ugyfel_mentes_teljes(u, "Vállalkozási Szerződés")
            pdf_bytes = dok.general_hivatalos_dokumentum(osszeallit_szerzodes_adat(szv, prof_snap, ssz_elo, ma_str)).getvalue()
            if st.button("👁️ Szerződés PDF Előnézet megtekintése (Oldalkép)", key="szv_prev_btn", use_container_width=True):
                st.session_state["szv_pdf_prev_aktiv"] = not st.session_state.get("szv_pdf_prev_aktiv", False)
            if st.session_state.get("szv_pdf_prev_aktiv"):
                try:
                    import fitz as _fz_szv
                    dv = _fz_szv.open(stream=pdf_bytes, filetype="pdf")
                    for pi in range(len(dv)): st.image(dv.load_page(pi).get_pixmap(dpi=170).tobytes("png"), caption=f"{pi+1}. oldal", use_container_width=True)
                    dv.close()
                except Exception as _eszv: st.error(f"Oldalkép hiba: {_eszv}")
            if st.button("💾 VÁLLALKOZÁSI SZERZŐDÉS MENTÉSE A FELHŐBE", type="primary", use_container_width=True, key="szv_ment_btn"):
                def _szv_up(utv, adat_b):
                    _sb_c = km.get_sb(); _url = f"{_sb_c.supabase_url}/storage/v1/object/{km.BUCKET_NEV}/{utv}"
                    _hdr = {"Authorization": f"Bearer {_sb_c.supabase_key}", "apikey": _sb_c.supabase_key, "Content-Type": "application/pdf", "x-upsert": "true", "Connection": "close"}
                    for _pr in range(4):
                        try:
                            with httpx.Client(http2=False, timeout=45.0) as _cl:
                                if _cl.post(_url, content=adat_b, headers=_hdr).status_code < 300: return
                        except Exception:
                            if _pr == 3: raise
                            time.sleep(0.8)
                pdf_nev = f"{ssz_elo}_Vallalkozasi_Szerzodes.pdf"
                alap_ssz = szv.get("csatolva_csomaghoz", "").strip() or szv.get("alap_ajanlat_ssz", "").strip()
                veg_oss = int(szv.get("anyag_koltseg", 0)) + int(szv.get("munkadij_koltseg", 0))
                if alap_ssz:
                    _szv_up(f"csomagok/{alap_ssz}/{pdf_nev}", pdf_bytes)
                    _sb_m = km.get_sb(); _alap_cs = next((x for x in km.csomagok_betolt(_sb_m) if x.get("sorszam") == alap_ssz), None)
                    if _alap_cs:
                        _alap_cs.setdefault("dokumentumok", []).append({"cim": f"Vállalkozási Szerződés ({ssz_elo})", "fajlnev": pdf_nev, "utvonal": f"csomagok/{alap_ssz}/{pdf_nev}", "datum": ma_str})
                        km.csomag_hozzaad_vagy_frissit(_sb_m, _alap_cs)
                    del st.session_state["szerz_uj"]; st.session_state["toast_msg"] = f"Szerződés mentése és rögzítése kész! ({ssz_elo})"; st.success(f"✅ A(z) {ssz_elo} Vállalkozási Szerződés csatolva a(z) {alap_ssz} csomaghoz!")
                    st.session_state["nyitott_csomag_ssz"], st.session_state["aktiv_oldal"] = alap_ssz, "mentett_dok"; st.rerun()
                else:
                    _szv_up(f"csomagok/{ssz_elo}/{pdf_nev}", pdf_bytes)
                    uj_cs = {"sorszam": ssz_elo, "kategoria": "PROJEKT", "dok_tipus": "Vállalkozási Szerződés (Ptk. 6:238. §)", "datum": ma_str, "statusz": "AKTÍV", "javito_forras": "Önálló Vállalkozási Szerződés", "ugyfel": szv["ugyfel"], "vegosszeg": veg_oss, "profil_pillanatkep": prof_snap, "dokumentumok": [{"cim": f"Vállalkozási Szerződés ({ssz_elo})", "fajlnev": pdf_nev, "utvonal": f"csomagok/{ssz_elo}/{pdf_nev}", "datum": ma_str}], "fotok_elotte": [], "fotok_kozben": [], "fotok_utana": []}
                    km.csomag_hozzaad_vagy_frissit(km.get_sb(), uj_cs)
                    del st.session_state["szerz_uj"]; st.session_state["toast_msg"] = f"Szerződés mentése és rögzítése kész! ({ssz_elo})"; st.success(f"✅ A(z) {ssz_elo} sorszámú Vállalkozási Szerződés elmentve!")
                    st.session_state["aktiv_oldal"] = "fooldal"; st.rerun()
            nav_gombok(szv, 4, None)
