import smtplib
from email.message import EmailMessage

# Gyors magyar irányítószám -> település feloldó (Tata, Komárom-Esztergom, Győr-Moson-Sopron, Pest, Budapest + országos alap)
IRSZ_ADATOK = {
    "2890": "Tata", "2800": "Tatabánya", "2837": "Vértesszőlős", "2840": "Oroszlány",
    "2851": "Környe", "2852": "Kecskéd", "2853": "Kömlőd", "2854": "Dad", "2855": "Bokod",
    "2856": "Szákszend", "2858": "Császár", "2859": "Vérteskethely", "2870": "Kisbér",
    "2881": "Ászár", "2882": "Kerékteleki", "2883": "Bársonyos", "2884": "Bakonyszombathely",
    "2885": "Bakonybánk", "2886": "Réde", "2887": "Ácsteszér", "2888": "Csatka", "2889": "Súr",
    "2896": "Szomód", "2897": "Dunaszentmiklós", "2898": "Kocs", "2899": "Naszály",
    "2831": "Tarján", "2832": "Héreg", "2833": "Vértestolna", "2834": "Tardos",
    "2835": "Tata-Agostyán", "2836": "Baj", "2821": "Gyermely", "2822": "Szomor",
    "2823": "Vértessomló", "2824": "Várgesztes", "2900": "Komárom", "2903": "Komárom-Koppánymonostor",
    "2921": "Komárom-Szőny", "2941": "Ács", "2942": "Nagyigmánd", "2943": "Bábolna",
    "2944": "Bana", "2945": "Tárkány", "2946": "Csép", "2947": "Ete", "2948": "Kisigmánd",
    "2949": "Csém", "2500": "Esztergom", "2509": "Esztergom-Kertváros", "2510": "Dorog",
    "2517": "Kesztölc", "2518": "Leányvár", "2519": "Piliscsév", "2521": "Csolnok",
    "2522": "Dág", "2523": "Sárisáp", "2524": "Nagysáp", "2525": "Bajna", "2526": "Epöl",
    "2527": "Máriahalom", "2528": "Úny", "2529": "Annavölgy", "2531": "Tokod",
    "2532": "Tokodaltáró", "2533": "Bajót", "2534": "Tát", "2535": "Mogyorósbánya",
    "2536": "Nyergesújfalu", "2541": "Lábatlan", "2543": "Süttő", "2544": "Neszmély",
    "2545": "Dunaalmás", "9000": "Győr", "9021": "Győr", "9022": "Győr", "9023": "Győr",
    "9024": "Győr", "9025": "Győr", "9026": "Győr", "9027": "Győr", "9028": "Győr",
    "9011": "Győr", "9012": "Győr", "9071": "Gönyű", "9072": "Nagyszentjános",
    "9073": "Bőny", "9074": "Rétalap", "9200": "Mosonmagyaróvár", "9400": "Sopron",
    "8000": "Székesfehérvár", "8060": "Mór", "8100": "Várpalota", "8200": "Veszprém",
    "2000": "Szentendre", "2030": "Érd", "2040": "Budaörs", "2045": "Törökbálint",
    "2051": "Biatorbágy", "2060": "Bicske", "2081": "Piliscsaba", "2083": "Solymár",
    "2085": "Pilisvörösvár", "2092": "Budakeszi", "2100": "Gödöllő", "2120": "Dunakeszi",
    "2600": "Vác", "2700": "Cegléd", "3000": "Hatvan", "3100": "Salgótarján",
    "3300": "Eger", "3500": "Miskolc", "4000": "Debrecen", "4400": "Nyíregyháza",
    "5000": "Szolnok", "5600": "Békéscsaba", "6000": "Kecskemét", "6700": "Szeged",
    "7100": "Szekszárd", "7400": "Kaposvár", "7600": "Pécs", "8800": "Nagykanizsa",
    "8900": "Zalaegerszeg", "9700": "Szombathely"
}

def varos_keres(irsz: str) -> str:
    tiszta = "".join(ch for ch in str(irsz or "") if ch.isdigit())
    if len(tiszta) != 4:
        return ""
    if tiszta in IRSZ_ADATOK:
        return IRSZ_ADATOK[tiszta]
    if tiszta.startswith("1"):
        ker = tiszta[1:3]
        if ker.isdigit() and 1 <= int(ker) <= 23:
            return f"Budapest {int(ker)}. kerület"
        return "Budapest"
    return ""

def email_kuldes_pdf(felado: str, jelszo: str, cimzett: str, targy: str, szoveg: str, pdf_lista: list):
    msg = EmailMessage()
    msg["Subject"] = targy
    msg["From"] = felado
    msg["To"] = cimzett
    msg.set_content(szoveg)
    for fnev, pdf_bytes in pdf_lista:
        msg.add_attachment(pdf_bytes, maintype="application", subtype="pdf", filename=fnev)
    with smtplib.SMTP_SSL("://gmail.com", 465, timeout=15) as smtp:
        smtp.login(felado, jelszo)
        smtp.send_message(msg)
