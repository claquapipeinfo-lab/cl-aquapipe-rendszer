import os, io, base64
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
import sos_bovites as sbv

def _hozzaad_egyedi_opcio(su, kat_kulcs, uj_nev):
    nev = str(uj_nev or "").strip()
    if not nev:
        return
    egyedi = su.setdefault("egyedi_opciok", {})
    lista = egyedi.setdefault(kat_kulcs, [])
    kulcs = f"egyedi_{kat_kulcs}_{len(lista)+1}_{abs(hash(nev)) % 10000}"
    if not any(x[1].lower() == nev.lower() for x in lista):
        lista.append([kulcs, nev, True])
    su.setdefault("hibak", {})[kulcs] = True

def render_ugyfel_varazslo(su, prof, sb, km):
    opciok = sbv.opciok_betolt()
    if sb:
        try:
            felho_opc = km.opcio_fajl_betolt(sb, "sos_opciok.json")
            if isinstance(felho_opc, dict) and felho_opc:
                opciok.update(felho_opc)
        except Exception:
            pass

    lepes_nevek = ["1️⃣ Helyszín", "2️⃣ Hiba & Leírás", "3️⃣ Fizetés", "4️⃣ Fotók & Kamera", "5️⃣ Aláírás & Küldés"]
    akt_l = int(su.get("lepes", 0))
    if akt_l < 0 or akt_l > 4:
        akt_l = 0
        su["lepes"] = 0

    nav_cols = st.columns(5)
    for i_l, nev_l in enumerate(lepes_nevek):
        tip = "primary" if i_l == akt_l else "secondary"
        if nav_cols[i_l].button(nev_l, type=tip, use_container_width=True, key=f"uv_step_btn_{i_l}"):
            su["lepes"] = i_l
            st.rerun()

    st.markdown("---")

    # 1. LEPES: HELYSZIN ES INGATLAN
    if akt_l == 0:
        st.markdown("### 🏠 1. lépés: Ingatlan és Helyszín adatai")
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

        if st.button("Tovább a következő lépésre ➡️", type="primary", use_container_width=True, key="uv_next_0"):
            su["lepes"] = 1
            st.rerun()
        return False

    # 2. LEPES: HIBA TIPUSA ES RESZLETES LEIRAS (+ Uj opcio hozzaadasa funkciogombokkal!)
    if akt_l == 1:
        st.markdown("### 🔧 2. lépés: Meghibásodás jellege és leírása")
        hibak = su.setdefault("hibak", {})
        egyedi = su.setdefault("egyedi_opciok", {})

        st.markdown("**💧 Vízszerelés / Csőtörés**")
        for kulcs, cimke, alap in opciok.get("hibak_viz", []) + egyedi.get("hibak_viz", []):
            hibak[kulcs] = st.checkbox(cimke, value=bool(hibak.get(kulcs, alap)), key=f"uv_hv_{kulcs}")
        cv1, cv2 = st.columns([3, 1])
        uj_hv = cv1.text_input("Új vízszerelési hiba megnevezése:", key="uv_in_hv", label_visibility="collapsed", placeholder="Egyéb vízszerelési hiba...")
        if cv2.button("➕ Hozzáadás", use_container_width=True, key="uv_add_hv") and uj_hv.strip():
            _hozzaad_egyedi_opcio(su, "hibak_viz", uj_hv)
            st.rerun()

        st.markdown("**🚽 Duguláselhárítás**")
        for kulcs, cimke, alap in opciok.get("hibak_dugulas", []) + egyedi.get("hibak_dugulas", []):
            hibak[kulcs] = st.checkbox(cimke, value=bool(hibak.get(kulcs, alap)), key=f"uv_hd_{kulcs}")
        cd1, cd2 = st.columns([3, 1])
        uj_hd = cd1.text_input("Új duguláselhárítási hiba:", key="uv_in_hd", label_visibility="collapsed", placeholder="Egyéb dugulási probléma...")
        if cd2.button("➕ Hozzáadás", use_container_width=True, key="uv_add_hd") and uj_hd.strip():
            _hozzaad_egyedi_opcio(su, "hibak_dugulas", uj_hd)
            st.rerun()

        st.markdown("**🛠️ Igényelt beavatkozás / Kármentesítés**")
        for kulcs, cimke, alap in opciok.get("hibak_karmentes", []) + egyedi.get("hibak_karmentes", []):
            hibak[kulcs] = st.checkbox(cimke, value=bool(hibak.get(kulcs, alap)), key=f"uv_hk_{kulcs}")
        ck1, ck2 = st.columns([3, 1])
        uj_hk = ck1.text_input("Új kármentesítési igény:", key="uv_in_hk", label_visibility="collapsed", placeholder="Egyéb igényelt beavatkozás...")
        if ck2.button("➕ Hozzáadás", use_container_width=True, key="uv_add_hk") and uj_hk.strip():
            _hozzaad_egyedi_opcio(su, "hibak_karmentes", uj_hk)
            st.rerun()

        su["megjegyzes"] = st.text_area("Részletes hibaleírás (hol folyik a víz, mióta áll fenn a probléma?):", value=su.get("megjegyzes", ""), height=100, key="uv_megj")

        b1, b2 = st.columns(2)
        if b1.button("⬅️ Előző lépés", use_container_width=True, key="uv_prev_1"):
            su["lepes"] = 0
            st.rerun()
        if b2.button("Tovább a következő lépésre ➡️", type="primary", use_container_width=True, key="uv_next_1"):
            su["lepes"] = 2
            st.rerun()
        return False

    # 3. LEPES: FIZETESI MOD (Elo online anyagár kereső NÉLKÜL, Bankkártya/POS NÉLKÜL!)
    if akt_l == 2:
        st.markdown("### 💳 3. lépés: Választott fizetési mód")
        nyers_fiz = opciok.get("fizetes", ["Készpénz", "Azonnali átutalás", "Átutalás (8 nap)"])
        fiz_lista = [f for f in nyers_fiz if "bankkártya" not in f.lower() and "pos" not in f.lower()]
        if "Helyszíni egyeztetés szerint" not in fiz_lista:
            fiz_lista.append("Helyszíni egyeztetés szerint")
        akt_fiz = su.get("fizetes", fiz_lista[0])
        idx_fiz = fiz_lista.index(akt_fiz) if akt_fiz in fiz_lista else 0
        su["fizetes"] = st.selectbox("Tervezett fizetési mód a helyszínen:", fiz_lista, index=idx_fiz, key="uv_fizetes")
        alapdij = int(prof.get("sos_alapdij", 25000))
        st.info(f"ℹ️ Az SOS sürgősségi kiszállás alapdíja: **{alapdij:,} Ft** (a pontos végösszeg a helyszíni felmérés után kerül rögzítésre).".replace(",", " "))

        b1, b2 = st.columns(2)
        if b1.button("⬅️ Előző lépés", use_container_width=True, key="uv_prev_2"):
            su["lepes"] = 1
            st.rerun()
        if b2.button("Tovább a következő lépésre ➡️", type="primary", use_container_width=True, key="uv_next_2"):
            su["lepes"] = 3
            st.rerun()
        return False

    # 4. LEPES: HELYSZINI FOTOK (Elo Kamera + Galeria)
    if akt_l == 3:
        st.markdown("### 📸 4. lépés: Helyszíni fotók készítése vagy feltöltése")
        components.html("""
        <div style="text-align:center;padding:6px;">
            <button onclick="navigator.mediaDevices.getUserMedia({video:{facingMode:'environment'}}).then(s=>{s.getTracks().forEach(t=>t.stop());document.getElementById('cam_st').innerText='✅ Kamera engedélyezve! Használja az alábbi kamerát.';}).catch(e=>{document.getElementById('cam_st').innerText='⚠️ Engedélyezze a kamerát a böngésző címsorában (lakat ikon)!';});"
            style="background:#D32F2F;color:#fff;border:2px solid #FFD54F;border-radius:10px;padding:12px 18px;font-weight:bold;font-size:15px;width:100%;cursor:pointer;">
            📷 Készülék Kamera jogosultság engedélyezése
            </button>
            <div id="cam_st" style="color:#FFD54F;font-size:13px;margin-top:6px;font-family:sans-serif;"></div>
        </div>
        """, height=78)

        fotok = su.setdefault("fotok", [])
        st.markdown("**1. Élő fotó készítése a készülék kamerájával:**")
        cam_pic = st.camera_input("Kattintson a kamera indításához és a fotó elkészítéséhez:", key="uv_camera_widget")
        if cam_pic is not None:
            c_bytes = cam_pic.getvalue()
            c_hash = hash(c_bytes)
            if c_hash not in st.session_state.get("uv_mentett_cam_hashes", set()):
                fotok.append({"nev": f"Kamera_{datetime.now().strftime('%H%M%S')}.jpg", "bytes": c_bytes})
                st.session_state.setdefault("uv_mentett_cam_hashes", set()).add(c_hash)
                st.success("✅ Kamera fotó hozzáadva a munkalaphoz!")

        st.markdown("**2. Meglévő képek kiválasztása a telefon galériájából:**")
        up_pics = st.file_uploader("Válasszon képeket az eszközéről:", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True, key="uv_file_uploader")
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
            st.markdown(f"**Csatolt helyszíni fotók ({len(fotok)} db):**")
            cols_f = st.columns(min(len(fotok), 3))
            for idx_f, fk in enumerate(fotok):
                if fk.get("bytes"):
                    cols_f[idx_f % 3].image(fk["bytes"], caption=fk.get("nev", f"Fotó {idx_f+1}"), use_container_width=True)
            if st.button("🗑️ Csatolt fotók törlése", key="uv_del_fotok"):
                su["fotok"] = []
                st.session_state["uv_mentett_cam_hashes"] = set()
                st.session_state["uv_mentett_up_hashes"] = set()
                st.rerun()

        b1, b2 = st.columns(2)
        if b1.button("⬅️ Előző lépés", use_container_width=True, key="uv_prev_3"):
            su["lepes"] = 2
            st.rerun()
        if b2.button("Tovább a következő lépésre ➡️", type="primary", use_container_width=True, key="uv_next_3"):
            su["lepes"] = 4
            st.rerun()
        return False

    # 5. LEPES: VALODI ERINTOKEPERNYOS ALAIRO PANEL (Fotofeltolto NELKUL!)
    if akt_l == 4:
        st.markdown("### ✍️ 5. lépés: Ügyfél digitális aláírása és Beküldés")
        st.caption("Írja alá ujjával vagy egérrel az alábbi fehér mezőben, majd nyomja meg az **Aláírás rögzítése** gombot — ezután rákerül a hivatalos SOS Munkalap PDF-re!")

        al_b64_val = components.html("""
        <div style="background:#13315C;padding:10px;border-radius:12px;border:2px solid #D4AF37;text-align:center;font-family:sans-serif;">
            <canvas id="sig_pad" width="320" height="150" style="background:#FFFFFF;border-radius:8px;touch-action:none;cursor:crosshair;border:2px solid #0B2545;"></canvas>
            <div style="margin-top:8px;display:flex;gap:8px;justify-content:center;">
                <button type="button" onclick="clearSig()" style="background:#455A64;color:#fff;border:none;border-radius:8px;padding:8px 14px;font-weight:bold;">🧹 Törlés</button>
                <button type="button" onclick="saveSig()" style="background:#2E7D32;color:#fff;border:2px solid #FFD54F;border-radius:8px;padding:8px 16px;font-weight:bold;">✅ Aláírás rögzítése</button>
            </div>
            <div id="sig_msg" style="color:#FFD54F;font-size:13px;margin-top:6px;"></div>
        </div>
        <script>
        const c = document.getElementById('sig_pad');
        const ctx = c.getContext('2d');
        ctx.strokeStyle = '#0B2545';
        ctx.lineWidth = 3;
        ctx.lineCap = 'round';
        let drawing = false;
        function getPos(e) {
            const r = c.getBoundingClientRect();
            const t = e.touches ? e.touches[0] : e;
            return { x: (t.clientX - r.left) * (c.width / r.width), y: (t.clientY - r.top) * (c.height / r.height) };
        }
        function startDraw(e) { e.preventDefault(); drawing = true; const p = getPos(e); ctx.beginPath(); ctx.moveTo(p.x, p.y); }
        function moveDraw(e) { if (!drawing) return; e.preventDefault(); const p = getPos(e); ctx.lineTo(p.x, p.y); ctx.stroke(); }
        function endDraw(e) { drawing = false; }
        c.addEventListener('mousedown', startDraw); c.addEventListener('mousemove', moveDraw); window.addEventListener('mouseup', endDraw);
        c.addEventListener('touchstart', startDraw, {passive:false}); c.addEventListener('touchmove', moveDraw, {passive:false}); window.addEventListener('touchend', endDraw);
        function clearSig() { ctx.clearRect(0, 0, c.width, c.height); document.getElementById('sig_msg').innerText = 'Mező törölve.'; }
        function saveSig() {
            const dataUrl = c.toDataURL('image/png');
            const p = new URLSearchParams(window.parent.location.search);
            localStorage.setItem('cl_aquapipe_last_sig', dataUrl);
            document.getElementById('sig_msg').innerText = '✅ Aláírás rögzítve! Nyomja meg az alsó piros KÜLDÉS gombot.';
            window.parent.postMessage({ isStreamlitMessage: true, type: 'streamlit:setComponentValue', value: dataUrl }, '*');
        }
        </script>
        """, height=245)

        if isinstance(al_b64_val, str) and al_b64_val.startswith("data:image/png;base64,"):
            raw_sig = base64.b64decode(al_b64_val.split(",", 1)[1])
            open("ugyfel_alairas_akt.png", "wb").write(raw_sig)
            su["alairas_bytes"] = raw_sig

        if su.get("alairas_bytes"):
            st.success("✅ Ügyfél aláírása rögzítve és kész a PDF-be illesztésre!")
            st.image(su["alairas_bytes"], width=220)

        if st.button("⬅️ Előző lépés", use_container_width=True, key="uv_prev_4"):
            su["lepes"] = 3
            st.rerun()
        return st.button("🚨 SOS MUNKALAP VÉGLEGESÍTÉSE ÉS KÜLDÉSE MOST", type="primary", use_container_width=True, key="uv_vegleges_kuldes")
    return False
