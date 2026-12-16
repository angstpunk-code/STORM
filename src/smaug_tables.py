# ==============================================================================
# STORM (Smaug Toolkit for Objects, Rooms, & Mobs)
# Copyright (c) 2026 Eric J. Stegner 
#
# Licensed for non-commercial use only. Original headers must remain intact.
#
# The author would like to hear from you. If you use this project, make 
# modifications, have a bug to report or have suggestions for future updates, 
# send an email to: angstpunk+STORM@gmail.com
# ==============================================================================

# Standard SmaugFUSS v1.9.9 Flag & Object-Value Definitions

AREA_FLAGS = [
    "nopkill", "freekill", "noteleport", "spelllimit", "prototype",
    "hidden", "silenced", "nosummon", "noscry", "nomagic", "noastral"
]

ROOM_SECTORS = [
    "inside", "city", "field", "forest", "hills", "mountain",
    "water_swim", "water_noswim", "underwater", "air", "desert",
    "dunno", "oceanfloor", "underground", "lava", "swamp", "ice"
]

ROOM_FLAGS = [
    "dark", "death", "nomob", "indoors", "lawful", "neutral", "chaotic",
    "nomagic", "tunnel", "private", "safe", "solitary", "petshop",
    "norecall", "donation", "nodropall", "silence", "logspeech", "nodrop",
    "clanstoreroom", "nosummon", "noastral", "teleport", "teleshowdesc",
    "nofloor", "nosupplicate", "arena", "nomissile", "prototype", "dnd",
    "bfs_mark"
]

EXIT_DIRECTIONS = [
    "north", "east", "south", "west", "up", "down",
    "northeast", "northwest", "southeast", "southwest", "somewhere"
]

EXIT_FLAGS = [
    "isdoor", "closed", "locked", "secret", "swim", "pickproof", "fly",
    "climb", "dig", "eatkey", "nopassdoor", "hidden", "passage", "portal",
    "overland", "can_climb", "can_enter", "can_leave", "auto", "noflee",
    "searchable", "bashed", "bashproof", "nomob", "window", "can_look",
    "isbolt", "bolted"
]

MOB_ACT_FLAGS = [
    "npc", "sentinel", "scavenger", "aggressive", "stayarea", "wimpy",
    "pet", "train", "practice", "immortal", "deadly", "polyself",
    "meta_aggr", "guardian", "running", "nowander", "mountable", "mounted",
    "scholar", "secretive", "hardhat", "mobinvis", "noassist", "autonomous",
    "pacifist", "noattack", "annoying", "statshield", "prototype"
]

AFFECTED_FLAGS = [
    "blind", "invisible", "detect_evil", "detect_invis", "detect_magic",
    "detect_hidden", "hold", "sanctuary", "faerie_fire", "infrared", "curse",
    "_flaming", "poison", "protect", "_paralysis", "sneak", "hide", "sleep",
    "charm", "flying", "pass_door", "floating", "truesight", "detect_traps",
    "scrying", "fireshield", "shockshield", "iceshield", "berserk",
    "aqua_breath", "recurringspell", "contagious", "acidmist", "venomshield"
]

RIS_FLAGS = [
    "fire", "cold", "electricity", "energy", "blunt", "pierce", "slash",
    "acid", "poison", "drain", "sleep", "charm", "hold", "nonmagic",
    "plus1", "plus2", "plus3", "plus4", "plus5", "plus6", "magic",
    "paralysis"
]

MOB_POSITIONS = [
    "dead", "mortal", "incapacitated", "stunned", "sleeping", "berserk",
    "resting", "aggressive", "sitting", "fighting", "defensive", "evasive",
    "standing", "mounted", "shove", "drag"
]

MOB_GENDERS = ["neuter", "male", "female"]

LANGUAGES = [
    "common", "elvish", "dwarvish", "pixie", "ogre", "orcish", "trollese",
    "rodent", "insectoid", "mammal", "reptile", "dragon", "spiritual",
    "magical", "goblin", "god", "ancient", "halfling", "clan", "gith"
]

OBJ_EXTRA_FLAGS = [
    "glow", "hum", "dark", "loyal", "evil", "invis", "magic", "nodrop",
    "bless", "antigood", "antievil", "antineutral", "noremove", "inventory",
    "antimage", "antithief", "antiwarrior", "anticleric", "organic", "metal",
    "donation", "clanobject", "clancorpse", "antivampire", "antidruid",
    "hidden", "poisoned", "covering", "deathrot", "buried", "prototype",
    "nolocate", "groundrot", "lootable", "permanent", "multi_invoke",
    "deathdrop", "skin"
]

OBJ_WEAR_FLAGS = [
    "take", "finger", "neck", "body", "head", "legs", "feet", "hands",
    "arms", "shield", "about", "waist", "wrist", "wield", "hold", "dual",
    "ears", "eyes", "missile", "back", "face", "ankle", "floating"
]

ITEM_VALUE_SCHEMAS = {
    "none":        ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "light":       ["Unused", "Unused", "Hours Left (-1=inf)", "Unused", "Unused", "Unused"],
    "scroll":      ["Spell Level", "Spell 1 (SN)", "Spell 2 (SN)", "Spell 3 (SN)", "Unused", "Unused"],
    "wand":        ["Spell Level", "Max Charges", "Current Charges", "Spell (SN)", "Unused", "Unused"],
    "staff":       ["Spell Level", "Max Charges", "Current Charges", "Spell (SN)", "Unused", "Unused"],
    "weapon":      ["Condition", "Num Damage Dice", "Size Damage Dice", "Weapon Type", "Weapon Skill", "Unused"],
    "fireweapon":  ["Condition", "Num Damage Dice", "Size Damage Dice", "Weapon Type", "Unused", "Unused"],
    "missile":     ["Condition", "Num Damage Dice", "Size Damage Dice", "Weapon Type", "Projectile Type", "Unused"],
    "treasure":    ["Type", "Condition", "Unused", "Unused", "Unused", "Unused"],
    "armor":       ["Current AC", "Max AC", "Unused", "Unused", "Unused", "Unused"],
    "potion":      ["Spell Level", "Spell 1 (SN)", "Spell 2 (SN)", "Spell 3 (SN)", "Unused", "Unused"],
    "worn":        ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "furniture":   ["Max People", "Max Weight", "Furniture Flags", "Heal Bonus %", "Mana Bonus %", "Unused"],
    "trash":       ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "oldtrap":     ["Charges", "Trap Type", "Trigger Flags", "Damage", "Unused", "Unused"],
    "container":   ["Max Weight Capacity", "Container Flags", "Key Vnum (-1=none)", "Condition", "Unused", "Unused"],
    "note":        ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "drinkcon":    ["Max Capacity", "Current Quantity", "Liquid Type", "Poisoned (0/1)", "Unused", "Unused"],
    "key":         ["Save on Quit (0/1)", "Duration", "Unused", "Unused", "Unused", "Unused"],
    "food":        ["Food Value (Hours)", "Condition", "Unused", "Poisoned (0/1)", "Unused", "Unused"],
    "money":       ["Gold Amount", "Coin Type", "Unused", "Unused", "Unused", "Unused"],
    "pen":         ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "boat":        ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "corpse":      ["Unused", "Unused", "Decay Timer", "Original Mob Vnum", "Unused", "Unused"],
    "corpse_pc":   ["Unused", "Unused", "Decay Timer", "Unused", "Unused", "Unused"],
    "fountain":    ["Max Capacity", "Current Quantity", "Liquid Type", "Poisoned (0/1)", "Unused", "Unused"],
    "pill":        ["Spell Level", "Spell 1 (SN)", "Spell 2 (SN)", "Spell 3 (SN)", "Food Value", "Unused"],
    "blood":       ["Max Capacity", "Current Quantity", "Liquid Type", "Poisoned (0/1)", "Unused", "Unused"],
    "bloodstain":  ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "scraps":      ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "pipe":        ["Max Capacity", "Current Quantity", "Herb Type", "Pipe Flags", "Unused", "Unused"],
    "herbcon":     ["Max Capacity", "Current Quantity", "Herb Type", "Unused", "Unused", "Unused"],
    "herb":        ["Unused", "Charges", "Herb Type", "Unused", "Unused", "Unused"],
    "incense":     ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "fire":        ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "book":        ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "switch":      ["Trigger Flags", "Target Vnum", "Vnum Value", "Direction", "Unused", "Unused"],
    "lever":       ["Trigger Flags", "Target Vnum", "Vnum Value", "Direction", "Unused", "Unused"],
    "pullchain":   ["Trigger Flags", "Target Vnum", "Vnum Value", "Direction", "Unused", "Unused"],
    "button":      ["Trigger Flags", "Target Vnum", "Vnum Value", "Direction", "Unused", "Unused"],
    "dial":        ["Trigger Flags", "Target Vnum", "Vnum Value", "Direction", "Unused", "Unused"],
    "rune":        ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "runepouch":   ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "match":       ["Unused", "Unused", "Light Hours", "Unused", "Unused", "Unused"],
    "trap":        ["Charges", "Trap Type", "Trigger Flags", "Damage", "Unused", "Unused"],
    "map":         ["Persist (0/1)", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "portal":      ["Charges (-1=inf)", "Exit Flags", "Portal Flags", "Target Room Vnum", "Unused", "Unused"],
    "paper":       ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "tinder":      ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "lockpick":    ["Bonus %", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "spike":       ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "disease":     ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "oil":         ["Unused", "Unused", "Fuel Hours", "Unused", "Unused", "Unused"],
    "fuel":        ["Unused", "Unused", "Fuel Hours", "Unused", "Unused", "Unused"],
    "quiver":      ["Max Arrows", "Container Flags", "Projectile Type", "Condition", "Unused", "Unused"],
    "shovel":      ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "salve":       ["Spell Level", "Charges", "Max Charges", "Delay", "Spell 1 (SN)", "Spell 2 (SN)"],
    "cook":        ["Food Value", "Condition", "Cooked Level", "Poisoned (0/1)", "Unused", "Unused"],
    "keyring":     ["Max Keys", "Unused", "Unused", "Unused", "Unused", "Unused"],
    "odor":        ["Unused", "Unused", "Unused", "Unused", "Unused", "Unused"],
}

ITEM_TYPES = list(ITEM_VALUE_SCHEMAS.keys())

WEAPON_TYPES = {
    0: "hit", 1: "slice", 2: "stab", 3: "slash", 4: "whip", 5: "claw",
    6: "blast", 7: "pound", 8: "crush", 9: "grep", 10: "bite", 11: "pierce",
    12: "suction", 13: "bolt", 14: "arrow", 15: "dart", 16: "stone", 17: "pea",
}

LIQUID_TYPES = {
    0: "water", 1: "beer", 2: "wine", 3: "ale", 4: "dark ale", 5: "whisky",
    6: "lemonade", 7: "firebreather", 8: "local specialty", 9: "slime mold juice",
    10: "milk", 11: "tea", 12: "coffee", 13: "blood", 14: "salt water",
    15: "cola", 16: "mead", 17: "grog",
}

CONTAINER_FLAGS = {
    1: "closeable", 2: "pickproof", 4: "closed", 8: "locked", 16: "eatkey",
}

RESET_COMMANDS = {
    "M": ("Load Mobile",     ["Unused (0)", "Mob Vnum", "Global Limit", "Room Vnum"]),
    "O": ("Load Object",     ["Unused (0)", "Obj Vnum", "Global Limit", "Room Vnum"]),
    "G": ("Give to Mob",     ["Unused (1)", "Obj Vnum", "Global Limit", "Unused (0)"]),
    "E": ("Equip on Mob",    ["Unused (1)", "Obj Vnum", "Global Limit", "Wear Location ID"]),
    "P": ("Put in Object",   ["Unused (1)", "Obj Vnum", "Global Limit", "Container Obj Vnum"]),
    "D": ("Door State",      ["Unused (0)", "Room Vnum", "Direction ID (0-9)", "State (0=Open, 1=Closed, 2=Locked)"]),
    "R": ("Randomize Exits", ["Unused (0)", "Room Vnum", "Num Directions", "Unused (0)"]),
    "T": ("Load Trap",       ["Trap Flags", "Trap Type", "Charges", "Damage"]),
}

MUDPROG_TYPES = [
    "act_prog", "speech_prog", "rand_prog", "fight_prog", "hitprcnt_prog",
    "death_prog", "entry_prog", "greet_prog", "all_greet_prog", "give_prog",
    "bribe_prog", "hour_prog", "time_prog", "wear_prog", "remove_prog",
    "sac_prog", "look_prog", "exa_prog", "zap_prog", "get_prog", "drop_prog",
    "damage_prog", "repair_prog", "pull_prog", "push_prog", "sleep_prog",
    "rest_prog", "leave_prog", "script_prog", "use_prog", "load_prog",
    "login_prog", "void_prog", "immortal_prog", "greet_in_fight_prog",
    "move_prog", "cmd_prog", "sell_prog", "tell_prog",
]
