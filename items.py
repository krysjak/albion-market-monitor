"""
Albion Online Complete Item Catalog
Dynamically loads ALL items from Albion Online Data Project
Supports all tiers, enchantments (@1-@4), and qualities
"""
import json
import os
import requests
from pathlib import Path
from typing import Optional

# Cache file path
CACHE_FILE = Path(__file__).parent / "items_cache.json"
ITEMS_URL = "https://raw.githubusercontent.com/broderickhyman/ao-bin-dumps/master/formatted/items.json"

# Tiers
TIERS = ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8"]

# Enchantments
ENCHANTMENTS = ["", "@1", "@2", "@3", "@4"]

# Quality names
QUALITY_NAMES = {
    1: "Обычное",
    2: "Хорошее", 
    3: "Выдающееся",
    4: "Превосходное",
    5: "Шедевр"
}

# Item categories for Black Market trading
EQUIPMENT_CATEGORIES = {
    "weapons": [
        "SWORD", "AXE", "MACE", "HAMMER", "CROSSBOW", "BOW",
        "SPEAR", "DAGGER", "QUARTERSTAFF", "FIRESTAFF", "HOLYSTAFF",
        "ARCANESTAFF", "FROSTSTAFF", "CURSEDSTAFF", "NATURESTAFF"
    ],
    "armor": ["HEAD", "ARMOR", "SHOES"],
    "offhand": ["OFF_", "SHIELD"],
    "accessories": ["BAG", "CAPE", "POTION"]
}

# Russian translations for common item types
TRANSLATIONS = {
    # Weapon Types
    "SWORD": "Меч",
    "CLAYMORE": "Клеймор",
    "SCIMITAR": "Ятаган",
    "DUALSWORD": "Парные мечи",
    "CLEAVER": "Резак",
    "GALALATINE": "Галатин",
    "RAPIER": "Рапира",
    "CARVINGSWORD": "Ледяной клинок",
    "KINGMAKER": "Делатель королей",
    
    # Axes
    "AXE": "Топор",
    "HATCHET": "Топорик",
    "HALBERD": "Алебарда",
    "SCYTHE": "Коса",
    "DUALAXE": "Парные топоры",
    "GREATAXE": "Секира",
    "BEAR_AXE": "Медвежьи лапы",
    
    # Maces & Hammers
    "MACE": "Булава",
    "ROCKMACE": "Утренняя звезда",
    "FLAIL": "Цеп",
    "POLEHAMMER": "Боевой молот",
    "HAMMER": "Молот",
    "DUALMACE": "Парные булавы",
    
    # Quarterstaffs
    "QUARTERSTAFF": "Посох",
    "IRONCLADEDSTAFF": "Железный посох",
    "DOUBLEBLADEDSTAFF": "Двухклинковый посох",
    "COMBATSTAFF": "Рунический посох",
    "TWINSCYTHE": "Чёрный монах",
    "ROCKSTAFF": "Сокол",
    
    # Daggers
    "DAGGER": "Кинжал",
    "DAGGERPAIR": "Парные кинжалы",
    "CLAWPAIR": "Когти",
    "DUALSICKLE": "Серпы",
    "IRONGAUNTLETS": "Кастеты",
    "KATAR": "Катар",
    
    # Spears
    "SPEAR": "Копьё",
    "GLAIVE": "Глефа",
    "HARPOON": "Гарпун",
    "TRIDENT": "Трезубец",
    "LANCE": "Копьё рыцаря",
    
    # Bows
    "BOW": "Лук",
    "WARBOW": "Боевой лук",
    "LONGBOW": "Длинный лук",
    
    # Crossbows
    "CROSSBOW": "Арбалет",
    "CROSSBOWLARGE": "Тяжёлый арбалет",
    "1HCROSSBOW": "Лёгкий арбалет",
    "REPEATINGCROSSBOW": "Скорострел",
    "DUALCROSSBOW": "Парные арбалеты",
    
    # Staffs
    "FIRESTAFF": "Огненный посох",
    "INFERNOSTAFF": "Адский посох",
    "BLAZINGSTAFF": "Пылающий посох",
    "HOLYSTAFF": "Священный посох",
    "DIVINESTAFF": "Божественный посох",
    "ARCANESTAFF": "Тайный посох",
    "ENIGMATICSTAFF": "Загадочный посох",
    "ENIGMATICORB": "Сфера Тайн",
    "FROSTSTAFF": "Морозный посох",
    "GLACIALSTAFF": "Ледяной посох",
    "ICEGAUNTLETS": "Ледяные перчатки",
    "CURSEDSTAFF": "Проклятый посох",
    "DEMONICSTAFF": "Демонический посох",
    "SKULLORB": "Череп Смерти",
    "NATURESTAFF": "Посох Природы",
    "WILDSTAFF": "Дикий посох",
    
    # Armor Types
    "PLATE": "Латы",
    "LEATHER": "Кожа",
    "CLOTH": "Ткань",
    
    # Armor Pieces
    "HEAD": "Шлем",
    "ARMOR": "Броня",
    "SHOES": "Сапоги",
    
    # Armor Sets
    "SET1": "",
    "SET2": "",  
    "SET3": "",
    
    # Offhands
    "BOOK": "Книга",
    "TORCH": "Факел",
    "SHIELD": "Щит",
    "TOWERSHIELD": "Башенный щит",
    "SPIKEDSHIELD": "Шипованный щит",
    "CENSER": "Кадило",
    "HORN": "Рог",
    "JESTERCANE": "Жезл шута",
    "LAMP": "Лампа",
    "SKULL": "Череп",
    "TOTEM": "Тотем",
    "CODEX": "Кодекс",
    "ORB": "Сфера",
    
    # Accessories
    "BAG": "Сумка",
    "CAPE": "Плащ",
    "POTION": "Зелье",
    
    # Resources
    "ORE": "Руда",
    "HIDE": "Кожа",
    "FIBER": "Волокно",
    "WOOD": "Древесина",
    "ROCK": "Камень",
    "METALBAR": "Слиток",
    "LEATHER": "Выделанная кожа",
    "CLOTH": "Ткань",
    "PLANKS": "Доски",
    "STONEBLOCK": "Каменный блок",
    
    # Mounts Basic
    "HORSE": "Лошадь",
    "OX": "Бык",
    "ARMORED": "Бронированный",
    "DIREWOLF": "Лютоволк",
    "DIREBOAR": "Лютокабан",
    "DIREBEAR": "Лютомедведь",
    "SWAMPDRAGON": "Болотный дракон",
    "MOOSE": "Лось",
    "RAM": "Баран",
    "MAMMOTH": "Мамонт",
    
    # Factions
    "KEEPER": "Хранителя",
    "MORGANA": "Морганы",
    "UNDEAD": "Нежити",
    "HELL": "Бездны",
    "AVALON": "Авалона",
    "ROYAL": "Королевский",
    
    # Common
    "MAIN": "Одноручный",
    "2H": "Двуручный",
    "OFF": "Левая рука",
}

# Complete item names cache
_ITEM_CACHE: dict = {}
_ALL_ITEMS: list = []

def fetch_items_from_api() -> list:
    """Fetch all items from Albion Online Data Project"""
    try:
        response = requests.get(ITEMS_URL, timeout=30)
        response.raise_for_status()
        items = response.json()
        
        # Save to cache
        with open(CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(items, f, ensure_ascii=False, indent=2)
        
        return items
    except Exception as e:
        print(f"Error fetching items: {e}")
        return []

def load_items_from_cache() -> list:
    """Load items from local cache"""
    try:
        if CACHE_FILE.exists():
            with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        print(f"Error loading cache: {e}")
    return []

def get_all_items(force_refresh: bool = False) -> list:
    """Get all item IDs, fetching from API if needed"""
    global _ALL_ITEMS
    
    if _ALL_ITEMS and not force_refresh:
        return _ALL_ITEMS
    
    # Try cache first
    items = load_items_from_cache()
    
    # Fetch from API if cache is empty or refresh requested
    if not items or force_refresh:
        items = fetch_items_from_api()
    
    _ALL_ITEMS = items
    return items

def parse_item_id(item_id: str) -> dict:
    """Parse item ID into components"""
    parts = item_id.replace("@", " @").split("_")
    
    tier = ""
    enchantment = ""
    
    # Extract tier
    if parts and parts[0] in TIERS:
        tier = parts[0]
        parts = parts[1:]
    
    # Extract enchantment  
    if "@" in item_id:
        enchantment = "@" + item_id.split("@")[1].split("_")[0]
        
    return {
        "tier": tier,
        "enchantment": enchantment,
        "base": "_".join(parts).split("@")[0],
        "original": item_id
    }

def translate_item_name(item_id: str) -> str:
    """Translate item ID to Russian name"""
    parsed = parse_item_id(item_id)
    
    name_parts = []
    
    # Add tier
    if parsed["tier"]:
        name_parts.append(parsed["tier"])
    
    # Translate base name
    base = parsed["base"]
    translated_parts = []
    
    for key, translation in TRANSLATIONS.items():
        if key in base:
            if translation:
                translated_parts.append(translation)
    
    if translated_parts:
        name_parts.extend(translated_parts)
    else:
        name_parts.append(base)
    
    # Add enchantment
    if parsed["enchantment"]:
        name_parts.append(parsed["enchantment"])
    
    return " ".join(name_parts)

def get_equipment_items() -> list:
    """Get only equipment items (weapons, armor, offhands, accessories)"""
    all_items = get_all_items()
    equipment = []
    
    for item in all_items:
        item_id = item.get("UniqueName", item) if isinstance(item, dict) else item
        
        # Check if it's equipment
        for category, keywords in EQUIPMENT_CATEGORIES.items():
            if any(kw in item_id for kw in keywords):
                equipment.append(item_id)
                break
    
    return equipment

def get_items_by_tier(tier: str) -> list:
    """Get all items of specific tier"""
    all_items = get_all_items()
    
    return [
        item.get("UniqueName", item) if isinstance(item, dict) else item
        for item in all_items
        if (item.get("UniqueName", item) if isinstance(item, dict) else item).startswith(tier + "_")
    ]

def get_tradable_items() -> list:
    """Get items that can be traded on Black Market (T4-T8 equipment)"""
    tradable = []
    tradable_tiers = ["T4", "T5", "T6", "T7", "T8"]
    
    for item_id in get_equipment_items():
        for tier in tradable_tiers:
            if item_id.startswith(tier + "_"):
                tradable.append(item_id)
                break
    
    return tradable

def generate_item_list_for_api() -> list:
    """Generate a flat list of all item IDs for API calls"""
    items = get_all_items()
    
    return [
        item.get("UniqueName", item) if isinstance(item, dict) else item
        for item in items
    ]

# Black Market relevant categories
BM_CATEGORIES = {
    # Plate Armor Sets
    "Латы Солдата": lambda items: [i for i in items if "_PLATE_SET1" in i],
    "Латы Рыцаря": lambda items: [i for i in items if "_PLATE_SET2" in i],
    "Латы Хранителя": lambda items: [i for i in items if "_PLATE_SET3" in i],
    
    # Leather Armor Sets
    "Кожа Наёмника": lambda items: [i for i in items if "_LEATHER_SET1" in i],
    "Кожа Охотника": lambda items: [i for i in items if "_LEATHER_SET2" in i],
    "Кожа Убийцы": lambda items: [i for i in items if "_LEATHER_SET3" in i],
    
    # Cloth Armor Sets
    "Ткань Учёного": lambda items: [i for i in items if "_CLOTH_SET1" in i],
    "Ткань Клирика": lambda items: [i for i in items if "_CLOTH_SET2" in i],
    "Ткань Чародея": lambda items: [i for i in items if "_CLOTH_SET3" in i],
    
    # Weapons
    "Мечи": lambda items: [i for i in items if any(x in i for x in ["MAIN_SWORD", "2H_CLAYMORE", "MAIN_SCIMITAR", "2H_DUALSWORD", "2H_CLEAVER", "2H_GALALATINE", "MAIN_RAPIER", "2H_CARVINGSWORD", "2H_KINGMAKER"])],
    "Топоры": lambda items: [i for i in items if any(x in i for x in ["MAIN_AXE", "2H_AXE", "MAIN_HATCHET", "2H_HALBERD", "2H_SCYTHE", "2H_DUALAXE", "2H_GREATAXE", "2H_BEAR_AXE"])],
    "Булавы": lambda items: [i for i in items if any(x in i for x in ["MAIN_MACE", "2H_MACE", "MAIN_ROCKMACE", "2H_FLAIL", "2H_POLEHAMMER", "2H_HAMMER", "2H_DUALMACE"]) and "AVALON" not in i],
    "Боевые посохи": lambda items: [i for i in items if any(x in i for x in ["2H_QUARTERSTAFF", "2H_IRONCLADEDSTAFF", "2H_DOUBLEBLADEDSTAFF", "2H_COMBATSTAFF", "2H_TWINSCYTHE", "2H_ROCKSTAFF"])],
    "Кинжалы": lambda items: [i for i in items if any(x in i for x in ["MAIN_DAGGER", "2H_DAGGERPAIR", "2H_CLAWPAIR", "2H_DUALSICKLE", "2H_IRONGAUNTLETS", "2H_DAGGER_KATAR"])],
    "Копья": lambda items: [i for i in items if any(x in i for x in ["MAIN_SPEAR", "2H_SPEAR", "2H_GLAIVE", "2H_HARPOON", "2H_TRIDENT", "2H_LANCE"])],
    "Луки": lambda items: [i for i in items if any(x in i for x in ["2H_BOW", "2H_WARBOW", "2H_LONGBOW"]) and "CROSSBOW" not in i],
    "Арбалеты": lambda items: [i for i in items if "CROSSBOW" in i],
    "Огненные посохи": lambda items: [i for i in items if "FIRESTAFF" in i],
    "Священные посохи": lambda items: [i for i in items if "HOLYSTAFF" in i],
    "Тайные посохи": lambda items: [i for i in items if "ARCANESTAFF" in i or "ENIGMATIC" in i],
    "Морозные посохи": lambda items: [i for i in items if "FROSTSTAFF" in i or "ICEGAUNTLETS" in i],
    "Проклятые посохи": lambda items: [i for i in items if "CURSEDSTAFF" in i or "SKULLORB" in i],
    "Посохи Природы": lambda items: [i for i in items if "NATURESTAFF" in i or "WILDSTAFF" in i],
    
    # Offhands
    "Левая рука": lambda items: [i for i in items if "OFF_" in i],
    
    # Accessories
    "Сумки": lambda items: [i for i in items if "_BAG" in i],
    "Плащи": lambda items: [i for i in items if "_CAPE" in i],
    
    # Resources
    "Ресурсы": lambda items: [i for i in items if any(x in i for x in ["_ORE", "_HIDE", "_FIBER", "_WOOD", "_ROCK"])],
    "Материалы": lambda items: [i for i in items if any(x in i for x in ["_METALBAR", "_LEATHER", "_CLOTH", "_PLANKS", "_STONEBLOCK"])],
    
    # Mounts
    "Маунты": lambda items: [i for i in items if any(x in i for x in ["MOUNT_", "_HORSE", "_OX", "_DIREWOLF", "_DIREBOAR", "_DIREBEAR", "_MAMMOTH"])],
    
    # Consumables
    "Зелья": lambda items: [i for i in items if "POTION" in i],
    "Еда": lambda items: [i for i in items if any(x in i for x in ["_MEAL_", "_STEW_", "_SOUP_", "_SANDWICH_", "_PIE_", "_SALAD_", "_OMELETTE_"])],
}

def get_category_items(category: str) -> list:
    """Get items for a specific category"""
    all_items = generate_item_list_for_api()
    tradable_tiers = ["T4", "T5", "T6", "T7", "T8"]
    
    if category in BM_CATEGORIES:
        category_items = BM_CATEGORIES[category](all_items)
        # Filter to tradable tiers for equipment
        return [i for i in category_items if any(i.startswith(t + "_") for t in tradable_tiers)]
    
    return []

def get_category_list() -> list:
    """Get list of all category names"""
    return list(BM_CATEGORIES.keys())

# Lazy loading item names - only generate when needed
_ITEM_NAMES_CACHE = {}

def get_item_name(item_id: str) -> str:
    """Get translated name for item, with lazy caching"""
    if item_id not in _ITEM_NAMES_CACHE:
        _ITEM_NAMES_CACHE[item_id] = translate_item_name(item_id)
    return _ITEM_NAMES_CACHE[item_id]

# Legacy support - ITEM_NAMES dict that uses lazy loading
class LazyItemNames(dict):
    """Dict-like object that lazily loads item names"""
    def __getitem__(self, key):
        return get_item_name(key)
    
    def get(self, key, default=None):
        if key:
            return get_item_name(key)
        return default
    
    def __contains__(self, key):
        return True  # All items can be translated

ITEM_NAMES = LazyItemNames()

def init_items():
    """Initialize items - preload item list only (names loaded lazily)"""
    try:
        all_items = get_all_items()
        print(f"Loaded {len(all_items)} item IDs from Albion Online database")
    except Exception as e:
        print(f"Warning: Could not load items: {e}")

# For backward compatibility
def get_all_item_ids() -> list:
    """Get flat list of all item IDs"""
    return generate_item_list_for_api()

def get_items_by_category(category: str) -> list:
    """Get all item IDs for a category"""
    return get_category_items(category)

# Categories alias for backward compatibility  
CATEGORIES = {}

def update_categories():
    """Update categories dict after items are loaded"""
    global CATEGORIES
    all_items = generate_item_list_for_api()
    
    for cat_name, filter_func in BM_CATEGORIES.items():
        CATEGORIES[cat_name] = filter_func(all_items)

if __name__ == "__main__":
    # Test
    print("Fetching items from API...")
    items = get_all_items(force_refresh=True)
    print(f"Total items: {len(items)}")
    
    print("\nSample item IDs:")
    for item in items[:20]:
        item_id = item.get("UniqueName", item) if isinstance(item, dict) else item
        print(f"  {item_id}")
    
    print("\nEquipment items count:", len(get_equipment_items()))
    print("Tradable items count:", len(get_tradable_items()))
