import os, importlib.util, streamlit as st
BOVITMENY_MAPPA = "bovitesek"
def elerheto_bovitmenyek_listaja():
    os.makedirs(BOVITMENY_MAPPA, exist_ok=True)
    return [f for f in sorted(os.listdir(BOVITMENY_MAPPA)) if f.startswith("csomag_") and f.endswith(".py")]
def render_bovitmeny_kozpont(sb=None):
    st.subheader("Bovitmenyek es Frissito Csomagok")
    csomagok = elerheto_bovitmenyek_listaja()
    if not csomagok:
        st.info("Jelenleg nincs telepitett kiegeszito csomag a bovitesek mappaban.")
        return
    val = st.selectbox("Valassz egy telepitett frissito csomagot:", csomagok, key="bov_valaszto")
    ut = os.path.join(BOVITMENY_MAPPA, val)
    try:
        spec = importlib.util.spec_from_file_location(val[:-3], ut)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        if hasattr(mod, "futtatas"): mod.futtatas(sb)
        else: st.warning("A kivalasztott csomagban nem talalhato indito resz.")
    except Exception as hiba:
        st.error(f"A kiegeszito csomag hibat jelzett, de az alaprendszer vedett maradt: {hiba}")
def csatlakozasi_pont(hely_id, sb=None):
    for fajl in elerheto_bovitmenyek_listaja():
        ut = os.path.join(BOVITMENY_MAPPA, fajl)
        try:
            spec = importlib.util.spec_from_file_location(fajl[:-3], ut)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            celok = getattr(mod, "CEL_HELYEK", [])
            if (hely_id in celok or "MINDEN" in celok) and hasattr(mod, "oldal_bovites"):
                mod.oldal_bovites(hely_id, sb)
        except Exception:
            pass