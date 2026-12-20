import os, base64, httpx, streamlit as st
import streamlit.components.v1 as components

def _get_config(sb):
    url = getattr(sb, 'options', None)
    supa_url = str(getattr(sb, 'supabase_url', '')).rstrip('/')
    supa_key = str(getattr(sb, 'supabase_key', ''))
    bucket = 'cl-aquapipe-dokumentumok'
    try:
        if 'supabase' in st.secrets:
            bucket = st.secrets['supabase'].get('bucket', bucket)
            if not supa_url: supa_url = str(st.secrets['supabase'].get('url', '')).rstrip('/')
            if not supa_key: supa_key = str(st.secrets['supabase'].get('key', ''))
    except Exception:
        pass
    return supa_url, supa_key, bucket

def render_vallalkozo_alairas_kezelo(sb):
    st.markdown('---')
    st.subheader('✍ Saját Vállalkozoi Alaírás Kezelése (minden PDF-re rákerül)')
    supa_url, supa_key, bucket = _get_config(sb)

    def _szinkron(b_adat):
        for cel in ['vallalkozo_alairas.png', os.path.join('Mobil_Felho_Csomag', 'vallalkozo_alairas.png')]:
            if os.path.isdir(os.path.dirname(cel) or '.'):
                open(cel, 'wb').write(b_adat)
        if supa_url and supa_key:
            try:
                _s = httpx.Client(http2=False, timeout=20.0)
                _u = f'{supa_url}/storage/v1/object/{bucket}/beallitasok/vallalkozo_alairas.png'
                _h = {'Authorization': f'Bearer {supa_key}', 'apikey': supa_key, 'Content-Type': 'image/png', 'x-upsert': 'true'}
                with _s as _c:
                    _c.post(_u, content=b_adat, headers=_h)
            except Exception:
                pass

    if supa_url and supa_key:
        try:
            _u = f'{supa_url}/storage/v1/object/{bucket}/beallitasok/vallalkozo_alairas.png'
            _h = {'Authorization': f'Bearer {supa_key}', 'apikey': supa_key}
            with httpx.Client(http2=False, timeout=15.0) as _c:
                r = _c.get(_u, headers=_h)
                if r.status_code == 200 and r.content:
                    open('vallalkozo_alairas.png', 'wb').write(r.content)
        except Exception:
            pass

    if os.path.exists('vallalkozo_alairas.png'):
        c1, c2 = st.columns([2, 1])
        c1.image('vallalkozo_alairas.png', caption='Jelenleg aktív vállalkozoi alairás', width=260)
        if c2.button('🗑️ Aláírás törlése', key='va_del_btn'):
            for cel in ['vallalkozo_alairas.png', os.path.join('Mobil_Felho_Csomag', 'vallalkozo_alairas.png')]:
                if os.path.exists(cel): os.remove(cel)
            if supa_url and supa_key:
                try:
                    _u = f'{supa_url}/storage/v1/object/{bucket}/beallitasok/vallalkozo_alairas.png'
                    _h = {'Authorization': f'Bearer {supa_key}', 'apikey': supa_key}
                    with httpx.Client(http2=False, timeout=15.0) as _c: _c.delete(_u, headers=_h)
                except Exception:
                    pass
            st.rerun()

    st.markdown( '**Új vállalkozói alairás rajrzolása (egérrel vagy ujjal):**')
    components.html("<div style='border:2px solid #D4AF37;border-radius:10px;background:#FFF;padding:8px;'><canvas id='v_pad' width='500' height='150' style='width:100%;height:150px;touch-action:none;'></canvas><button type='button' onclick=\"var d=document.getElementById('v_pad').toDataURL('image/png');var t=window.parent.document.querySelectorAll('textarea');for(var i=0;i<t.length;i++)if(t[i].getAttribute('aria-label')==='V_AL'){t[i].focus();Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set.call(t[i],d);t[i].dispatchEvent(new Event('input',{bubbles:true}));t[i].dispatchEvent(new Event('change',{bubbles:true}));t[i].blur();break;}setTimeout(function(){var bs=window.parent.document.querySelectorAll('button');for(var j=0;j<bs.length;j++)if(bs[j].innerText.includes('Vállalkozoi alairás mentése')){bs[j].click();break;}},250);\" style='width:100%;padding:10px;background:#0B2545;color:#D4AF37;font-weight:bold;border:none;border-radius:8px;cursor:pointer;'>✍ Új vállalkozoi alairás rögzítése</button></div><script>var c=document.getElementById('v_pad'),x=c.getContext('2d'),r=false;x.lineWidth=3;c.ontouchstart=c.onmousedown=e=>{e.preventDefault();r=true;var b=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;x.beginPath();x.moveTo((t.clientX-b.left)*(c.width/b.width),(t.clientY-b.top)*(c.height/b.height));};c.ontouchmove=c.onmousemove=e=>{if(!r)return;e.preventDefault();var b=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;x.lineTo((t.clientX-b.left)*(c.width/b.width),(t.clientY-b.top)*(c.height/b.height));x.stroke();};c.ontouchend=c.onmouseup=()=>r=false;</script>", height=215)
    if st.button('🖾 Vállalkozoi alairás mentése', key='v_al_sync_btn', type='primary'):
        val_b64 = st.session_state.get('V_AL', '')
        if val_b64 and val_b64.startswith('data:image/png;base64,'):
            _s = base64.b64decode(val_b64.split(',')[1])
            _szinkron(_s)
            st.session_state['v_utolso_al'] = val_b64
            st.success('✅ Vállalkozói alairás elmentve és szinkronizálva!')
            st.rerun()
    val_b64 = st.text_area('V_AL', height=1, label_visibility='collapsed', key='V_AL')
    if val_b64 and val_b64.startswith('data:image/png;base64,') and st.session_state.get('v_utolso_al') != val_b64:
        _szinkron(base64.b64decode(val_b64.split(',')[1]))
        st.session_state['v_utolso_al'] = val_b64
        st.success('✅ Vállalkozói alairás rögzítve és elmentve!')
        st.rerun()
    up_al = st.file_uploader('Új aláírás kép feltöltése (PNG / JPG):', type=['png', 'jpg', 'jpeg'], key='va_up_file')
    if up_al and st.button('🗥 Feltöltött alairás mentése', key='va_up_save'):
        _szinkron(up_al.getvalue())
        st.success('✅ Feltöltött alairás mentve!')
        st.rerun()


import os, json, base64, re
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components
import kozos_motor as km
import iranyitoszamok as irsz_mod
import dokumentumok as dok
import ajanlat_opciok as ao

def nav_es_megjegyzes(pu, oldal_idx, kov_idx, rog_callback=None, kihagy_callback=None):
    st.markdown('---')
    mj_kulcs = f'megj_oldal_{oldal_idx}'
    st_kulcs = f'stat_oldal_{oldal_idx}'
    pu.setdefault('oldal_megj', {})[mj_kulcs] = st.text_area('📝 Megjegyzés ehhez az oldalhoz (opcionális):', value=pu.get('oldal_megj', {}).get(mj_kulcs, ''), height=70, key=f'ta_{mj_kulcs}')
    pu.setdefault('oldal_stat', {})[st_kulcs] = st.text_area('🏗️ Statikai / Strukturális észrevétel (opcionális):', value=pu.get('oldal_stat', {}).get(st_kulcs, ''), height=70, key=f'ta_{st_kulcs}')
    c1, c2, c3 = st.columns(3)
    if c1.button('💾 Rögzítés', type='primary', use_container_width=True, key=f'btn_rog_{oldal_idx}'):
        pu.setdefault('rogzitett_oldalak', set()).add(oldal_idx)
        if rog_callback: rog_callback()
        st.success('✅ Az oldal adatai, kijelölt négyzetei és megjegyzései rögzítve az összesítő dokumentumba!')
    if kov_idx is not None:
        if c2.button('➡️ Tovább', use_container_width=True, key=f'btn_tov_{oldal_idx}'):
            pu.setdefault('rogzitett_oldalak', set()).add(oldal_idx)
            if rog_callback: rog_callback()
            pu['lepes'] = kov_idx
            st.rerun()
        if c3.button('⏭️ Tovább mentés nélkül', use_container_width=True, key=f'btn_kihagy_{oldal_idx}'):
            pu.setdefault('rogzitett_oldalak', set()).discard(oldal_idx)
            if kihagy_callback: kihagy_callback()
            pu['lepes'] = kov_idx
            st.rerun()

def szerkesztheto_pipa_szektor(pu, cim, kategoria, key_pref):
    st.markdown(f'**{cim}**')
    lista = ao.opciok_lekerese(kategoria)
    kijelolt = pu.setdefault('egyedi_pipak', {}).setdefault(kategoria, {})
    for idx, szov in enumerate(list(lista)):
        c1, c2 = st.columns([6.2, 0.6])
        kijelolt[szov] = c1.checkbox(f'[ X ] {szov}', value=kijelolt.get(szov, False), key=f'{key_pref}_cb_{idx}')
        if c2.button('❌', key=f'{key_pref}_del_{idx}'):
            ao.opcio_torlese(kategoria, szov)
            kijelolt.pop(szov, None)
            st.rerun()
    ca1, ca2 = st.columns([4.5, 1.5])
    uj_p = ca1.text_input('Új jelölőnégyzet szövege:', key=f'{key_pref}_in', label_visibility='collapsed', placeholder='Új választható feltétel / nyilatkozat...')
    if ca2.button('➕ Új hozzáadása', key=f'{key_pref}_add', use_container_width=True) and uj_p.strip():
        ao.opcio_hozzaadasa(kategoria, uj_p.strip())
        kijelolt[uj_p.strip()] = True
        st.rerun()

def render_elso_negy_oldal(sb, pu):
    if pu['lepes'] == 0:
        st.subheader('1. Fődokumentum típusa és Megrendelő adatai')
        dok_op = ['Tételes Árajánlat', 'Munka Megrendelőlap', 'Vállalkozási Szerződés (Ptk. 6:238. §)']
        pu['dok_tipus'] = st.radio('Válaszd ki a fődokumentum típusát:', dok_op, index=dok_op.index(pu['dok_tipus']), horizontal=True)
        if pu['dok_tipus'] == 'Vállalkozási Szerződés (Ptk. 6:238. §)':
            st.session_state.pop('proj_uj', None)
            st.session_state['aktiv_oldal'] = 'uj_szerzodes'
            st.rerun()
        mentett_u = km.ugyfelek_betolt(sb)
        val_u = '-- Új ügyfél kézi megadása --'
        if mentett_u:
            u_op = ['-- Új ügyfél kézi megadása --'] + [f"{x.get('nev')} — {x.get('irsz', '')} {x.get('varos', '')}, {x.get('utca', x.get('cim', ''))}".strip(', ') for x in mentett_u]
            val_u = st.selectbox('👥 Gyors kiválasztás a Törzsadatbázisból:', u_op, key='pu_ugyfel_valaszto')
            if val_u != '-- Új ügyfél kézi megadása --' and st.session_state.get('pu_utolso_val') != val_u:
                kiv = mentett_u[u_op.index(val_u) - 1]
                p_irsz, p_varos, p_utca = str(kiv.get('irsz', '')).strip(), str(kiv.get('varos', '')).strip(), str(kiv.get('utca', '')).strip()
                if not p_irsz and not p_varos:
                    nyers = str(kiv.get('cim', '')).strip()
                    m = re.match(r'^(\d{4})[\.,\s]+([^,\d]+?)(?:[,\s]+(.+))?$', nyers)
                    if m: p_irsz, p_varos, p_utca = m.group(1) or '', (m.group(2) or '').strip(), (m.group(3) or '').strip()
                    else: p_utca = nyers
                pu['ugyfel'] = {'nev': str(kiv.get('nev', '')), 'irsz': p_irsz, 'varos': p_varos, 'utca': p_utca, 'tel': str(kiv.get('telefon', '')), 'email': str(kiv.get('email', '')), 'adoszam': str(kiv.get('adoszam', ''))}
                st.session_state['pu_utolso_val'] = val_u
                st.rerun()
        u = pu['ugyfel']
        k_pref = f'pu_{val_u}'
        u['nev'] = st.text_input('Megrendelő / Cégnév *:', value=u['nev'], key=f'{k_pref}_nev')
        ca1, ca2, ca3 = st.columns([1, 1.5, 2.5])
        uj_irsz = ca1.text_input('Irányítószám:', value=u['irsz'], max_chars=4, key=f'{k_pref}_irsz')
        if uj_irsz != u['irsz']:
            u['irsz'] = uj_irsz
            v = irsz_mod.varos_keres(uj_irsz)
            if v: u['varos'] = v
        u['varos'] = ca2.text_input('Város:', value=u['varos'], key=f'{k_pref}_varos')
        u['utca'] = ca3.text_input('Utca, házszám:', value=u['utca'], key=f'{k_pref}_utca')
        cb1, cb2, cb3 = st.columns(3)
        u['tel'] = cb1.text_input('Telefonszám:', value=u['tel'], key=f'{k_pref}_tel')
        u['email'] = cb2.text_input('E-mail cím:', value=u['email'], key=f'{k_pref}_email')
        u['adoszam'] = cb3.text_input('Adószám (opcionális):', value=u['adoszam'], key=f'{k_pref}_ado')
        with st.expander('📋 Kiegészítő Fejléc & Helyszíni adatok (opcionális)', expanded=True):
            pu['ajanlat_targy'] = st.text_input('Ajánlat tárgya / Műszaki összefoglaló:', value=pu.get('ajanlat_targy', ''), placeholder='pl. Fő szennyvíz-ejtővezeték (DN140 Eternit) alsó szakaszának kiváltása rozsdamentes acélszerkezetre')
            kh1, kh2, kh3 = st.columns(3)
            pu['kepviselo'] = kh1.text_input('Megrendelő képviselője:', value=pu.get('kepviselo', ''))
            pu['szemle_datum'] = kh2.text_input('Helyszíni szemle dátuma:', value=pu.get('szemle_datum', datetime.now().strftime('%Y.%m.%d.')))
            pu['munkavegzes_helye'] = kh3.text_input('Munkavégzés pontos helye:', value=pu.get('munkavegzes_helye', ''))
            pu['ervenyesseg'] = ao.szerkesztheto_valaszto('Ajánlat érvényessége:', 'ervenyesseg', pu.get('ervenyesseg', '15 nap'), 'pu_erv')
        def _ell0():
            if not u['nev'].strip(): st.error('⚠️ A Megrendelő neve kötelező!')
        nav_es_megjegyzes(pu, 0, 1 if u['nev'].strip() else None, rog_callback=_ell0)
        return True
    return False

def render_masodik_oldal(pu):
    if pu['lepes'] != 1: return False
    st.subheader('2. Előzetes Szakmai Tájékoztatás & Statikai Méretezési Adatok (opcionális)')
    strat_sablon = ao.szerkesztheto_valaszto('Kivitelezési stratégia sablon:', 'strategia_sablonok', pu.get('strat_sablon', ''), 'pu_strat')
    pu['strat_sablon'] = strat_sablon
    if st.button('📥 Sablon szövegének betöltése a szakmai tájékoztatóba', key='btn_load_strat'):
        pu['szakmai_tajekoztato'] = strat_sablon
        st.rerun()
    pu['szakmai_tajekoztato'] = st.text_area('1. Előzetes szakmai tájékoztatás és kivitelezési stratégia:', value=pu.get('szakmai_tajekoztato', ''), height=110, placeholder='Részletes műszaki stratégia, ütemezési indoklás, üzembiztonsági előírások...')
    st.markdown('**2. Statikai és terhelési méretezési paraméterek (szerkeszthető táblázat)**')
    op_adat = ao.opciok_betolt()
    stat_sablonok = op_adat.get('statikai_parameterek', [])
    if stat_sablonok:
        sp_nevek = ['-- Válassz előre definiált statikai paramétert --'] + [f"{x['param']} ({x['ertek']})" for x in stat_sablonok]
        sp_val = st.selectbox('Sablon paraméter gyors beszúrása:', sp_nevek, key='pu_sp_sel')
        cs1, cs2 = st.columns([1.5, 1])
        if sp_val != '-- Válassz előre definiált statikai paramétert --' and cs1.button('➕ Kiválasztott paraméter beszúrása', key='pu_sp_ins'):
            elem = stat_sablonok[sp_nevek.index(sp_val) - 1]
            pu.setdefault('statikai_sorok', []).append(dict(elem))
            st.rerun()
        if cs2.button('📋 Összes alap statikai sor betöltése', key='pu_sp_all'):
            pu['statikai_sorok'] = [dict(x) for x in stat_sablonok]
            st.rerun()
    with st.expander('➕ Új egyedi statikai / méretezési sor hozzáadása (és ❌ törlés)', expanded=False):
        u_p = st.text_input('Terhelési összetevő / Műszaki paraméter:', key='uj_sp_p')
        u_a = st.text_input('Méretezési alapadatok és számítás:', key='uj_sp_a')
        u_e = st.text_input('Terhelés / Érték:', key='uj_sp_e')
        b_s1, b_s2 = st.columns(2)
        if b_s1.button('➕ Hozzáadás csak ehhez az ajánlathoz', key='btn_sp_once') and u_p.strip():
            pu.setdefault('statikai_sorok', []).append({'param': u_p.strip(), 'alapadat': u_a.strip(), 'ertek': u_e.strip()})
            st.rerun()
        if b_s2.button('💾 Mentés a sablonok közé + Hozzáadás', key='btn_sp_save') and u_p.strip():
            uj_e = {'param': u_p.strip(), 'alapadat': u_a.strip(), 'ertek': u_e.strip()}
            op_adat.setdefault('statikai_parameterek', []).append(uj_e)
            ao.opciok_ment(op_adat)
            pu.setdefault('statikai_sorok', []).append(dict(uj_e))
            st.rerun()
        for si, s_el in enumerate(list(op_adat.get('statikai_parameterek', []))):
            sc1, sc2 = st.columns([6.2, 0.6])
            sc1.caption(f"• {s_el['param']} — {s_el['ertek']}")
            if sc2.button('❌', key=f'del_sp_tpl_{si}'):
                op_adat['statikai_parameterek'].pop(si)
                ao.opciok_ment(op_adat)
                st.rerun()
    for idx, sr in enumerate(list(pu.get('statikai_sorok', []))):
        r1, r2, r3, r4 = st.columns([2.2, 3.2, 1.3, 0.5])
        sr['param'] = r1.text_input('Paraméter', value=sr.get('param', ''), key=f'sr_p_{idx}', label_visibility='collapsed')
        sr['alapadat'] = r2.text_input('Alapadat', value=sr.get('alapadat', ''), key=f'sr_a_{idx}', label_visibility='collapsed')
        sr['ertek'] = r3.text_input('Érték', value=sr.get('ertek', ''), key=f'sr_e_{idx}', label_visibility='collapsed')
        if r4.button('❌', key=f'sr_d_{idx}'):
            pu['statikai_sorok'].pop(idx)
            st.rerun()
    pu['szerkezeti_kialakitas'] = st.text_area('Szerkezeti kialakítás & anyagminőség részletezése (opcionális):', value=pu.get('szerkezeti_kialakitas', ''), height=95, placeholder='pl. KO33 (AISI 304) rozsdamentes acél, EPDM tömítés, M10 rögzítéstechnika...')
    nav_es_megjegyzes(pu, 1, 2)
    return True

def render_harmadik_negyedik_otodik(pu):
    if pu['lepes'] == 2:
        st.markdown('#### 3. Munkafázisok, Tételes Árajánlat és Költségvetés (Online / TERC)')
        fazis_opciok = ao.opciok_lekerese('fazis_sablonok')
        c_f1, c_f2 = st.columns([3, 1])
        akt_fazis = c_f1.selectbox('Melyik munkafázishoz adod hozzá a következő tételt?', fazis_opciok, key='akt_fazis_sel')
        if c_f2.button('➖ Fázis törlése', key='del_fazis_btn'): ao.opcio_torlese('fazis_sablonok', akt_fazis); st.rerun()
        with st.expander('➕ Új munkafázis hozzáadása és mentése a sablonok közé'):
            nf1, nf2 = st.columns([4, 1])
            uj_fz = nf1.text_input('Új fázis megnevezése:', key='uj_fz_inp', placeholder='pl. III. FÁZIS – Utólagos nyomáspróba és átadás')
            if nf2.button('Mentés', key='uj_fz_btn'): ao.opcio_hozzaadasa('fazis_sablonok', uj_fz); st.rerun()
        forras = st.radio('Tétel hozzáadása:', ['TERC / Anyagadatbázis kereső', 'Online cikkszám / webáruház import', 'Egyedi kézi tétel'], horizontal=True, key='tet_forras')
        if forras == 'TERC / Anyagadatbázis kereső':
            ker = st.text_input('Keresés (TERC norma vagy anyag megnevezése):', key='terc_ker')
            if ker:
                tal = km.online_terc_kereses(ker) + km.online_anyag_kereses(ker)
                for i, r in enumerate(tal[:20]):
                    ca, cb, cc = st.columns([4, 1.5, 1])
                    cim_r = r.get('cim', '')
                    egys_r = r.get('egyseg', 'db')
                    ar_r = int(km.szam_tisztit(r.get('ar', 0)))
                    ca.write(f'**{cim_r}** ({egys_r})')
                    cb.write(f'{ar_r:,} Ft'.replace(',', ' '))
                    if cc.button('➕ Hozzáad', key=f'ta_{i}'):
                        tip_r = 'Munkadíj' if 'TERC' in r.get('leiras', '') or cim_r.startswith('[') else 'Anyag'
                        pu['tetelek'].append({'Fázis': akt_fazis, 'Típus': tip_r, 'Megnevezés': cim_r, 'Mennyiség': 1.0, 'Egység': egys_r, 'Egységár': ar_r, 'Összesen': ar_r}); st.rerun()
        elif forras == 'Online cikkszám / webáruház import':
            oc1, oc2 = st.columns([3, 1])
            url_vagy_kod = oc1.text_input('Termék URL vagy cikkszám:', key='onl_inp')
            if oc2.button('🔍 Lekérés', key='onl_btn') and url_vagy_kod:
                import urllib.request
                try:
                    if url_vagy_kod.startswith('http'):
                        req = urllib.request.Request(url_vagy_kod, headers={'User-Agent': 'Mozilla/5.0'})
                        html = urllib.request.urlopen(req, timeout=6).read().decode('utf-8', errors='ignore')
                        m_t = re.search(r'<title[^>]*>(.*?)</title>', html, re.I | re.S)
                        cim_t = re.sub(r'\s+', ' ', m_t.group(1)).strip()[:90] if m_t else url_vagy_kod
                        m_p = re.search(r'(\d[\d\s\.]{2,9})\s*(?:Ft|HUF)', html, re.I)
                        ar_t = int(re.sub(r'\D', '', m_p.group(1))) if m_p else 0
                    else:
                        cim_t, ar_t = f'Online cikkszám: {url_vagy_kod}', 0
                    pu['tetelek'].append({'Fázis': akt_fazis, 'Típus': 'Online anyag', 'Megnevezés': cim_t, 'Mennyiség': 1.0, 'Egység': 'db', 'Egységár': ar_t, 'Összesen': ar_t}); st.rerun()
                except Exception as ex:
                    st.warning(f'Nem érhető el közvetlenül ({ex}) – rögzítve kézi szerkesztésre.')
                    pu['tetelek'].append({'Fázis': akt_fazis, 'Típus': 'Online anyag', 'Megnevezés': url_vagy_kod, 'Mennyiség': 1.0, 'Egység': 'db', 'Egységár': 0, 'Összesen': 0}); st.rerun()
        else:
            kt1, kt2, kt3, kt4, kt5 = st.columns([1.2, 3.5, 1, 1, 1.3])
            tip = kt1.selectbox('Típus', ['Anyag', 'Munkadíj', 'Gyártás', 'Hulladékkezelés', 'Kiszállás'], key='kt_tip')
            megn = kt2.text_input('Tétel megnevezése és műszaki tartalma:', key='kt_megn')
            menny = kt3.number_input('Menny.', min_value=0.1, value=1.0, step=0.5, key='kt_menny')
            egys = kt4.text_input('Egység', value='db', key='kt_egys')
            ear = kt5.number_input('Egységár (Ft)', min_value=0, value=0, step=500, key='kt_ear')
            if st.button('➕ Tétel rögzítése a kiválasztott fázishoz', key='kt_add') and megn.strip():
                pu['tetelek'].append({'Fázis': akt_fazis, 'Típus': tip, 'Megnevezés': megn.strip(), 'Mennyiség': menny, 'Egység': egys, 'Egységár': int(ear), 'Összesen': int(round(menny * ear))}); st.rerun()
        if pu['tetelek']:
            st.markdown('##### Rögzített tételek fázisonként')
            for idx, it in enumerate(list(pu['tetelek'])):
                tc1, tc2, tc3, tc4, tc5 = st.columns([2, 3.5, 1.2, 1.3, 0.5])
                it['Fázis'] = tc1.text_input('Fázis', value=it.get('Fázis', akt_fazis), key=f'tf_{idx}', label_visibility='collapsed')
                it['Megnevezés'] = tc2.text_input('Megnevezés', value=it.get('Megnevezés', ''), key=f'tm_{idx}', label_visibility='collapsed')
                it['Mennyiség'] = tc3.number_input('Menny', value=float(it.get('Mennyiség', 1.0)), min_value=0.1, step=0.5, key=f'tq_{idx}', label_visibility='collapsed')
                it['Egységár'] = tc4.number_input('Ár', value=int(it.get('Egységár', 0)), min_value=0, step=500, key=f'tp_{idx}', label_visibility='collapsed')
                it['Összesen'] = int(round(it['Mennyiség'] * it['Egységár']))
                if tc5.button('🗑️', key=f'td_{idx}'): pu['tetelek'].pop(idx); st.rerun()
            st.info(f"**Összesen:** {sum(int(x.get('Összesen',0)) for x in pu['tetelek']):,} Ft".replace(',', ' '))
        nav_es_megjegyzes(pu, 2, 3, kihagy_callback=lambda: pu['tetelek'].clear())
        return True
    elif pu['lepes'] == 3:
        st.markdown('#### 4. Vállalási Feltételek, Záradékok és Jelölőnégyzetek')
        szerkesztheto_pipa_szektor(pu, '4.1 Vállalási feltételek és ütemezés', 'vallalasi_feltetelek', 'vf')
        szerkesztheto_pipa_szektor(pu, '4.2 Munkavédelmi, statikai és hulladékkezelési előírások', 'munkavedelmi_eloirasok', 'mv')
        szerkesztheto_pipa_szektor(pu, '4.3 Garanciális és átadás-átvételi nyilatkozatok', 'garancialis_nyilatkozatok', 'gn')
        pu['megjegyzes'] = st.text_area('Kiegészítő záradék / egyedi megjegyzés a dokumentum törzsébe:', value=pu.get('megjegyzes',''), height=90, key='pu_megj_fo')
        nav_es_megjegyzes(pu, 3, 4)
        return True
    elif pu['lepes'] == 4:
        st.markdown('#### 5. Helyszíni Fotódokumentáció (Előtte állapot)')
        up_f = st.file_uploader('Fotók feltöltése (JPG/PNG):', type=['jpg','jpeg','png'], accept_multiple_files=True, key='pe_up')
        if up_f and st.button('📸 Kijelölt fotók hozzáadása', key='pe_add'):
            for f in up_f: pu['fotok_elotte'].append({'nev': f.name, 'bytes': f.getvalue()})
            st.rerun()
        for idx, fk in enumerate(list(pu['fotok_elotte'])):
            c1, c2, c3 = st.columns([1, 4, 0.6])
            c1.image(fk['bytes'], width=80)
            fk['nev'] = c2.text_input('Fotó elnevezése:', value=fk['nev'], key=f'pe_n_{idx}')
            if c3.button('🗑️', key=f'pe_d_{idx}'): pu['fotok_elotte'].pop(idx); st.rerun()
        nav_es_megjegyzes(pu, 4, 5, kihagy_callback=lambda: pu['fotok_elotte'].clear())
        return True
    return False

def osszeallit_cs_adat(pu, u, prof_snap, ssz_elo, ma_str, veg):
    rog = pu.get('rogzitett_oldalak', {0, 1, 2, 3, 4})
    pp = pu['pipak']
    zar_lista = []
    for z in pu.get('zaradekok', []):
        try: szov = km.SZAKMAI_SZERZODES_ZARADEKOK[z]
        except Exception: szov = 'A hatályos szakmai és műszaki előírásoknak megfelelő kivitelezés.'
        zar_lista.append(f'• {z}: {szov}')
    zar_szoveg = '\n\n'.join(zar_lista)
    pipa_lista = [
        dok.jelolonegyzet(pp['garancia'], 'Jótállási és szavatossági kötelezettség vállalása'),
        dok.jelolonegyzet(pp['helyszin_tiszta'], 'Munkaterület munkavégzésre alkalmas átadása'),
        dok.jelolonegyzet(pp['anyag_eloleg'], 'Anyagköltség megrendeléskor, munkadíj átadáskor esedékes'),
        dok.jelolonegyzet(pp['utemterv'], 'Műszaki eltérés esetén Pótmunka-megrendelő felvétele')
    ]
    if True:
        for kat, pipak in pu.get('egyedi_pipak', {}).items():
            for szov, jel in pipak.items():
                if jel: pipa_lista.append(dok.jelolonegyzet(True, szov))
    blokkok = []
    if True:
        fej_extra = []
        if pu.get('ajanlat_targy'): fej_extra.append(f"Tárgy: {pu['ajanlat_targy']}")
        if pu.get('kepviselo'): fej_extra.append(f"Képviselő: {pu['kepviselo']}")
        if pu.get('szemle_datum'): fej_extra.append(f"Helyszíni szemle: {pu['szemle_datum']}")
        if pu.get('munkavegzes_helye'): fej_extra.append(f"Munkavégzés helye: {pu['munkavegzes_helye']}")
        if pu.get('ervenyesseg'): fej_extra.append(f"Ajánlat érvényessége: {pu['ervenyesseg']}")
        if fej_extra: blokkok.append('DOKUMENTUM & HELYSZÍNI ADATOK:\n' + ' | '.join(fej_extra))
    if True:
        if pu.get('szakmai_tajekoztato', '').strip(): blokkok.append('1. ELŐZETES SZAKMAI TÁJÉKOZTATÁS ÉS KIVITELEZÉSI STRATÉGIA:\n' + pu['szakmai_tajekoztato'].strip())
        if pu.get('statikai_sorok'):
            st_sorok = ['2. STATIKAI ÉS TERHELÉSI MÉRETEZÉSI ADATOK:']
            for sr in pu['statikai_sorok']:
                st_sorok.append(f"• {sr.get('param','')} — {sr.get('alapadat','')} [{sr.get('ertek','')}]")
            blokkok.append('\n'.join(st_sorok))
        if pu.get('szerkezeti_kialakitas', '').strip(): blokkok.append('SZERKEZETI KIALAKÍTÁS & ANYAGMINŐSÉG:\n' + pu['szerkezeti_kialakitas'].strip())
    fazis_osszeg = {}
    for it in pu.get('tetelek', []):
        fz = it.get('Fázis', 'Egységes kivitelezés')
        if fz != 'Egységes kivitelezés': fazis_osszeg[fz] = fazis_osszeg.get(fz, 0) + km.szam_tisztit(it.get('Összesen', 0))
    if fazis_osszeg:
        blokkok.append('MUNKAFÁZISONKÉNTI ÖSSZESÍTÉS:\n' + '\n'.join([f'• {k}: {v:,} Ft'.replace(',', ' ') for k, v in fazis_osszeg.items()]))
    if zar_szoveg: blokkok.append('SZAKMAI ÉS SZERZŐDÉSES FELTÉTELEK:\n' + zar_szoveg)
    blokkok.append('NYILATKOZATOK ÉS VÁLLALÁSI FELTÉTELEK:\n' + '\n'.join(pipa_lista))
    if 3 in rog and pu.get('megjegyzes', '').strip(): blokkok.append('ÁLTALÁNOS MEGJEGYZÉS:\n' + pu['megjegyzes'].strip())
    oldal_nevek = {0: '1. Típus & Ügyfél', 1: '2. Műszaki & Statikai Elemzés', 2: '3. Tételek', 3: '4. Záradékok & [X]', 4: '5. Előtte Fotók'}
    for oi in range(5):
        m_sz = pu.get('oldal_megj', {}).get(f'megj_oldal_{oi}', '').strip()
        s_sz = pu.get('oldal_stat', {}).get(f'stat_oldal_{oi}', '').strip()
        if m_sz: blokkok.append(f'MEGJEGYZÉS ({oldal_nevek.get(oi, "")}):\n{m_sz}')
        if s_sz: blokkok.append(f'STATIKAI / STRUKTURÁLIS ÉSZREVÉTEL ({oldal_nevek.get(oi, "")}):\n{s_sz}')
    lab = f"Jelen dokumentum a(z) {pu['javito_forras']} sorszámú sztornózott dokumentum helyett kiállított hivatalos javító dokumentum." if pu['javito_forras'] else ''
    return {
        'dok_cim': pu['dok_tipus'], 'sorszam': ssz_elo, 'datum': ma_str,
        'hivatkozas_fejlec': f"Javító bizonylat — Eredeti sorszám: {pu['javito_forras']}" if pu['javito_forras'] else '',
        'labjegyzet': lab, 'profil_pillanatkep': prof_snap, 'szakma_blokk': km.profil_szoveges_blokk(prof_snap),
        'ugyfel_nev': u['nev'], 'ugyfel_cim': f"{u['irsz']} {u['varos']}, {u['utca']}".strip(', '),
        'ugyfel_tel': u['tel'], 'ugyfel_email': u['email'], 'ugyfel_adoszam': u['adoszam'],
        'fizetes': pu['fizetes'], 'tetelek': pu['tetelek'], 'vegosszeg': f'{veg:,}'.replace(',', ' '),
        'torzs_szoveg': '\n\n'.join(blokkok),
        'ajanlat_targy': pu.get('ajanlat_targy', ''),
        'kepviselo': pu.get('kepviselo', ''),
        'szemle_datum': pu.get('szemle_datum', ''),
        'munkavegzes_helye': pu.get('munkavegzes_helye', ''),
        'ervenyesseg': pu.get('ervenyesseg', ''),
        'szakmai_tajekoztato': pu.get('szakmai_tajekoztato', '').strip(),
        'statikai_sorok': pu.get('statikai_sorok', []),
        'szerkezeti_kialakitas': pu.get('szerkezeti_kialakitas', '').strip(),
        'zaradek_szoveg': zar_szoveg,
        'pipa_lista': pipa_lista,
        'altalanos_megjegyzes': pu.get('megjegyzes', '').strip(),
        'oldal_megjegyzesek': [f"MEGJEGYZÉS ({oldal_nevek.get(oi,'')}): {pu.get('oldal_megj',{}).get(f'megj_oldal_{oi}','').strip()}" for oi in range(5) if pu.get('oldal_megj',{}).get(f'megj_oldal_{oi}','').strip()] + [f"STATIKAI / STRUKTURÁLIS ÉSZREVÉTEL ({oldal_nevek.get(oi,'')}): {pu.get('oldal_stat',{}).get(f'stat_oldal_{oi}','').strip()}" for oi in range(5) if pu.get('oldal_stat',{}).get(f'stat_oldal_{oi}','').strip()],
        'ugyfel_alairas': 'ugyfel_alairas_akt.png' if os.path.exists('ugyfel_alairas_akt.png') else '',
        'vallalkozo_alairas': 'vallalkozo_alairas.png' if os.path.exists('vallalkozo_alairas.png') else ''
    }
