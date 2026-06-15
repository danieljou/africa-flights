# -*- coding: utf-8 -*-
"""
Compagnies aeriennes africaines et internationales operant en Afrique
Codes IATA officiels
"""

AIRLINES = [
    # ── AFRIQUE CENTRALE ──────────────────────────────────────────
    {
        "code": "QC", "name": "Camair-Co",
        "country": "Cameroun", "region": "Afrique Centrale",
        "hub": "DLA",
        "google_name": "Camair-Co",
        "active": True,
        "color": "#009900",
    },
    {
        "code": "GY", "name": "Afrijet",
        "country": "Gabon", "region": "Afrique Centrale",
        "hub": "LBV",
        "google_name": "Afrijet",
        "active": True,
        "color": "#006633",
    },
    {
        "code": "EN", "name": "Air Gabon",
        "country": "Gabon", "region": "Afrique Centrale",
        "hub": "LBV",
        "google_name": "Air Gabon",
        "active": True,
        "color": "#009966",
    },
    {
        "code": "EC", "name": "ECAir",
        "country": "Congo", "region": "Afrique Centrale",
        "hub": "BZV",
        "google_name": "ECAir",
        "active": False,
        "color": "#cc3300",
    },
    {
        "code": "8P", "name": "Air Corridors",
        "country": "RDC", "region": "Afrique Centrale",
        "hub": "FIH",
        "google_name": "Air Corridors",
        "active": True,
        "color": "#336699",
    },

    # ── AFRIQUE DE L'OUEST ────────────────────────────────────────
    {
        "code": "KP", "name": "ASKY Airlines",
        "country": "Togo", "region": "Afrique Ouest",
        "hub": "LFW",
        "google_name": "ASKY Airlines",
        "active": True,
        "color": "#003399",
    },
    {
        "code": "HF", "name": "Air Cote d Ivoire",
        "country": "Cote Ivoire", "region": "Afrique Ouest",
        "hub": "ABJ",
        "google_name": "Air Cote d'Ivoire",
        "active": True,
        "color": "#ff6600",
    },
    {
        "code": "W3", "name": "Arik Air",
        "country": "Nigeria", "region": "Afrique Ouest",
        "hub": "LOS",
        "google_name": "Arik Air",
        "active": True,
        "color": "#cc0000",
    },
    {
        "code": "P4", "name": "Air Peace",
        "country": "Nigeria", "region": "Afrique Ouest",
        "hub": "LOS",
        "google_name": "Air Peace",
        "active": True,
        "color": "#009933",
    },
    {
        "code": "B2", "name": "Overland Airways",
        "country": "Nigeria", "region": "Afrique Ouest",
        "hub": "ABV",
        "google_name": "Overland Airways",
        "active": True,
        "color": "#660099",
    },
    {
        "code": "GH", "name": "Africa World Airlines",
        "country": "Ghana", "region": "Afrique Ouest",
        "hub": "ACC",
        "google_name": "Africa World Airlines",
        "active": True,
        "color": "#cc9900",
    },
    {
        "code": "2J", "name": "Air Burkina",
        "country": "Burkina Faso", "region": "Afrique Ouest",
        "hub": "OUA",
        "google_name": "Air Burkina",
        "active": True,
        "color": "#cc0066",
    },
    {
        "code": "DS", "name": "Air Senegal",
        "country": "Senegal", "region": "Afrique Ouest",
        "hub": "DKR",
        "google_name": "Air Senegal",
        "active": True,
        "color": "#009933",
    },

    # ── AFRIQUE DU NORD ───────────────────────────────────────────
    {
        "code": "AT", "name": "Royal Air Maroc",
        "country": "Maroc", "region": "Afrique Nord",
        "hub": "CMN",
        "google_name": "Royal Air Maroc",
        "active": True,
        "color": "#cc0000",
    },
    {
        "code": "TU", "name": "Tunisair",
        "country": "Tunisie", "region": "Afrique Nord",
        "hub": "TUN",
        "google_name": "Tunisair",
        "active": True,
        "color": "#cc0000",
    },
    {
        "code": "AH", "name": "Air Algerie",
        "country": "Algerie", "region": "Afrique Nord",
        "hub": "ALG",
        "google_name": "Air Algerie",
        "active": True,
        "color": "#009933",
    },
    {
        "code": "MS", "name": "Egyptair",
        "country": "Egypte", "region": "Afrique Nord",
        "hub": "CAI",
        "google_name": "EgyptAir",
        "active": True,
        "color": "#003399",
    },

    # ── AFRIQUE DE L'EST ──────────────────────────────────────────
    {
        "code": "ET", "name": "Ethiopian Airlines",
        "country": "Ethiopie", "region": "Afrique Est",
        "hub": "ADD",
        "google_name": "Ethiopian Airlines",
        "active": True,
        "color": "#009933",
    },
    {
        "code": "KQ", "name": "Kenya Airways",
        "country": "Kenya", "region": "Afrique Est",
        "hub": "NBO",
        "google_name": "Kenya Airways",
        "active": True,
        "color": "#cc0000",
    },
    {
        "code": "WB", "name": "RwandAir",
        "country": "Rwanda", "region": "Afrique Est",
        "hub": "KGL",
        "google_name": "RwandAir",
        "active": True,
        "color": "#003399",
    },
    {
        "code": "UT", "name": "UTair",
        "country": "Tanzanie", "region": "Afrique Est",
        "hub": "DAR",
        "google_name": "Precision Air",
        "active": True,
        "color": "#ff6600",
    },
    {
        "code": "PW", "name": "Precision Air",
        "country": "Tanzanie", "region": "Afrique Est",
        "hub": "DAR",
        "google_name": "Precision Air",
        "active": True,
        "color": "#ff6600",
    },

    # ── AFRIQUE AUSTRALE ──────────────────────────────────────────
    {
        "code": "SA", "name": "South African Airways",
        "country": "Afrique du Sud", "region": "Afrique Australe",
        "hub": "JNB",
        "google_name": "South African Airways",
        "active": True,
        "color": "#003399",
    },
    {
        "code": "FA", "name": "Fly Safair",
        "country": "Afrique du Sud", "region": "Afrique Australe",
        "hub": "JNB",
        "google_name": "FlySafair",
        "active": True,
        "color": "#ff6600",
    },
    {
        "code": "TN", "name": "Air Tahiti Nui",
        "country": "Madagascar", "region": "Afrique Australe",
        "hub": "TNR",
        "google_name": "Air Madagascar",
        "active": True,
        "color": "#cc0000",
    },
    {
        "code": "DT", "name": "TAAG Angola Airlines",
        "country": "Angola", "region": "Afrique Australe",
        "hub": "LAD",
        "google_name": "TAAG Angola Airlines",
        "active": True,
        "color": "#cc0000",
    },
    {
        "code": "UM", "name": "Air Zimbabwe",
        "country": "Zimbabwe", "region": "Afrique Australe",
        "hub": "HRE",
        "google_name": "Air Zimbabwe",
        "active": True,
        "color": "#009933",
    },

    # ── COMPAGNIES INTERNATIONALES MAJEURES ───────────────────────
    {
        "code": "AF", "name": "Air France",
        "country": "France", "region": "Europe",
        "hub": "CDG",
        "google_name": "Air France",
        "active": True,
        "color": "#003399",
    },
    {
        "code": "SN", "name": "Brussels Airlines",
        "country": "Belgique", "region": "Europe",
        "hub": "BRU",
        "google_name": "Brussels Airlines",
        "active": True,
        "color": "#003399",
    },
    {
        "code": "TK", "name": "Turkish Airlines",
        "country": "Turquie", "region": "Proche-Orient",
        "hub": "IST",
        "google_name": "Turkish Airlines",
        "active": True,
        "color": "#cc0000",
    },
    {
        "code": "EK", "name": "Emirates",
        "country": "Emirats", "region": "Proche-Orient",
        "hub": "DXB",
        "google_name": "Emirates",
        "active": True,
        "color": "#cc0000",
    },
]

def get_active_airlines():
    return [a for a in AIRLINES if a["active"]]

def get_airline(code):
    for a in AIRLINES:
        if a["code"] == code:
            return a
    return None

def get_airlines_by_region():
    result = {}
    for a in AIRLINES:
        r = a["region"]
        if r not in result:
            result[r] = []
        result[r].append(a)
    return result
