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
    szv.setdefault("oldal_megj", {})[mj_k] = st.text_area("📝 Kiegészítő szerződéses megjegyzés ehhez a szakaszhoz (opcionális):", value=szv.get("oldal_megj", {}).get(mj_k, ""), height=70, key=f"ta_{mj_k}")
    c1, c2, c3 = st.columns(3)
    if c1.button("💾 Rögzítés", type="primary", use_container_width=True, key=f"szv_rog_{oldal_idx}"):
        szv.setdefault("rogzitett", set()).add(oldal_idx)
        st.toast("Rögzítve a dokumentumra!", icon="✅"); st.success("✅ A szakasz feltételei és megjegyzései rögzítve a szerződésbe!")
    if kov_idx is not None:
        if c2.button("➡️ Tovább", use_container_width=True, key=f"szv_tov_{oldal_idx}"):
            szv.setdefault("rogzitett", set()).add(oldal_idx); szv["lepes"] = kov_idx; st.rerun()
        if c3.button("⏭️ Tovább mentés nélkül", use_container_width=True, key=f"szv_kih_{oldal_idx}"):
            szv.setdefault("rogzitett", set()).discard(oldal_idx)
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
    mv_hely = szv.get("munkavegzes_helye", "").strip() or ugyfel_cim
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
        cb1, cb2, cb3 = st.columns(3)
        u["tel"], u["email"], u["adoszam"] = cb1.text_input("Telefonszám:", value=u.get("tel", ""), key="szv_u_tel"), cb2.text_input("E-mail cím:", value=u.get("email", ""), key="szv_u_email"), cb3.text_input("Adószám (cég esetén):", value=u.get("adoszam", ""), key="szv_u_ado")
        alap_cim = f"{u.get('irsz', '')} {u.get('varos', '')}, {u.get('utca', '')}".strip(", ")
        szv["munkavegzes_helye"] = st.text_input("📍 Munkavégzés pontos helyszíne (ha eltér a lakcímtől/székhelytől):", value=szv.get("munkavegzes_helye", "") or alap_cim, key="szv_mv_hely")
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
        with st.expander("✍️ Digitális aláírás felvétele terepen (opcionális — élő aláíráshoz kihagyható)", expanded=True):
            components.html('<div style="border:2px solid #D4AF37;border-radius:10px;background:#FFF;padding:6px;text-align:center"><canvas id="pad" width="400" height="140" style="width:100%;height:140px;touch-action:none;border-bottom:1px dashed #ccc"></canvas><div style="margin-top:6px;display:flex;gap:8px"><button type="button" onclick="ctx.clearRect(0,0,c.width,c.height)" style="flex:1;padding:8px;border-radius:8px;border:1px solid #0B2545;background:#f0f0f0;font-weight:bold">🗑️ Törlés</button><button type="button" onclick="ment()" style="flex:2;padding:8px;border-radius:8px;border:none;background:#D4AF37;color:#0B2545;font-weight:bold">✍️ Kész, rögzítés</button></div></div><script>var c=document.getElementById("pad"),ctx=c.getContext("2d"),d=false;ctx.lineWidth=3;ctx.lineCap="round";ctx.strokeStyle="#0B2545";function pos(e){var r=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;return{x:(t.clientX-r.left)*(c.width/r.width),y:(t.clientY-r.top)*(c.height/r.height)}}function st(e){e.preventDefault();d=true;var p=pos(e);ctx.beginPath();ctx.moveTo(p.x,p.y)}function mv(e){if(!d)return;e.preventDefault();var p=pos(e);ctx.lineTo(p.x,p.y);ctx.stroke()}function en(){d=false}c.addEventListener("touchstart",st,{passive:false});c.addEventListener("touchmove",mv,{passive:false});c.addEventListener("touchend",en);c.addEventListener("mousedown",st);c.addEventListener("mousemove",mv);c.addEventListener("mouseup",en);function ment(){var u=c.toDataURL("image/png"),ts=window.parent.document.querySelectorAll("textarea");for(var i=0;i<ts.length;i++)if(ts[i].getAttribute("aria-label")==="SZV_AL"){ts[i].focus();Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,"value").set.call(ts[i],u);ts[i].dispatchEvent(new Event("input",{bubbles:true}));ts[i].dispatchEvent(new Event("change",{bubbles:true}));break;}setTimeout(function(){var bs=window.parent.document.querySelectorAll("button");for(var j=0;j<bs.length;j++)if(bs[j].innerText.includes("Aláírás ráhelyezése")){bs[j].click();break;}},250);}</script>', height=215)
            st.button("📥 Aláírás ráhelyezése a PDF-re", key="szv_al_sync")
            al_b64 = st.text_area("SZV_AL", height=1, label_visibility="collapsed")
            if al_b64 and al_b64.startswith("data:image/png;base64,") and st.session_state.get("szv_utolso_al") != al_b64:
                open("ugyfel_alairas_akt.png", "wb").write(base64.b64decode(al_b64.split(",")[1])); st.session_state["szv_utolso_al"] = al_b64; st.rerun()
            if os.path.exists("ugyfel_alairas_akt.png"):
                ac1, ac2 = st.columns([3, 1])
                ac1.success("✅ Megrendelő aláírása rögzítve a szerződésen!")
                if ac2.button("🗑️ Aláírás törlése", key="szv_al_del"): os.remove("ugyfel_alairas_akt.png"); st.rerun()
        pdf_bytes = dok.general_hivatalos_dokumentum(osszeallit_szerzodes_adat(szv, prof_snap, ssz_elo, ma_str)).getvalue()
        if st.button("👁️ Szerződés PDF Előnézet megtekintése", key="szv_prev_btn", use_container_width=True):
            dv = fitz.open(stream=pdf_bytes, filetype="pdf")
            for pi in range(len(dv)): st.image(dv.load_page(pi).get_pixmap(dpi=190).tobytes("png"), width=720)
            dv.close()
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
