import sqlite3
import os
import pandas as pd
from datetime import datetime, timedelta

DB_FAJL = "cl_aquapipe.db"

def _kapcs():
    return sqlite3.connect(DB_FAJL, check_same_thread=False)

def inicializal_db(crm_csv="ajanlatok_crm.csv"):
    conn = _kapcs()
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS ugyfelek (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nev TEXT NOT NULL,
        cim TEXT,
        telefon TEXT,
        email TEXT,
        adoszam TEXT,
        ingatlan TEXT,
        megjegyzes TEXT,
        letrehozva TEXT
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS jotallasok (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ugyfel_id INTEGER,
        ugyfel_nev TEXT,
        berendezes TEXT,
        telepites_datum TEXT,
        garancia_honap INTEGER,
        lejarat_datum TEXT,
        megjegyzes TEXT,
        FOREIGN KEY(ugyfel_id) REFERENCES ugyfelek(id)
    )""")
    conn.commit()
    cur.execute("SELECT COUNT(*) FROM ugyfelek")
    if cur.fetchone()[0] == 0 and os.path.exists(crm_csv):
        try:
            df = pd.read_csv(crm_csv, sep=";", encoding="utf-8-sig")
            u_col = next((c for c in df.columns if any(k in c.lower() for k in ("ugyfel", "ügyfél", "nev", "név"))), None)
            c_col = next((c for c in df.columns if "cim" in c.lower() or "cím" in c.lower()), None)
            t_col = next((c for c in df.columns if "tel" in c.lower()), None)
            e_col = next((c for c in df.columns if "mail" in c.lower()), None)
            latott = set()
            for _, r in df.iterrows():
                nev = str(r[u_col]).strip() if u_col and pd.notna(r[u_col]) else ""
                if nev and nev not in latott:
                    latott.add(nev)
                    cur.execute("INSERT INTO ugyfelek (nev, cim, telefon, email, adoszam, ingatlan, megjegyzes, letrehozva) VALUES (?,?,?,?,?,?,?,?)",
                        (nev, str(r[c_col]) if c_col and pd.notna(r[c_col]) else "", str(r[t_col]) if t_col and pd.notna(r[t_col]) else "", str(r[e_col]) if e_col and pd.notna(r[e_col]) else "", "", "Családi ház", "CRM-ből importálva", datetime.now().strftime("%Y.%m.%d.")))
            conn.commit()
        except Exception:
            pass
    conn.close()

def ugyfel_mentes(nev, cim, telefon, email, adoszam, ingatlan, megjegyzes, uid=None):
    conn = _kapcs()
    cur = conn.cursor()
    if uid:
        cur.execute("UPDATE ugyfelek SET nev=?, cim=?, telefon=?, email=?, adoszam=?, ingatlan=?, megjegyzes=? WHERE id=?", (nev, cim, telefon, email, adoszam, ingatlan, megjegyzes, uid))
    else:
        cur.execute("INSERT INTO ugyfelek (nev, cim, telefon, email, adoszam, ingatlan, megjegyzes, letrehozva) VALUES (?,?,?,?,?,?,?,?)", (nev, cim, telefon, email, adoszam, ingatlan, megjegyzes, datetime.now().strftime("%Y.%m.%d.")))
    conn.commit()
    conn.close()

def ugyfel_torles(uid):
    conn = _kapcs()
    conn.execute("DELETE FROM ugyfelek WHERE id=?", (uid,))
    conn.execute("DELETE FROM jotallasok WHERE ugyfel_id=?", (uid,))
    conn.commit()
    conn.close()

def osszes_ugyfel():
    conn = _kapcs()
    df = pd.read_sql_query("SELECT * FROM ugyfelek ORDER BY nev ASC", conn)
    conn.close()
    return df

def jotallas_hozzaadas(uid, unev, berendezes, tel_datum, honap, megj):
    d0 = datetime.strptime(str(tel_datum), "%Y-%m-%d")
    lej = (d0 + timedelta(days=int(honap)*30)).strftime("%Y-%m-%d")
    conn = _kapcs()
    conn.execute("INSERT INTO jotallasok (ugyfel_id, ugyfel_nev, berendezes, telepites_datum, garancia_honap, lejarat_datum, megjegyzes) VALUES (?,?,?,?,?,?,?)", (uid, unev, berendezes, str(tel_datum), int(honap), lej, megj))
    conn.commit()
    conn.close()

def jotallas_torles(jid):
    conn = _kapcs()
    conn.execute("DELETE FROM jotallasok WHERE id=?", (jid,))
    conn.commit()
    conn.close()

def osszes_jotallas():
    conn = _kapcs()
    df = pd.read_sql_query("SELECT * FROM jotallasok ORDER BY lejarat_datum ASC", conn)
    conn.close()
    return df
