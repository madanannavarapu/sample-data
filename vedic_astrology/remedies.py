"""
Remedies Database
=================
Contains planetary remedies based on classical texts.
Includes gemstones, mantras, charities, and rituals.
"""

from typing import Dict, List, Optional
from dataclasses import dataclass, field

from .constants import (
    Planet, Gemstone,
    PLANET_NAMES, PLANET_GEMSTONES, PLANET_MANTRAS, PLANET_DEITIES
)

# --- Universal practice layer (NOT a planetary field) ---
# Source: Patanjali Yoga Sutras, Sadhanapada.
YAMA_NIYAMA: List[str] = [
    "Ahimsa", "Satya", "Asteya", "Brahmacharya", "Aparigraha",
    "Shaucha", "Santosha", "Tapas", "Svadhyaya", "Ishvara Pranidhana",
]

# --- Shared safeguard strings for the remedy data ---
JADI_USAGE = ("Traditional devotional/remedial association; not an instruction "
              "to ingest or self-administer any herb. Some items are toxic if ingested.")
BHASMA_USAGE = ("Devotional/external application only (e.g. forehead application); "
                "not for ingestion or medicinal use.")
RUDRAKSHA_TRADITION = "Modern Jyotisha convention"


def _rudraksha(mukhi: str, planet_name: str) -> Dict[str, str]:
    """Rudraksha entry per the standard 1-14 mukhi modern-Jyotisha grid."""
    return {
        "items": "{} Mukhi Rudraksha".format(mukhi),
        "source": "Shiva Purana (Vidyeshvara Samhita); Rudraksha Jabala Upanishad",
        "tradition": RUDRAKSHA_TRADITION,
        "notes": "The {}-mukhi/{} pairing is a modern Jyotisha convention, not a "
                 "direct Puranic attribution. The Puranas establish Rudraksha's "
                 "sanctity and per-mukhi significance, not the planetary grid.".format(mukhi, planet_name),
    }


@dataclass
class PlanetaryRemedy:
    """Complete remedy information for a planet"""
    planet: Planet
    planet_name: str
    deity: str
    gemstone: Gemstone
    gemstone_details: Dict[str, str]
    mantras: List[str]
    charities: List[str]
    rituals: List[str]
    colors: List[str]
    numbers: List[int]
    days: List[str]
    foods: List[str]
    donations: List[str]
    fasting_days: List[str]
    temples: List[str]
    plants: List[str]
    metals: List[str]
    # --- Additional remedy categories (all uniform {items, source, optional metadata}) ---
    havan: Dict[str, str]
    jadi: Dict[str, str]
    seva: Dict[str, str]
    mudras: Dict[str, str]
    asanas: Dict[str, str]
    yantras: Dict[str, str]
    bhasma: Dict[str, str]
    snan: Dict[str, str]
    rudraksha: Dict[str, str]


class RemediesDatabase:
    """
    Database of planetary remedies based on classical Vedic texts.
    
    Sources:
    - Brihat Parashara Hora Shastra (BPHS)
    - Uttara Kalamrita
    - Jataka Parijata
    - Various Puranas
    """
    
    def __init__(self):
        """Initialize the remedies database"""
        self.remedies = self._build_remedies_database()
    
    def _build_remedies_database(self) -> Dict[Planet, PlanetaryRemedy]:
        """Build the complete remedies database"""
        remedies = {}
        
        # SUN (Surya) Remedies
        remedies[Planet.SUN] = PlanetaryRemedy(
            planet=Planet.SUN,
            planet_name="Sun (Surya)",
            deity="Lord Surya, Lord Brahma",
            gemstone=Gemstone.RUBY,
            gemstone_details={
                "name": "Ruby (Manikya)",
                "weight": "3-5 carats minimum",
                "metal": "Gold",
                "finger": "Ring finger (right hand)",
                "day": "Sunday",
                "time": "Sunrise",
                "mantra": "Om Hram Hreem Hraum Sah Suryaya Namaha",
            },
            mantras=[
                "Om Hram Hreem Hraum Sah Suryaya Namaha",
                "Om Suryaya Namaha",
                "Aditya Hridayam",
                "Surya Ashtakam",
                "Om Japakusuma Sankasham (Navagraha-stotra v.1)",
            ],
            charities=[
                "Donate wheat",
                "Donate red cloth",
                "Donate copper items",
                "Donate jaggery",
                "Help the needy on Sundays",
            ],
            rituals=[
                "Offer water to rising Sun (Arghya)",
                "Surya Namaskar (Sun Salutations)",
                "Light sesame oil lamp facing East",
                "Worship with red flowers",
                "Chant mantras at sunrise",
            ],
            colors=["Red", "Orange", "Golden"],
            numbers=[1, 10, 19],
            days=["Sunday"],
            foods=["Wheat", "Jaggery", "Red lentils", "Pomegranate"],
            donations=["Wheat", "Copper", "Red cloth", "Jaggery", "Gold"],
            fasting_days=["Sunday", "Sankranti days"],
            temples=[
                "Surya temples",
                "Konark Sun Temple",
                "Modhera Sun Temple",
            ],
            plants=["Sunflower", "Lotus", "Red sandalwood"],
            metals=["Gold", "Copper"],
            havan={
                "items": "Aditya Homa on Sunday at sunrise - 108 ghee ahutis with kusha grass, red sandalwood; copper vessel",
                "source": "Graha Shanti paddhati tradition; Muhurta Chintamani; Agni Purana",
            },
            jadi={
                "items": "Khus (vetiver) root; Rakta Chandana (red sandalwood)",
                "source": "Charaka Samhita; Sushruta Samhita; Bhavaprakasha Nighantu; Garuda Purana",
                "usage": JADI_USAGE,
            },
            seva={
                "items": "Offer water to the thirsty at sunrise; serve the elderly; help those in authority with humility",
                "source": "Bhagavad Gita - Karma Yoga; established daan/seva tradition",
            },
            mudras={
                "items": "Surya Mudra (ring finger tip at thumb base)",
                "source": "practice: Hatha Yoga Pradipika / Gheranda Samhita (classical mudrās are whole-body); per-planet finger-seal assignment: modern Jyotisha convention, not attested in those texts",
            },
            asanas={
                "items": "Surya Namaskar (Sun Salutation); Padmasana; Tadasana",
                "source": "practice: Hatha Yoga Pradipika / Gheranda Samhita; per-planet āsana assignment: modern Jyotisha convention, not attested in those texts",
            },
            yantras={
                "items": "Surya Yantra - of gold or copper, placed facing East",
                "source": "Narada Pancharatra; Sharda Tilaka Tantra; Tantrasara - general household yantra tradition",
            },
            bhasma={
                "items": "Vibhuti (sacred ash) applied traditionally on the forehead - on Sundays",
                "source": "Shiva Purana; Agni Purana - vibhuti tradition",
                "usage": BHASMA_USAGE,
            },
            snan={
                "items": "Morning bath before sunrise; Arghya - offering water to the rising Sun",
                "source": "Dharma Shastra / Grihya Sutras - snana vidhi; Charaka Samhita - dinacharya",
            },
            rudraksha=_rudraksha("1", "Sun"),
        )
        
        # MOON (Chandra) Remedies
        remedies[Planet.MOON] = PlanetaryRemedy(
            planet=Planet.MOON,
            planet_name="Moon (Chandra)",
            deity="Lord Shiva, Goddess Parvati",
            gemstone=Gemstone.PEARL,
            gemstone_details={
                "name": "Pearl (Moti)",
                "weight": "4-6 carats minimum",
                "metal": "Silver",
                "finger": "Little finger (right hand)",
                "day": "Monday",
                "time": "Night",
                "mantra": (
                    "Om Shram Shreem Shraum Sah Chandramase Namaha (Vedic-dative paddhati) / "
                    "Om Shram Shreem Shraum Sah Chandraya Namaha (Purohit Darpan paddhati)"
                ),
            },
            mantras=[
                "Om Shram Shreem Shraum Sah Chandramase Namaha (Vedic-dative paddhati)",
                "Om Shram Shreem Shraum Sah Chandraya Namaha (Purohit Darpan paddhati)",
                "Om Chandraya Namaha",
                "Shiva Chalisa",
                "Chandra Stotram",
                "Dadhi Shankha Tusharabham (Navagraha-stotra v.2)",
            ],
            charities=[
                "Donate rice",
                "Donate white cloth",
                "Donate silver items",
                "Donate milk",
                "Help the needy on Mondays",
            ],
            rituals=[
                "Worship Lord Shiva",
                "Offer milk to Shiva Lingam",
                "Light ghee lamp at night",
                "Chant mantras on Mondays",
                "Meditate under Moonlight",
            ],
            colors=["White", "Silver", "Cream"],
            numbers=[2, 11, 20],
            days=["Monday"],
            foods=["Rice", "Milk", "White sweets", "Coconut"],
            donations=["Rice", "Silver", "White cloth", "Milk"],
            fasting_days=["Monday", "Purnima"],
            temples=[
                "Shiva temples",
                "Chandra temples",
            ],
            plants=["Jasmine", "White lotus", "White sandalwood"],
            metals=["Silver", "White metals"],
            havan={
                "items": "Chandra Homa on Monday night or Purnima - ghee, white rice, milk, white flowers; silver vessel",
                "source": "Graha Shanti paddhati tradition; Muhurta Chintamani; Agni Purana",
            },
            jadi={
                "items": "Brahmi (Bacopa monnieri); Shankhapushpi; Shweta Chandana (white sandalwood)",
                "source": "Charaka Samhita; Sushruta Samhita; Bhavaprakasha Nighantu; Garuda Purana",
                "usage": JADI_USAGE,
            },
            seva={
                "items": "Feed the hungry; serve milk to children; comfort the distressed on Mondays",
                "source": "Bhagavad Gita - Karma Yoga; established daan/seva tradition",
            },
            mudras={
                "items": "Chandra Mudra (index and thumb tips joined, palms up)",
                "source": "practice: Hatha Yoga Pradipika / Gheranda Samhita (classical mudrās are whole-body); per-planet finger-seal assignment: modern Jyotisha convention, not attested in those texts",
            },
            asanas={
                "items": "Shashankasana (Moon pose); Vajrasana; Balasana",
                "source": "practice: Hatha Yoga Pradipika / Gheranda Samhita; per-planet āsana assignment: modern Jyotisha convention, not attested in those texts",
            },
            yantras={
                "items": "Chandra Yantra - of silver, placed facing North-West",
                "source": "Narada Pancharatra; Sharda Tilaka Tantra; Tantrasara - general household yantra tradition",
            },
            bhasma={
                "items": "Vibhuti (sacred ash) applied traditionally on the forehead - Mondays, in Shiva worship",
                "source": "Shiva Purana; Agni Purana - vibhuti tradition",
                "usage": BHASMA_USAGE,
            },
            snan={
                "items": "Cooling bath with sandalwood paste on Monday nights; bathing in moonlight (traditionally Chandrodaya snana)",
                "source": "Dharma Shastra / Grihya Sutras - snana vidhi; Charaka Samhita - dinacharya",
            },
            rudraksha=_rudraksha("2", "Moon"),
        )
        
        # MARS (Mangal) Remedies
        remedies[Planet.MARS] = PlanetaryRemedy(
            planet=Planet.MARS,
            planet_name="Mars (Mangal)",
            deity="Lord Kartikeya, Lord Hanuman",
            gemstone=Gemstone.RED_CORAL,
            gemstone_details={
                "name": "Red Coral (Moonga)",
                "weight": "4-6 carats minimum",
                "metal": "Gold or Copper",
                "finger": "Ring finger (right hand)",
                "day": "Tuesday",
                "time": "Morning",
                "mantra": (
                    "Om Kram Kreem Kraum Sah Bhaumaya Namaha (Purohit Darpan / tantric triad) / "
                    "Om Kling Kling Kling Sauh Mangalaya Namaha (kāma-bīja tantric variant)"
                ),
            },
            mantras=[
                "Om Kram Kreem Kraum Sah Bhaumaya Namaha (Purohit Darpan / tantric triad)",
                "Om Kling Kling Kling Sauh Mangalaya Namaha (kāma-bīja tantric variant)",
                "Om Mangalaya Namaha",
                "Hanuman Chalisa",
                "Mangal Stotram",
                "Subramanya Bhujangam",
            ],
            charities=[
                "Donate red lentils (masoor dal)",
                "Donate red cloth",
                "Donate copper items",
                "Donate sweets on Tuesdays",
                "Help soldiers or police",
            ],
            rituals=[
                "Worship Lord Hanuman",
                "Read Hanuman Chalisa",
                "Light sesame oil lamp on Tuesdays",
                "Offer red flowers to Hanuman",
                "Visit Hanuman temple on Tuesdays",
            ],
            colors=["Red", "Coral", "Orange"],
            numbers=[3, 12, 21],
            days=["Tuesday"],
            foods=["Red lentils", "Ginger", "Red sweets", "Garlic"],
            donations=["Red lentils", "Copper", "Red cloth", "Sweets"],
            fasting_days=["Tuesday", "Mangalvar"],
            temples=[
                "Hanuman temples",
                "Murugan temples",
                "Subramanya temples",
            ],
            plants=["Red lotus", "Tulsi", "Banyan tree"],
            metals=["Copper", "Iron"],
            havan={
                "items": "Mangal Homa on Tuesday - red sandalwood, red flowers, jaggery, red cloth; 108 ahutis",
                "source": "Graha Shanti paddhati tradition; Muhurta Chintamani; Agni Purana",
            },
            jadi={
                "items": "Amla (amalaki); Rakta Chandana (red sandalwood)",
                "source": "Charaka Samhita; Sushruta Samhita; Bhavaprakasha Nighantu; Garuda Purana",
                "usage": JADI_USAGE,
            },
            seva={
                "items": "Serve soldiers, police and security personnel; donate blood; protect the vulnerable",
                "source": "Bhagavad Gita - Karma Yoga; established daan/seva tradition",
            },
            mudras={
                "items": "Linga Mudra (thumbs interlocked, right thumb upright)",
                "source": "practice: Hatha Yoga Pradipika / Gheranda Samhita (classical mudrās are whole-body); per-planet finger-seal assignment: modern Jyotisha convention, not attested in those texts",
            },
            asanas={
                "items": "Virabhadrasana (Warrior pose); Bhujangasana",
                "source": "practice: Hatha Yoga Pradipika / Gheranda Samhita; per-planet āsana assignment: modern Jyotisha convention, not attested in those texts",
            },
            yantras={
                "items": "Mangal Yantra - of copper, placed facing South",
                "source": "Narada Pancharatra; Sharda Tilaka Tantra; Tantrasara - general household yantra tradition",
            },
            bhasma={
                "items": "Vibhuti (sacred ash) applied traditionally on the forehead - on Tuesdays",
                "source": "Shiva Purana; Agni Purana - vibhuti tradition",
                "usage": BHASMA_USAGE,
            },
            snan={
                "items": "Bath with red sandalwood paste on Tuesday mornings",
                "source": "Dharma Shastra / Grihya Sutras - snana vidhi; Charaka Samhita - dinacharya",
            },
            rudraksha=_rudraksha("3", "Mars"),
        )
        
        # MERCURY (Budha) Remedies
        remedies[Planet.MERCURY] = PlanetaryRemedy(
            planet=Planet.MERCURY,
            planet_name="Mercury (Budha)",
            deity="Lord Vishnu, Lord Krishna",
            gemstone=Gemstone.EMERALD,
            gemstone_details={
                "name": "Emerald (Panna)",
                "weight": "2-4 carats minimum",
                "metal": "Gold",
                "finger": "Little finger (right hand)",
                "day": "Wednesday",
                "time": "Morning",
                "mantra": "Om Bram Breem Broum Sah Budhaya Namaha",
            },
            mantras=[
                "Om Bram Breem Broum Sah Budhaya Namaha",
                "Om Budhaya Namaha",
                "Vishnu Sahasranama",
                "Krishna Ashtakam",
                "Dasha-avatar Stotram",
            ],
            charities=[
                "Donate green moong dal",
                "Donate green cloth",
                "Donate books",
                "Donate green sweets",
                "Help students",
            ],
            rituals=[
                "Worship Lord Vishnu",
                "Read Vishnu Sahasranama",
                "Light green ghee lamp on Wednesdays",
                "Offer green grass to cows",
                "Chant mantras on Wednesdays",
            ],
            colors=["Green", "Emerald", "Light Green"],
            numbers=[5, 14, 23],
            days=["Wednesday"],
            foods=["Green moong dal", "Green vegetables", "Green sweets"],
            donations=["Green moong dal", "Emerald", "Green cloth", "Books"],
            fasting_days=["Wednesday"],
            temples=[
                "Vishnu temples",
                "Krishna temples",
            ],
            plants=["Tulsi", "Green plants", "Basil"],
            metals=["Gold", "Electrum"],
            havan={
                "items": "Budha Homa on Wednesday - green moong dal, green flowers, tulsi leaves, ghee",
                "source": "Graha Shanti paddhati tradition; Muhurta Chintamani; Agni Purana",
            },
            jadi={
                "items": "Brahmi (Bacopa monnieri); Tulsi (as sacred offering)",
                "source": "Charaka Samhita; Sushruta Samhita; Bhavaprakasha Nighantu; Garuda Purana",
                "usage": JADI_USAGE,
            },
            seva={
                "items": "Teach or mentor students; donate books; guide traders with honest counsel",
                "source": "Bhagavad Gita - Karma Yoga; established daan/seva tradition",
            },
            mudras={
                "items": "Gyan Mudra (thumb and index tips joined)",
                "source": "practice: Hatha Yoga Pradipika / Gheranda Samhita (classical mudrās are whole-body); per-planet finger-seal assignment: modern Jyotisha convention, not attested in those texts",
            },
            asanas={
                "items": "Vrikshasana (Tree pose); Matsyasana",
                "source": "practice: Hatha Yoga Pradipika / Gheranda Samhita; per-planet āsana assignment: modern Jyotisha convention, not attested in those texts",
            },
            yantras={
                "items": "Budha Yantra - of gold or panchaloha, placed facing North",
                "source": "Narada Pancharatra; Sharda Tilaka Tantra; Tantrasara - general household yantra tradition",
            },
            bhasma={
                "items": "Vibhuti (sacred ash) applied traditionally on the forehead - on Wednesdays",
                "source": "Shiva Purana; Agni Purana - vibhuti tradition",
                "usage": BHASMA_USAGE,
            },
            snan={
                "items": "Bath before sunrise on Wednesdays - water infused with tulsi",
                "source": "Dharma Shastra / Grihya Sutras - snana vidhi; Charaka Samhita - dinacharya",
            },
            rudraksha=_rudraksha("4", "Mercury"),
        )
        
        # JUPITER (Guru) Remedies
        remedies[Planet.JUPITER] = PlanetaryRemedy(
            planet=Planet.JUPITER,
            planet_name="Jupiter (Guru/Brihaspati)",
            deity="Guru Brihaspati, Lord Vishnu",
            gemstone=Gemstone.YELLOW_SAPPHIRE,
            gemstone_details={
                "name": "Yellow Sapphire (Pukhraj)",
                "weight": "4-6 carats minimum",
                "metal": "Gold",
                "finger": "Index finger (right hand)",
                "day": "Thursday",
                "time": "Morning",
                "mantra": "Om Gram Greem Groum Sah Guruve Namaha",
            },
            mantras=[
                "Om Gram Greem Groum Sah Guruve Namaha",
                "Om Guruve Namaha",
                "Guru Stotram",
                "Vishnu Sahasranama",
                "Brihaspati Stotram",
            ],
            charities=[
                "Donate yellow lentils (chana dal)",
                "Donate yellow cloth",
                "Donate gold items",
                "Donate books to students",
                "Help teachers and priests",
            ],
            rituals=[
                "Worship Lord Vishnu",
                "Read Vishnu Sahasranama",
                "Light ghee lamp on Thursdays",
                "Offer yellow sweets",
                "Visit Vishnu temples on Thursdays",
            ],
            colors=["Yellow", "Golden", "Saffron"],
            numbers=[3, 12, 21, 30],
            days=["Thursday"],
            foods=["Yellow lentils", "Banana", "Yellow sweets", "Turmeric"],
            donations=["Yellow lentils", "Gold", "Yellow cloth", "Books"],
            fasting_days=["Thursday", "Ekadashi"],
            temples=[
                "Vishnu temples",
                "Tirupati Balaji",
            ],
            plants=["Banana tree", "Peepal tree", "Yellow flowers"],
            metals=["Gold", "Electrum"],
            havan={
                "items": "Guru Homa on Thursday - yellow flowers, chana dal, turmeric, ghee; gold-coloured items",
                "source": "Graha Shanti paddhati tradition; Muhurta Chintamani; Agni Purana",
            },
            jadi={
                "items": "Ashwagandha root; Peepal bark (sacred to Guru); yellow sandalwood",
                "source": "Charaka Samhita; Sushruta Samhita; Bhavaprakasha Nighantu; Garuda Purana",
                "usage": JADI_USAGE,
            },
            seva={
                "items": "Serve teachers and priests; sponsor education; guide the young",
                "source": "Bhagavad Gita - Karma Yoga; established daan/seva tradition",
            },
            mudras={
                "items": "Vayu Mudra (index finger folded to thumb base)",
                "source": "practice: Hatha Yoga Pradipika / Gheranda Samhita (classical mudrās are whole-body); per-planet finger-seal assignment: modern Jyotisha convention, not attested in those texts",
            },
            asanas={
                "items": "Vajrasana; Padmasana",
                "source": "practice: Hatha Yoga Pradipika / Gheranda Samhita; per-planet āsana assignment: modern Jyotisha convention, not attested in those texts",
            },
            yantras={
                "items": "Guru (Brihaspati) Yantra - of gold, placed facing East",
                "source": "Narada Pancharatra; Sharda Tilaka Tantra; Tantrasara - general household yantra tradition",
            },
            bhasma={
                "items": "Bhasma of havan samagri (yagna ash) applied traditionally - on Thursdays",
                "source": "Shiva Purana; Agni Purana - vibhuti tradition",
                "usage": BHASMA_USAGE,
            },
            snan={
                "items": "Abhyanga snana - warm-oil massage before bath on Thursdays (per Charaka dinacharya)",
                "source": "Dharma Shastra / Grihya Sutras - snana vidhi; Charaka Samhita - dinacharya",
            },
            rudraksha=_rudraksha("5", "Jupiter"),
        )
        
        # VENUS (Shukra) Remedies
        remedies[Planet.VENUS] = PlanetaryRemedy(
            planet=Planet.VENUS,
            planet_name="Venus (Shukra)",
            deity="Goddess Lakshmi, Lord Shiva",
            gemstone=Gemstone.DIAMOND,
            gemstone_details={
                "name": "Diamond (Heera)",
                "weight": "1-2 carats minimum",
                "metal": "Platinum or Silver",
                "finger": "Middle finger (right hand)",
                "day": "Friday",
                "time": "Evening",
                "mantra": "Om Dram Dreem Droum Sah Shukraya Namaha",
            },
            mantras=[
                "Om Dram Dreem Droum Sah Shukraya Namaha",
                "Om Shukraya Namaha",
                "Lakshmi Stotram",
                "Sri Sukta",
                "Mahalakshmi Ashtakam",
            ],
            charities=[
                "Donate white sweets",
                "Donate white cloth",
                "Donate silver items",
                "Donate perfumes",
                "Help women in need",
            ],
            rituals=[
                "Worship Goddess Lakshmi",
                "Light ghee lamp on Fridays",
                "Offer white flowers to Lakshmi",
                "Chant Sri Sukta",
                "Keep Friday fasts",
            ],
            colors=["White", "Silver", "Pink", "Light Blue"],
            numbers=[6, 15, 24],
            days=["Friday"],
            foods=["White sweets", "Sugar", "Milk", "Ghee"],
            donations=["White sweets", "Silver", "White cloth", "Perfumes"],
            fasting_days=["Friday", "Shukravar"],
            temples=[
                "Lakshmi temples",
                "Shiva temples",
            ],
            plants=["White lotus", "Jasmine", "White flowers"],
            metals=["Silver", "Platinum"],
            havan={
                "items": "Shukra Homa on Friday - white sweets, white flowers, ghee; silver vessel",
                "source": "Graha Shanti paddhati tradition; Muhurta Chintamani; Agni Purana",
            },
            jadi={
                "items": "Shweta Chandana (white sandalwood); rose and jasmine (as devotional offerings)",
                "source": "Charaka Samhita; Sushruta Samhita; Bhavaprakasha Nighantu; Garuda Purana",
                "usage": JADI_USAGE,
            },
            seva={
                "items": "Serve women in need; beautify temples; hospitality to guests",
                "source": "Bhagavad Gita - Karma Yoga; established daan/seva tradition",
            },
            mudras={
                "items": "Matangi Mudra (palms together, ring and little fingers interlaced) - traditional Venus association",
                "source": "practice: Hatha Yoga Pradipika / Gheranda Samhita (classical mudrās are whole-body); per-planet finger-seal assignment: modern Jyotisha convention, not attested in those texts",
            },
            asanas={
                "items": "Ushtrasana (Camel pose); Sukhasana with slow breathing",
                "source": "practice: Hatha Yoga Pradipika / Gheranda Samhita; per-planet āsana assignment: modern Jyotisha convention, not attested in those texts",
            },
            yantras={
                "items": "Sri Yantra or Shukra Yantra - of silver, placed facing South-East",
                "source": "Narada Pancharatra; Sharda Tilaka Tantra; Tantrasara - general household yantra tradition",
            },
            bhasma={
                "items": "Vibhuti (sacred ash) applied traditionally on the forehead - on Fridays",
                "source": "Shiva Purana; Agni Purana - vibhuti tradition",
                "usage": BHASMA_USAGE,
            },
            snan={
                "items": "Fragrant bath with sandalwood on Fridays",
                "source": "Dharma Shastra / Grihya Sutras - snana vidhi; Charaka Samhita - dinacharya",
            },
            rudraksha=_rudraksha("6", "Venus"),
        )
        
        # SATURN (Shani) Remedies
        remedies[Planet.SATURN] = PlanetaryRemedy(
            planet=Planet.SATURN,
            planet_name="Saturn (Shani)",
            deity="Lord Yama, Lord Hanuman",
            gemstone=Gemstone.BLUE_SAPPHIRE,
            gemstone_details={
                "name": "Blue Sapphire (Neelam)",
                "weight": "4-6 carats minimum",
                "metal": "Silver or Panchaloha",
                "finger": "Middle finger (right hand)",
                "day": "Saturday",
                "time": "Evening",
                "mantra": "Om Pram Preem Proum Sah Shanaishcharaya Namaha",
            },
            mantras=[
                "Om Pram Preem Proum Sah Shanaishcharaya Namaha",
                "Om Shanaye Namaha",
                "Shani Stotram",
                "Hanuman Chalisa",
                "Shani Ashtakam",
            ],
            charities=[
                "Donate black sesame seeds",
                "Donate black cloth",
                "Donate iron items",
                "Donate mustard oil",
                "Help the disabled and elderly",
            ],
            rituals=[
                "Worship Lord Hanuman",
                "Light mustard oil lamp on Saturdays",
                "Offer black sesame to Shani temple",
                "Chant Hanuman Chalisa",
                "Visit Shani temples on Saturdays",
            ],
            colors=["Black", "Dark Blue", "Purple"],
            numbers=[8, 17, 26],
            days=["Saturday"],
            foods=["Black sesame", "Mustard oil", "Black lentils"],
            donations=["Black sesame", "Iron", "Black cloth", "Mustard oil"],
            fasting_days=["Saturday", "Shanivar"],
            temples=[
                "Shani temples",
                "Hanuman temples",
            ],
            plants=["Peepal tree", "Mustard plant", "Banyan tree"],
            metals=["Iron", "Lead"],
            havan={
                "items": "Shani Shanti Homa on Saturday - black sesame seeds, mustard oil, iron items, black cloth",
                "source": "Graha Shanti paddhati tradition; Muhurta Chintamani; Agni Purana",
            },
            jadi={
                "items": "Shami plant (Prosopis cineraria) - sacred to Shani; Bael (as Shiva-related offering)",
                "source": "Charaka Samhita; Sushruta Samhita; Bhavaprakasha Nighantu; Garuda Purana",
                "usage": JADI_USAGE,
            },
            seva={
                "items": "Serve the elderly, disabled and laborers; work without expectation of reward (karma yoga)",
                "source": "Bhagavad Gita - Karma Yoga; established daan/seva tradition",
            },
            mudras={
                "items": "Shunya Mudra (middle finger folded to thumb base)",
                "source": "practice: Hatha Yoga Pradipika / Gheranda Samhita (classical mudrās are whole-body); per-planet finger-seal assignment: modern Jyotisha convention, not attested in those texts",
            },
            asanas={
                "items": "Shashankasana; Siddhasana; Shavasana",
                "source": "practice: Hatha Yoga Pradipika / Gheranda Samhita; per-planet āsana assignment: modern Jyotisha convention, not attested in those texts",
            },
            yantras={
                "items": "Shani Yantra - of iron or steel, placed facing West",
                "source": "Narada Pancharatra; Sharda Tilaka Tantra; Tantrasara - general household yantra tradition",
            },
            bhasma={
                "items": "Vibhuti (sacred ash) applied traditionally on the forehead - on Saturdays",
                "source": "Shiva Purana; Agni Purana - vibhuti tradition",
                "usage": BHASMA_USAGE,
            },
            snan={
                "items": "Taila snana - sesame-oil bath before sunrise on Saturdays (traditional Shani bathing rite)",
                "source": "Dharma Shastra / Grihya Sutras - snana vidhi; Charaka Samhita - dinacharya",
            },
            rudraksha=_rudraksha("7", "Saturn"),
        )
        
        # RAHU Remedies
        remedies[Planet.RAHU] = PlanetaryRemedy(
            planet=Planet.RAHU,
            planet_name="Rahu (North Node)",
            deity="Goddess Durga, Lord Shiva",
            gemstone=Gemstone.HESSONITE,
            gemstone_details={
                "name": "Hessonite (Gomed)",
                "weight": "4-6 carats minimum",
                "metal": "Silver or Panchaloha",
                "finger": "Middle finger (right hand)",
                "day": "Saturday",
                "time": "Night",
                "mantra": (
                    "Om Bhram Bhreem Bhraum Sah Rahave Namaha (Purohit Darpan / tantric triad) / "
                    "Om Raam Rahave Namaha (short compilation form)"
                ),
            },
            mantras=[
                "Om Bhram Bhreem Bhraum Sah Rahave Namaha (Purohit Darpan / tantric triad)",
                "Om Raam Rahave Namaha (short compilation form)",
                "Durga Chalisa",
                "Rahu Stotram",
                "Mahamrityunjaya Mantra",
            ],
            charities=[
                "Donate blue/black cloth",
                "Donate iron items",
                "Donate to charities for leprosy patients",
                "Donate mustard oil",
                "Help the needy anonymously",
            ],
            rituals=[
                "Worship Goddess Durga",
                "Light sesame oil lamp",
                "Offer blue flowers to Durga",
                "Chant Durga Chalisa",
                "Meditate on Saturdays",
            ],
            colors=["Blue", "Black", "Dark Grey"],
            numbers=[4, 13, 22, 31],
            days=["Saturday"],
            foods=["Blueberries", "Eggplant", "Black sesame"],
            donations=["Blue/black cloth", "Iron", "Mustard oil"],
            fasting_days=["Saturday"],
            temples=[
                "Durga temples",
                "Shiva temples",
            ],
            plants=["Blue lotus", "Neem tree", "Basil"],
            metals=["Iron", "Blue metals"],
            havan={
                "items": "Rahu Shanti Homa on Saturday night - neem, black sesame, mustard oil, blue cloth",
                "source": "Graha Shanti paddhati tradition; Muhurta Chintamani; Agni Purana",
            },
            jadi={
                "items": "Neem (nimb) - as protective offering; Datura - offering in traditional worship only (toxic if ingested)",
                "source": "Charaka Samhita; Sushruta Samhita; Bhavaprakasha Nighantu; Garuda Purana",
                "usage": JADI_USAGE,
            },
            seva={
                "items": "Serve the marginalized and ostracized; anonymous charity",
                "source": "Bhagavad Gita - Karma Yoga; established daan/seva tradition",
            },
            mudras={
                "items": "Prithvi Mudra (ring finger tip at thumb base)",
                "source": "practice: Hatha Yoga Pradipika / Gheranda Samhita (classical mudrās are whole-body); per-planet finger-seal assignment: modern Jyotisha convention, not attested in those texts",
            },
            asanas={
                "items": "Sukhasana with Nadi Shodhana breathing; Shavasana",
                "source": "practice: Hatha Yoga Pradipika / Gheranda Samhita; per-planet āsana assignment: modern Jyotisha convention, not attested in those texts",
            },
            yantras={
                "items": "Rahu Yantra - of silver or panchaloha, placed facing South-West",
                "source": "Narada Pancharatra; Sharda Tilaka Tantra; Tantrasara - general household yantra tradition",
            },
            bhasma={
                "items": "Vibhuti (sacred ash) applied traditionally on the forehead - on Saturdays",
                "source": "Shiva Purana; Agni Purana - vibhuti tradition",
                "usage": BHASMA_USAGE,
            },
            snan={
                "items": "Cooling bath with neem-infused water on Saturdays",
                "source": "Dharma Shastra / Grihya Sutras - snana vidhi; Charaka Samhita - dinacharya",
            },
            rudraksha=_rudraksha("8", "Rahu"),
        )
        
        # KETU Remedies
        remedies[Planet.KETU] = PlanetaryRemedy(
            planet=Planet.KETU,
            planet_name="Ketu (South Node)",
            deity="Lord Ganesha, Lord Buddha",
            gemstone=Gemstone.CATS_EYE,
            gemstone_details={
                "name": "Cat's Eye (Lehsunia)",
                "weight": "4-6 carats minimum",
                "metal": "Silver or Panchaloha",
                "finger": "Middle finger (right hand)",
                "day": "Tuesday",
                "time": "Night",
                "mantra": (
                    "Om Sram Sreem Sraum Sah Ketave Namaha (Purohit Darpan / tantric triad) / "
                    "Om Kem Ketave Namaha (short compilation form)"
                ),
            },
            mantras=[
                "Om Sram Sreem Sraum Sah Ketave Namaha (Purohit Darpan / tantric triad)",
                "Om Kem Ketave Namaha (short compilation form)",
                "Ganesh Chalisa",
                "Ketu Stotram",
                "Ganesh Atharvashirsha",
            ],
            charities=[
                "Donate grey cloth",
                "Donate to spiritual organizations",
                "Donate to orphanages",
                "Feed stray animals",
                "Help the mentally challenged",
            ],
            rituals=[
                "Worship Lord Ganesha",
                "Light sandalwood incense",
                "Offer durva grass to Ganesha",
                "Chant Ganesh Chalisa",
                "Meditate regularly",
            ],
            colors=["Grey", "Brown", "Smoky"],
            numbers=[7, 16, 25],
            days=["Tuesday"],
            foods=["Mushrooms", "Eggplant", "Grey sweets"],
            donations=["Grey cloth", "To spiritual causes"],
            fasting_days=["Tuesday"],
            temples=[
                "Ganesha temples",
                "Buddhist temples",
            ],
            plants=["Durva grass", "Banyan tree", "Lotus"],
            metals=["Panchaloha", "Mixed metals"],
            havan={
                "items": "Ketu Shanti Homa on Tuesday night - kusha grass, grey/white cloth, ghee with sesame",
                "source": "Graha Shanti paddhati tradition; Muhurta Chintamani; Agni Purana",
            },
            jadi={
                "items": "Durva grass (sacred to Ganesha); Kusha grass",
                "source": "Charaka Samhita; Sushruta Samhita; Bhavaprakasha Nighantu; Garuda Purana",
                "usage": JADI_USAGE,
            },
            seva={
                "items": "Serve in temples and spiritual institutions; feed stray animals; serve sadhus",
                "source": "Bhagavad Gita - Karma Yoga; established daan/seva tradition",
            },
            mudras={
                "items": "Apan Mudra (thumb, middle and ring tips joined)",
                "source": "practice: Hatha Yoga Pradipika / Gheranda Samhita (classical mudrās are whole-body); per-planet finger-seal assignment: modern Jyotisha convention, not attested in those texts",
            },
            asanas={
                "items": "Viparita Karani (legs-up inversion); Padmasana with meditation",
                "source": "practice: Hatha Yoga Pradipika / Gheranda Samhita; per-planet āsana assignment: modern Jyotisha convention, not attested in those texts",
            },
            yantras={
                "items": "Ketu Yantra - of silver or panchaloha, placed facing South-West",
                "source": "Narada Pancharatra; Sharda Tilaka Tantra; Tantrasara - general household yantra tradition",
            },
            bhasma={
                "items": "Vibhuti (sacred ash) applied traditionally on the forehead - on Tuesdays",
                "source": "Shiva Purana; Agni Purana - vibhuti tradition",
                "usage": BHASMA_USAGE,
            },
            snan={
                "items": "Early-morning bath before sunrise on Tuesdays - herbal cleansing bath",
                "source": "Dharma Shastra / Grihya Sutras - snana vidhi; Charaka Samhita - dinacharya",
            },
            rudraksha=_rudraksha("9", "Ketu"),
        )
        
        return remedies
    
    def get_remedy(self, planet: Planet) -> Optional[PlanetaryRemedy]:
        """
        Get remedies for a specific planet.
        
        Args:
            planet: Planet
            
        Returns:
            PlanetaryRemedy object or None
        """
        return self.remedies.get(planet)
    
    def get_gemstone_remedy(self, planet: Planet) -> Dict[str, str]:
        """
        Get gemstone remedy for a planet.
        
        Args:
            planet: Planet
            
        Returns:
            Dictionary with gemstone details
        """
        remedy = self.remedies.get(planet)
        if remedy:
            return remedy.gemstone_details
        return {}
    
    def get_mantras(self, planet: Planet) -> List[str]:
        """
        Get mantras for a planet.
        
        Args:
            planet: Planet
            
        Returns:
            List of mantras
        """
        remedy = self.remedies.get(planet)
        if remedy:
            return remedy.mantras
        return []
    
    def get_charities(self, planet: Planet) -> List[str]:
        """
        Get charity recommendations for a planet.
        
        Args:
            planet: Planet
            
        Returns:
            List of charities
        """
        remedy = self.remedies.get(planet)
        if remedy:
            return remedy.charities
        return []
    
    def get_rituals(self, planet: Planet) -> List[str]:
        """
        Get ritual recommendations for a planet.
        
        Args:
            planet: Planet
            
        Returns:
            List of rituals
        """
        remedy = self.remedies.get(planet)
        if remedy:
            return remedy.rituals
        return []
    
    def get_weekly_remedies(self, planet: Planet) -> Dict[str, List[str]]:
        """
        Get weekly remedy schedule for a planet.
        
        Args:
            planet: Planet
            
        Returns:
            Dictionary with daily remedies
        """
        remedy = self.remedies.get(planet)
        if not remedy:
            return {}
        
        return {
            "colors": remedy.colors,
            "numbers": [str(n) for n in remedy.numbers],
            "days": remedy.days,
            "foods": remedy.foods,
            "donations": remedy.donations,
        }
    
    def format_remedy_report(self, planet: Planet) -> str:
        """
        Format a complete remedy report for a planet.
        
        Args:
            planet: Planet
            
        Returns:
            Formatted string
        """
        remedy = self.remedies.get(planet)
        if not remedy:
            return f"No remedies found for {PLANET_NAMES[planet][1]}"
        
        lines = []
        lines.append("=" * 60)
        lines.append(f"REMEDIES FOR {remedy.planet_name.upper()}")
        lines.append("=" * 60)
        
        lines.append(f"\nDeity: {remedy.deity}")
        lines.append(f"Day: {', '.join(remedy.days)}")
        lines.append(f"Colors: {', '.join(remedy.colors)}")
        lines.append(f"Numbers: {', '.join([str(n) for n in remedy.numbers])}")
        
        lines.append("\n" + "-" * 40)
        lines.append("GEMSTONE REMEDY:")
        lines.append("-" * 40)
        for key, value in remedy.gemstone_details.items():
            lines.append(f"  {key.title()}: {value}")
        
        lines.append("\n" + "-" * 40)
        lines.append("MANTRAS:")
        lines.append("-" * 40)
        for i, mantra in enumerate(remedy.mantras, 1):
            lines.append(f"  {i}. {mantra}")
        
        lines.append("\n" + "-" * 40)
        lines.append("CHARITIES:")
        lines.append("-" * 40)
        for charity in remedy.charities:
            lines.append(f"  • {charity}")
        
        lines.append("\n" + "-" * 40)
        lines.append("RITUALS:")
        lines.append("-" * 40)
        for ritual in remedy.rituals:
            lines.append(f"  • {ritual}")
        
        lines.append("\n" + "-" * 40)
        lines.append("FOODS:")
        lines.append("-" * 40)
        for food in remedy.foods:
            lines.append(f"  • {food}")
        
        lines.append("\n" + "-" * 40)
        lines.append("DONATIONS:")
        lines.append("-" * 40)
        for donation in remedy.donations:
            lines.append(f"  • {donation}")
        
        lines.append("\n" + "-" * 40)
        lines.append("TEMPLES:")
        lines.append("-" * 40)
        for temple in remedy.temples:
            lines.append(f"  • {temple}")
        
        for field, label in [
            ("havan", "HAVAN / HOMA"),
            ("jadi", "JADI (PLANT ROOTS)"),
            ("seva", "SEVA (SERVICE)"),
            ("mudras", "MUDRAS"),
            ("asanas", "ASANAS (YOGA)"),
            ("yantras", "YANTRAS"),
            ("bhasma", "BHASMA"),
            ("snan", "SNAN (BATH)"),
            ("rudraksha", "RUDRAKSHA"),
        ]:
            entry = getattr(remedy, field)
            if not entry:
                continue
            lines.append("\n" + "-" * 40)
            lines.append(f"{label}:")
            lines.append("-" * 40)
            lines.append(f"  {entry.get('items', '')}")
            if entry.get("usage"):
                lines.append(f"  Usage: {entry['usage']}")
            if entry.get("tradition"):
                lines.append(f"  Tradition: {entry['tradition']}")
            if entry.get("notes"):
                lines.append(f"  Note: {entry['notes']}")
            lines.append(f"  Source: {entry.get('source', '')}")
        
        lines.append("\n" + "=" * 60)
        lines.append("UNIVERSAL PRACTICES (YAMA / NIYAMA):")
        lines.append("-" * 40)
        lines.append("  " + "; ".join(YAMA_NIYAMA))
        lines.append("  Source: Patanjali Yoga Sutras, Sadhanapada.")
        lines.append("=" * 60)
        
        return "\n".join(lines)
    
    def get_all_remedies_summary(self) -> str:
        """
        Get a summary of all planetary remedies.
        
        Returns:
            Formatted string with all remedies
        """
        lines = []
        lines.append("=" * 60)
        lines.append("COMPLETE PLANETARY REMEDIES GUIDE")
        lines.append("=" * 60)
        
        for planet in [Planet.SUN, Planet.MOON, Planet.MARS, Planet.MERCURY,
                       Planet.JUPITER, Planet.VENUS, Planet.SATURN, 
                       Planet.RAHU, Planet.KETU]:
            remedy = self.remedies.get(planet)
            if remedy:
                lines.append(f"\n{remedy.planet_name}")
                lines.append(f"  Day: {', '.join(remedy.days)}")
                lines.append(f"  Gemstone: {remedy.gemstone_details.get('name', 'N/A')}")
                lines.append(f"  Primary Mantra: {remedy.mantras[0] if remedy.mantras else 'N/A'}")
                lines.append(f"  Primary Charity: {remedy.charities[0] if remedy.charities else 'N/A'}")
        
        lines.append("\n" + "=" * 60)
        
        return "\n".join(lines)