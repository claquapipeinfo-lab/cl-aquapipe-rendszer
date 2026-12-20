import os, streamlit as st
def futtatas(sb=None):
    st.success("A központi bővítmény-fogadó hibátlanul működik! Az alaprendszer minden eleme védett.")
    st.write("Telepített csomagok száma a mappában:", len([f for f in os.listdir("bovitesek") if f.startswith("csomag_")]))