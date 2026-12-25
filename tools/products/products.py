"""Every product in the store. Read by labels.py, models.py (Blender) and make_data.py."""

# id, name, brand, category, shelf, shape, (w, h, d) m, price $, kg, colour, accent, per box, use, fragile, popularity, blurb
P = """
chips_salt|Salted Chips|CRAGG'S|food|dry|bag|.17,.24,.08|3|.15|#d8a21c|#8c1c13|12|eat|0|1.6|Ridge cut. Mostly air.
chips_chili|Chili Chips|CRAGG'S|food|dry|bag|.17,.24,.08|3|.15|#a81e17|#f2b632|12|eat|0|1.3|Hot enough to keep you awake.
pretzels|Pretzels|TWISTLE|food|dry|bag|.16,.22,.07|3|.18|#7a4a22|#f0dfb4|12|eat|0|.8|Salted knots.
popcorn|Popcorn|MOVIE NITE|food|dry|bag|.18,.25,.09|2|.1|#c8202a|#f4eedd|12|eat|0|.9|Butter flavour. No butter.
nuts|Roast Nuts|GROVE|food|dry|bag|.12,.17,.05|4|.2|#4a6b2a|#e8d29a|14|eat|0|.7|Cashew and almond.
biscuits|Biscuits|MORNLEY|food|dry|box|.2,.07,.07|2|.25|#1f4f8f|#f3e3b0|16|eat|0|1.0|Plain. Reliable.
cookies|Choc Cookies|MORNLEY|food|dry|box|.19,.14,.06|4|.3|#5b2f1c|#f0c060|12|eat|0|1.1|Fourteen in a tray.
crackers|Snack Crackers|SALTINE CO|food|dry|box|.14,.2,.06|3|.2|#d9641e|#fbf0d0|12|eat|0|.7|For soup you do not have.
cereal|Corn Cereal|SUNNY PINE|food|dry|box|.2,.29,.07|5|.4|#e8b51e|#1e5a3c|8|eat|0|.6|Free ring inside. Nobody claims the ring.
noodles|Cup Noodles|TOKI|food|dry|cup|.1,.11,.1|2|.1|#e9e2d2|#c4261d|16|eat|0|1.3|Hot water at the coffee bar.
bread|Sliced Bread|MILLSTONE|food|dry|loaf|.12,.13,.27|3|.5|#e6d3a8|#7a3b16|8|eat|0|.8|Baked this week, probably.
tissues|Tissue Box|CLOUDLEAF|general|dry|box|.22,.1,.12|2|.2|#8fc3d6|#ffffff|10|clean|0|.6|Two ply.
paper_towel|Paper Towels|CLOUDLEAF|general|dry|roll|.12,.24,.12|3|.25|#f2f2ee|#2f7f9f|9|clean|0|.6|Soaks up anything. Anything.
batteries|AA Batteries|VOLTRA|general|dry|card|.1,.14,.025|6|.1|#1b1b1d|#e07a18|20|battery|0|.8|Fits your flashlight.
flashlight|Flashlight|VOLTRA|general|dry|torch|.05,.19,.05|12|.3|#c22a1e|#1b1b1d|10|battery|0|.4|Batteries included, for once.
soap|Bar Soap|IVERNE|general|dry|box|.1,.06,.04|2|.12|#f0ece0|#4f8f6b|20|none|0|.5|Unscented.
sanitizer|Hand Sanitizer|IVERNE|general|dry|pump|.07,.17,.05|4|.25|#9fd8e8|#1f6f8f|12|clean|0|.6|Kills 99.9 percent.
toothpaste|Toothpaste|BRYTE|general|dry|box|.19,.045,.045|3|.15|#f4f6f8|#1e63b8|18|none|0|.5|Cool mint.
toothbrush|Toothbrush|BRYTE|general|dry|card|.07,.21,.02|2|.03|#e6f0f8|#1ea07a|20|none|0|.4|Medium bristle.
charger|Phone Charger|LINKUP|general|dry|card|.12,.17,.04|15|.12|#f0f2f4|#5a2f9a|12|none|0|.8|Works until it matters.
cups|Paper Cups|SAEBYEOK|general|dry|cupstack|.09,.24,.09|3|.12|#f3efe4|#0f6f66|12|none|0|.4|Sleeve of twenty.
cleaner|Surface Cleaner|SPARKLE|general|dry|spray|.1,.27,.06|5|.6|#2f7fd0|#f4e23a|10|clean|0|.5|Lifts stains. Most stains.
notebook|Notebook|PAGEWAY|general|dry|book|.15,.21,.015|3|.2|#1f3a5a|#d8d2c0|18|none|0|.4|Ruled, eighty pages.
pens|Ballpoint Pens|PAGEWAY|general|dry|card|.08,.18,.02|2|.05|#f4f4f0|#1c3f9a|20|none|0|.4|Three blue.
umbrella|Umbrella|DRIZZLE|general|dry|umbrella|.06,.5,.06|9|.4|#20242c|#8c1c13|8|none|0|.4|Opens indoors too. Do not.
choc_bar|Chocolate Bar|DUSKY|food|candy|bar|.06,.16,.015|2|.05|#4a1d12|#e2b34a|24|energy|0|1.8|Dark. Seventy percent.
energy_bar|Energy Bar|SUMMIT|food|candy|bar|.05,.15,.02|2|.06|#2e6b3e|#f28c1e|24|energy|0|1.2|Oats and stubbornness.
candy|Gummy Candy|WIGGLES|food|candy|bag|.13,.17,.04|2|.1|#e23c7a|#fbe04a|16|eat|0|1.2|Shaped like bears. Allegedly.
mints|Peppermints|FROSTY|food|candy|tin|.07,.02,.055|2|.05|#e8f4f2|#2f8f7a|30|calm|0|1.0|Clears the head.
lighter|Lighter|EMBER|general|candy|lighter|.028,.085,.015|2|.03|#d8322a|#d9dde0|30|none|0|.9|Child resistant.
water|Spring Water|PINE SPRING|drink|cold|bottle|.065,.22,.065|2|.5|#a9d6ee|#1c5fa8|24|calm|0|1.8|From a spring. Ask which one.
cola|Cola|RUSH|drink|cold|can|.066,.125,.066|2|.35|#b3141c|#ffffff|24|energy|0|1.7|Same recipe since 1962.
lemon_soda|Lemon Soda|RUSH|drink|cold|can|.066,.125,.066|2|.35|#e6d21e|#1e7a3a|24|energy|0|1.1|Sharp.
orange_juice|Orange Juice|GROVE|drink|cold|bottle|.075,.21,.075|4|.6|#f08a1c|#2f7a2e|12|calm|1|1.0|With bits.
energy_drink|Energy Drink|NIGHTHAWK|drink|cold|slimcan|.054,.16,.054|3|.27|#101418|#3ce05a|24|energy|0|1.5|For people who should be asleep.
milk|Milk|HILLFOLD|drink|cold|carton|.09,.23,.09|3|1.0|#f4f6f8|#2a5fb0|10|calm|0|.9|Check the date.
coffee_can|Iced Coffee|NIGHTHAWK|drink|cold|slimcan|.054,.145,.054|3|.25|#5a3a22|#e8d2a8|24|energy|0|1.4|Cold. Bitter. Honest.
tea|Iced Tea|LEAFMARK|drink|cold|bottle|.068,.215,.068|3|.5|#b5651d|#3f7a2a|18|calm|1|1.0|Peach.
sports_drink|Sports Drink|SUMMIT|drink|cold|widebottle|.075,.21,.075|3|.6|#2a7fe0|#f4f4f4|15|energy|0|1.0|Blue flavour.
sandwich|Sandwich|FRESHCUT|food|cold|wedge|.17,.1,.08|5|.2|#e9d9b0|#4c8a2e|10|eat|0|1.2|Ham and something.
yogurt|Yogurt|HILLFOLD|food|cold|tub|.08,.09,.08|2|.2|#f4eef4|#b83a6a|16|eat|0|.6|Strawberry.
ice_cream|Ice Cream Tub|POLAR|food|frozen|tub|.13,.12,.13|6|.5|#f4e4cc|#7a2a4a|8|eat|0|.8|Vanilla. Melts if you forget it.
ice_pop|Ice Pops|POLAR|food|frozen|box|.18,.12,.06|4|.35|#3aa8e0|#f04a5a|10|eat|0|.7|Eight per box.
engine_oil|Engine Oil|TORQUE|auto|auto|jug|.12,.25,.075|14|1.0|#1c1c20|#e0a81c|8|spill|0|.9|5W-30.
coolant|Coolant|TORQUE|auto|auto|jug|.12,.25,.075|11|1.1|#2f8f4a|#f4f4f4|8|spill|0|.6|Do not drink. People ask.
washer_fluid|Washer Fluid|CLEARVIEW|auto|auto|bigjug|.16,.29,.11|6|2.0|#3a7fe0|#f4f4f4|6|clean|0|.7|Good to minus twenty.
car_shampoo|Car Shampoo|CLEARVIEW|auto|auto|pump|.09,.23,.06|7|.7|#d8472a|#f8e8c0|10|clean|0|.5|Streak free.
air_freshener|Air Freshener|SAEBYEOK|auto|auto|tree|.08,.15,.008|3|.02|#1e7a3a|#f2e23a|30|calm|0|1.0|New pine smell.
cloths|Microfiber Cloths|CLEARVIEW|auto|auto|box|.16,.05,.12|5|.1|#f0c21e|#2a2a30|14|clean|0|.5|Pack of six.
tyre_gauge|Tyre Gauge|TORQUE|auto|auto|card|.1,.18,.03|8|.12|#24262c|#d8322a|14|none|0|.4|Reads low. Always reads low.
wiper|Wiper Blade|CLEARVIEW|auto|auto|card|.06,.34,.025|10|.2|#e8e8e4|#1c1c20|10|none|0|.4|Fits most cars.
"""
FIELDS = "id name brand category shelf shape size price weight color accent box use fragile weight_buy blurb".split()


def load():
    out = []
    for i, line in enumerate(P.strip().splitlines()):
        p = dict(zip(FIELDS, line.split("|")))
        p["cell"] = i
        p["size"] = [float(v) for v in p["size"].split(",")]
        for k in ("price", "box", "fragile"):
            p[k] = int(p[k])
        for k in ("weight", "weight_buy"):
            p[k] = float(p[k])
        out.append(p)
    return out
