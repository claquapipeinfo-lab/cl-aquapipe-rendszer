import os, importlib.util, streamlit as st

def csatlakozasi_pont(hely_id, sb=None):
    mappa = os.path.join(os.path.dirname(__file__), 'bovitesek')
    if os.path.isdir(mappa):
        for fnv in sorted(os.listdir(mappa)):
            if fnv.startswith('csomag_') and fnv.endswith('.py'):
                try:
                    sp = importlib.util.spec_from_file_location(fnv[:-3], os.path.join(mappa, fnv))
                    md = importlib.util.module_from_spec(sp)
                    sp.loader.exec_module(md)
                    if hasattr(md, 'CEL_HELYEK') and ('MINDEN' in md.CEL_HELYEK or hely_id in md.CEL_HELYEK):
                        if hasattr(md, 'oldal_bovites'): md.oldal_bovites(hely_id, sb)
                except Exception as e:
                    st.warning(f'Bovitmeny hiba ({fnv}): {e}')
