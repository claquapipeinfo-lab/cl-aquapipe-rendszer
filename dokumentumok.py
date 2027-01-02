import kozos_motor as km
import kiszallas_kozponti as kk
import io, os, json, fitz

def _hex_to_rgb(h: str, alap=(0.04, 0.15, 0.27)):
    try:
        h = str(h).lstrip("#")
        if len(h) == 6:
            return tuple(round(int(h[i:i+2], 16) / 255.0, 3) for i in (0, 2, 4))
    except Exception:
        pass
    return alap

def _studio_arculat_betolt(dok_cim: str = ""):
    try:
        import pdf_arculat_studio as pas
        return pas.sablon_leker_cim_alapjan(dok_cim)
    except Exception:
        return {}

_AKT_SAB = {}
KEK = (0.04, 0.15, 0.27)
ARANY = (0.83, 0.69, 0.22)
SZEL_KEK = (0.04, 0.15, 0.27)
TAB_FEJ_HAT = (0.04, 0.15, 0.27)
TAB_FEJ_SZOV = (0.83, 0.69, 0.22)
ZEBRA_HAT = (0.95, 0.97, 0.99)
LAB_VONAL = (0.83, 0.69, 0.22)
VILAGOS_KEK = (0.95, 0.97, 0.99)
VILAGOS_ARANY = (0.98, 0.96, 0.90)
SZURKE_VONAL = (0.84, 0.87, 0.91)

def jelolonegyzet(pipa: bool, szoveg: str) -> str:
    return f"[ X ]  {szoveg}" if pipa else f"[   ]  {szoveg}"

def _biztonsagos_int(ertek) -> int:
    try:
        return int(float(str(ertek or 0).replace(" ", "").replace(",", ".")))
    except Exception:
        return 0

def _get_font():
    try:
        import pdf_arculat_studio as pas
        val_f = _AKT_SAB.get("betutipus", "")
        f_ut = pas.FONT_OPCIOK.get(val_f, "")
        if f_ut and os.path.exists(f_ut):
            return "f_reg", f_ut
    except Exception:
        pass
    for ut in [r"C:\Windows\Fonts\arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if os.path.exists(ut):
            return "f_reg", ut
    return "helv", None

def _tordel(szoveg: str, max_kar: int) -> list:
    sorok = []
    for nyers in str(szoveg or "").split("\n"):
        if not nyers.strip():
            sorok.append("")
            continue
        akt = ""
        for sz in nyers.split(" "):
            if len(akt) + len(sz) + 1 <= max_kar:
                akt = f"{akt} {sz}".strip()
            else:
                if akt: sorok.append(akt)
                akt = sz
        if akt: sorok.append(akt)
    return sorok

def _uj_oldal_fejlec(doc, cim: str, sorszam: str, datum: str, hivatkozas: str = "", extra_jobb: list = None):
    page = doc.new_page(width=595, height=842)
    fn, fut = _get_font()
    if fut: page.insert_font(fontname=fn, fontfile=fut)
    page.draw_rect(fitz.Rect(0, 0, 595, 86), color=KEK, fill=KEK)
    page.draw_line((0, 86), (595, 86), color=ARANY, width=2.5)
    lg_ut = _AKT_SAB.get("egyedi_logo_ut") if (_AKT_SAB.get("egyedi_logo_ut") and os.path.exists(str(_AKT_SAB.get("egyedi_logo_ut")))) else ("logo.png" if os.path.exists("logo.png") else "")
    lg_poz = _AKT_SAB.get("logo_pozicio", "Balra")
    lg_mutat = _AKT_SAB.get("mutat_logo", True) and lg_poz != "Elrejtve" and bool(lg_ut)
    lg_szel = max(45.0, min(145.0, float(_AKT_SAB.get("logo_szelesseg_mm", 45)) * 1.45))
    cim_x = 36
    if lg_mutat and lg_poz == "Balra":
        try: page.insert_image(fitz.Rect(28, 12, 28 + lg_szel, 74), filename=lg_ut, keep_proportion=True); cim_x = int(38 + lg_szel)
        except Exception: pass
    elif lg_mutat and lg_poz == "Jobbra":
        try: page.insert_image(fitz.Rect(565 - lg_szel, 12, 565, 74), filename=lg_ut, keep_proportion=True)
        except Exception: pass
    cm = float(_AKT_SAB.get("cim_meret", 13.5))
    page.insert_text((cim_x, 34), cim.upper(), fontsize=cm, fontname=fn, color=ARANY)
    elvalaszto = chr(124)
    page.insert_text((cim_x, 52), f"Dokumentum sorszáma: {sorszam}   {elvalaszto}   Kelt: {datum}", fontsize=9.2, fontname=fn, color=(1, 1, 1))
    if hivatkozas:
        page.insert_text((cim_x, 67), hivatkozas, fontsize=8.3, fontname=fn, color=(0.95, 0.85, 0.45))
    if extra_jobb:
        ej_y = 24
        for ej in extra_jobb[:4]:
            page.insert_text((405, ej_y), ej[:36], fontsize=8.0, fontname=fn, color=(0.95, 0.96, 0.98))
            ej_y += 13
    return page, fn, 102

def _labjegyzet_es_oldalszam(doc, labjegyzet: str):
    alap_lab = "Készült a CL-AquaPipe Szabványos Kivitelezői Rendszerrel — Minden jog fenntartva."
    szov = labjegyzet if labjegyzet else alap_lab
    osszes = len(doc)
    for idx, pg in enumerate(doc):
        fn, fut = _get_font()
        if fut: pg.insert_font(fontname=fn, fontfile=fut)
        pg.draw_line((36, 795), (559, 795), color=LAB_VONAL, width=1.0)
        pg.insert_text((36, 809), szov[:95], fontsize=7.8, fontname=fn, color=(0.35, 0.38, 0.42))
        if _AKT_SAB.get("mutat_oldalszam", True):
            pg.insert_text((505, 809), f"Oldal: {idx+1} / {osszes}", fontsize=8.0, fontname=fn, color=KEK)

def _szekcio_cim(doc, page, fn, y, cim, sorszam, datum, hiv, extra_jobb):
    if y > 730:
        page, fn, y = _uj_oldal_fejlec(doc, f"{cim} (Folytatás)", sorszam, datum, hiv, extra_jobb)
    y += 6
    page.insert_text((36, y + 11), cim.upper(), fontsize=10.5, fontname=fn, color=SZEL_KEK)
    page.draw_line((36, y + 15), (559, y + 15), color=ARANY, width=1.4)
    return page, fn, y + 23

def _kiemelt_kartya(doc, page, fn, y, szoveg, hatter=VILAGOS_KEK, csik=KEK, cim_doc="", ssz="", dat="", hiv="", ej=None):
    sorok = _tordel(szoveg, 88)
    if not sorok: return page, fn, y
    mag = len(sorok) * 13.5 + 14
    if y + mag > 775:
        page, fn, y = _uj_oldal_fejlec(doc, f"{cim_doc} (Folytatás)", ssz, dat, hiv, ej)
    page.draw_rect(fitz.Rect(36, y, 559, y + mag), color=SZURKE_VONAL, fill=hatter, width=0.6)
    page.draw_rect(fitz.Rect(36, y, 39.5, y + mag), color=csik, fill=csik)
    sy = y + 13
    for sr in sorok:
        page.insert_text((48, sy), sr, fontsize=8.8, fontname=fn, color=(0.12, 0.14, 0.18))
        sy += 13.5
    return page, fn, y + mag + 8

def _statikai_tabla_ir(doc, page, fn, y, sorok, cim_doc, ssz, dat, hiv, ej):
    def _st_fej(pg, f_n, yy):
        pg.draw_rect(fitz.Rect(36, yy, 559, yy + 20), color=KEK, fill=KEK)
        pg.insert_text((42, yy + 13), "Terhelési összetevő / Műszaki paraméter", fontsize=8.2, fontname=f_n, color=ARANY)
        pg.insert_text((205, yy + 13), "Méretezési alapadatok és számítás", fontsize=8.2, fontname=f_n, color=ARANY)
        pg.insert_text((468, yy + 13), "Terhelés / Érték", fontsize=8.2, fontname=f_n, color=ARANY)
        return yy + 20
    y = _st_fej(page, fn, y)
    for sr in sorok:
        p_s = _tordel(sr.get("param", ""), 27)
        a_s = _tordel(sr.get("alapadat", ""), 46)
        e_s = _tordel(sr.get("ertek", ""), 15)
        osszesito_e = not a_s or all(not x.strip() for x in a_s)
        mag = max(len(p_s), len(a_s), len(e_s), 1) * 12.2 + 10
        if y + mag > 775:
            page, fn, y = _uj_oldal_fejlec(doc, f"{cim_doc} (Folytatás)", ssz, dat, hiv, ej)
            y = _st_fej(page, fn, y)
        hat = VILAGOS_ARANY if osszesito_e else (1, 1, 1)
        page.draw_rect(fitz.Rect(36, y, 559, y + mag), color=SZURKE_VONAL, fill=hat, width=0.6)
        if not osszesito_e:
            page.draw_line((199, y), (199, y + mag), color=SZURKE_VONAL, width=0.5)
            page.draw_line((462, y), (462, y + mag), color=SZURKE_VONAL, width=0.5)
        for idx, l in enumerate(p_s):
            page.insert_text((42, y + 12 + idx * 12.2), l, fontsize=8.3, fontname=fn, color=KEK)
        for idx, l in enumerate(a_s):
            page.insert_text((205, y + 12 + idx * 12.2), l, fontsize=8.2, fontname=fn, color=(0.15, 0.17, 0.21))
        for idx, l in enumerate(e_s):
            page.insert_text((468, y + 12 + idx * 12.2), l, fontsize=8.4, fontname=fn, color=KEK)
        y += mag
    return page, fn, y + 8

def _tetel_tabla_ir(doc, page, fn, y, tetelek, vegosszeg, cim_doc, ssz, dat, hiv, ej):
    def _tt_fej(pg, f_n, yy):
        pg.draw_rect(fitz.Rect(36, yy, 559, yy + 20), color=TAB_FEJ_HAT, fill=TAB_FEJ_HAT)
        pg.insert_text((42, yy + 13), "Tétel megnevezése és műszaki tartalma", fontsize=8.3, fontname=f_n, color=TAB_FEJ_SZOV)
        pg.insert_text((365, yy + 13), "Menny.", fontsize=8.3, fontname=f_n, color=TAB_FEJ_SZOV)
        pg.insert_text((430, yy + 13), "Egységár", fontsize=8.3, fontname=f_n, color=TAB_FEJ_SZOV)
        pg.insert_text((495, yy + 13), "Összesen", fontsize=8.3, fontname=f_n, color=TAB_FEJ_SZOV)
        return yy + 20
    fazisok = []
    for it in tetelek:
        fz = it.get("Fázis", "Egységes kivitelezés")
        if fz not in fazisok: fazisok.append(fz)
    fazis_osszegek = []
    for fz in fazisok:
        f_tet = [x for x in tetelek if x.get("Fázis", "Egységes kivitelezés") == fz]
        if fz != "Egységes kivitelezés":
            if y > 710: page, fn, y = _uj_oldal_fejlec(doc, f"{cim_doc} (Folytatás)", ssz, dat, hiv, ej)
            page.draw_rect(fitz.Rect(36, y, 559, y + 22), color=SZURKE_VONAL, fill=VILAGOS_KEK, width=0.6)
            page.draw_rect(fitz.Rect(36, y, 40, y + 22), color=ARANY, fill=ARANY)
            page.insert_text((48, y + 14), fz[:78], fontsize=9.2, fontname=fn, color=KEK)
            y += 26
        y = _tt_fej(page, fn, y)
        fz_sum = 0
        for it in f_tet:
            tip = str(it.get("Típus", "")).strip()
            nev = str(it.get("Megnevezés", "")).strip()
            teljes = f"[{tip}] {nev}" if tip else nev
            n_sor = _tordel(teljes, 58)
            egys = str(it.get("Egység", "db"))
            ear = _biztonsagos_int(it.get("Egységár", 0))
            oar = _biztonsagos_int(it.get("Összesen", 0))
            fz_sum += oar
            mag = max(len(n_sor), 1) * 12.2 + 10
            if y + mag > 775:
                page, fn, y = _uj_oldal_fejlec(doc, f"{cim_doc} (Folytatás)", ssz, dat, hiv, ej)
                y = _tt_fej(page, fn, y)
            page.draw_rect(fitz.Rect(36, y, 559, y + mag), color=SZURKE_VONAL, fill=(1, 1, 1), width=0.5)
            page.draw_line((359, y), (359, y + mag), color=SZURKE_VONAL, width=0.5)
            page.draw_line((424, y), (424, y + mag), color=SZURKE_VONAL, width=0.5)
            page.draw_line((489, y), (489, y + mag), color=SZURKE_VONAL, width=0.5)
            for idx, l in enumerate(n_sor):
                page.insert_text((42, y + 12 + idx * 12.2), l, fontsize=8.3, fontname=fn, color=(0.12, 0.14, 0.18))
            page.insert_text((365, y + 12), f"{it.get('Mennyiség', 1)} {egys}"[:11], fontsize=8.1, fontname=fn, color=(0.12, 0.14, 0.18))
            page.insert_text((430, y + 12), f"{ear:,} Ft".replace(",", " "), fontsize=8.1, fontname=fn, color=(0.12, 0.14, 0.18))
            page.insert_text((495, y + 12), f"{oar:,} Ft".replace(",", " "), fontsize=8.3, fontname=fn, color=KEK)
            y += mag
        if fz != "Egységes kivitelezés":
            page.draw_rect(fitz.Rect(36, y, 559, y + 20), color=SZURKE_VONAL, fill=VILAGOS_KEK, width=0.6)
            page.insert_text((42, y + 13), f"{fz[:56]} összesen:", fontsize=8.6, fontname=fn, color=KEK)
            page.insert_text((495, y + 13), f"{fz_sum:,} Ft".replace(",", " "), fontsize=8.8, fontname=fn, color=KEK)
            y += 28
            fazis_osszegek.append((fz, fz_sum))
    if y + 36 + len(fazis_osszegek) * 18 > 775:
        page, fn, y = _uj_oldal_fejlec(doc, f"{cim_doc} (Folytatás)", ssz, dat, hiv, ej)
    y += 4
    for fz_nev, fz_oss in fazis_osszegek:
        page.draw_rect(fitz.Rect(36, y, 559, y + 19), color=SZURKE_VONAL, fill=VILAGOS_KEK, width=0.6)
        page.insert_text((44, y + 13), fz_nev[:66], fontsize=8.5, fontname=fn, color=KEK)
        page.insert_text((495, y + 13), f"{fz_oss:,} Ft".replace(",", " "), fontsize=8.7, fontname=fn, color=KEK)
        y += 19
    page.draw_rect(fitz.Rect(36, y, 559, y + 32), color=ARANY, fill=KEK, width=1.4)
    page.insert_text((44, y + 14), "MINDÖSSZESEN:", fontsize=10.2, fontname=fn, color=ARANY)
    page.insert_text((44, y + 26), "Alanyi adómentes (AAM) — a feltüntetett árak nettó = bruttó végösszegek", fontsize=7.6, fontname=fn, color=(0.93, 0.95, 0.98))
    page.insert_text((482, y + 19), f"{vegosszeg} Ft", fontsize=11.0, fontname=fn, color=ARANY)
    return page, fn, y + 40

def _szoveg_sorok_ir(doc, page, fn, y, szoveg, fsize=8.8, szin=(0.12, 0.14, 0.18), x_bal=36, max_kar=92, cim_doc="", ssz="", dat="", hiv="", ej=None):
    for l in _tordel(szoveg, max_kar):
        if not l.strip(): y += 6; continue
        if y > 775: page, fn, y = _uj_oldal_fejlec(doc, f"{cim_doc} (Folytatás)", ssz, dat, hiv, ej)
        page.insert_text((x_bal, y), l, fontsize=fsize, fontname=fn, color=szin)
        y += fsize + 4.0
    return page, fn, y

def general_hivatalos_dokumentum(adat: dict) -> io.BytesIO:
    global _AKT_SAB, KEK, ARANY, SZEL_KEK, TAB_FEJ_HAT, TAB_FEJ_SZOV, ZEBRA_HAT, LAB_VONAL, VILAGOS_KEK, VILAGOS_ARANY
    _st_sab = _studio_arculat_betolt(adat.get("dok_cim", ""))
    _AKT_SAB = _st_sab or {}
    if _st_sab:
        KEK = _hex_to_rgb(_st_sab.get("fejlec_hatter"), (0.04, 0.15, 0.27))
        ARANY = _hex_to_rgb(_st_sab.get("kiemelo_szin"), (0.83, 0.69, 0.22))
        SZEL_KEK = _hex_to_rgb(_st_sab.get("szekcio_szin"), KEK)
        TAB_FEJ_HAT = _hex_to_rgb(_st_sab.get("tabla_fej_hatter"), KEK)
        TAB_FEJ_SZOV = _hex_to_rgb(_st_sab.get("tabla_fej_szoveg"), ARANY)
        ZEBRA_HAT = _hex_to_rgb(_st_sab.get("zebra_hatter"), (0.95, 0.97, 0.99))
        LAB_VONAL = _hex_to_rgb(_st_sab.get("lablec_vonal"), ARANY)
        VILAGOS_KEK = _hex_to_rgb(_st_sab.get("kartya_hatter"), (0.95, 0.97, 0.99))
        VILAGOS_ARANY = _hex_to_rgb(_st_sab.get("kiemelt_sav_hatter"), (0.98, 0.96, 0.90))
        if _st_sab.get("egyedi_focim"): adat["dok_cim"] = _st_sab["egyedi_focim"]
        if _st_sab.get("fejlec_szlogen"): adat["hivatkozas_fejlec"] = _st_sab["fejlec_szlogen"]
        if "lablec_szoveg" in _st_sab: adat["labjegyzet"] = _st_sab["lablec_szoveg"]
        if _st_sab.get("egyedi_zaradek") and _st_sab.get("mutat_zaradek", True):
            adat["zaradek_szoveg"] = (str(adat.get("zaradek_szoveg", "")) + "\n" + _st_sab["egyedi_zaradek"]).strip()
        for _b in _st_sab.get("blokkok", []):
            if not _b.get("lathato", True):
                continue
            if _b.get("id") == "fejlec" and _b.get("szoveg"):
                adat["dok_cim"] = _b["szoveg"]
            elif _b.get("id") == "targy" and _b.get("szoveg"):
                adat.setdefault("ajanlat_targy", _b["szoveg"])
            elif _b.get("id") == "zaradek" and _b.get("szoveg"):
                if _b["szoveg"] not in str(adat.get("megjegyzes", "")):
                    adat["megjegyzes"] = (str(adat.get("megjegyzes", "")) + "\n" + _b["szoveg"]).strip()
            elif _b.get("id") == "lablec" and _b.get("szoveg"):
                adat["labjegyzet"] = _b["szoveg"]
    try:
        import streamlit as _st
        _em = _st.session_state.get("st_pdf_egyedi_mezok", {})
        if _em:
            _extra_txt = " | ".join(f"{k}: {v}" for k, v in _em.items())
            adat["megjegyzes"] = (str(adat.get("megjegyzes", "")) + "\nEgyedi műszaki adatok: " + _extra_txt).strip()
    except Exception:
        pass
    doc = fitz.open()
    cim = adat.get("dok_cim", "HIVATALOS DOKUMENTUM")
    sorszam, datum = adat.get("sorszam", ""), adat.get("datum", "")
    hiv, lab = adat.get("hivatkozas_fejlec", ""), adat.get("labjegyzet", "")
    prof = adat.get("profil_pillanatkep", {})
    ej = []
    if adat.get("szemle_datum"): ej.append(f"Helyszíni szemle: {adat['szemle_datum']}")
    if adat.get("ervenyesseg"): ej.append(f"Érvényesség: {adat['ervenyesseg']}")
    page, fn, y = _uj_oldal_fejlec(doc, cim, sorszam, datum, hiv, ej)
    elval = chr(124)
    if adat.get("ajanlat_targy"):
        page, fn, y = _kiemelt_kartya(doc, page, fn, y, adat["ajanlat_targy"], VILAGOS_ARANY, ARANY, cim, sorszam, datum, hiv, ej)
    if y + 124 > 775: page, fn, y = _uj_oldal_fejlec(doc, cim, sorszam, datum, hiv, ej)
    page.draw_rect(fitz.Rect(36, y, 290, y + 118), color=KEK, fill=VILAGOS_KEK, width=1)
    page.draw_rect(fitz.Rect(305, y, 559, y + 118), color=KEK, fill=VILAGOS_KEK, width=1)
    szekhely = prof.get("szekhely") or prof.get("cim") or ""
    nyilv = prof.get("nyilvantartasi_szam") or prof.get("evny") or ""
    page.insert_text((44, y + 15), "VÁLLALKOZÓ / KIVITELEZŐ ADATAI:", fontsize=9.5, fontname=fn, color=KEK)
    v_sorok = [f"Név: {prof.get('cegnev', '')}", f"Székhely: {szekhely}", f"Adószám: {prof.get('adoszam', '')} {elval} Nyilv.: {nyilv}", f"Bankszámla: {prof.get('bankszamla', '')}", f"Felelős: {prof.get('felelos_nev', '')} ({prof.get('igazolvany_szam', '')})" if prof.get('igazolvany_szam') else (f"Felelős: {prof.get('felelos_nev', '')}" if prof.get('felelos_nev') else ""), f"Elérhetőség: {prof.get('telefon', '')} {elval} {prof.get('email', '')}"]
    vy = y + 30
    for vs in v_sorok: page.insert_text((44, vy), vs[:52], fontsize=8.2, fontname=fn, color=(0.12, 0.14, 0.18)); vy += 13
    page.insert_text((313, y + 15), "MEGRENDELŐ / ÜGYFÉL ADATAI:", fontsize=9.5, fontname=fn, color=KEK)
    kepv_sor = f"Képviselő: {adat['kepviselo']}" if adat.get("kepviselo") else f"Telefonszám: {adat.get('ugyfel_tel', '')}"
    _mv_val = str(adat.get("munkavegzes_helye") or (km.munkavegzes_cim_kinyer(adat.get("ugyfel", {})) if hasattr(km, "munkavegzes_cim_kinyer") else "")).strip()
    hely_sor = f"Munkavégzés helye: {_mv_val}" if _mv_val else f"Fizetési mód: {adat.get('fizetes', 'Készpénz / Átutalás')}"
    m_sorok = [f"Név: {adat.get('ugyfel_nev', '')}", kepv_sor, f"Székhely / Cím: {adat.get('ugyfel_cim', '')}", f"Adószám: {adat.get('ugyfel_adoszam', '-')}", f"Elérhetőség: {adat.get('ugyfel_tel', '')} / {adat.get('ugyfel_email', '')}", hely_sor]
    my = y + 30
    for ms in m_sorok:
        if ms.startswith('Munkavégzés helye:') and len(ms) > 50:
            page.insert_text((313, my), ms[:50], fontsize=8.0, fontname=fn, color=(0.05, 0.25, 0.45)); my += 11
            page.insert_text((313, my), '  ' + ms[50:102], fontsize=8.0, fontname=fn, color=(0.05, 0.25, 0.45)); my += 12
        else:
            page.insert_text((313, my), ms[:52], fontsize=8.2, fontname=fn, color=(0.12, 0.14, 0.18)); my += 13
    y += 126
    if _mv_val:
        page, fn, y = _kiemelt_kartya(doc, page, fn, y, f"MUNKAVÉGZÉS PONTOS HELYSZÍNE: {_mv_val}", VILAGOS_ARANY, ARANY, cim, sorszam, datum, hiv, ej)
    if adat.get("szakma_blokk"):
        page, fn, y = _szoveg_sorok_ir(doc, page, fn, y, f"Vállalkozó tevékenységi körei: {str(adat['szakma_blokk']).split('Szakterületek:')[-1].strip()}", 8.2, KEK, 36, 95, cim, sorszam, datum, hiv, ej)
        y += 4
    sz_taj = adat.get("szakmai_tajekoztato", "")
    st_sor = adat.get("statikai_sorok", [])
    sz_kia = adat.get("szerkezeti_kialakitas", "")
    tetelek = adat.get("tetelek", [])
    if sz_taj or st_sor or sz_kia or adat.get("zaradek_szoveg"):
        if sz_taj:
            page, fn, y = _szekcio_cim(doc, page, fn, y, "1. Előzetes szakmai tájékoztatás és kivitelezési stratégia", sorszam, datum, hiv, ej)
            page, fn, y = _kiemelt_kartya(doc, page, fn, y, sz_taj, VILAGOS_KEK, KEK, cim, sorszam, datum, hiv, ej)
        if st_sor or sz_kia:
            page, fn, y = _szekcio_cim(doc, page, fn, y, "2. Statikai és terhelési méretezési adatok", sorszam, datum, hiv, ej)
            if st_sor: page, fn, y = _statikai_tabla_ir(doc, page, fn, y, st_sor, cim, sorszam, datum, hiv, ej)
            if sz_kia: page, fn, y = _kiemelt_kartya(doc, page, fn, y, f"Szerkezeti kialakítás: {sz_kia}", VILAGOS_KEK, ARANY, cim, sorszam, datum, hiv, ej)
        if tetelek:
            page, fn, y = _szekcio_cim(doc, page, fn, y, "3. Munkatervi árajánlat és költségvetés", sorszam, datum, hiv, ej)
            page, fn, y = _tetel_tabla_ir(doc, page, fn, y, tetelek, adat.get("vegosszeg", "0"), cim, sorszam, datum, hiv, ej)
        page, fn, y = _szekcio_cim(doc, page, fn, y, "4. Vállalási feltételek, záradékok és nyilatkozatok", sorszam, datum, hiv, ej)
        if adat.get("zaradek_szoveg"):
            page, fn, y = _szoveg_sorok_ir(doc, page, fn, y, adat["zaradek_szoveg"], 8.6, (0.12, 0.14, 0.18), 40, 90, cim, sorszam, datum, hiv, ej)
            y += 4
        if adat.get("pipa_lista"):
            page, fn, y = _szoveg_sorok_ir(doc, page, fn, y, "\n".join(adat["pipa_lista"]), 8.6, KEK, 40, 90, cim, sorszam, datum, hiv, ej)
            y += 4
        if adat.get("altalanos_megjegyzes"):
            page, fn, y = _kiemelt_kartya(doc, page, fn, y, f"Megjegyzés: {adat['altalanos_megjegyzes']}", VILAGOS_ARANY, ARANY, cim, sorszam, datum, hiv, ej)
        for om in adat.get("oldal_megjegyzesek", []):
            page, fn, y = _kiemelt_kartya(doc, page, fn, y, om, VILAGOS_KEK, ARANY, cim, sorszam, datum, hiv, ej)
    else:
        if tetelek:
            page, fn, y = _tetel_tabla_ir(doc, page, fn, y, tetelek, adat.get("vegosszeg", "0"), cim, sorszam, datum, hiv, ej)
        if adat.get("torzs_szoveg"):
            page, fn, y = _szoveg_sorok_ir(doc, page, fn, y, adat["torzs_szoveg"], 8.8, (0.12, 0.14, 0.18), 36, 92, cim, sorszam, datum, hiv, ej)
    if _AKT_SAB.get("mutat_alairas", True):
        if y > 685: page, fn, y = _uj_oldal_fejlec(doc, f"{cim} — ALÁÍRÁSOK", sorszam, datum, hiv, ej)
        y += 16
        if adat.get("ugyfel_alairas") and os.path.exists(adat["ugyfel_alairas"]):
            try: page.insert_image(fitz.Rect(55, y, 215, y + 52), filename=adat["ugyfel_alairas"], keep_proportion=True)
            except Exception: pass
        if adat.get("vallalkozo_alairas") and os.path.exists(adat["vallalkozo_alairas"]):
            try: page.insert_image(fitz.Rect(365, y, 525, y + 52), filename=adat["vallalkozo_alairas"], keep_proportion=True)
            except Exception: pass
        y += 56
        page.draw_line((45, y), (235, y), color=KEK, width=1.1)
        page.draw_line((355, y), (545, y), color=KEK, width=1.1)
        page.insert_text((82, y + 13), "Megrendelő / Ügyfél aláírása", fontsize=8.5, fontname=fn, color=KEK)
        page.insert_text((392, y + 13), "Vállalkozó / Kivitelező aláírása", fontsize=8.5, fontname=fn, color=KEK)
    else:
        pass
    if adat.get("helyszini_fotok"):
        try:
            import foto_pdf_melleklet as fpm
            fpm.hozzafuz_foto_melleklet(doc, adat["helyszini_fotok"], sorszam, datum, _uj_oldal_fejlec)
        except Exception: pass
    vz_t = _AKT_SAB.get("vizjel_tipus", "Nincs")
    if vz_t != "Nincs":
        op_f = max(0.05, min(0.45, float(_AKT_SAB.get("vizjel_atlatszosag", 14)) / 100.0))
        for pg in doc:
            try:
                if vz_t == "Szöveges vízjel" and _AKT_SAB.get("vizjel_szoveg"):
                    fn_v, fut_v = _get_font()
                    if fut_v: pg.insert_font(fontname=fn_v, fontfile=fut_v)
                    pg.insert_text((115, 465), str(_AKT_SAB["vizjel_szoveg"])[:24], fontsize=46, fontname=fn_v, color=(0.75, 0.78, 0.82), fill_opacity=op_f)
                elif vz_t == "Képes vízjel" and _AKT_SAB.get("vizjel_kep_ut") and os.path.exists(str(_AKT_SAB["vizjel_kep_ut"])):
                    from PIL import Image as _PILIm
                    _vim = _PILIm.open(str(_AKT_SAB["vizjel_kep_ut"])).convert("RGBA")
                    _px = _vim.load(); _w, _h = _vim.size
                    for _yy in range(_h):
                        for _xx in range(_w):
                            _rr, _gg, _bb, _aa = _px[_xx, _yy]
                            if _rr > 246 and _gg > 246 and _bb > 246:
                                _px[_xx, _yy] = (_rr, _gg, _bb, 0)
                            else:
                                _px[_xx, _yy] = (_rr, _gg, _bb, int(_aa * min(1.0, op_f * 5.5)))
                    _vbuf = io.BytesIO(); _vim.save(_vbuf, format="PNG")
                    pg.insert_image(fitz.Rect(148, 270, 448, 570), stream=_vbuf.getvalue(), keep_proportion=True, overlay=True)
            except Exception: pass
    _labjegyzet_es_oldalszam(doc, lab)
    buf = io.BytesIO(); doc.save(buf); doc.close(); buf.seek(0); return buf

def general_fotodokumentacio_pdf(adat: dict, fotok: list, fazis_cim: str = "HELYSZÍNI FOTÓDOKUMENTÁCIÓ") -> io.BytesIO:
    doc = fitz.open()
    sorszam, datum, lab = adat.get("sorszam", ""), adat.get("datum", ""), adat.get("labjegyzet", "")
    page, fn, y = _uj_oldal_fejlec(doc, f"FOTÓDOKUMENTÁCIÓ — {fazis_cim}", sorszam, datum)
    page.insert_text((36, y), f"Ügyfél: {adat.get('ugyfel_nev', '')}   {chr(124)}   Helyszín: {adat.get('munkavegzes_helye') or adat.get('ugyfel_cim', '')}", fontsize=10, fontname=fn, color=KEK)
    y += 20
    for idx, fk in enumerate(fotok):
        if y > 560: page, fn, y = _uj_oldal_fejlec(doc, f"FOTÓDOKUMENTÁCIÓ — {fazis_cim}", sorszam, datum)
        page.insert_text((36, y), f"{idx + 1}. {fk.get('nev', 'Helyszíni felvétel')}", fontsize=10, fontname=fn, color=KEK)
        y += 8
        try: page.insert_image(fitz.Rect(36, y, 360, y + 195), stream=fk["bytes"], keep_proportion=True); y += 212
        except Exception: y += 18
    _labjegyzet_es_oldalszam(doc, lab)
    buf = io.BytesIO(); doc.save(buf); doc.close(); buf.seek(0); return buf


def sos_munkalap_pdf(prof, sorszam, datum, bejelentes_ido, erkezes_ido, ingatlan, ugyfel, hibak, tetelek, fizetes, megjegyzes, fotok=None):
    u = ugyfel if isinstance(ugyfel, dict) else {}
    mv = km.munkavegzes_cim_kinyer(u) if hasattr(km, "munkavegzes_cim_kinyer") else ""
    osszeg = sum(int(t.get("Összesen", 0)) for t in (tetelek or []))
    adat = {
        "dok_cim": "SOS Hibaelhárítási & Kármentési Munkalap",
        "sorszam": str(sorszam), "datum": str(datum), "profil_pillanatkep": prof or {},
        "ugyfel": u, "ugyfel_nev": u.get("nev", ""),
        "ugyfel_cim": f"{u.get('irsz','')} {u.get('varos','')}, {u.get('utca','')}".strip(", "),
        "munkavegzes_helye": mv, "ugyfel_tel": u.get("tel", ""), "ugyfel_email": u.get("email", ""),
        "ugyfel_adoszam": u.get("adoszam", "-"), "ingatlan": ingatlan,
        "tetelek": tetelek or [], "vegosszeg": f"{osszeg:,}".replace(",", " "),
        "fizetes": fizetes, "megjegyzes": megjegyzes,
    }
    return general_hivatalos_dokumentum(adat).getvalue()
