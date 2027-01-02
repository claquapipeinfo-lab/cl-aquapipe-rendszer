import kiszallas_kozponti as kk
import os
import re
import json
import time
import smtplib
import imaplib
import unicodedata
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import email as py_email
from io import BytesIO
from datetime import datetime
from email.header import decode_header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from PIL import Image as _PILImg
from supabase import create_client

SUPABASE_URL = "https://" + "wveiouzslaqeihyhkcaw.supabase.co"
SUPABASE_KEY = "sb_publishable_yjYJuPNcPYrH2_bYJpheOg_71U67WKZ"
BUCKET_NEV = "cl-aquapipe-fajlok"

PROFIL_FAJL = "vallalkozoi_profil.json"
ELRENDEZES_FAJL = "admin_elrendezes.json"
CSOMAGOK_INDEX = "dokumentum_csomagok.json"
UGYFELEK_FAJL = "ugyfelek_helyi.json"
NAPTAR_FAJL = "naptar_adatok.json"
GMAIL_FAJL = "gmail_beallitas.json"
RAKTAR_FAJL = "raktar_keszlet.json"

def get_sb():
    return create_client(SUPABASE_URL, SUPABASE_KEY)

def szam_tisztit(ertek) -> int:
    s = re.sub(r"[^\d]", "", str(ertek or "0"))
    return int(s) if s else 0

def biztonsagos_nev(szoveg: str) -> str:
    norm = unicodedata.normalize("NFKD", str(szoveg or "fajl")).encode("ASCII", "ignore").decode("ASCII")
    return re.sub(r"[^A-Za-z0-9_-]", "_", norm).strip("_") or "CL_Fajl"

SZAKMA_STRUKTURA = {
    "Épületgépészet": ["Vízvezetékszerelő", "Fűtésszerelő", "Gázszerelő", "Klíma- és hőszivattyú-szerelő", "Szellőzéstechnika"],
    "Villamosság": ["Erősáramú villanyszerelő", "Gyengeáramú / Okosotthon szerelő", "Napelem / Töltőállomás kivitelező"],
    "Szerkezetépítés": ["Kőműves", "Ács-állványozó", "Tetőfedő-bádogos"],
    "Szakipari munkák": ["Hideg-meleg burkoló", "Festő-mázoló-tapétázó", "Gipszkartonozó / Szárazépítő"],
    "Fővállalkozás": ["Generálkivitelező", "Műszaki ellenőr / Felelős műszaki vezető"]
}

SZAKMAI_SZERZODES_ZARADEKOK = {
    "Épületgépészet": "A Vállalkozó a vízellátási, csatornázási, fűtési és gázszerelési munkákat az MSZ EN 806 szabványsorozat, a 11/2013. (III. 21.) NGM rendelet (GMBSZ), valamint a gyártói beépítési előírások maradéktalan betartásával végzi. Rejtett vezetékek elburkolása előtt nyomáspróba-jegyzőkönyv felvétele kötelező.",
    "Villamosság": "A Vállalkozó a villanyszerelési munkákat az MSZ HD 60364 szabványsorozat (érintésvédelem, túláram- és túlfeszültség-védelem) előírásai szerint végzi, és az elkészült hálózatról első felülvizsgálati jegyzőkönyvet ad át.",
    "Szerkezetépítés": "A Vállalkozó a kőműves, ács és tetőfedő szerkezeti munkákat az OTÉK és az érvényes statikai/kiviteli tervek szerint, első osztályú minőségben végzi.",
    "Szakipari munkák": "A Vállalkozó a burkolási, festési és szárazépítési munkákat a megfelelő alapfelület-előkészítés (alapozás, vízszigetelés) után, a technológiai száradási idők betartásával végzi.",
    "Fővállalkozás": "A Vállalkozó fővállalkozóként felel a szakágak összehangolásáért, az építési napló vezetéséért és a határidőre történő műszaki átadásért."
}
ALAP_PROFIL = {
    "beallitva": False,
    "cegnev": "",
    "szekhely": "",
    "adoszam": "",
    "nyilvantartasi_szam": "",
    "bankszamla": "",
    "felelos_nev": "",
    "igazolvany_szam": "",
    "telefon": "",
    "email": "",
    "weboldal": "",
    "szakmak": {"Épületgépészet": ["Vízvezetékszerelő", "Fűtésszerelő", "Gázszerelő"]},
    "utolso_modositas": ""
}

def profil_szoveges_blokk(profil) -> str:
    if not isinstance(profil, dict):
        return ""
    reszek = []
    if profil.get("adoszam"):
        reszek.append(f"Adószám: {profil['adoszam']}")
    evny = profil.get("nyilvantartasi_szam") or profil.get("evny")
    if evny:
        reszek.append(f"EVNY: {evny}")
    cim = profil.get("szekhely") or profil.get("cim")
    if cim:
        reszek.append(f"Székhely: {cim}")
    if profil.get("telefon"):
        reszek.append(f"Tel.: {profil['telefon']}")
    sz = profil.get("szakmak", [])
    if isinstance(sz, dict):
        sz_lista = [k for k in sz.keys()]
    elif isinstance(sz, list):
        sz_lista = [str(x) for x in sz]
    else:
        sz_lista = []
    if sz_lista:
        reszek.append("Szakterületek: " + ", ".join(sz_lista))
    return " | ".join(reszek)

def profil_betolt(sb) -> dict:
    if os.path.exists(PROFIL_FAJL):
        try:
            with open(PROFIL_FAJL, "r", encoding="utf-8") as fp:
                d = json.load(fp)
            if d.get("cegnev"):
                return d
        except Exception:
            pass
    try:
        adat = sb.storage.from_(BUCKET_NEV).download(f"rendszer/{PROFIL_FAJL}")
        if adat:
            d = json.loads(adat.decode("utf-8"))
            with open(PROFIL_FAJL, "w", encoding="utf-8") as fp:
                json.dump(d, fp, ensure_ascii=False, indent=2)
            return d
    except Exception:
        pass
    return ALAP_PROFIL.copy()

def profil_ment(sb, profil: dict):
    profil["beallitva"] = True
    profil["utolso_modositas"] = datetime.now().strftime("%Y.%m.%d. %H:%M")
    with open(PROFIL_FAJL, "w", encoding="utf-8") as fp:
        json.dump(profil, fp, ensure_ascii=False, indent=2)
    try:
        sb.storage.from_(BUCKET_NEV).upload(
            f"rendszer/{PROFIL_FAJL}",
            json.dumps(profil, ensure_ascii=False, indent=2).encode("utf-8"),
            {"x-upsert": "true"}
        )
    except Exception:
        pass
ALAP_ELRENDEZES = {
    "pc_oszlop": 3,
    "mobil_oszlop": 2,
    "csempek": [
        {"id": "uj_projekt", "ikon": "📄", "nev": "ÚJ PROJEKT / FŐDOKUMENTUM", "aktiv": True},
        {"id": "sos_munka", "ikon": "🚨", "nev": "SOS HIBAELHÁRÍTÁS & KÁRMENTÉS", "aktiv": True},
        {"id": "mentett_dok", "ikon": "📁", "nev": "MENTETT DOKUMENTUMOK", "aktiv": True},
        {"id": "munkanaptar", "ikon": "📅", "nev": "MUNKANAPTÁR (0–24)", "aktiv": True},
        {"id": "uzenetkozpont", "ikon": "✉️", "nev": "E-MAIL & ÜZENETKÖZPONT", "aktiv": True},
        {"id": "vallalkozoi_profil", "ikon": "🏢", "nev": "VÁLLALKOZÓI PROFIL", "aktiv": True},
        {"id": "uj_szerzodes", "ikon": "📜", "nev": "VÁLLALKOZÁSI SZERZŐDÉS", "aktiv": True},
        {"id": "torzsadatbazis", "ikon": "🗄️", "nev": "TÖRZSADATBÁZIS & ÜGYFÉLTÖRZS", "aktiv": True}
    ]
}

def elrendezes_betolt(sb) -> dict:
    if os.path.exists(ELRENDEZES_FAJL):
        try:
            with open(ELRENDEZES_FAJL, "r", encoding="utf-8") as fp:
                return json.load(fp)
        except Exception:
            pass
    try:
        adat = sb.storage.from_(BUCKET_NEV).download(f"rendszer/{ELRENDEZES_FAJL}")
        if adat:
            d = json.loads(adat.decode("utf-8"))
            with open(ELRENDEZES_FAJL, "w", encoding="utf-8") as fp:
                json.dump(d, fp, ensure_ascii=False, indent=2)
            return d
    except Exception:
        pass
    return json.loads(json.dumps(ALAP_ELRENDEZES))

def elrendezes_ment(sb, elrendezes: dict):
    with open(ELRENDEZES_FAJL, "w", encoding="utf-8") as fp:
        json.dump(elrendezes, fp, ensure_ascii=False, indent=2)
    try:
        sb.storage.from_(BUCKET_NEV).upload(
            f"rendszer/{ELRENDEZES_FAJL}",
            json.dumps(elrendezes, ensure_ascii=False, indent=2).encode("utf-8"),
            {"x-upsert": "true"}
        )
    except Exception:
        pass

def uj_csomag_sorszam(sb, tipus: str = "PROJEKT") -> str:
    ev = datetime.now().year
    elotag = "SOS" if tipus == "SOS" else "CLA"
    csomagok = csomagok_betolt(sb)
    azonos = [c for c in csomagok if str(c.get("sorszam", "")).startswith(f"{elotag}-{ev}-")]
    kov = len(azonos) + 1
    return f"{elotag}-{ev}-{kov:04d}"

def csomagok_betolt(sb) -> list:
    if os.path.exists(CSOMAGOK_INDEX):
        try:
            with open(CSOMAGOK_INDEX, "r", encoding="utf-8") as fp:
                return json.load(fp)
        except Exception:
            pass
    try:
        adat = sb.storage.from_(BUCKET_NEV).download(f"rendszer/{CSOMAGOK_INDEX}")
        if adat:
            lista = json.loads(adat.decode("utf-8"))
            with open(CSOMAGOK_INDEX, "w", encoding="utf-8") as fp:
                json.dump(lista, fp, ensure_ascii=False, indent=2)
            return lista
    except Exception:
        pass
    return []

def csomagok_ment(sb, lista: list):
    with open(CSOMAGOK_INDEX, "w", encoding="utf-8") as fp:
        json.dump(lista, fp, ensure_ascii=False, indent=2)
    try:
        sb.storage.from_(BUCKET_NEV).upload(
            f"rendszer/{CSOMAGOK_INDEX}",
            json.dumps(lista, ensure_ascii=False, indent=2).encode("utf-8"),
            {"x-upsert": "true"}
        )
    except Exception:
        pass

def csomag_hozzaad_vagy_frissit(sb, uj_csomag: dict):
    auto_torzs_ugyfel_mentes(uj_csomag)
    lista = csomagok_betolt(sb)
    meglevo_idx = next((i for i, c in enumerate(lista) if c.get("sorszam") == uj_csomag.get("sorszam")), None)
    if meglevo_idx is not None:
        lista[meglevo_idx] = uj_csomag
    else:
        lista.insert(0, uj_csomag)
    csomagok_ment(sb, lista)
MERTEKEGYSEGEK = ["db", "folyóméter", "m²", "m³", "óra", "alkalom", "készlet", "kg"]

ELOKESZITESI_MUNKAK = [
    "Horonymarás téglafalban csőnyomvonalhoz (folyóméter)",
    "Horonymarás betonfalban / vasbetonban (folyóméter)",
    "Kézi és gépi falvésés vezetékek számára (folyóméter)",
    "Födém- és faláttörés fúrása DN32–DN160 (db)",
    "Meglévő régi víz-, fűtés- vagy lefolyóvezeték bontása (folyóméter)",
    "Régi szaniter, bojler vagy radiátor leszerelése, bontása (db)",
    "Aljzatbeton és hidegburkolat feltörése bontókalapáccsal (m²)",
    "Víz- és fűtési hálózat víztelenítése, szakaszolása (alkalom)",
    "Védőcső (gégecső) és hőszigetelő csőhéj felhelyezése (folyóméter)",
    "Építési törmelék összegyűjtése, zsákolása, elszállítása (m³)",
    "Munkaterület takarása, védőfóliázása, állványozás (alkalom)"
]

def elo_web_keres(kerdes: str, max_db: int = 8) -> list:
    eredm = []
    try:
        q_ddg = urllib.parse.quote(kerdes)
        d_url = f"https://duckduckgo.com{q_ddg}&format=json&no_html=1&skip_disambig=1"
        dd = json.loads(urllib.request.urlopen(urllib.request.Request(d_url, headers={"User-Agent": "Mozilla/5.0"}), timeout=5).read().decode("utf-8"))
        if dd.get("AbstractText"):
            eredm.append({"cim": dd.get("Heading", kerdes), "leiras": dd["AbstractText"][:240], "ar": 0, "egyseg": "db"})
        for rt in dd.get("RelatedTopics", [])[:4]:
            if isinstance(rt, dict) and rt.get("Text"):
                eredm.append({"cim": rt["Text"][:70], "leiras": rt["Text"][:240], "ar": 0, "egyseg": "db"})
    except Exception:
        pass
    try:
        qw = urllib.parse.quote(kerdes)
        wh = "hu." + "wikipedia.org"
        wurl = f"https://{wh}/w/api.php?action=query&list=search&srsearch={qw}&format=json&utf8=1"
        wd = json.loads(urllib.request.urlopen(urllib.request.Request(wurl, headers={"User-Agent": "CL-AquaPipe/3.0"}), timeout=5).read().decode("utf-8"))
        for sr in wd.get("query", {}).get("search", [])[:4]:
            snip = re.sub(r"<.*?>", "", sr.get("snippet", ""))
            eredm.append({"cim": f"Műszaki adatbázis: {sr.get('title', '')}", "leiras": snip, "ar": 0, "egyseg": "db"})
    except Exception:
        pass
    return eredm[:max_db]

def online_anyag_kereses(keresoszo: str) -> list:
    katalogus = [
        {"cim": "Ötrétegű víz- és fűtéscső 16x2 mm (szigetelt)", "egyseg": "folyóméter", "ar": 890},
        {"cim": "Ötrétegű víz- és fűtéscső 20x2 mm (szigetelt)", "egyseg": "folyóméter", "ar": 1190},
        {"cim": "Ötrétegű press T-idom 16x16x16", "egyseg": "db", "ar": 1450},
        {"cim": "Ötrétegű press falikorong 16x1/2\"", "egyseg": "db", "ar": 1690},
        {"cim": "Sarokszelep 1/2\"-3/8\" kerámiabetétes", "egyseg": "db", "ar": 2490},
        {"cim": "Golyóscsap 1/2\" BB pillangókaros", "egyseg": "db", "ar": 2890},
        {"cim": "Golyóscsap 3/4\" BB pillangókaros", "egyseg": "db", "ar": 4190},
        {"cim": "Biztonsági szelep 1/2\" 6 bar bojlerhez", "egyseg": "db", "ar": 3490},
        {"cim": "Flexibilis bekötőcső 3/8\"-1/2\" 50 cm", "egyseg": "db", "ar": 1850},
        {"cim": "PVC lefolyócső DN50", "egyseg": "folyóméter", "ar": 1150},
        {"cim": "PVC lefolyócső DN110", "egyseg": "folyóméter", "ar": 2490},
        {"cim": "Mosdó szifon búraszifon 1 1/4\"", "egyseg": "db", "ar": 2690},
        {"cim": "Geberit falba épített WC tartály", "egyseg": "db", "ar": 68900},
        {"cim": "Hajdu Z80 EK-1 elektromos bojler 80L", "egyseg": "db", "ar": 118900},
        {"cim": "Hajdu Z120 EK-1 elektromos bojler 120L", "egyseg": "db", "ar": 139900},
        {"cim": "Thermostatikus radiátorszelep készlet 1/2\"", "egyseg": "készlet", "ar": 8990},
        {"cim": "Iszapleválasztó mágneses 3/4\"", "egyseg": "db", "ar": 42900}
    ]
    talalatok = []
    szavak = [s for s in keresoszo.lower().split() if len(s) > 1]
    for a in katalogus:
        if not szavak or any(s in a["cim"].lower() for s in szavak):
            talalatok.append({"cim": a["cim"], "leiras": f"Mértékegység: {a['egyseg']} | Irányadó magyar listaár", "ar": a["ar"], "egyseg": a["egyseg"]})
    talalatok.extend(elo_web_keres(keresoszo, max_db=5))
    return talalatok

def online_terc_kereses(munka_nev: str) -> list:
    terc_lista = [
        {"cim": "[ÖN-26-4110] Ötrétegű vízvezeték szerelése falhoronyban DN16-20", "egyseg": "folyóméter", "ar": 4860},
        {"cim": "[ÖN-26-4120] Hideg-meleg víz kiállás kiépítése falikoronggal", "egyseg": "db", "ar": 17280},
        {"cim": "[ÖN-26-4210] PVC/PP szennyvíz lefolyócső szerelése DN50", "egyseg": "folyóméter", "ar": 4320},
        {"cim": "[ÖN-26-4215] PVC/PP szennyvíz alapvezeték szerelése DN110", "egyseg": "folyóméter", "ar": 7020},
        {"cim": "[ÖN-26-4310] Lapradiátor felszerelése szelepekkel, bekötéssel", "egyseg": "db", "ar": 23760},
        {"cim": "[ÖN-26-4325] Padlófűtési cső fektetése rendszerlemezbe DN16", "egyseg": "m²", "ar": 3450},
        {"cim": "[ÖN-26-4410] Villanybojler 80-120L csere kompletten", "egyseg": "db", "ar": 41040},
        {"cim": "[ÖN-26-4425] Kondenzációs gázkazán felszerelése, bekötése", "egyseg": "db", "ar": 86250},
        {"cim": "[ÖN-26-4510] Falba épített WC tartály (Geberit) szerelése", "egyseg": "db", "ar": 34560},
        {"cim": "[ÖN-26-4520] Mosdó vagy mosogató szerelése csapteleppel", "egyseg": "db", "ar": 19440},
        {"cim": "[ÖN-26-4610] MSZ EN 806-4 műszeres nyomáspróba és jegyzőkönyv", "egyseg": "alkalom", "ar": 16200}
    ]
    talalatok = []
    szavak = [s for s in munka_nev.lower().split() if len(s) > 1]
    for t in terc_lista:
        if not szavak or any(s in t["cim"].lower() for s in szavak):
            talalatok.append({"cim": t["cim"], "leiras": f"TERC / Építési Normagyűjtemény | Egység: {t['egyseg']}", "ar": t["ar"], "egyseg": t["egyseg"]})
    talalatok.extend(elo_web_keres(f"TERC normaidő {munka_nev}", max_db=4))
    return talalatok
def ugyfelek_betolt(sb) -> list:
    if os.path.exists(UGYFELEK_FAJL):
        try:
            with open(UGYFELEK_FAJL, "r", encoding="utf-8") as fp:
                return json.load(fp)
        except Exception:
            pass
    try:
        adat = sb.storage.from_(BUCKET_NEV).download(f"rendszer/{UGYFELEK_FAJL}")
        if adat:
            lista = json.loads(adat.decode("utf-8"))
            with open(UGYFELEK_FAJL, "w", encoding="utf-8") as fp:
                json.dump(lista, fp, ensure_ascii=False, indent=2)
            return lista
    except Exception:
        pass
    return []

def ugyfelek_ment_lista(sb, lista: list):
    with open(UGYFELEK_FAJL, "w", encoding="utf-8") as fp:
        json.dump(lista, fp, ensure_ascii=False, indent=2)
    try:
        sb.storage.from_(BUCKET_NEV).upload(
            f"rendszer/{UGYFELEK_FAJL}",
            json.dumps(lista, ensure_ascii=False, indent=2).encode("utf-8"),
            {"x-upsert": "true"}
        )
    except Exception:
        pass

def naptar_betolt(sb) -> list:
    if os.path.exists(NAPTAR_FAJL):
        try:
            with open(NAPTAR_FAJL, "r", encoding="utf-8") as fp:
                return json.load(fp)
        except Exception:
            pass
    try:
        adat = sb.storage.from_(BUCKET_NEV).download(f"rendszer/{NAPTAR_FAJL}")
        if adat:
            lista = json.loads(adat.decode("utf-8"))
            with open(NAPTAR_FAJL, "w", encoding="utf-8") as fp:
                json.dump(lista, fp, ensure_ascii=False, indent=2)
            return lista
    except Exception:
        pass
    return []

def naptar_ment(sb, lista: list):
    with open(NAPTAR_FAJL, "w", encoding="utf-8") as fp:
        json.dump(lista, fp, ensure_ascii=False, indent=2)
    try:
        sb.storage.from_(BUCKET_NEV).upload(
            f"rendszer/{NAPTAR_FAJL}",
            json.dumps(lista, ensure_ascii=False, indent=2).encode("utf-8"),
            {"x-upsert": "true"}
        )
    except Exception:
        pass

def gmail_betolt(sb) -> dict:
    if os.path.exists(GMAIL_FAJL):
        try:
            with open(GMAIL_FAJL, "r", encoding="utf-8") as fp:
                return json.load(fp)
        except Exception:
            pass
    try:
        adat = sb.storage.from_(BUCKET_NEV).download(f"rendszer/{GMAIL_FAJL}")
        if adat:
            d = json.loads(adat.decode("utf-8"))
            with open(GMAIL_FAJL, "w", encoding="utf-8") as fp:
                json.dump(d, fp, ensure_ascii=False, indent=2)
            return d
    except Exception:
        pass
    return {"email": "", "jelszo": ""}

def gmail_ment(sb, cim: str, jelszo: str):
    d = {"email": cim.strip(), "jelszo": re.sub(r"\s+", "", jelszo.strip())}
    with open(GMAIL_FAJL, "w", encoding="utf-8") as fp:
        json.dump(d, fp, ensure_ascii=False, indent=2)
    try:
        sb.storage.from_(BUCKET_NEV).upload(
            f"rendszer/{GMAIL_FAJL}",
            json.dumps(d, ensure_ascii=False, indent=2).encode("utf-8"),
            {"x-upsert": "true"}
        )
    except Exception:
        pass

def kep_optimalizal(b: bytes) -> bytes:
    try:
        im = _PILImg.open(BytesIO(b)).convert("RGB")
        im.thumbnail((1600, 1600))
        out = BytesIO()
        im.save(out, format="JPEG", quality=82, optimize=True)
        return out.getvalue()
    except Exception:
        return b

def biztonsagos_upload(sb, utvonal: str, adat: bytes, mime: str = "application/pdf"):
    if mime.startswith("image/"):
        adat = kep_optimalizal(adat)
    for probalkozas in range(3):
        try:
            kliens = sb if probalkozas == 0 else get_sb()
            return kliens.storage.from_(BUCKET_NEV).upload(utvonal, adat, {"content-type": mime, "x-upsert": "true"})
        except Exception as e:
            if probalkozas == 2:
                raise e
            time.sleep(0.8)

def raktar_betolt(sb) -> list:
    if os.path.exists(RAKTAR_FAJL):
        try:
            with open(RAKTAR_FAJL, "r", encoding="utf-8") as fp:
                return json.load(fp)
        except Exception:
            pass
    try:
        adat = sb.storage.from_(BUCKET_NEV).download(f"rendszer/{RAKTAR_FAJL}")
        if adat:
            lista = json.loads(adat.decode("utf-8"))
            with open(RAKTAR_FAJL, "w", encoding="utf-8") as fp:
                json.dump(lista, fp, ensure_ascii=False, indent=2)
            return lista
    except Exception:
        pass
    return [
        {"id": "r1", "nev": "1/2 colos Sarokszelep (króm, szűrős)", "egyseg": "db", "keszlet": 8, "min_keszlet": 4, "beszerzesi_ar": 2400},
        {"id": "r2", "nev": "3/8 - 3/8 colos Flexibilis bekötőcső 50 cm", "egyseg": "db", "keszlet": 10, "min_keszlet": 5, "beszerzesi_ar": 1650},
        {"id": "r3", "nev": "5 rétegű ötrétegű cső 20x2 mm", "egyseg": "fm", "keszlet": 45, "min_keszlet": 20, "beszerzesi_ar": 580},
        {"id": "r4", "nev": "TH Press T-idom 20x20x20", "egyseg": "db", "keszlet": 12, "min_keszlet": 6, "beszerzesi_ar": 1950}
    ]

def raktar_ment(sb, lista: list):
    with open(RAKTAR_FAJL, "w", encoding="utf-8") as fp:
        json.dump(lista, fp, ensure_ascii=False, indent=2)
    try:
        sb.storage.from_(BUCKET_NEV).upload(
            f"rendszer/{RAKTAR_FAJL}",
            json.dumps(lista, ensure_ascii=False, indent=2).encode("utf-8"),
            {"x-upsert": "true"}
        )
    except Exception:
        pass

def tel_nemzetkozi(tel: str) -> str:
    szamok = "".join(c for c in str(tel) if c.isdigit())
    if szamok.startswith("06"):
        szamok = "36" + szamok[2:]
    elif szamok.startswith("0036"):
        szamok = "36" + szamok[4:]
    return szamok

def ertesito_szoveg(sablon_tipus: str, ugyfel_nev: str, cim: str = "", idosav: str = "", ceg_nev: str = "CL-AquaPipe", ceg_tel: str = "+36 30 657 5044") -> str:
    nev = ugyfel_nev.strip() or "Ügyfelünk"
    if sablon_tipus == "indulas":
        return f"Tisztelt {nev}! {ceg_nev} vagyok. Elindultam a helyszínre ({cim}), várható érkezésem: {idosav}. Üdvözlettel: {ceg_nev} | {ceg_tel}"
    elif sablon_tipus == "dokumentum":
        return f"Tisztelt {nev}! Elkészült a hivatalos dokumentum / munkalap ({cim}). Kérdés esetén keressen bizalommal! Üdvözlettel: {ceg_nev} | {ceg_tel}"
    return f"Tisztelt {nev}! Esedékessé vált az éves épületgépészeti karbantartás és rendszer-ellenőrzés ({cim}). Időpont-egyeztetéshez hívjon bizalommal! Üdvözlettel: {ceg_nev} | {ceg_tel}"

ADMIN_FAJL = "admin_beallitasok.json"

def admin_sema_betolt(sb):
    alap = {"cimkek": {}, "foto_sablonok": ["Előtte állapot", "Közben (feltárás)", "Utána (helyreállítva)", "Nyomáspróba / Mérés", "Átadás utáni állapot"]}
    try:
        if sb:
            b = sb.storage.from_(BUCKET_NEV).download(f"rendszer/{ADMIN_FAJL}")
            d = json.loads(b.decode("utf-8"))
            alap.update(d)
            with open(ADMIN_FAJL, "w", encoding="utf-8") as fp: json.dump(alap, fp, ensure_ascii=False, indent=2)
            return alap
    except Exception: pass
    if os.path.exists(ADMIN_FAJL):
        try:
            with open(ADMIN_FAJL, "r", encoding="utf-8") as fp: alap.update(json.load(fp))
        except Exception: pass
    return alap

def admin_sema_ment(sb, adat: dict):
    with open(ADMIN_FAJL, "w", encoding="utf-8") as fp: json.dump(adat, fp, ensure_ascii=False, indent=2)
    try:
        if sb:
            sb.storage.from_(BUCKET_NEV).upload(f"rendszer/{ADMIN_FAJL}", json.dumps(adat, ensure_ascii=False, indent=2).encode("utf-8"), {"x-upsert": "true"})
    except Exception: pass

def opcio_fajl_betolt(sb, fn: str):
    try:
        if sb:
            b = sb.storage.from_(BUCKET_NEV).download(f"rendszer/{fn}")
            d = json.loads(b.decode("utf-8"))
            with open(fn, "w", encoding="utf-8") as fp: json.dump(d, fp, ensure_ascii=False, indent=2)
            return d
    except Exception: pass
    if os.path.exists(fn):
        with open(fn, "r", encoding="utf-8") as fp: return json.load(fp)
    return {}

def opcio_fajl_ment(sb, fn: str, adat: dict):
    with open(fn, "w", encoding="utf-8") as fp: json.dump(adat, fp, ensure_ascii=False, indent=2)
    try:
        if sb:
            sb.storage.from_(BUCKET_NEV).upload(f"rendszer/{fn}", json.dumps(adat, ensure_ascii=False, indent=2).encode("utf-8"), {"x-upsert": "true"})
    except Exception: pass

import hashlib

ALAP_PIN_HASH = "2796a8818229d93a826f906a11b2a19d988c070a4f1b242b3305896b75e15130"

def pin_ellenoriz(beirt_pin: str, adm_adat: dict) -> bool:
    tarolt = adm_adat.get("pin_hash") or ALAP_PIN_HASH
    return hashlib.sha256(str(beirt_pin).strip().encode("utf-8")).hexdigest() == tarolt

def pin_modosit(sb, adm_adat: dict, regi_pin: str, uj_pin: str) -> tuple:
    if not pin_ellenoriz(regi_pin, adm_adat):
        return False, "A jelenlegi PIN-kód hibás!"
    uj = str(uj_pin).strip()
    if len(uj) < 4 or not uj.isdigit():
        return False, "Az új PIN-kódnak legalább 4 számjegyből kell állnia!"
    adm_adat["pin_hash"] = hashlib.sha256(uj.encode("utf-8")).hexdigest()
    admin_sema_ment(sb, adm_adat)
    return True, "Az új PIN-kód titkosítva (SHA-256) mentve és szinkronizálva!"

def szamlazz_hu_xml_elokeszit(csomag: dict, profil: dict, agent_kulcs: str = "") -> str:
    u = csomag.get("ugyfel", {})
    ssz = csomag.get("sorszam", "")
    ma = datetime.now().strftime("%Y-%m-%d")
    veg = int(csomag.get("vegosszeg", 0) or (int(csomag.get("anyag_koltseg", 0)) + int(csomag.get("munkadij_koltseg", 0))))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<xmlszamla xmlns="http://szamlazz.hu" xmlns:xsi="http://w3.org">
  <beallitasok>
    <szamlaagentkulcs>{agent_kulcs}</szamlaagentkulcs>
    <eszamla>true</eszamla>
    <szamlaLetoltes>true</szamlaLetoltes>
    <valaszVerzio>2</valaszVerzio>
  </beallitasok>
  <fejlec>
    <keltDatum>{ma}</keltDatum>
    <teljesitesDatum>{ma}</teljesitesDatum>
    <fizetesiHataridoDatum>{ma}</fizetesiHataridoDatum>
    <fizmod>Átutalás</fizmod>
    <penznem>HUF</penznem>
    <szamlaNyelve>hu</szamlaNyelve>
    <megjegyzes>Hivatkozási sorszám: {ssz}</megjegyzes>
    <rendelesSzam>{ssz}</rendelesSzam>
  </fejlec>
  <elado>
    <bank>{profil.get("bankszamla", "")}</bank>
  </elado>
  <vevo>
    <nev>{u.get("nev", "Megrendelő")}</nev>
    <irsz>{u.get("irsz", "")}</irsz>
    <telepules>{u.get("varos", "")}</telepules>
    <cim>{u.get("cim", "")}</cim>
    <email>{u.get("email", "")}</email>
    <adoszam>{u.get("adoszam", "")}</adoszam>
  </vevo>
  <tetelek>
    <tetel>
      <megnevezes>Épületgépészeti / vízszerelési szolgáltatás ({ssz})</megnevezes>
      <mennyiseg>1</mennyiseg>
      <mennyisegiEgyseg>csomag</mennyisegiEgyseg>
      <nettoEgysegar>{veg}</nettoEgysegar>
      <afakulcs>AAM</afakulcs>
      <nettoErtek>{veg}</nettoErtek>
      <afaErtek>0</afaErtek>
      <bruttoErtek>{veg}</bruttoErtek>
    </tetel>
  </tetelek>
</xmlszamla>"""


# === HAROMSZOROS (TRIPLA) ADATBIZTONSAGI RETEG (AUTOMATIKUS HELYI + FELHO ARCHIVUM) ===
import json as _v_json
import shutil as _v_shutil
from datetime import datetime as _v_dt

_ARCHIV_MAPPA = "Helyi_Adatbazis"
_ARCHIV_JSON = os.path.join(_ARCHIV_MAPPA, "mentett_csomagok_archivum.json")
_PILLANAT_MAPPA = os.path.join(_ARCHIV_MAPPA, "Napi_Pillanatkepek")
_FAJL_ARCHIV = os.path.join(_ARCHIV_MAPPA, "Fajl_Archivum")

def _archiv_olvas() -> dict:
    if not os.path.exists(_ARCHIV_JSON):
        return {}
    try:
        with open(_ARCHIV_JSON, "r", encoding="utf-8") as _f:
            adat = _v_json.load(_f)
            return adat if isinstance(adat, dict) else {}
    except Exception:
        return {}

def _archiv_ir(osszes_dict: dict):
    os.makedirs(_ARCHIV_MAPPA, exist_ok=True)
    os.makedirs(_PILLANAT_MAPPA, exist_ok=True)
    tmp_f = _ARCHIV_JSON + ".tmp"
    with open(tmp_f, "w", encoding="utf-8") as _f:
        _v_json.dump(osszes_dict, _f, ensure_ascii=False, indent=2)
    os.replace(tmp_f, _ARCHIV_JSON)
    napi_f = os.path.join(_PILLANAT_MAPPA, f"csomagok_{_v_dt.now():%Y%m%d}.json")
    _v_shutil.copy2(_ARCHIV_JSON, napi_f)

if "osszes_csomag_betolt" in globals() and "_eredeti_osszes_csomag_betolt" not in globals():
    _eredeti_osszes_csomag_betolt = osszes_csomag_betolt
    def osszes_csomag_betolt(sb):
        archiv = _archiv_olvas()
        felho_lista = []
        try:
            felho_lista = _eredeti_osszes_csomag_betolt(sb) or []
        except Exception:
            felho_lista = []
        egyesitett = dict(archiv)
        valtozott_archiv = False
        for c in felho_lista:
            ssz = c.get("sorszam")
            if ssz:
                # Ha a helyiben tobb dokumentum van, megorizzuk a gazdagabb verziot
                regi = egyesitett.get(ssz, {})
                if len(c.get("dokumentumok", [])) >= len(regi.get("dokumentumok", [])):
                    egyesitett[ssz] = c
                    valtozott_archiv = True
        if valtozott_archiv and egyesitett:
            try:
                _archiv_ir(egyesitett)
            except Exception:
                pass
        return sorted(egyesitett.values(), key=lambda x: str(x.get("sorszam", "")), reverse=True)

if "csomag_hozzaad_vagy_frissit" in globals() and "_eredeti_csomag_hozzaad_vagy_frissit" not in globals():
    _eredeti_csomag_hozzaad_vagy_frissit = csomag_hozzaad_vagy_frissit
    def csomag_hozzaad_vagy_frissit(sb, uj_csomag: dict):
        ssz = uj_csomag.get("sorszam")
        if ssz:
            archiv = _archiv_olvas()
            archiv[ssz] = uj_csomag
            _archiv_ir(archiv)
        try:
            return _eredeti_csomag_hozzaad_vagy_frissit(sb, uj_csomag)
        except Exception:
            return True

if "biztonsagos_upload" in globals() and "_eredeti_biztonsagos_upload" not in globals():
    _eredeti_biztonsagos_upload = biztonsagos_upload
    def biztonsagos_upload(sb, utvonal: str, adat_bytes: bytes, mime_tipus: str = "application/pdf"):
        try:
            helyi_cel = os.path.join(_FAJL_ARCHIV, utvonal.replace("/", os.sep))
            os.makedirs(os.path.dirname(helyi_cel), exist_ok=True)
            with open(helyi_cel, "wb") as _hf:
                _hf.write(adat_bytes)
        except Exception:
            pass
        return _eredeti_biztonsagos_upload(sb, utvonal, adat_bytes, mime_tipus)

# --- MULTI-TENANT CSATORNA IZOLACIO START ---
import hashlib as _hl, json as _js, os as _os_mt

def get_aktiv_cegkod(override_kod=None):
    if override_kod and str(override_kod).strip():
        return str(override_kod).strip().upper()
    for _fn in ["ceg_konfig.json", "vallalkozoi_profil.json"]:
        if _os_mt.path.exists(_fn):
            try:
                _d = _js.loads(open(_fn, encoding="utf-8").read())
                _c = str(_d.get("ceg_kod", "")).strip().upper()
                if _c:
                    return _c
            except Exception:
                pass
    return "CLAQUAPIPE-01"

def get_izolalt_csatorna(override_kod=None):
    _ck = get_aktiv_cegkod(override_kod)
    _h = _hl.sha256(f"CL-AQUAPIPE-SECURE-CHANNEL::{_ck}".encode("utf-8")).hexdigest()[:16]
    return f"{_ck}_{_h}"
# --- MULTI-TENANT CSATORNA IZOLACIO END ---


# --- MODULARIS KIEGESZITES: MUNKAVEGZES HELYE + AUTO UGYFELTORZS MENTES ---
def munkavegzes_cim_kinyer(u: dict, extra_szoveg: str = "") -> str:
    if isinstance(u, dict):
        try:
            import kiszallas_kozponti as _kk_mc
            if hasattr(_kk_mc, "cim_osszeallit_6"):
                c6_mv = str(_kk_mc.cim_osszeallit_6(u, prefix="mv_", csak_terkep=True) or "").strip()
                if c6_mv:
                    return c6_mv
        except Exception:
            pass
        mv_irsz = str(u.get("mv_irsz", "")).strip()
        mv_varos = str(u.get("mv_varos", "")).strip()
        mv_utca = str(u.get("mv_utca", "")).strip()
        mv_hsz = str(u.get("mv_hazszam", "")).strip()
        if mv_irsz or mv_varos or mv_utca:
            utca_teljes = f"{mv_utca} {mv_hsz}".strip()
            return f"{mv_irsz} {mv_varos}, {utca_teljes}".strip(", ").strip()
        if str(u.get("munkavegzes_helye", "")).strip():
            return str(u.get("munkavegzes_helye", "")).strip()
    if str(extra_szoveg or "").strip():
        return str(extra_szoveg).strip()
    if isinstance(u, dict):
        try:
            import kiszallas_kozponti as _kk_mc2
            if hasattr(_kk_mc2, "cim_osszeallit_6"):
                return str(_kk_mc2.cim_osszeallit_6(u, prefix="", csak_terkep=True) or "").strip()
        except Exception:
            pass
    return ""

def auto_torzs_ugyfel_mentes(csomag_adat: dict):
    try:
        u = csomag_adat.get("ugyfel", {}) if isinstance(csomag_adat.get("ugyfel"), dict) else {}
        nev = str(u.get("nev") or csomag_adat.get("ugyfel_nev") or "").strip()
        if not nev or nev == "-":
            return
        lakcim = f"{u.get('irsz', '')} {u.get('varos', '')}, {u.get('utca', '')}".strip(", ").strip()
        if not lakcim:
            lakcim = str(csomag_adat.get("ugyfel_cim", "")).strip()
        mv_cim = munkavegzes_cim_kinyer(u, csomag_adat.get("munkavegzes_helye", ""))
        tel = str(u.get("tel") or csomag_adat.get("ugyfel_tel") or "").strip()
        email = str(u.get("email") or csomag_adat.get("ugyfel_email") or "").strip()
        adoszam = str(u.get("adoszam") or csomag_adat.get("ugyfel_adoszam") or "").strip()
        ingatlan = str(csomag_adat.get("ingatlan") or u.get("ingatlan") or "Családi ház").strip()
        megj = f"Automatikusan mentve ({csomag_adat.get('dok_tipus', 'Dokumentum')} - {csomag_adat.get('sorszam', '')})"
        if mv_cim and mv_cim != lakcim:
            megj += f" | Munkavégzés helye: {mv_cim}"
        import adatbazis as _ab_auto
        if hasattr(_ab_auto, "inicializal_db"):
            _ab_auto.inicializal_db()
        meglevok_df = _ab_auto.osszes_ugyfel() if hasattr(_ab_auto, "osszes_ugyfel") else None
        van_mar = False
        if meglevok_df is not None and hasattr(meglevok_df, "iterrows"):
            for _, m in meglevok_df.iterrows():
                if str(m.get("nev", "")).strip().lower() == nev.lower() and (
                    str(m.get("cim", "")).strip().lower() == lakcim.lower() or (tel and str(m.get("telefon", "")).strip() == tel)
                ):
                    van_mar = True
                    break
        if not van_mar and hasattr(_ab_auto, "ugyfel_mentes"):
            _ab_auto.ugyfel_mentes(nev, lakcim, tel, email, adoszam, ingatlan, megj)
    except Exception:
        pass
