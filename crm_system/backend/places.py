"""Split a listing into area (locality) and project/building name.

The old regex took the first capitalised words after "in", so "Assetz" and
"Munnekollal NO BROKERAGE" landed in locality. Here the area comes from a fixed
gazetteer of real areas, and the building comes from project-name patterns.
Anything not found stays None and is shown as "Not mentioned" — never dropped.
"""
import re
import unicodedata

_AREAS = {
    "bangalore": (
        "Whitefield|Koramangala|HSR Layout|Indiranagar|Jayanagar|JP Nagar|BTM Layout|"
        "Marathahalli|Bellandur|Sarjapur Road|Sarjapur|Electronic City|Hebbal|Yelahanka|"
        "Banashankari|Rajajinagar|Malleshwaram|Basavanagudi|Domlur|CV Raman Nagar|"
        "Old Airport Road|Brookefield|Kundalahalli|AECS Layout|Munnekolala|Munnekollal|"
        "Kadubeesanahalli|Panathur|Varthur|Mahadevapura|Hoodi|KR Puram|Ramamurthy Nagar|"
        "Hennur|Kalyan Nagar|Kammanahalli|Frazer Town|Cox Town|Cooke Town|Richmond Town|"
        "Shivajinagar|Ulsoor|Halasuru|Sadashivanagar|Sanjaynagar|RT Nagar|Ganganagar|"
        "Vidyaranyapura|Jalahalli|Yeshwanthpur|Nagarbhavi|Kengeri|RR Nagar|Uttarahalli|"
        "Bannerghatta Road|Arekere|Hulimavu|Bommanahalli|Singasandra|Kudlu Gate|Hosa Road|"
        "Attibele|Bommasandra|Jigani|Kasavanahalli|Harlur|Doddakannelli|Carmelaram|Gunjur|"
        "Balagere|Thubarahalli|Kadugodi|Channasandra|Battarahalli|Thanisandra|Jakkur|"
        "Sahakar Nagar|Kodigehalli|Vijayanagar|Chandra Layout|Nagarabhavi|Peenya|"
        "Magadi Road|Tumkur Road|Hosur Road|Mysore Road|Kanakapura Road|Begur|"
        "Yelahanka New Town|Hegde Nagar|Kothanur|Bagalur|Hennur Road|Nelamangala|"
        "Gandhi Nagar|Binny Pete|Sampangi Rama Nagar|Chamrajpet|Majestic|Seshadripuram|"
        "Vasanth Nagar|Benson Town|Horamavu|Kalkere|Vimanapura|Jeevan Bima Nagar|"
        "Kaggadasapura|Doddanekkundi|Vibhutipura|Maruthi Sevanagar|Siddapura|"
        "Basaveshwaranagar|Nagashettyhalli|Mathikere|Gokula|HMT Layout|Kodigehalli|"
        "Brigade Road|MG Road|Commercial Street|Church Street|Infantry Road|"
        "Residency Road|Lavelle Road|Vittal Mallya Road|Anekal|Sarjapura|Hoskote|"
        "Devanahalli|Chikkajala|Doddajala|Bettahalsoor|Murugeshpalya|Murgeshpalya|"
        "Kumarswamy Layout|Chikkabellandur|Bhoganahalli|Seegehalli|Krishnarajapuram|"
        "Nagawara|Vyalikaval|Kabubeesanahalli|K G Cudasandra|KG Cudasandra|"
        "Manyata Tech Park|Karvenagar|Madhapur"
    ),
    "pune": (
        "Kharadi|Hinjewadi|Wakad|Baner|Aundh|Kothrud|Karve Nagar|Warje|Shivajinagar|"
        "Deccan|Kalyani Nagar|Viman Nagar|Koregaon Park|Hadapsar|Magarpatta|Mundhwa|"
        "Keshav Nagar|Wagholi|Lohegaon|Vishrantwadi|Yerawada|Dhanori|Pimpri|Chinchwad|"
        "Akurdi|Nigdi|Bhosari|Moshi|Chakan|Talegaon|Ravet|Punawale|Tathawade|Balewadi|"
        "Pashan|Bavdhan|Erandwane|Sadashiv Peth|Narayan Peth|Shaniwar Peth|Parvati|"
        "Sahakar Nagar|Dhankawadi|Katraj|Kondhwa|NIBM|Undri|Pisoli|Handewadi|Manjri|"
        "Ghorpadi|Camp|Bhawani Peth|Dighi|Thergaon|Sangvi|Khadki|Sus|Mhalunge|"
        "Mahalunge|Marunji|Ambegaon|Dhayari|Nanded|Sinhagad Road|Anand Nagar|Vadgaon|"
        "Shewalewadi|Phursungi|Gahunje|Mamurdi|Dehu Road|Pimple Saudagar|Pimple Nilakh|"
        "Pimple Gurav|Rahatani|Chinchwad Gaon|Morwadi|Chikhali|Talwade|Bhumkar|Bhugaon|"
        "Vadgaon Budruk|Vadgaon Sheri|Yewalewadi|Mohammadwadi|Kad Nagar|Salunke Vihar|"
        "Wanowrie|Fatima Nagar|Saswad|Jejuri|Baramati|Uruli Kanchan|Shivane|Kothrud|"
        "Madhapur|Karvenagar"
    ),
    "delhi": (
        "Rohini|Pitampura|Dwarka|Janakpuri|Rajouri Garden|Punjabi Bagh|Karol Bagh|"
        "Patel Nagar|Rajinder Nagar|Lajpat Nagar|Saket|Malviya Nagar|Hauz Khas|"
        "Greater Kailash|GK-1|Kalkaji|Nehru Place|Okhla|Jasola|Sarita Vihar|Mayur Vihar|"
        "Laxmi Nagar|Preet Vihar|Dilshad Garden|Shahdara|Vivek Vihar|Krishna Nagar|"
        "Gandhi Nagar|IP Extension|Patparganj|Pandav Nagar|Geeta Colony|"
        "Connaught Place|Model Town|GTB Nagar|Mukherjee Nagar|Burari|Yamuna Vihar|"
        "Shalimar Bagh|Ashok Vihar|Keshav Puram|Rani Bagh|Paschim Vihar|Tilak Nagar|"
        "Subhash Nagar|Uttam Nagar|Najafgarh|Palam|Vasant Kunj|Vasant Vihar|Munirka|"
        "RK Puram|Defence Colony|South Extension|Safdarjung|Green Park|"
        "Chittaranjan Park|Alaknanda|Govindpuri|Sangam Vihar|Badarpur|Noida|"
        "Greater Noida|Indirapuram|Vaishali|Gurgaon|Gurugram|Faridabad|Ghaziabad|"
        "Sushant Lok|Golf Course Road|DLF Phase 1|DLF Phase 2|DLF Phase 3|Sector 62|"
        "Sector 18|Sector 137|Sector 76|Sector 150|Raj Nagar Extension|Vasundhara|"
        "Kaushambi|Shakarpur|Vikaspuri|Hari Nagar|Moti Nagar|Kirti Nagar|Naraina|"
        "Mahavir Enclave|Dwarka Mor|Nawada|Kakrola|Bindapur|Tihar|Paharganj|"
        "Daryaganj|Chandni Chowk|Civil Lines|Kamla Nagar|Shastri Nagar|Wazirabad|"
        "Shadipur|Rajendra Place|Dev Nagar|Prasad Nagar|Naraina Vihar|Maya Puri|"
        "Old Rajinder Nagar|New Rajinder Nagar|Ramesh Nagar|Rajouri|Saraswati Vihar"
    ),
}

AREAS = {city: {a.lower(): a for a in spec.split("|")} for city, spec in _AREAS.items()}

# spellings that collapse the space, or common misspellings, mapped to the canonical area
_ALIASES = {
    "bangalore": {"karvenagar": "Karve Nagar", "murgeshpalya": "Murugeshpalya",
                  "kabubeesanahalli": "Kadubeesanahalli", "kabubeesanahalli": "Kadubeesanahalli"},
    "pune": {"karvenagar": "Karve Nagar", "manjari": "Manjri"},
}
for _city, _m in _ALIASES.items():
    AREAS.setdefault(_city, {}).update(_m)

# words that mean "a building/society", not an area
SUFFIX = (r"(?:apartments?|apts?|residency|enclave|heights?|towers?|complex|society|chs|"
          r"villas?|greens|gardens?|meadows?|estates?|residences?|homes?|habitat|nests?|"
          r"co-?op(?:erative)?)")

# builders whose name alone identifies the project
BUILDERS = ("prestige|sobha|brigade|godrej|puravankara|provident|mantri|purva|kolte patil|"
            "lodha|dlf|shapoorji|tata|mahindra|vtp|kumar|gera|nyati|kalpataru|assetz|bren|"
            "sumadhura|shriram|casagrand|alliance|sattva|salarpuria|embassy|karle|nitesh|"
            "century|oberoi|hiranandani|total environment|akshaya|pashmina|yashone|leela|"
            "amanora|nanded city|blue ridge|life republic|casa|arvind|sukhwani|kohinoor|"
            "gagan|pride|majestique|vishal|sanchi|paranjape|rohan|aakriti")

RX_SUFFIX = re.compile(
    r"((?:[A-Z][\w&.'\-]*)(?:\s+(?:[A-Z][\w&.'\-]*|of|the|and)){0,4})\s+(?i:" + SUFFIX + r")\b")
RX_BUILDER = re.compile(rf"\b((?:{BUILDERS})(?:\s+[A-Z][\w&.'\-]*){{0,3}})", re.I)
RX_PIN = re.compile(r"\U0001F4CD\s*([^\n,|\u2022]{3,45})")
RX_JUNK = re.compile(r"\b(bhk|rk|rent|flat|room|available|location|near|price|"
                     r"deposit|call|contact|owner|broker|brokerage|direct|prime|new|"
                     r"parking|flatmate|flat mate|roommate|required|needed|looking|"
                     r"vacancy|vacancies|urgent|wanted|sharing|occupancy|name|"
                     r"real estate|behind|opposite|beside|adjacent)\b", re.I)
# landmarks and businesses that look like project names but are not
RX_LANDMARK = re.compile(r"\b(motors?|hospital|school|college|mall|metro|station|airport|"
                         r"bank|temple|church|hotel|gym|office|theatre|cinema|labs?|"
                         r"showroom|chowk|circle|pillar)\b", re.I)

STOP = {"flat", "room", "rent", "available", "location", "near", "new", "prime",
        "price", "deposit", "call", "contact", "house", "home", "property", "project",
        "society", "apartment", "apartments", "the", "a", "an"}
# a project name never starts with these, they are adjectives or articles
LEAD = {"this", "the", "that", "these", "those", "a", "an", "any", "all", "our", "your",
        "its", "my", "one", "new", "full", "fully", "semi", "spacious", "prime", "near",
        "gated", "standalone", "independent", "beautiful", "lavish", "luxury", "premium",
        "dedicated", "covered", "attached", "common", "ample", "free", "open", "private",
        "mr", "mrs", "ms", "dr", "none", "owner", "name", "just", "behind", "opposite"}
# never part of a building name, in any case: "YOUR DREAM HOME IS WAITING" is a slogan
LEAD_ALWAYS = {"your", "our", "my", "its", "this", "that", "these", "those", "any", "all",
               "perfect", "comfy", "premium", "spacious", "beautiful", "luxury", "lavish",
               "modern", "multiple", "options", "budgets", "locations", "sharing",
               "occupancy", "fully", "semi", "brand", "dream", "lovely", "cozy", "nice",
               "good", "best", "excellent", "comfortable", "available", "furnished"}


def _clean(text: str) -> str:
    return " ".join(re.sub(r"[,.|•·–—:;()\[\]/]", " ", text.lower()).split())


def find_area(text: str, city: str | None = None) -> str | None:
    """Longest gazetteer area found in the text, else None."""
    t = f" {_clean(text)} "
    best = None
    # prefer the row's own city, but fall back to every city (city tags are sometimes wrong)
    order = ([city] if city else []) + [c for c in AREAS if c != city]
    for c in order:
        for key, display in AREAS.get(c, {}).items():
            if f" {key} " in t and (best is None or len(key) > len(best[0])):
                best = (key, display)
    return best[1] if best else None


def _tidy(name: str) -> str | None:
    name = unicodedata.normalize("NFKC", name)  # 𝖬𝖾𝗀𝖺𝗉𝗈𝗅𝗂𝗌 -> Megapolis
    name = " ".join(name.split()).strip(" -.,&'")
    if not name or len(name) < 4 or len(name) > 60:
        return None
    if not re.fullmatch(r"[A-Za-z0-9 &.'\-]+", name):
        return None  # emoji, markdown, Devanagari addresses are not project names
    if name.lower() in STOP or RX_JUNK.search(name) or RX_LANDMARK.search(name):
        return None
    words = name.split()
    if words[0].lower().strip(".") in LEAD_ALWAYS:
        return None
    if words[0].lower().strip(".") in LEAD and not words[0].isupper():
        return None
    # a lowercase trailing "apartment"/"society" is prose, not part of the name
    if len(words) > 1 and words[-1].islower():
        words.pop()
    name = " ".join(words)
    if name.isupper():
        name = name.title()
    return name


def tidy(name: str) -> str | None:
    """Public: clean a candidate building name, or None if it is not one."""
    return _tidy(name)


def looks_like_project(name: str) -> bool:
    """True when a string is a building/society, not an area."""
    if not name:
        return False
    if re.search(rf"\b(?i:{SUFFIX})\b", name):
        return True
    return bool(RX_BUILDER.fullmatch(name.strip()))


def find_project(text: str, city: str | None = None) -> str | None:
    """Building/society name, else None. Area names are never returned here."""
    area = find_area(text, city)

    for m in RX_SUFFIX.finditer(text):
        words = m.group(0).split()
        # "This Syeda Serenity apartment" starts at the article; drop it and keep the name
        while words and words[0].lower() in LEAD and not words[0].isupper():
            words.pop(0)
        cand = _tidy(" ".join(words))
        if cand and cand != area:
            return cand

    m = RX_BUILDER.search(text)
    if m:
        cand = _tidy(m.group(1))
        if cand and cand != area and not find_area(cand, city):
            return cand

    m = RX_PIN.search(text)
    if m:
        cand = _tidy(re.sub(r"^(location|address)\s*:?\s*", "", m.group(1), flags=re.I))
        if cand and cand != area and not find_area(cand, city):
            return cand

    return None


def extract(text: str, city: str | None = None) -> tuple[str | None, str | None]:
    """(locality, project). Either may be None -> shown as "Not mentioned"."""
    return find_area(text, city), find_project(text, city)


def selfcheck() -> None:
    cases = [
        ("2 BHK Semi-Furnished Flat for Rent - Wakad \U0001F4CD Casa Imperia, Wakad",
         "pune", "Wakad", "Casa Imperia"),
        ("Single Occupancy | Hinjewadi Phase 2 | Yashone Eternitee Society",
         "pune", "Hinjewadi", "Yashone Eternitee Society"),
        ("Location: Chinchwad Gaon, Near Lokmanya Hospital oppo Tata Motors",
         "pune", "Chinchwad Gaon", None),
        ("THE CLIFF GARDEN APARTMENTS, Hinjewadi Phase 3", "pune",
         "Hinjewadi", "The Cliff Garden Apartments"),
        ("KOTHRUD Urgent 1 FEMALE vacancy in 2 BHK fully furnished flat",
         "pune", "Kothrud", None),
        ("ETA The Gardens is an apartment located in Majestic, Bangalore",
         "bangalore", "Majestic", "ETA The Gardens"),
        ("2BHK available in Whitefield, rent 28000, no brokerage",
         "bangalore", "Whitefield", None),
        ("PG for boys in Koramangala, 6000 per month", "bangalore", "Koramangala", None),
    ]
    for text, city, area, proj in cases:
        got = extract(text, city)
        assert got == (area, proj), f"{got} != {(area, proj)} for {text!r}"

    # a project name must never be reported as the area
    area, proj = extract("Assetz Sun and Sanctum, Sarjapur Road", "bangalore")
    assert area == "Sarjapur Road" and proj and "Assetz" in proj, (area, proj)
    assert looks_like_project("Munnekollal NO BROKERAGE") is False
    assert looks_like_project("VSR SunLavender") is False
    assert looks_like_project("Leela Heights") is True
    assert extract("nothing useful here", "pune") == (None, None)
    print("selfcheck ok")


if __name__ == "__main__":
    selfcheck()
