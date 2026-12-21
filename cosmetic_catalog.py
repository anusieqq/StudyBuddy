"""Cosmo customization catalogue."""

COSMETICS = [
    {"id": "sage", "slot": "paint", "name": "Sage", "cost": 0, "color": "#819a87"},
    {"id": "coral", "slot": "paint", "name": "Coral", "cost": 30, "color": "#c47b58"},
    {"id": "blue", "slot": "paint", "name": "Ocean blue", "cost": 40, "color": "#6886a6"},
    {"id": "lilac", "slot": "paint", "name": "Lilac", "cost": 50, "color": "#8b789d"},
    {"id": "cream", "slot": "paint", "name": "Buttercream", "cost": 60, "color": "#d2a266"},
    {"id": "auto", "slot": "hat", "name": "Level accessory", "cost": 0, "color": "#819a87"},
    {"id": "cap", "slot": "hat", "name": "Campus cap", "cost": 35, "color": "#6886a6"},
    {"id": "wizard", "slot": "hat", "name": "Stargazer hat", "cost": 70, "color": "#8b789d"},
    {"id": "crown", "slot": "hat", "name": "Little crown", "cost": 100, "color": "#c39850"},
    {"id": "mint", "slot": "visor", "name": "Mint display", "cost": 0, "color": "#e8e8b9"},
    {"id": "pink", "slot": "visor", "name": "Rose display", "cost": 25, "color": "#f0a6bc"},
    {"id": "ice", "slot": "visor", "name": "Ice display", "cost": 25, "color": "#a9e3ed"},
]

def add_cosmetics(slot, entries):
    for key, name, color in entries:
        COSMETICS.append({"id": key, "slot": slot, "name": name, "color": color, "cost": 0})


add_cosmetics("paint", [
    ("peach", "Peach", "#e7a58d"), ("navy", "Midnight navy", "#475777"),
    ("berry", "Berry", "#b56379"), ("mintpaint", "Mint cream", "#9acdb4"),
    ("sunflower", "Sunflower", "#d9b557"), ("silver", "Silver", "#a9b5b8"),
    ("lavender", "Lavender", "#b2a1ce"), ("espresso", "Espresso", "#866b58"),
    ("sky", "Sky glass", "#8dbbd0"), ("moss", "Forest moss", "#69805a"),
    ("rosewood", "Rosewood", "#a86e69"), ("plum", "Plum", "#795977"),
])
add_cosmetics("hat", [
    ("beret", "Artist beret", "#c56d67"), ("beanie", "Winter beanie", "#b59bc8"),
    ("halo", "Pixel halo", "#e5bd69"), ("ears", "Signal fins", "#84a9c5"),
    ("topper", "Tiny top hat", "#596379"), ("flower", "Flower pin", "#e99baf"),
    ("mushroom", "Mushroom cap", "#c7755e"), ("visorcap", "Explorer cap", "#7d9c75"),
])
add_cosmetics("visor", [
    ("amber", "Amber glow", "#f0c572"), ("violet", "Violet glow", "#c4a4ef"),
    ("lime", "Lime glow", "#c4e888"), ("pearl", "Pearl glow", "#edf0ed"),
    ("aqua", "Aqua glow", "#86d9c9"), ("sunset", "Sunset glow", "#f29b78"),
])
add_cosmetics("antenna", [
    ("antenna_default", "Classic signal", "#c47b58"), ("star", "Star signal", "#e3bb63"),
    ("heart", "Heart signal", "#e89cad"), ("orb", "Bubble signal", "#8fc6d7"),
    ("leaf", "Leaf signal", "#91ad72"), ("bolt", "Lightning signal", "#e4c659"),
])
add_cosmetics("chest", [
    ("chest_default", "Classic panel", "#a2b79a"), ("planet", "Planet badge", "#90a8d7"),
    ("book", "Book badge", "#d4a266"), ("moon", "Moon badge", "#b6a4d5"),
    ("heart_badge", "Heart badge", "#e79aab"), ("flower_badge", "Flower badge", "#db93bb"),
    ("spark", "Spark badge", "#e9c369"), ("music", "Music badge", "#89c6bd"),
])
add_cosmetics("wall", [
    ("wall_sage", "Sage studio", "#c6d29e"), ("wall_blush", "Blush studio", "#e0b7ad"),
    ("wall_sky", "Cloud blue", "#a9c8d6"), ("wall_lilac", "Lilac dusk", "#c4b5d6"),
    ("wall_sand", "Warm sand", "#dfc99e"), ("wall_mint", "Mint glass", "#a9d2bd"),
    ("wall_night", "Midnight room", "#62748b"), ("wall_peach", "Apricot room", "#e2b393"),
])
add_cosmetics("floor", [
    ("floor_sage", "Moss tiles", "#adbc89"), ("floor_wood", "Honey wood", "#c79d71"),
    ("floor_rose", "Rose tiles", "#c99b99"), ("floor_blue", "Blue tiles", "#8da9bc"),
    ("floor_lilac", "Lilac tiles", "#a99ab9"), ("floor_sand", "Sandstone", "#c8b487"),
])
add_cosmetics("window", [
    ("hills", "Hills at dawn", "#98b9ad"), ("stars", "Starry night", "#546787"),
    ("city", "City skyline", "#91aabc"), ("ocean", "Ocean view", "#80b5c3"),
    ("sunrise", "Peach sunrise", "#dba58e"), ("forest", "Pine forest", "#80a28b"),
])
add_cosmetics("shelf", [
    ("lamp", "Desk lamp", "#d2a266"), ("plant", "Potted plant", "#91ad72"),
    ("globe", "Study globe", "#6887a0"), ("trophy", "Little trophy", "#c39850"),
    ("shelf_mug", "Star mug", "#b9829f"), ("shelf_clock", "Pixel clock", "#8faac0"),
    ("shelf_crystal", "Crystal cluster", "#a99acb"), ("shelf_radio", "Retro radio", "#c47b58"),
    ("shelf_catpot", "Round cactus", "#84a57b"), ("shelf_rocket", "Toy rocket", "#d69675"),
])
add_cosmetics("rug", [
    ("rug_sage", "Sage cushion", "#a5a17d"), ("rug_rose", "Rose rug", "#c68991"),
    ("rug_blue", "Ocean rug", "#7899b8"), ("rug_lilac", "Lilac rug", "#a795bd"),
    ("rug_gold", "Golden rug", "#d0ad66"), ("rug_mint", "Mint rug", "#82b5a2"),
])
# The customization collection is free during testing.
for cosmetic in COSMETICS:
    cosmetic["cost"] = 0
COSMETIC_BY_ID = {item["id"]: item for item in COSMETICS}
ROOM_SLOTS = ("wall", "floor", "window", "shelf", "rug")


