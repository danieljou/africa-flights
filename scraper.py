# -*- coding: utf-8 -*-
"""
Moteur de scraping multi-compagnies via Google Flights
Supporte : filtrage par compagnie, classe, nb passagers, escales
"""

import asyncio
import logging
import json
from datetime import datetime

logger = logging.getLogger("aggregator")

# ─────────────────────────────────────────────────────────────────
# PARAMETRES DE RECHERCHE
# ─────────────────────────────────────────────────────────────────
class SearchParams:
    def __init__(self, origin, destination, departure_date,
                 return_date=None, adults=1, children=0, infants=0,
                 cabin_class="economy", max_stops=None,
                 airlines=None, max_price=None, currency="USD"):
        self.origin = origin.upper()
        self.destination = destination.upper()
        self.departure_date = departure_date        # YYYY-MM-DD
        self.return_date = return_date              # YYYY-MM-DD ou None
        self.adults = int(adults)
        self.children = int(children)
        self.infants = int(infants)
        self.cabin_class = cabin_class              # economy / business / first
        self.max_stops = max_stops                  # None / 0 / 1 / 2
        self.airlines = airlines or []              # liste de codes IATA compagnies
        self.max_price = max_price                  # USD
        self.currency = currency
        self.trip_type = "roundTrip" if return_date else "oneWay"

    def to_dict(self):
        return {
            "origin": self.origin,
            "destination": self.destination,
            "departure_date": self.departure_date,
            "return_date": self.return_date,
            "adults": self.adults,
            "children": self.children,
            "infants": self.infants,
            "cabin_class": self.cabin_class,
            "max_stops": self.max_stops,
            "airlines": self.airlines,
            "max_price": self.max_price,
            "trip_type": self.trip_type,
        }

# ─────────────────────────────────────────────────────────────────
# SCRAPER PRINCIPAL
# ─────────────────────────────────────────────────────────────────
async def scrape_google_flights(params: SearchParams) -> list:
    """
    Scrape Google Flights pour une route donnee avec parametres avances.
    Retourne une liste de vols trouves, filtrés par les compagnies demandees.
    """
    from playwright.async_api import async_playwright

    results = []

    # Construire l'URL Google Flights
    passengers = params.adults + params.children + params.infants
    url = _build_google_flights_url(params)

    logger.info(f"[SCRAPER] {params.origin} -> {params.destination} | {params.departure_date} | {passengers} pax | {params.cabin_class}")
    if params.airlines:
        logger.info(f"[SCRAPER] Filtres compagnies : {', '.join(params.airlines)}")

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage",
                      "--disable-blink-features=AutomationControlled"]
            )
            context = await browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/122.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1440, "height": 900},
                locale="en-US",
                timezone_id="Europe/Paris",
            )
            # Masquer Playwright
            await context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
                window.chrome = { runtime: {} };
            """)

            page = await context.new_page()

            async def _dismiss_consent(p):
                """Gère la page de consentement Google (iframe ou page directe)."""
                consent_texts = [
                    "Accept all", "Tout accepter", "Accepter tout", "I agree",
                    "Reject all", "Tout refuser",
                ]
                # Essai direct sur la page
                for txt in consent_texts:
                    try:
                        await p.click(f"button:has-text('{txt}')", timeout=3000)
                        await p.wait_for_timeout(800)
                        return
                    except Exception:
                        pass
                # Essai dans les iframes (Google met parfois le consentement dans un iframe)
                for frame in p.frames:
                    for txt in consent_texts:
                        try:
                            await frame.click(f"button:has-text('{txt}')", timeout=1500)
                            await p.wait_for_timeout(800)
                            return
                        except Exception:
                            pass

            # Accepter les cookies Google
            await page.goto("https://consent.google.com", wait_until="domcontentloaded", timeout=30000)
            await _dismiss_consent(page)

            # Naviguer vers Google Flights
            logger.info(f"[SCRAPER] Chargement Google Flights...")
            await page.goto(url, wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_timeout(3000)
            # Si la page de consentement réapparaît sur Flights, la fermer
            await _dismiss_consent(page)
            await page.wait_for_timeout(5000)

            # Screenshot de debug (active si DEBUG_SCREENSHOT=1)
            import os
            if os.environ.get("DEBUG_SCREENSHOT") == "1":
                await page.screenshot(path=f"debug_{params.origin}_{params.destination}_{params.departure_date}.png", full_page=True)

            # Extraire les resultats
            raw = await page.evaluate(_EXTRACTION_SCRIPT)

            await browser.close()

            # Post-traitement : filtrer, enrichir, trier
            results = _process_results(raw, params)
            logger.info(f"[SCRAPER] {len(results)} vol(s) trouve(s) apres filtrage")

    except Exception as e:
        logger.error(f"[SCRAPER] Erreur : {e}")

    return results

def _build_google_flights_url(params: SearchParams) -> str:
    """Construit l'URL Google Flights avec tous les parametres."""

    # Classe de cabine : 1=eco, 2=premium eco, 3=business, 4=first
    cabin_map = {"economy": 1, "premium_economy": 2, "business": 3, "first": 4}
    cabin_code = cabin_map.get(params.cabin_class, 1)

    # Type de voyage : 1=aller-retour, 2=aller simple, 3=multi-city
    trip_code = 1 if params.return_date else 2

    # Construction basique - URL de recherche textuelle (plus stable)
    date_str = params.departure_date
    ret_str = f" {params.return_date}" if params.return_date else ""
    q = f"flights from {params.origin} to {params.destination} on {date_str}{ret_str}"

    base = (
        f"https://www.google.com/travel/flights/search"
        f"?hl=en&gl=cm&curr={params.currency}"
        f"&q={q.replace(' ', '+')}"
    )
    return base

# Script JS d'extraction complet
_EXTRACTION_SCRIPT = """
() => {
    const flights = [];
    const seen = new Set();

    // ── Strategies d extraction multiples ──

    // Strategy 1 : elements de liste de vols (structure normale Google Flights)
    const tryExtractFromList = () => {
        const selectors = [
            'li[data-ved]', 'li.pIav2d', '[jsname="IWWDBc"] li',
            'ul[role="list"] > li', '.yR1fYd', '[data-isin] li',
            'div[role="listitem"]', '.gws-flights-results__collapsed-itinerary'
        ];

        for (const sel of selectors) {
            const items = document.querySelectorAll(sel);
            if (items.length > 0) {
                items.forEach(item => {
                    const text = item.innerText || '';
                    if (text.length < 20) return;

                    const flight = parseFlightText(text);
                    if (flight) {
                        const key = `${flight.airline}-${flight.price_usd}-${flight.departure_time}`;
                        if (!seen.has(key)) {
                            seen.add(key);
                            flights.push({ ...flight, extraction: 'list' });
                        }
                    }
                });
                if (flights.length > 0) break;
            }
        }
    };

    // Strategy 2 : parsing du texte complet de la page par blocs
    const tryExtractFromBody = () => {
        const bodyText = document.body.innerText;
        const lines = bodyText.split('\\n').filter(l => l.trim().length > 5);

        // Chercher des sequences de lignes qui forment un vol
        for (let i = 0; i < lines.length - 3; i++) {
            const block = lines.slice(i, i + 10).join(' ');
            const flight = parseFlightText(block);
            if (flight) {
                const key = `${flight.airline}-${flight.price_usd}-${flight.departure_time}`;
                if (!seen.has(key)) {
                    seen.add(key);
                    flights.push({ ...flight, extraction: 'body' });
                }
            }
        }
    };

    // Fonction de parsing d'un bloc de texte
    const parseFlightText = (text) => {
        // Detecter la compagnie (optionnel - on garde le vol meme si inconnue)
        const airlinePatterns = [
            { pattern: /Ethiopian/i,         name: 'Ethiopian Airlines', code: 'ET'  },
            { pattern: /Camair/i,            name: 'Camair-Co',          code: 'QC'  },
            { pattern: /ASKY/i,              name: 'ASKY Airlines',      code: 'KP'  },
            { pattern: /Royal Air Maroc|RAM/i, name: 'Royal Air Maroc',  code: 'AT'  },
            { pattern: /Air France/i,        name: 'Air France',         code: 'AF'  },
            { pattern: /Brussels/i,          name: 'Brussels Airlines',  code: 'SN'  },
            { pattern: /Turkish/i,           name: 'Turkish Airlines',   code: 'TK'  },
            { pattern: /Kenya Airways/i,     name: 'Kenya Airways',      code: 'KQ'  },
            { pattern: /RwandAir/i,          name: 'RwandAir',           code: 'WB'  },
            { pattern: /Air C[oô]te/i,       name: "Air Cote d'Ivoire",  code: 'HF'  },
            { pattern: /Afrijet/i,           name: 'Afrijet',            code: 'GY'  },
            { pattern: /Air Gabon/i,         name: 'Air Gabon',          code: 'EN'  },
            { pattern: /Air S[eé]n[eé]gal/i, name: 'Air Senegal',        code: 'DS'  },
            { pattern: /Air Peace/i,         name: 'Air Peace',          code: 'P4'  },
            { pattern: /Arik/i,              name: 'Arik Air',           code: 'W3'  },
            { pattern: /Emirates/i,          name: 'Emirates',           code: 'EK'  },
            { pattern: /EgyptAir/i,          name: 'EgyptAir',           code: 'MS'  },
            { pattern: /South African/i,     name: 'South African Airways', code: 'SA'},
            { pattern: /TAAG/i,              name: 'TAAG Angola',        code: 'DT'  },
            { pattern: /Lufthansa/i,         name: 'Lufthansa',          code: 'LH'  },
            { pattern: /KLM/i,              name: 'KLM',                 code: 'KL'  },
            { pattern: /\\bET\\s?\\d{3,4}\\b/, name: 'Ethiopian Airlines', code: 'ET' },
            { pattern: /\\bQC\\s?\\d{3,4}\\b/, name: 'Camair-Co',          code: 'QC' },
            { pattern: /\\bKP\\s?\\d{3,4}\\b/, name: 'ASKY Airlines',      code: 'KP' },
            { pattern: /\\bAF\\s?\\d{3,4}\\b/, name: 'Air France',         code: 'AF' },
        ];

        let airline = null;
        let airlineCode = null;
        for (const { pattern, name, code } of airlinePatterns) {
            if (pattern.test(text)) {
                airline = name;
                airlineCode = code;
                break;
            }
        }
        // On continue meme si la compagnie est inconnue

        // Prix : accepte $, €, £, ou un nombre seul suivi de la devise
        const priceMatch = text.match(/[$€£]([\d,]+)/)
                        || text.match(/([\d,]{3,})\s*(USD|EUR|XAF|FCFA|CFA)/i)
                        || text.match(/\b(\d{3,6})\s*(?:USD|EUR)\b/i);
        if (!priceMatch) return null;
        const rawPrice = (priceMatch[1] || '').replace(/,/g, '');
        const price = parseFloat(rawPrice);
        if (isNaN(price) || price < 30 || price > 500000) return null;

        // Horaires
        const timePattern = /\\b(\\d{1,2}:\\d{2}\\s?(?:AM|PM))\\b/gi;
        const times = [...text.matchAll(timePattern)].map(m => m[1]);

        // Duree
        const durMatch = text.match(/(\\d+)\\s*hr?\\s*(\\d*)\\s*min?/i)
                      || text.match(/(\\d+)h\\s*(\\d*)m?/);
        const duration = durMatch
            ? durMatch[1] + 'h' + (durMatch[2] ? durMatch[2] + 'm' : '')
            : '';

        // Escales
        const isNonstop = /nonstop|direct|sans escale/i.test(text);
        const stopsMatch = text.match(/(\\d+)\\s*stop/i);
        const stops = isNonstop ? 0 : stopsMatch ? parseInt(stopsMatch[1]) : 1;

        // Numero de vol
        const flightNumMatch = text.match(/\\b([A-Z]{2}\\s?\\d{3,4})\\b/);
        const flightNumber = flightNumMatch ? flightNumMatch[1].replace(/\\s/g,'') : '';

        // Escale via
        const viaMatch = text.match(/via\\s+([A-Za-z\\s,]+?)(?:\\s{2,}|\\n|\\$|\\d{1,2}:)/i);
        const via = viaMatch ? viaMatch[1].trim() : '';

        return {
            airline,
            airline_code: airlineCode,
            price_usd: price,
            departure_time: times[0] || '',
            arrival_time: times[1] || '',
            duration,
            stops,
            flight_number: flightNumber,
            via,
        };
    };

    // Lancer les strategies
    tryExtractFromList();
    if (flights.length === 0) tryExtractFromBody();

    return flights;
}
"""

def _process_results(raw: list, params: SearchParams) -> list:
    """Filtre, enrichit et trie les resultats bruts."""
    results = []

    for r in raw:
        # Filtre compagnies si specifie
        if params.airlines and r.get("airline_code") not in params.airlines:
            continue

        # Filtre prix max
        if params.max_price and r.get("price_usd", 0) > params.max_price:
            continue

        # Filtre escales max
        if params.max_stops is not None and r.get("stops", 99) > params.max_stops:
            continue

        # Enrichir avec les parametres de recherche
        r["origin"] = params.origin
        r["destination"] = params.destination
        r["departure_date"] = params.departure_date
        r["return_date"] = params.return_date
        r["cabin_class"] = params.cabin_class
        r["passengers"] = params.adults + params.children + params.infants
        r["currency"] = params.currency
        r["scraped_at"] = datetime.utcnow().isoformat()

        # Calcul prix par personne
        total_pax = max(params.adults + params.children + params.infants, 1)
        r["price_per_pax"] = round(r["price_usd"] / total_pax, 2)
        r["total_price"] = r["price_usd"]

        results.append(r)

    # Trier par prix croissant
    results.sort(key=lambda x: x.get("price_usd", 99999))
    return results

def run_scrape_sync(params: SearchParams) -> list:
    """Version synchrone du scraper (pour Flask threads)."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(scrape_google_flights(params))
    finally:
        loop.close()
