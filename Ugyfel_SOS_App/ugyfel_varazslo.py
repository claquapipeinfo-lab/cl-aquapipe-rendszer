import os, io, base64
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
import sos_bovites as sbv

def render_ugyfel_varazslo(su, prof, sb, km):
    opciok = sbv.opciok_betolt()
    if sb:
        try:
            felho_opc = km.opcio_fajl_betolt(sb, "sos_opciok.json")
            if isinstance(felho_opc, dict) and felho_opc:
                opciok.update(felho_opc)
        except Exception:
            pass

    lapok = st.tabs([
        "1️⃣ Helyszín",
        "2️⃣ Hiba & Leírás",
        "3️⃣ Fizetési mód",
        "4️⃣ Fotók & Kamera",
        "5️⃣ Aláírás & Küldés"
    ])

    # 1. LAPFUL: HELYSZIN ES INGATLAN
    with lapok[0]:
        st.markdown("### 🏠 Ingatlan és Helyszín adatai")
        ing_lista = opciok.get("ingatlan", ["Családi ház", "Társasházi lakás", "Üzlethelyiség / Iroda", "Ipari / Telephely"])
        akt_ing = su.get("ingatlan", ing_lista[0])
        idx_ing = ing_lista.index(akt_ing) if akt_ing in ing_lista else 0
        su["ingatlan"] = st.selectbox("Ingatlan típusa:", ing_lista, index=idx_ing, key="uv_ingatlan")

        u = su.get("ugyfel", {})
        c1, c2 = st.columns(2)
        u["nev"] = c1.text_input("Név / Cégnév:", value=u.get("nev", ""), key="uv_nev")
        u["tel"] = c2.text_input("Telefonszám:", value=u.get("tel", ""), key="uv_tel")
        c3, c4, c5 = st.columns([1, 1.5, 2.5])
        u["irsz"] = c3.text_input("Irányítószám:", value=u.get("irsz", ""), key="uv_irsz")
        u["varos"] = c4.text_input("Város:", value=u.get("varos", ""), key="uv_varos")
        u["utca"] = c5.text_input("Utca, házszám:", value=u.get("utca", ""), key="uv_utca")
        su["ugyfel"] = u
        st.info("👉 Lépjen tovább a **2️⃣ Hiba & Leírás** lapfülre!")

    # 2. LAPFUL: HIBA TIPUSA ES RESZLETES LEIRAS
    with lapok[1]:
        st.markdown("### 🔧 Meghibásodás jellege és leírása")
        hibak = su.setdefault("hibak", {})
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("**💧 Vízszerelés / Csőtörés**")
            for kulcs, cimke, alap in opciok.get("hibak_viz", []):
                hibak[kulcs] = st.checkbox(cimke, value=bool(hibak.get(kulcs, alap)), key=f"uv_hv_{kulcs}")
        with col_b:
            st.markdown("**🚽 Duguláselhárítás**")
            for kulcs, cimke, alap in opciok.get("hibak_dugulas", []):
                hibak[kulcs] = st.checkbox(cimke, value=bool(hibak.get(kulcs, alap)), key=f"uv_hd_{kulcs}")

        st.markdown("**🛠️ Igényelt beavatkozás / Kármentesítés**")
        c_k = st.columns(2)
        for i_k, (kulcs, cimke, alap) in enumerate(opciok.get("hibak_karmentes", [])):
            hibak[kulcs] = c_k[i_k % 2].checkbox(cimke, value=bool(hibak.get(kulcs, alap)), key=f"uv_hk_{kulcs}")

        su["megjegyzes"] = st.text_area("Részletes hibaleírás (hol folyik a víz, mióta áll fenn a probléma?):", value=su.get("megjegyzes", ""), height=110, key="uv_megj")
        st.info("👉 Lépjen tovább a **3️⃣ Fizetési mód** lapfülre!")

    # 3. LAPFUL: FIZETESI MOD (Elo online anyagár kereső NÉLKÜL, Bankkártya/POS NÉLKÜL!)
    with lapok[2]:
        st.markdown("### 💳 Választott fizetési mód")
        nyers_fiz = opciok.get("fizetes", ["Készpénz", "Azonnali átutalás", "Átutalás (8 nap)"])
        fiz_lista = [f for f in nyers_fiz if "bankkártya" not in f.lower() and "pos" not in f.lower()]
        if "Helyszíni egyeztetés szerint" not in fiz_lista:
            fiz_lista.append("Helyszíni egyeztetés szerint")
        akt_fiz = su.get("fizetes", fiz_lista[0])
        idx_fiz = fiz_lista.index(akt_fiz) if akt_fiz in fiz_lista else 0
        su["fizetes"] = st.selectbox("Tervezett fizetési mód a helyszínen:", fiz_lista, index=idx_fiz, key="uv_fizetes")
        alapdij = int(prof.get("sos_alapdij", 25000))
        st.info(f"ℹ️ Az SOS sürgősségi kiszállás alapdíja: **{alapdij:,} Ft** (a pontos végösszeg a helyszíni felmérés után kerül rögzítésre).".replace(",", " "))
        st.info("👉 Lépjen tovább a **4️⃣ Fotók & Kamera** lapfülre!")

    # 4. LAPFUL: HELYSZINI FOTOK (Elo Kamera + Feltoltes eszkozrol)
    with lapok[3]:
        st.markdown("### 📸 Helyszíni fotók készítése vagy feltöltése")
        if st.button("🔓 Kamera és Galéria jogosultság engedélyezése", use_container_width=True, key="uv_cam_perm"):
            components.html("""
            <script>
            if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
                navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } })
                .then(s => { s.getTracks().forEach(t => t.stop()); alert('✅ Kamera jogosultság engedélyezve!'); })
                .catch(e => { alert('⚠️ Kérjük, a böngésző címsorában engedélyezze a Kamera hozzáférést!'); });
            }
            </script>
            """, height=0)

        fotok = su.setdefault("fotok", [])
        f_tab1, f_tab2 = st.tabs(["📷 Élő Kamera (Fotó készítése)", "🖼️ Feltöltés eszközről / Galériából"])
        with f_tab1:
            cam_pic = st.camera_input("Készítsen fotót a meghibásodásról:", key="uv_camera_widget")
            if cam_pic is not None:
                c_bytes = cam_pic.getvalue()
                c_hash = hash(c_bytes)
                if c_hash not in st.session_state.get("uv_mentett_cam_hashes", set()):
                    fotok.append({"nev": f"Kamera_{datetime.now().strftime('%H%M%S')}.jpg", "bytes": c_bytes})
                    st.session_state.setdefault("uv_mentett_cam_hashes", set()).add(c_hash)
                    st.success("✅ Kamera fotó hozzáadva a munkalaphoz!")

        with f_tab2:
            up_pics = st.file_uploader("Válasszon képeket a készülékéről:", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True, key="uv_file_uploader")
            if up_pics:
                for uf in up_pics:
                    u_bytes = uf.read()
                    if u_bytes:
                        u_hash = hash(u_bytes)
                        if u_hash not in st.session_state.get("uv_mentett_up_hashes", set()):
                            fotok.append({"nev": uf.name, "bytes": u_bytes})
                            st.session_state.setdefault("uv_mentett_up_hashes", set()).add(u_hash)
                            st.success(f"✅ {uf.name} csatolva!")

        if fotok:
            st.markdown(f"**Csatolt fotók ({len(fotok)} db):**")
            cols_f = st.columns(min(len(fotok), 3))
            for idx_f, fk in enumerate(fotok):
                if fk.get("bytes"):
                    cols_f[idx_f % 3].image(fk["bytes"], caption=fk.get("nev", f"Fotó {idx_f+1}"), use_container_width=True)
            if st.button("🗑️ Csatolt fotók törlése", key="uv_del_fotok"):
                su["fotok"] = []
                st.session_state["uv_mentett_cam_hashes"] = set()
                st.session_state["uv_mentett_up_hashes"] = set()
                st.rerun()
        st.info("👉 Lépjen tovább az **5️⃣ Aláírás & Küldés** lapfülre!")

    # 5. LAPFUL: PDF-HEZ INTEGRALT UGYFEL ALAIRO PANEL ES BEKULDES
    with lapok[4]:
        st.markdown("### ✍️ Ügyfél digitális aláírása és Munkalap beküldése")
        st.caption("Kérjük, írja alá az alábbi mezőben — az aláírás közvetlenül rákerül a hivatalos SOS Munkalap PDF dokumentumra.")
        alairas_kesz = False
        try:
            from streamlit_drawable_canvas import st_canvas
            vaszon = st_canvas(
                fill_color="rgba(255,255,255,0)",
                stroke_width=3,
                stroke_color="#0B2545",
                background_color="#FFFFFF",
                height=160,
                width=340,
                drawing_mode="freedraw",
                key="uv_alairas_canvas"
            )
            if vaszon.image_data is not None:
                img_al = Image.fromarray(vaszon.image_data.astype("uint8"), "RGBA")
                if img_al.getextrema()[3][1] > 0:
                    buf_al = io.BytesIO()
                    img_al.save(buf_al, format="PNG")
                    al_b = buf_al.getvalue()
                    open("ugyfel_alairas_akt.png", "wb").write(al_b)
                    su["alairas_bytes"] = al_b
                    alairas_kesz = True
                    st.success("✅ Digitális aláírás rögzítve!")
        except Exception:
            al_up = st.file_uploader("Aláírás képfájl feltöltése:", type=["png", "jpg"], key="uv_al_up")
            if al_up:
                al_b = al_up.read()
                open("ugyfel_alairas_akt.png", "wb").write(al_b)
                su["alairas_bytes"] = al_b
                alairas_kesz = True

        return st.button("🚨 SOS MUNKALAP VÉGLEGESÍTÉSE ÉS KÜLDÉSE MOST", type="primary", use_container_width=True, key="uv_vegleges_kuldes")
    return False
