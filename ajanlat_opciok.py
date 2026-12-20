import json, os, streamlit as st

FAJL = "ajanlat_opciok.json"

ALAP_OPCIOK = {
    "ervenyesseg": ["15 nap", "30 nap", "8 nap", "60 nap"],
    "munkafazisok": [
        "Egységes kivitelezés",
        "I. FÁZIS – Előzetes állapotfelmérés, konzolgyártás és statikai stabilizálás",
        "II. FÁZIS – Egyedi szerkezet gyártása, fő kivitelezés és üzembe helyezés",
        "III. FÁZIS – Utólagos helyreállítás, próbaüzem és átadás"
    ],
    "strategia_sablonok": [
        "Kétlépcsős üzembiztonsági kivitelezés (előzetes statikai rögzítés + ütemezett üzemszüneti fő szerelés)",
        "Folyamatos üzem melletti szakaszos kiváltás előzetes tehermentesítéssel",
        "Azonnali hibaelhárítási és szerkezet-megerősítési beavatkozás"
    ],
    "statikai_parameterek": [
        {"param": "1. Meglévő csőtest / szerkezet önsúlya", "alapadat": "Teljes függőleges szakasz + tetőtéri kiszellőzés (≈ 30,0 fm; DN140 Eternit)", "ertek": "≈ 192 kg"},
        {"param": "2. Tokos kötőidomok és ágidomok súlya", "alapadat": "Szintenkénti tokok, tömítések és lakásbekötő ágidomok (+18% szerelvénypótlék)", "ertek": "≈ 35 kg"},
        {"param": "3. Belső lerakódások többletsúlya", "alapadat": "Cső belső falán lerakódott vízkő, húgykő és csatornasár (3–5 mm)", "ertek": "≈ 68 kg"},
        {"param": "4. Normál üzemi vízhasználat + dinamikus ütés", "alapadat": "Csúcsidős egyidejű vízhasználatkor lezúduló szennyvíz dinamikus ütőereje", "ertek": "+ 80–110 kg"},
        {"param": "5. Esetleges dugulás / visszaduzzadás többletterhe", "alapadat": "Vészhelyzeti elzáródás esetén feltelő vízoszlop többletterhe szintenként", "ertek": "+ 33,2 kg / emelet"},
        {"param": "Tervezési méretezési terhelés (γ = 1,6–2,0 biztonsági tényezővel)", "alapadat": "Összesített statikai és dinamikai méretezési határérték", "ertek": "min. 650–800 kg"}
    ],
    "vallalasi_pipak": [
        "Kétfázisú ütemezés és lakossági tájékoztatás: Az I. fázis strang lezárása nélkül, a II. fázis előre meghirdetett 8 órás üzemszünetben zajlik (72 órás előzetes értesítéssel).",
        "Hozzáférés biztosítása: A Megrendelő biztosítja a zavartalan bejutást az érintett szerelőaknákhoz és pincei/alagsori helyiségekhez.",
        "Rejtett szerkezeti eltérések: Előre nem látható födémáttörési vagy alapvezetéki sérülés többletmunkája azonnali helyszíni egyeztetéssel kerül elszámolásra.",
        "Jótállás és felelősségbiztosítás: A kivitelező a jogszabály szerinti jótállást vállalja, és érvényes szakmai felelősségbiztosítással rendelkezik.",
        "Veszélyes hulladék kezelése: A kitermelt azbesztcement (Eternit) elemek légmentes csomagolásban, engedélyezett lerakóhelyen átvételi igazolással kerülnek leadásra."
    ]
}

def opciok_betolt():
    adat = json.loads(json.dumps(ALAP_OPCIOK))
    if os.path.exists(FAJL):
        try:
            mentett = json.load(open(FAJL, encoding="utf-8"))
            for k, v in mentett.items():
                adat[k] = v
        except Exception:
            pass
    return adat

def opciok_ment(adat):
    json.dump(adat, open(FAJL, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def szerkesztheto_valaszto(cim, kategoria, aktualis_val, key_pref):
    op_adat = opciok_betolt()
    lista = op_adat.get(kategoria, [])
    if aktualis_val and aktualis_val not in lista:
        lista = [aktualis_val] + lista
    idx = lista.index(aktualis_val) if aktualis_val in lista else 0
    val = st.selectbox(cim, lista if lista else ["-"], index=idx, key=f"{key_pref}_sel")
    with st.expander(f"⚙️ {cim} opcióinak szerkesztése (➕ Új hozzáadása / ❌ Törlés)", expanded=False):
        c_uj1, c_uj2 = st.columns([4, 1.3])
        uj_sz = c_uj1.text_input("Új opció szövege:", key=f"{key_pref}_uj_in", label_visibility="collapsed", placeholder="Írd be az új opciót...")
        if c_uj2.button("➕ Új hozzáadása", key=f"{key_pref}_uj_btn", use_container_width=True) and uj_sz.strip():
            if uj_sz.strip() not in op_adat[kategoria]:
                op_adat[kategoria].append(uj_sz.strip())
                opciok_ment(op_adat)
            st.rerun()
        for oi, o_sz in enumerate(list(op_adat.get(kategoria, []))):
            co1, co2 = st.columns([6, 0.7])
            co1.caption(f"• {o_sz}")
            if co2.button("❌", key=f"{key_pref}_del_{oi}"):
                op_adat[kategoria].pop(oi)
                opciok_ment(op_adat)
                st.rerun()
    return val

def opciok_lekerese(kategoria):
    adat = opciok_betolt()
    if kategoria == 'fazis_sablonok': return adat.get('munkafazisok', ALAP_OPCIOK['munkafazisok'])
    if kategoria in ('vallalasi_feltetelek', 'munkavedelmi_eloirasok', 'garancialis_nyilatkozatok'): return adat.get(kategoria, adat.get('vallalasi_pipak', ALAP_OPCIOK['vallalasi_pipak']))
    return adat.get(kategoria, [])

def opcio_hozzaadasa(kategoria, uj_ertek):
    if not uj_ertek or not str(uj_ertek).strip(): return
    adat = opciok_betolt()
    kulcs = 'munkafazisok' if kategoria == 'fazis_sablonok' else kategoria
    lista = adat.get(kulcs, [])
    if uj_ertek.strip() not in lista: lista.append(uj_ertek.strip()); adat[kulcs] = lista; opciok_ment(adat)

def opcio_torlese(kategoria, ertek):
    adat = opciok_betolt()
    kulcs = 'munkafazisok' if kategoria == 'fazis_sablonok' else kategoria
    lista = adat.get(kulcs, [])
    if ertek in lista: lista.remove(ertek); adat[kulcs] = lista; opciok_ment(adat)
