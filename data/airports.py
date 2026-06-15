# -*- coding: utf-8 -*-
"""
Base de donnees complete des aeroports africains
Codes IATA officiels - pre-charge au demarrage de l'application
"""

AFRICAN_AIRPORTS = [
    # ── AFRIQUE CENTRALE ──────────────────────────────────────────
    {"code": "NSI", "name": "Yaounde Nsimalen Intl",        "city": "Yaounde",      "country": "Cameroun",         "region": "Afrique Centrale"},
    {"code": "DLA", "name": "Douala Intl",                   "city": "Douala",       "country": "Cameroun",         "region": "Afrique Centrale"},
    {"code": "GOU", "name": "Garoua Intl",                   "city": "Garoua",       "country": "Cameroun",         "region": "Afrique Centrale"},
    {"code": "NGE", "name": "Ngaoundere",                    "city": "Ngaoundere",   "country": "Cameroun",         "region": "Afrique Centrale"},
    {"code": "MVR", "name": "Maroua Salak",                  "city": "Maroua",       "country": "Cameroun",         "region": "Afrique Centrale"},
    {"code": "LBV", "name": "Libreville Leon Mba Intl",      "city": "Libreville",   "country": "Gabon",            "region": "Afrique Centrale"},
    {"code": "POG", "name": "Port Gentil",                   "city": "Port Gentil",  "country": "Gabon",            "region": "Afrique Centrale"},
    {"code": "BZV", "name": "Maya Maya Intl",                "city": "Brazzaville",  "country": "Congo",            "region": "Afrique Centrale"},
    {"code": "PNR", "name": "Pointe Noire",                  "city": "Pointe Noire", "country": "Congo",            "region": "Afrique Centrale"},
    {"code": "FIH", "name": "Kinshasa Ndjili Intl",          "city": "Kinshasa",     "country": "RDC",              "region": "Afrique Centrale"},
    {"code": "FBM", "name": "Lubumbashi Intl",               "city": "Lubumbashi",   "country": "RDC",              "region": "Afrique Centrale"},
    {"code": "BGF", "name": "Bangui Mpoko Intl",             "city": "Bangui",       "country": "RCA",              "region": "Afrique Centrale"},
    {"code": "NDJ", "name": "N Djamena Intl Hassan Djamous", "city": "N'Djamena",    "country": "Tchad",            "region": "Afrique Centrale"},
    {"code": "SSG", "name": "Malabo Santa Isabel",           "city": "Malabo",       "country": "Guinee Equator",   "region": "Afrique Centrale"},
    {"code": "BSG", "name": "Bata",                          "city": "Bata",         "country": "Guinee Equator",   "region": "Afrique Centrale"},
    {"code": "SSY", "name": "Mbandaka",                      "city": "Mbandaka",     "country": "RDC",              "region": "Afrique Centrale"},
    {"code": "MJM", "name": "Mbuji Mayi",                    "city": "Mbuji Mayi",   "country": "RDC",              "region": "Afrique Centrale"},
    {"code": "GOM", "name": "Goma Intl",                     "city": "Goma",         "country": "RDC",              "region": "Afrique Centrale"},

    # ── AFRIQUE DE L'OUEST ────────────────────────────────────────
    {"code": "LOS", "name": "Lagos Murtala Muhammed Intl",   "city": "Lagos",        "country": "Nigeria",          "region": "Afrique Ouest"},
    {"code": "ABV", "name": "Abuja Nnamdi Azikiwe Intl",     "city": "Abuja",        "country": "Nigeria",          "region": "Afrique Ouest"},
    {"code": "PHC", "name": "Port Harcourt Intl",            "city": "Port Harcourt","country": "Nigeria",          "region": "Afrique Ouest"},
    {"code": "KAN", "name": "Kano Mallam Aminu Intl",        "city": "Kano",         "country": "Nigeria",          "region": "Afrique Ouest"},
    {"code": "ACC", "name": "Accra Kotoka Intl",             "city": "Accra",        "country": "Ghana",            "region": "Afrique Ouest"},
    {"code": "ABJ", "name": "Abidjan Felix Houphouet Boigny","city": "Abidjan",      "country": "Cote Ivoire",      "region": "Afrique Ouest"},
    {"code": "DKR", "name": "Dakar Leopold Sedar Senghor",   "city": "Dakar",        "country": "Senegal",          "region": "Afrique Ouest"},
    {"code": "LFW", "name": "Lome Gnassingbe Eyadema Intl",  "city": "Lome",         "country": "Togo",             "region": "Afrique Ouest"},
    {"code": "COO", "name": "Cotonou Cadjehoun",             "city": "Cotonou",      "country": "Benin",            "region": "Afrique Ouest"},
    {"code": "BKO", "name": "Bamako Modibo Keita Intl",      "city": "Bamako",       "country": "Mali",             "region": "Afrique Ouest"},
    {"code": "OUA", "name": "Ouagadougou Thomas Sankara Intl","city": "Ouagadougou", "country": "Burkina Faso",     "region": "Afrique Ouest"},
    {"code": "NIM", "name": "Niamey Diori Hamani Intl",      "city": "Niamey",       "country": "Niger",            "region": "Afrique Ouest"},
    {"code": "CKY", "name": "Conakry Gbessia Intl",          "city": "Conakry",      "country": "Guinee",           "region": "Afrique Ouest"},
    {"code": "FNA", "name": "Freetown Lungi Intl",           "city": "Freetown",     "country": "Sierra Leone",     "region": "Afrique Ouest"},
    {"code": "ROB", "name": "Monrovia Roberts Intl",         "city": "Monrovia",     "country": "Liberia",          "region": "Afrique Ouest"},
    {"code": "ABX", "name": "Abidjan Yamoussoukro",          "city": "Yamoussoukro", "country": "Cote Ivoire",      "region": "Afrique Ouest"},
    {"code": "NKC", "name": "Nouakchott Oumtounsy Intl",     "city": "Nouakchott",   "country": "Mauritanie",       "region": "Afrique Ouest"},
    {"code": "OXB", "name": "Bissau Osvaldo Vieira Intl",    "city": "Bissau",       "country": "Guinee-Bissau",    "region": "Afrique Ouest"},
    {"code": "BXO", "name": "Bissau",                        "city": "Bissau",       "country": "Guinee-Bissau",    "region": "Afrique Ouest"},
    {"code": "BJL", "name": "Banjul Banjul Intl",            "city": "Banjul",       "country": "Gambie",           "region": "Afrique Ouest"},
    {"code": "TML", "name": "Tamale",                        "city": "Tamale",       "country": "Ghana",            "region": "Afrique Ouest"},
    {"code": "ISL", "name": "Ile de Sal",                    "city": "Sal",          "country": "Cap Vert",         "region": "Afrique Ouest"},
    {"code": "RAI", "name": "Praia",                         "city": "Praia",        "country": "Cap Vert",         "region": "Afrique Ouest"},

    # ── AFRIQUE DE L'EST ──────────────────────────────────────────
    {"code": "ADD", "name": "Addis Abeba Bole Intl",         "city": "Addis Abeba",  "country": "Ethiopie",         "region": "Afrique Est"},
    {"code": "NBO", "name": "Nairobi Jomo Kenyatta Intl",    "city": "Nairobi",      "country": "Kenya",            "region": "Afrique Est"},
    {"code": "MBA", "name": "Mombasa Moi Intl",              "city": "Mombasa",      "country": "Kenya",            "region": "Afrique Est"},
    {"code": "DAR", "name": "Dar es Salaam Julius Nyerere",  "city": "Dar es Salaam","country": "Tanzanie",         "region": "Afrique Est"},
    {"code": "JRO", "name": "Kilimanjaro Intl",              "city": "Kilimanjaro",  "country": "Tanzanie",         "region": "Afrique Est"},
    {"code": "ZNZ", "name": "Zanzibar Kisauni Intl",         "city": "Zanzibar",     "country": "Tanzanie",         "region": "Afrique Est"},
    {"code": "EBB", "name": "Entebbe Intl",                  "city": "Kampala",      "country": "Ouganda",          "region": "Afrique Est"},
    {"code": "KGL", "name": "Kigali Bugesera Intl",          "city": "Kigali",       "country": "Rwanda",           "region": "Afrique Est"},
    {"code": "BJM", "name": "Bujumbura Intl",                "city": "Bujumbura",    "country": "Burundi",          "region": "Afrique Est"},
    {"code": "JIB", "name": "Djibouti Ambouli Intl",         "city": "Djibouti",     "country": "Djibouti",         "region": "Afrique Est"},
    {"code": "MGQ", "name": "Mogadiscio Aden Adde Intl",     "city": "Mogadiscio",   "country": "Somalie",          "region": "Afrique Est"},
    {"code": "JUB", "name": "Juba Intl",                     "city": "Juba",         "country": "Soudan Sud",       "region": "Afrique Est"},
    {"code": "KRT", "name": "Khartoum Intl",                 "city": "Khartoum",     "country": "Soudan",           "region": "Afrique Est"},
    {"code": "ASM", "name": "Asmara Intl",                   "city": "Asmara",       "country": "Erythree",         "region": "Afrique Est"},
    {"code": "SSZ", "name": "Dire Dawa",                     "city": "Dire Dawa",    "country": "Ethiopie",         "region": "Afrique Est"},

    # ── AFRIQUE AUSTRALE ──────────────────────────────────────────
    {"code": "JNB", "name": "Johannesburg OR Tambo Intl",    "city": "Johannesburg", "country": "Afrique du Sud",   "region": "Afrique Australe"},
    {"code": "CPT", "name": "Le Cap Intl",                   "city": "Le Cap",       "country": "Afrique du Sud",   "region": "Afrique Australe"},
    {"code": "DUR", "name": "Durban King Shaka Intl",        "city": "Durban",       "country": "Afrique du Sud",   "region": "Afrique Australe"},
    {"code": "LUN", "name": "Lusaka Kenneth Kaunda Intl",    "city": "Lusaka",       "country": "Zambie",           "region": "Afrique Australe"},
    {"code": "HRE", "name": "Harare Intl",                   "city": "Harare",       "country": "Zimbabwe",         "region": "Afrique Australe"},
    {"code": "BUQ", "name": "Bulawayo Joshua Mqabuko Intl",  "city": "Bulawayo",     "country": "Zimbabwe",         "region": "Afrique Australe"},
    {"code": "MPM", "name": "Maputo Intl",                   "city": "Maputo",       "country": "Mozambique",       "region": "Afrique Australe"},
    {"code": "TNR", "name": "Antananarivo Ivato Intl",       "city": "Antananarivo", "country": "Madagascar",       "region": "Afrique Australe"},
    {"code": "LLW", "name": "Lilongwe Kamuzu Intl",          "city": "Lilongwe",     "country": "Malawi",           "region": "Afrique Australe"},
    {"code": "LAD", "name": "Luanda Quatro de Fevereiro",    "city": "Luanda",       "country": "Angola",           "region": "Afrique Australe"},
    {"code": "WDH", "name": "Windhoek Hosea Kutako Intl",    "city": "Windhoek",     "country": "Namibie",          "region": "Afrique Australe"},
    {"code": "GBE", "name": "Gaborone Sir Seretse Khama",    "city": "Gaborone",     "country": "Botswana",         "region": "Afrique Australe"},
    {"code": "MTS", "name": "Manzini King Mswati III Intl",  "city": "Manzini",      "country": "Eswatini",         "region": "Afrique Australe"},
    {"code": "MSU", "name": "Maseru Moshoeshoe I Intl",      "city": "Maseru",       "country": "Lesotho",          "region": "Afrique Australe"},
    {"code": "SEZ", "name": "Mahe Seychelles Intl",          "city": "Mahe",         "country": "Seychelles",       "region": "Afrique Australe"},
    {"code": "RUN", "name": "La Reunion Roland Garros",      "city": "Saint Denis",  "country": "Reunion",          "region": "Afrique Australe"},
    {"code": "MRU", "name": "Maurice Sir Seewoosagur Intl",  "city": "Port Louis",   "country": "Maurice",          "region": "Afrique Australe"},

    # ── AFRIQUE DU NORD ───────────────────────────────────────────
    {"code": "CAI", "name": "Le Caire Intl",                 "city": "Le Caire",     "country": "Egypte",           "region": "Afrique Nord"},
    {"code": "HRG", "name": "Hurghada Intl",                 "city": "Hurghada",     "country": "Egypte",           "region": "Afrique Nord"},
    {"code": "SSH", "name": "Charm el-Cheikh Intl",          "city": "Charm el-Cheikh","country": "Egypte",         "region": "Afrique Nord"},
    {"code": "CMN", "name": "Casablanca Mohammed V Intl",    "city": "Casablanca",   "country": "Maroc",            "region": "Afrique Nord"},
    {"code": "RAK", "name": "Marrakech Menara",              "city": "Marrakech",    "country": "Maroc",            "region": "Afrique Nord"},
    {"code": "RBA", "name": "Rabat Sale",                    "city": "Rabat",        "country": "Maroc",            "region": "Afrique Nord"},
    {"code": "TUN", "name": "Tunis Carthage Intl",           "city": "Tunis",        "country": "Tunisie",          "region": "Afrique Nord"},
    {"code": "ALG", "name": "Alger Houari Boumediene Intl",  "city": "Alger",        "country": "Algerie",          "region": "Afrique Nord"},
    {"code": "TIP", "name": "Tripoli Intl",                  "city": "Tripoli",      "country": "Libye",            "region": "Afrique Nord"},
    {"code": "KHT", "name": "Khartoum Intl",                 "city": "Khartoum",     "country": "Soudan",           "region": "Afrique Nord"},
    {"code": "NKL", "name": "Nkayi",                         "city": "Nkayi",        "country": "Congo",            "region": "Afrique Nord"},

    # ── HORS AFRIQUE (hubs connectes) ────────────────────────────
    {"code": "CDG", "name": "Paris Charles de Gaulle",       "city": "Paris",        "country": "France",           "region": "Europe"},
    {"code": "LHR", "name": "Londres Heathrow",              "city": "Londres",      "country": "Royaume-Uni",      "region": "Europe"},
    {"code": "BRU", "name": "Bruxelles Zaventem",            "city": "Bruxelles",    "country": "Belgique",         "region": "Europe"},
    {"code": "IST", "name": "Istanbul Ataturk Intl",         "city": "Istanbul",     "country": "Turquie",          "region": "Proche-Orient"},
    {"code": "DXB", "name": "Dubai Intl",                    "city": "Dubai",        "country": "Emirats",          "region": "Proche-Orient"},
    {"code": "CAN", "name": "Guangzhou Baiyun Intl",         "city": "Guangzhou",    "country": "Chine",            "region": "Asie"},
    {"code": "PEK", "name": "Pekin Capital Intl",            "city": "Pekin",        "country": "Chine",            "region": "Asie"},
    {"code": "JFK", "name": "New York JFK Intl",             "city": "New York",     "country": "USA",              "region": "Amerique Nord"},
    {"code": "IAD", "name": "Washington Dulles Intl",        "city": "Washington",   "country": "USA",              "region": "Amerique Nord"},
]

def get_airports_by_region():
    """Retourne les aeroports groupes par region."""
    result = {}
    for ap in AFRICAN_AIRPORTS:
        r = ap["region"]
        if r not in result:
            result[r] = []
        result[r].append(ap)
    return result

def get_airport(code):
    """Retourne un aeroport par son code IATA."""
    for ap in AFRICAN_AIRPORTS:
        if ap["code"] == code:
            return ap
    return None

def search_airports(query):
    """Recherche un aeroport par code, ville ou pays."""
    q = query.lower()
    return [
        ap for ap in AFRICAN_AIRPORTS
        if q in ap["code"].lower()
        or q in ap["city"].lower()
        or q in ap["country"].lower()
        or q in ap["name"].lower()
    ]
