import re
# ==============================================================================
# STORM (Smaug Toolkit for Objects, Rooms, & Mobs)
# Copyright (c) 2026 Eric J. Stegner 
#
# Licensed for non-commercial use only. Original headers must remain intact.
# The author would like to hear from you. If you use this project, make modifications, have a bug to report or have suggestions for future updates, send an email with 'STORM' in the subject line to:
#   angstpunk@gmail.com
# ==============================================================================

from dataclasses import dataclass, field
from typing import List, Tuple, Optional


@dataclass
class ExtraDesc:
    keywords: str = ""
    description: str = ""


@dataclass
class MudProg:
    type: str = "act_prog"
    arglist: str = "100"
    comlist: str = ""


@dataclass
class ExitData:
    direction: str = "north"
    description: str = ""
    keywords: str = ""
    flags: List[str] = field(default_factory=list)
    key: int = -1
    to_room: int = 0
    distance: int = 0
    pull: int = 0
    pulltype: int = 0


@dataclass
class ResetData:
    command: str = "M"
    extra: int = 0
    arg1: int = 0
    arg2: int = 1
    arg3: int = 0
    arg4: int = 0


@dataclass
class ShopData:
    buy_types: List[int] = field(default_factory=lambda: [0, 0, 0, 0, 0])
    profit_buy: int = 120
    profit_sell: int = 90
    open_hour: int = 0
    close_hour: int = 23


@dataclass
class RepairData:
    fix_types: List[int] = field(default_factory=lambda: [0, 0, 0])
    profit_fix: int = 100
    shop_type: int = 1
    open_hour: int = 0
    close_hour: int = 23


@dataclass
class RoomData:
    vnum: int = 100
    name: str = "An Empty Room"
    description: str = ""
    flags: List[str] = field(default_factory=list)
    sector: str = "inside"
    teledelay: int = 0
    televnum: int = 0
    tunnel: int = 0
    exits: List[ExitData] = field(default_factory=list)
    extra_descs: List[ExtraDesc] = field(default_factory=list)
    mudprogs: List[MudProg] = field(default_factory=list)
    resets: List[ResetData] = field(default_factory=list)


@dataclass
class MobileData:
    vnum: int = 100
    keywords: str = "mobile"
    short_desc: str = "a mobile"
    long_desc: str = "A mobile stands here.\n"
    description: str = ""
    race: str = "human"
    mob_class: str = "warrior"
    position: str = "standing"
    def_position: str = "standing"
    gender: str = "neuter"
    specfun: str = ""
    act_flags: List[str] = field(default_factory=lambda: ["npc"])
    affected_flags: List[str] = field(default_factory=list)
    stats1: List[int] = field(default_factory=lambda: [0, 0, 0, 0, 0, 0, 0, 0])
    stats2: List[int] = field(default_factory=lambda: [1, 1, 8, 10, 0, 0])
    stats3: List[int] = field(default_factory=lambda: [1, 4, 0, 0])
    stats4: List[int] = field(default_factory=lambda: [100, 0, 0, 0, 0])
    attribs: List[int] = field(default_factory=lambda: [13, 13, 13, 13, 13, 13, 13])
    saves: List[int] = field(default_factory=lambda: [0, 0, 0, 0, 0])
    speaks: List[str] = field(default_factory=lambda: ["common"])
    speaking: str = "common"
    num_attacks: float = 0.0
    hitroll: int = 0
    damroll: int = 0
    bodyparts: List[str] = field(default_factory=list)
    resist: List[str] = field(default_factory=list)
    immune: List[str] = field(default_factory=list)
    suscept: List[str] = field(default_factory=list)
    attacks: List[str] = field(default_factory=list)
    defenses: List[str] = field(default_factory=list)
    shop: Optional[ShopData] = None
    repair: Optional[RepairData] = None
    mudprogs: List[MudProg] = field(default_factory=list)


@dataclass
class ObjectData:
    vnum: int = 100
    keywords: str = "object"
    short_desc: str = "an object"
    long_desc: str = "An object lies here."
    action_desc: str = ""
    item_type: str = "trash"
    flags: List[str] = field(default_factory=list)
    wear_flags: List[str] = field(default_factory=list)
    layers: int = 0
    values: List[int] = field(default_factory=lambda: [0, 0, 0, 0, 0, 0])
    stats: List[int] = field(default_factory=lambda: [1, 0, 0, 1, 0])
    spells: List[str] = field(default_factory=lambda: ["NONE", "NONE", "NONE"])
    affects: List[str] = field(default_factory=list)
    extra_descs: List[ExtraDesc] = field(default_factory=list)
    mudprogs: List[MudProg] = field(default_factory=list)


@dataclass
class AreaFile:
    version: int = 1000
    name: str = "New Area"
    author: str = "Builder"
    credits: str = ""
    vnums: Tuple[int, int] = (100, 199)
    ranges: List[int] = field(default_factory=lambda: [0, 60, 0, 60])
    weather_x: int = 0
    weather_y: int = 0
    low_economy: int = 0
    high_economy: int = 0
    reset_msg: str = "You hear some squeaking sounds."
    reset_freq: int = 15
    flags: List[str] = field(default_factory=list)
    rooms: List[RoomData] = field(default_factory=list)
    mobiles: List[MobileData] = field(default_factory=list)
    objects: List[ObjectData] = field(default_factory=list)


class _LineReader:
    def __init__(self, text: str):
        if text.startswith("\ufeff"):
            text = text[1:]
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        self.lines = text.split("\n")
        self.idx = 0

    def eof(self) -> bool:
        return self.idx >= len(self.lines)

    def peek_line(self) -> str:
        if self.eof():
            return ""
        return self.lines[self.idx]

    def read_line(self) -> str:
        if self.eof():
            return ""
        line = self.lines[self.idx]
        self.idx += 1
        return line

    def read_tilde_string(self, initial: str = "") -> str:
        buf = initial
        if "~" in buf:
            return buf.split("~", 1)[0]
        parts = [buf] if buf else []
        while not self.eof():
            line = self.read_line()
            if "~" in line:
                parts.append(line.split("~", 1)[0])
                break
            parts.append(line)
        return "\n".join(parts)

    def read_unknown_value(self, rest: str):
        if "~" in rest:
            return
        if rest and not rest.lstrip().startswith(("-", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9")):
            while not self.eof():
                nxt = self.peek_line()
                if nxt.strip().startswith("#"):
                    break
                self.read_line()
                if "~" in nxt:
                    break


def _parse_ints(s: str, count: int, default: int = 0) -> List[int]:
    vals = []
    for tok in s.split():
        try:
            vals.append(int(tok))
        except ValueError:
            pass
    while len(vals) < count:
        vals.append(default)
    return vals[:count]


def _parse_spells_line(s: str) -> List[str]:
    tokens: List[str] = []
    cur = []
    in_quote = False
    for ch in s.strip():
        if ch in ("'", '"'):
            in_quote = not in_quote
        elif ch.isspace() and not in_quote:
            if cur:
                tokens.append("".join(cur))
                cur = []
        else:
            cur.append(ch)
    if cur:
        tokens.append("".join(cur))
    while len(tokens) < 3:
        tokens.append("NONE")
    return tokens[:3]


def _split_key_rest(line: str) -> Tuple[str, str]:
    stripped = line.strip()
    if not stripped:
        return "", ""
    parts = stripped.split(None, 1)
    key = parts[0].lower()
    rest = parts[1] if len(parts) > 1 else ""
    return key, rest


def parse_area_file(content: str) -> AreaFile:
    reader = _LineReader(content)
    area = AreaFile()
    explicit_vnums = False

    while not reader.eof():
        raw = reader.read_line().strip()
        if not raw:
            continue

        if raw == "#$":
            break
        elif raw == "#FUSSAREA":
            area.version = 1000
        elif raw in ("#AREA", "#AREADATA"):
            v_flag = _parse_areadata(reader, area)
            if v_flag:
                explicit_vnums = True
        elif raw == "#MOBILE":
            area.mobiles.append(_parse_mobile(reader))
        elif raw == "#OBJECT":
            area.objects.append(_parse_object(reader))
        elif raw == "#ROOM":
            area.rooms.append(_parse_room(reader))
        elif raw.startswith("#AREA "):
            area.name = raw[6:].rstrip("~").strip()
        elif raw.startswith("#AUTHOR "):
            area.author = raw[8:].rstrip("~").strip()
        elif raw.startswith("#VERSION "):
            pass
        elif raw.startswith("#CLIMATE "):
            parts = _parse_ints(raw[9:], 3, 0)
            area.weather_x, area.weather_y = parts[0], parts[1]
        elif raw == "#RANGES":
            rng_line = reader.read_line().strip()
            area.ranges = _parse_ints(rng_line, 4, 0)
            if reader.peek_line().strip() == "$":
                reader.read_line()
        elif raw.startswith("#RESETMSG "):
            area.resetmsg = raw[10:].rstrip("~").strip()
        elif raw == "#FLAGS":
            reader.read_line()
        elif raw.startswith("#ECONOMY "):
            econ = _parse_ints(raw[9:], 2, 0)
            area.low_economy, area.high_economy = econ[0], econ[1]
        elif raw == "#MOBILES":
            _parse_legacy_mobiles(reader, area)
        elif raw == "#OBJECTS":
            _parse_legacy_objects(reader, area)
        elif raw == "#ROOMS":
            _parse_legacy_rooms(reader, area)
        elif raw == "#RESETS":
            _parse_legacy_resets(reader, area)
        elif raw == "#SHOPS":
            _parse_legacy_shops(reader, area)
        elif raw == "#REPAIRS":
            _parse_legacy_repairs(reader, area)
        elif raw == "#SPECIALS":
            _parse_legacy_specials(reader, area)
        elif raw.startswith("#AUTHOR"):
            _, rest = _split_key_rest(raw)
            area.author = reader.read_tilde_string(rest).strip()
        elif raw.startswith("#RANGES"):
            _, rest = _split_key_rest(raw)
            area.ranges = _parse_ints(rest or reader.read_line(), 4, 0)
        elif raw.startswith("#ECONOMY"):
            _, rest = _split_key_rest(raw)
            econ = _parse_ints(rest or reader.read_line(), 2, 0)
            area.low_economy, area.high_economy = econ[0], econ[1]
        elif raw.startswith("#RESETMSG"):
            _, rest = _split_key_rest(raw)
            area.reset_msg = reader.read_tilde_string(rest).strip()
        elif raw.startswith("#FLAGS"):
            _, rest = _split_key_rest(raw)
            area.flags = reader.read_tilde_string(rest).split()

    if not explicit_vnums:
        all_vnums = (
            [r.vnum for r in area.rooms]
            + [m.vnum for m in area.mobiles]
            + [o.vnum for o in area.objects]
        )
        if all_vnums:
            area.vnums = (min(all_vnums), max(all_vnums))

    return area


def _parse_areadata(reader: _LineReader, area: AreaFile) -> bool:
    explicit_vnums = False
    while not reader.eof():
        raw = reader.read_line().strip()
        if not raw:
            continue
        if raw in ("#ENDAREA", "#ENDAREADATA"):
            break
        if raw.startswith("#"):
            reader.idx -= 1
            break

        key, rest = _split_key_rest(raw)
        if key == "version":
            area.version = int(rest.split()[0]) if rest else 1000
        elif key == "name":
            area.name = reader.read_tilde_string(rest).strip()
        elif key == "author":
            area.author = reader.read_tilde_string(rest).strip()
        elif key == "credits":
            area.credits = reader.read_tilde_string(rest).strip()
        elif key == "vnums":
            vals = _parse_ints(rest, 2, 100)
            area.vnums = (vals[0], vals[1])
            explicit_vnums = True
        elif key == "ranges":
            area.ranges = _parse_ints(rest, 4, 0)
        elif key == "weatherx":
            area.weather_x = int(rest.split()[0]) if rest else 0
        elif key == "weathery":
            area.weather_y = int(rest.split()[0]) if rest else 0
        elif key == "economy":
            vals = _parse_ints(rest, 2, 0)
            area.low_economy, area.high_economy = vals[0], vals[1]
        elif key == "resetmsg":
            area.reset_msg = reader.read_tilde_string(rest).strip()
        elif key == "resetfreq":
            area.reset_freq = int(rest.split()[0]) if rest else 15
        elif key == "flags":
            area.flags = reader.read_tilde_string(rest).split()
        else:
            reader.read_unknown_value(rest)
    return explicit_vnums


def _parse_mudprog(reader: _LineReader) -> MudProg:
    mp = MudProg()
    while not reader.eof():
        raw = reader.read_line().strip()
        if not raw:
            continue
        if raw in ("#ENDPROG", "#ENDMUDPROG"):
            break
        key, rest = _split_key_rest(raw)
        if key == "progtype":
            mp.type = reader.read_tilde_string(rest).strip()
        elif key == "arglist":
            mp.arglist = reader.read_tilde_string(rest).strip()
        elif key == "comlist":
            mp.comlist = reader.read_tilde_string(rest)
        else:
            reader.read_unknown_value(rest)
    return mp


def _parse_exdesc(reader: _LineReader) -> ExtraDesc:
    ed = ExtraDesc()
    while not reader.eof():
        raw = reader.read_line().strip()
        if not raw:
            continue
        if raw == "#ENDEXDESC":
            break
        key, rest = _split_key_rest(raw)
        if key == "exdesckey":
            ed.keywords = reader.read_tilde_string(rest).strip()
        elif key == "exdesc":
            ed.description = reader.read_tilde_string(rest)
        else:
            reader.read_unknown_value(rest)
    return ed


def _parse_mobile(reader: _LineReader) -> MobileData:
    mob = MobileData()
    while not reader.eof():
        raw = reader.read_line().strip()
        if not raw:
            continue
        if raw == "#ENDMOBILE":
            break
        if raw == "#MUDPROG":
            mob.mudprogs.append(_parse_mudprog(reader))
            continue
        if raw == "#SHOP":
            mob.shop = _parse_shop_block(reader)
            continue
        if raw == "#REPAIR":
            mob.repair = _parse_repair_block(reader)
            continue

        key, rest = _split_key_rest(raw)
        if key == "vnum":
            mob.vnum = int(rest.split()[0])
        elif key == "keywords":
            mob.keywords = reader.read_tilde_string(rest).strip()
        elif key == "short":
            mob.short_desc = reader.read_tilde_string(rest).strip()
        elif key == "long":
            mob.long_desc = reader.read_tilde_string(rest)
        elif key == "desc":
            mob.description = reader.read_tilde_string(rest)
        elif key == "race":
            mob.race = reader.read_tilde_string(rest).strip()
        elif key == "class":
            mob.mob_class = reader.read_tilde_string(rest).strip()
        elif key == "position":
            mob.position = reader.read_tilde_string(rest).strip()
        elif key == "defpos":
            mob.def_position = reader.read_tilde_string(rest).strip()
        elif key == "gender":
            mob.gender = reader.read_tilde_string(rest).strip()
        elif key == "specfun":
            mob.specfun = reader.read_tilde_string(rest).strip()
        elif key == "actflags":
            mob.act_flags = reader.read_tilde_string(rest).split()
        elif key == "affected":
            mob.affected_flags = reader.read_tilde_string(rest).split()
        elif key == "stats1":
            mob.stats1 = _parse_ints(rest, 8, 0)
        elif key == "stats2":
            mob.stats2 = _parse_ints(rest, 6, 0)
        elif key == "stats3":
            mob.stats3 = _parse_ints(rest, 4, 0)
        elif key == "stats4":
            mob.stats4 = _parse_ints(rest, 5, 0)
        elif key == "attribs":
            mob.attribs = _parse_ints(rest, 7, 13)
        elif key == "saves":
            mob.saves = _parse_ints(rest, 5, 0)
        elif key == "speaks":
            mob.speaks = reader.read_tilde_string(rest).split()
        elif key == "speaking":
            mob.speaking = reader.read_tilde_string(rest).strip()
        elif key == "numattacks":
            mob.num_attacks = float(rest.split()[0]) if rest else 0.0
        elif key == "bodyparts":
            mob.bodyparts = reader.read_tilde_string(rest).split()
        elif key == "resist":
            mob.resist = reader.read_tilde_string(rest).split()
        elif key == "immune":
            mob.immune = reader.read_tilde_string(rest).split()
        elif key == "suscept":
            mob.suscept = reader.read_tilde_string(rest).split()
        elif key == "attacks":
            mob.attacks = reader.read_tilde_string(rest).split()
        elif key == "defenses":
            mob.defenses = reader.read_tilde_string(rest).split()
        elif key == "shopdata":
            vals = _parse_ints(rest, 9, 0)
            mob.shop = ShopData(
                buy_types=vals[0:5],
                profit_buy=vals[5] if vals[5] else 120,
                profit_sell=vals[6] if vals[6] else 90,
                open_hour=vals[7],
                close_hour=vals[8] if vals[8] else 23,
            )
        elif key == "repairdata":
            vals = _parse_ints(rest, 7, 0)
            mob.repair = RepairData(
                fix_types=vals[0:3],
                profit_fix=vals[3] if vals[3] else 100,
                shop_type=vals[4] if vals[4] else 1,
                open_hour=vals[5],
                close_hour=vals[6] if vals[6] else 23,
            )
        else:
            reader.read_unknown_value(rest)
    return mob


def _parse_shop_block(reader: _LineReader) -> ShopData:
    shop = ShopData()
    while not reader.eof():
        raw = reader.read_line().strip()
        if not raw:
            continue
        if raw == "#ENDSHOP":
            break
        key, rest = _split_key_rest(raw)
        if key == "buytypes":
            shop.buy_types = _parse_ints(rest, 5, 0)
        elif key == "profitbuy":
            shop.profit_buy = int(rest.split()[0])
        elif key == "profitsell":
            shop.profit_sell = int(rest.split()[0])
        elif key == "openhour":
            shop.open_hour = int(rest.split()[0])
        elif key == "closehour":
            shop.close_hour = int(rest.split()[0])
        else:
            reader.read_unknown_value(rest)
    return shop


def _parse_repair_block(reader: _LineReader) -> RepairData:
    rep = RepairData()
    while not reader.eof():
        raw = reader.read_line().strip()
        if not raw:
            continue
        if raw == "#ENDREPAIR":
            break
        key, rest = _split_key_rest(raw)
        if key == "fixtypes":
            rep.fix_types = _parse_ints(rest, 3, 0)
        elif key == "profitfix":
            rep.profit_fix = int(rest.split()[0])
        elif key == "shoptype":
            rep.shop_type = int(rest.split()[0])
        elif key == "openhour":
            rep.open_hour = int(rest.split()[0])
        elif key == "closehour":
            rep.close_hour = int(rest.split()[0])
        else:
            reader.read_unknown_value(rest)
    return rep


def _parse_object(reader: _LineReader) -> ObjectData:
    obj = ObjectData()
    while not reader.eof():
        raw = reader.read_line().strip()
        if not raw:
            continue
        if raw == "#ENDOBJECT":
            break
        if raw == "#EXDESC":
            obj.extra_descs.append(_parse_exdesc(reader))
            continue
        if raw == "#MUDPROG":
            obj.mudprogs.append(_parse_mudprog(reader))
            continue

        key, rest = _split_key_rest(raw)
        if key == "vnum":
            obj.vnum = int(rest.split()[0])
        elif key == "keywords":
            obj.keywords = reader.read_tilde_string(rest).strip()
        elif key == "short":
            obj.short_desc = reader.read_tilde_string(rest).strip()
        elif key == "long":
            obj.long_desc = reader.read_tilde_string(rest).strip()
        elif key == "action":
            obj.action_desc = reader.read_tilde_string(rest).strip()
        elif key == "type":
            obj.item_type = reader.read_tilde_string(rest).strip()
        elif key == "flags":
            obj.flags = reader.read_tilde_string(rest).split()
        elif key in ("wflags", "wearflags"):
            obj.wear_flags = reader.read_tilde_string(rest).split()
        elif key == "layers":
            obj.layers = int(rest.split()[0]) if rest else 0
        elif key == "values":
            obj.values = _parse_ints(rest, 6, 0)
        elif key == "stats":
            obj.stats = _parse_ints(rest, 5, 0)
        elif key == "spells":
            obj.spells = _parse_spells_line(rest)
        elif key == "affect":
            obj.affects.append(rest.strip())
        else:
            reader.read_unknown_value(rest)
    return obj


def _parse_exit(reader: _LineReader) -> ExitData:
    ex = ExitData()
    while not reader.eof():
        raw = reader.read_line().strip()
        if not raw:
            continue
        if raw == "#ENDEXIT":
            break
        key, rest = _split_key_rest(raw)
        if key == "direction":
            ex.direction = reader.read_tilde_string(rest).strip()
        elif key == "toroom":
            ex.to_room = int(rest.split()[0])
        elif key == "key":
            ex.key = int(rest.split()[0])
        elif key == "flags":
            ex.flags = reader.read_tilde_string(rest).split()
        elif key == "keywords":
            ex.keywords = reader.read_tilde_string(rest).strip()
        elif key == "desc":
            ex.description = reader.read_tilde_string(rest)
        elif key == "distance":
            ex.distance = int(rest.split()[0])
        elif key == "pull":
            ex.pull = int(rest.split()[0])
        elif key == "pulltype":
            ex.pulltype = int(rest.split()[0])
        else:
            reader.read_unknown_value(rest)
    return ex


def _parse_room(reader: _LineReader) -> RoomData:
    room = RoomData()
    while not reader.eof():
        raw = reader.read_line().strip()
        if not raw:
            continue
        if raw == "#ENDROOM":
            break
        if raw == "#EXIT":
            room.exits.append(_parse_exit(reader))
            continue
        if raw == "#EXDESC":
            room.extra_descs.append(_parse_exdesc(reader))
            continue
        if raw == "#MUDPROG":
            room.mudprogs.append(_parse_mudprog(reader))
            continue

        key, rest = _split_key_rest(raw)
        if key == "vnum":
            room.vnum = int(rest.split()[0])
        elif key == "name":
            room.name = reader.read_tilde_string(rest).strip()
        elif key == "sector":
            room.sector = reader.read_tilde_string(rest).strip()
        elif key == "flags":
            room.flags = reader.read_tilde_string(rest).split()
        elif key == "desc":
            room.description = reader.read_tilde_string(rest)
        elif key == "teledelay":
            room.teledelay = int(rest.split()[0])
        elif key == "televnum":
            room.televnum = int(rest.split()[0])
        elif key == "tunnel":
            room.tunnel = int(rest.split()[0])
        elif key == "reset":
            parts = rest.split()
            if parts:
                cmd = parts[0]
                nums = _parse_ints(" ".join(parts[1:]), 5, 0)
                room.resets.append(
                    ResetData(
                        command=cmd,
                        extra=nums[0],
                        arg1=nums[1],
                        arg2=nums[2],
                        arg3=nums[3],
                        arg4=nums[4],
                    )
                )
        else:
            reader.read_unknown_value(rest)
    return room


# ==========================================
# Legacy Smaug 1.4a / 1.8b Section Importers
# ==========================================

def _parse_legacy_mobiles(reader: _LineReader, area: AreaFile):
    while not reader.eof():
        line = reader.read_line().strip()
        if not line:
            continue
        if line == "#0":
            break
        if line.startswith("#"):
            vnum = int(line[1:].split()[0])
            mob = MobileData(vnum=vnum)
            mob.keywords = reader.read_tilde_string().strip()
            mob.short_desc = reader.read_tilde_string().strip()
            mob.long_desc = reader.read_tilde_string()
            mob.description = reader.read_tilde_string()

            l1 = reader.read_line().strip().split()
            mob_type = l1[-1].upper() if l1 and l1[-1].upper() in ("C", "S") else "S"

            l2 = reader.read_line().strip().split()
            level = int(l2[0]) if len(l2) > 0 and l2[0].lstrip("-").isdigit() else 1
            hitroll = int(l2[1]) if len(l2) > 1 and l2[1].lstrip("-").isdigit() else 0
            ac = int(l2[2]) if len(l2) > 2 and l2[2].lstrip("-").isdigit() else 0
            hp_num, hp_size, hp_plus = 1, 1, 10
            if len(l2) > 3:
                m = re.match(r"(-?\d+)d(-?\d+)([+-]\d+)?", l2[3])
                if m:
                    hp_num = int(m.group(1))
                    hp_size = int(m.group(2))
                    hp_plus = int(m.group(3) or 0)
            dam_num, dam_size, dam_plus = 1, 4, 0
            if len(l2) > 4:
                m = re.match(r"(-?\d+)d(-?\d+)([+-]\d+)?", l2[4])
                if m:
                    dam_num = int(m.group(1))
                    dam_size = int(m.group(2))
                    dam_plus = int(m.group(3) or 0)

            l3 = reader.read_line().strip().split()
            gold = int(l3[0]) if len(l3) > 0 and l3[0].lstrip("-").isdigit() else 0
            exp = int(l3[1]) if len(l3) > 1 and l3[1].lstrip("-").isdigit() else 0

            l4 = reader.read_line().strip().split()
            pos_map = {"4": "sleeping", "5": "resting", "6": "sitting", "7": "fighting", "8": "standing"}
            gen_map = {"0": "neutral", "1": "male", "2": "female"}
            if len(l4) > 0:
                mob.position = pos_map.get(l4[0], "standing")
            if len(l4) > 1:
                mob.def_position = pos_map.get(l4[1], "standing")
            if len(l4) > 2:
                mob.gender = gen_map.get(l4[2], "neutral")

            mob.stats1 = [0, level, hitroll, ac, gold, exp, 0, 0]
            mob.stats2 = [hp_num, hp_size, hp_plus, 0, 0, 0]
            mob.stats3 = [dam_num, dam_size, dam_plus, 0]

            if mob_type == "C":
                mob.attribs = _parse_ints(reader.read_line(), 7, 13)
                mob.saves = _parse_ints(reader.read_line(), 5, 0)
                l7 = reader.read_line().strip().split()
                if len(l7) > 6:
                    try:
                        mob.num_attacks = float(l7[6])
                    except ValueError:
                        pass
                reader.read_line()

            while not reader.eof():
                nxt = reader.peek_line().strip()
                if nxt.startswith("#"):
                    break
                if nxt.startswith(">"):
                    prog_hdr = reader.read_line().strip()[1:].strip()
                    parts = prog_hdr.split(None, 1)
                    ptype = parts[0] if parts else "greet_prog"
                    arglist = parts[1] if len(parts) > 1 else ""
                    code = reader.read_tilde_string()
                    mob.mudprogs.append(MudProg(type=ptype, arglist=arglist, comlist=code))
                elif nxt == "|":
                    reader.read_line()
                    break
                else:
                    reader.read_line()

            area.mobiles.append(mob)


def _parse_legacy_objects(reader: _LineReader, area: AreaFile):
    while not reader.eof():
        line = reader.read_line().strip()
        if not line:
            continue
        if line == "#0":
            break
        if line.startswith("#"):
            vnum = int(line[1:].split()[0])
            obj = ObjectData(vnum=vnum)
            obj.keywords = reader.read_tilde_string().strip()
            obj.short_desc = reader.read_tilde_string().strip()
            obj.long_desc = reader.read_tilde_string().strip()
            obj.action_desc = reader.read_tilde_string().strip()
            reader.read_line()  # type/flags/wear
            obj.values = _parse_ints(reader.read_line(), 6, 0)
            obj.stats = _parse_ints(reader.read_line(), 5, 0)
            while not reader.eof():
                nxt = reader.peek_line().strip()
                if nxt.startswith("#"):
                    break
                if nxt == "E":
                    reader.read_line()
                    kw = reader.read_tilde_string().strip()
                    desc = reader.read_tilde_string()
                    obj.extra_descs.append(ExtraDesc(kw, desc))
                elif nxt == "A":
                    reader.read_line()
                    obj.affects.append(reader.read_line().strip())
                elif nxt.startswith(">"):
                    reader.read_line()
                    reader.read_tilde_string()
                else:
                    reader.read_line()
            area.objects.append(obj)


def _parse_legacy_rooms(reader: _LineReader, area: AreaFile):
    dir_names = ["north", "east", "south", "west", "up", "down", "northeast", "northwest", "southeast", "southwest"]
    while not reader.eof():
        line = reader.read_line().strip()
        if not line:
            continue
        if line == "#0":
            break
        if line.startswith("#"):
            vnum = int(line[1:].split()[0])
            room = RoomData(vnum=vnum)
            room.name = reader.read_tilde_string().strip()
            room.description = reader.read_tilde_string()
            reader.read_line()  # area_num room_flags sector
            while not reader.eof():
                nxt = reader.peek_line().strip()
                if nxt == "S":
                    reader.read_line()
                    break
                if nxt.startswith("D"):
                    d_idx = int(reader.read_line()[1:].split()[0])
                    ex_desc = reader.read_tilde_string()
                    ex_kw = reader.read_tilde_string().strip()
                    vals = _parse_ints(reader.read_line(), 3, 0)
                    d_name = dir_names[d_idx] if 0 <= d_idx < len(dir_names) else "north"
                    room.exits.append(
                        ExitData(direction=d_name, description=ex_desc, keywords=ex_kw, key=vals[1], to_room=vals[2])
                    )
                elif nxt == "E":
                    reader.read_line()
                    kw = reader.read_tilde_string().strip()
                    desc = reader.read_tilde_string()
                    room.extra_descs.append(ExtraDesc(kw, desc))
                elif nxt.startswith(">"):
                    reader.read_line()
                    reader.read_tilde_string()
                else:
                    reader.read_line()
            area.rooms.append(room)


def _parse_legacy_resets(reader: _LineReader, area: AreaFile):
    room_map = {r.vnum: r for r in area.rooms}
    last_room: Optional[RoomData] = None
    while not reader.eof():
        line = reader.read_line().strip()
        if not line or line.startswith("*"):
            continue
        if line == "S":
            break
        parts = line.split()
        cmd = parts[0].upper()
        nums = _parse_ints(" ".join(parts[1:]), 5, 0)
        res = ResetData(command=cmd, extra=nums[0], arg1=nums[1], arg2=nums[2], arg3=nums[3], arg4=nums[4])
        if cmd in ("M", "O") and nums[3] in room_map:
            last_room = room_map[nums[3]]
        elif cmd in ("D", "T") and nums[1] in room_map:
            last_room = room_map[nums[1]]
        if last_room is not None:
            last_room.resets.append(res)


def _parse_legacy_shops(reader: _LineReader, area: AreaFile):
    mob_map = {m.vnum: m for m in area.mobiles}
    while not reader.eof():
        line = reader.read_line().strip()
        if not line or line.startswith("*"):
            continue
        if line == "0":
            break
        nums = _parse_ints(line, 10, 0)
        if nums[0] in mob_map:
            mob_map[nums[0]].shop = ShopData(
                buy_types=nums[1:6],
                profit_buy=nums[6],
                profit_sell=nums[7],
                open_hour=nums[8],
                close_hour=nums[9],
            )


def _parse_legacy_repairs(reader: _LineReader, area: AreaFile):
    mob_map = {m.vnum: m for m in area.mobiles}
    while not reader.eof():
        line = reader.read_line().strip()
        if not line or line.startswith("*"):
            continue
        if line == "0":
            break
        nums = _parse_ints(line, 8, 0)
        if nums[0] in mob_map:
            mob_map[nums[0]].repair = RepairData(
                fix_types=nums[1:4],
                profit_fix=nums[4],
                shop_type=nums[5],
                open_hour=nums[6],
                close_hour=nums[7],
            )


def _parse_legacy_specials(reader: _LineReader, area: AreaFile):
    mob_map = {m.vnum: m for m in area.mobiles}
    while not reader.eof():
        line = reader.read_line().strip()
        if not line or line.startswith("*"):
            continue
        if line == "S":
            break
        parts = line.split()
        if len(parts) >= 3 and parts[0].upper() == "M" and parts[1].isdigit():
            vnum = int(parts[1])
            if vnum in mob_map:
                mob_map[vnum].specfun = parts[2]


# ==========================================
# SmaugFUSS #FUSSAREA Serializer
# ==========================================

def _clean_tilde(s: str) -> str:
    return (s or "").replace("~", "-")


def serialize_area_file(area: AreaFile) -> str:
    out: List[str] = []
    out.append("#FUSSAREA")
    out.append("#AREADATA")
    out.append(f"Version      {area.version}")
    out.append(f"Name         {_clean_tilde(area.name)}~")
    out.append(f"Author       {_clean_tilde(area.author)}~")
    if area.credits:
        out.append(f"Credits      {_clean_tilde(area.credits)}~")
    out.append(f"Vnums        {area.vnums[0]} {area.vnums[1]}")
    rng = (area.ranges + [0] * 4)[:4]
    out.append(f"Ranges       {rng[0]} {rng[1]} {rng[2]} {rng[3]}")
    out.append(f"WeatherX     {area.weather_x}")
    out.append(f"WeatherY     {area.weather_y}")
    out.append(f"Economy      {area.low_economy} {area.high_economy}")
    if area.reset_msg:
        out.append(f"ResetMsg     {_clean_tilde(area.reset_msg)}~")
    out.append(f"ResetFreq    {area.reset_freq}")
    if area.flags:
        out.append(f"Flags        {' '.join(area.flags)}~")
    out.append("#ENDAREADATA\n")

    for mob in area.mobiles:
        out.append("#MOBILE")
        out.append(f"Vnum       {mob.vnum}")
        out.append(f"Keywords   {_clean_tilde(mob.keywords)}~")
        out.append(f"Short      {_clean_tilde(mob.short_desc)}~")
        out.append(f"Long       {_clean_tilde(mob.long_desc)}\n~")
        if mob.description:
            out.append(f"Desc       {_clean_tilde(mob.description)}\n~")
        out.append(f"Race       {_clean_tilde(mob.race)}~")
        out.append(f"Class      {_clean_tilde(mob.mob_class)}~")
        out.append(f"Position   {_clean_tilde(mob.position)}~")
        out.append(f"DefPos     {_clean_tilde(mob.def_position)}~")
        if mob.specfun:
            out.append(f"Specfun    {_clean_tilde(mob.specfun)}~")
        out.append(f"Gender     {_clean_tilde(mob.gender)}~")
        if mob.act_flags:
            out.append(f"Actflags   {' '.join(mob.act_flags)}~")
        if mob.affected_flags:
            out.append(f"Affected   {' '.join(mob.affected_flags)}~")
        out.append(f"Stats1     {' '.join(str(x) for x in mob.stats1)}")
        out.append(f"Stats2     {' '.join(str(x) for x in mob.stats2)}")
        out.append(f"Stats3     {' '.join(str(x) for x in mob.stats3)}")
        out.append(f"Stats4     {' '.join(str(x) for x in mob.stats4)}")
        out.append(f"Attribs    {' '.join(str(x) for x in mob.attribs)}")
        out.append(f"Saves      {' '.join(str(x) for x in mob.saves)}")
        if mob.speaks:
            out.append(f"Speaks     {' '.join(mob.speaks)}~")
        if mob.speaking:
            out.append(f"Speaking   {_clean_tilde(mob.speaking)}~")
        if mob.num_attacks > 0:
            out.append(f"NumAttacks {mob.num_attacks}")
        if mob.bodyparts:
            out.append(f"Bodyparts  {' '.join(mob.bodyparts)}~")
        if mob.resist:
            out.append(f"Resist     {' '.join(mob.resist)}~")
        if mob.immune:
            out.append(f"Immune     {' '.join(mob.immune)}~")
        if mob.suscept:
            out.append(f"Suscept    {' '.join(mob.suscept)}~")
        if mob.attacks:
            out.append(f"Attacks    {' '.join(mob.attacks)}~")
        if mob.defenses:
            out.append(f"Defenses   {' '.join(mob.defenses)}~")

        if mob.shop:
            bt = (mob.shop.buy_types + [0] * 5)[:5]
            out.append(
                f"ShopData   {bt[0]} {bt[1]} {bt[2]} {bt[3]} {bt[4]} "
                f"{mob.shop.profit_buy} {mob.shop.profit_sell} "
                f"{mob.shop.open_hour} {mob.shop.close_hour}"
            )

        if mob.repair:
            ft = (mob.repair.fix_types + [0] * 3)[:3]
            out.append(
                f"RepairData {ft[0]} {ft[1]} {ft[2]} "
                f"{mob.repair.profit_fix} {mob.repair.shop_type} "
                f"{mob.repair.open_hour} {mob.repair.close_hour}"
            )

        for mp in mob.mudprogs:
            out.append("#MUDPROG")
            out.append(f"Progtype  {_clean_tilde(mp.type)}~")
            out.append(f"Arglist   {_clean_tilde(mp.arglist)}~")
            out.append(f"Comlist   {_clean_tilde(mp.comlist)}\n~")
            out.append("#ENDPROG")

        out.append("#ENDMOBILE\n")

    for obj in area.objects:
        out.append("#OBJECT")
        out.append(f"Vnum     {obj.vnum}")
        out.append(f"Keywords {_clean_tilde(obj.keywords)}~")
        out.append(f"Type     {_clean_tilde(obj.item_type)}~")
        out.append(f"Short    {_clean_tilde(obj.short_desc)}~")
        out.append(f"Long     {_clean_tilde(obj.long_desc)}~")
        if obj.action_desc:
            out.append(f"Action   {_clean_tilde(obj.action_desc)}~")
        if obj.flags:
            out.append(f"Flags    {' '.join(obj.flags)}~")
        if obj.wear_flags:
            out.append(f"WFlags   {' '.join(obj.wear_flags)}~")
        if obj.layers:
            out.append(f"Layers   {obj.layers}")
        out.append(f"Values   {' '.join(str(x) for x in obj.values)}")
        out.append(f"Stats    {' '.join(str(x) for x in obj.stats)}")
        if obj.item_type in ("potion", "scroll", "pill", "wand", "staff", "salve") or any(
            s != "NONE" for s in obj.spells
        ):
            sp = (obj.spells + ["NONE"] * 3)[:3]
            out.append(f"Spells   '{_clean_tilde(sp[0])}' '{_clean_tilde(sp[1])}' '{_clean_tilde(sp[2])}'")
        for aff in obj.affects:
            out.append(f"Affect   {aff}")
        for ed in obj.extra_descs:
            out.append("#EXDESC")
            out.append(f"ExDescKey    {_clean_tilde(ed.keywords)}~")
            out.append(f"ExDesc       {_clean_tilde(ed.description)}\n~")
            out.append("#ENDEXDESC")
        for mp in obj.mudprogs:
            out.append("#MUDPROG")
            out.append(f"Progtype  {_clean_tilde(mp.type)}~")
            out.append(f"Arglist   {_clean_tilde(mp.arglist)}~")
            out.append(f"Comlist   {_clean_tilde(mp.comlist)}\n~")
            out.append("#ENDPROG")
        out.append("#ENDOBJECT\n")

    for room in area.rooms:
        out.append("#ROOM")
        out.append(f"Vnum     {room.vnum}")
        out.append(f"Name     {_clean_tilde(room.name)}~")
        out.append(f"Sector   {_clean_tilde(room.sector)}~")
        if room.flags:
            out.append(f"Flags    {' '.join(room.flags)}~")
        if room.teledelay:
            out.append(f"TeleDelay {room.teledelay}")
        if room.televnum:
            out.append(f"TeleVnum  {room.televnum}")
        if room.tunnel:
            out.append(f"Tunnel   {room.tunnel}")
        out.append(f"Desc     {_clean_tilde(room.description)}\n~")

        for ex in room.exits:
            out.append("#EXIT")
            out.append(f"Direction {_clean_tilde(ex.direction)}~")
            out.append(f"ToRoom    {ex.to_room}")
            if ex.key != -1:
                out.append(f"Key       {ex.key}")
            if ex.flags:
                out.append(f"Flags     {' '.join(ex.flags)}~")
            if ex.keywords:
                out.append(f"Keywords  {_clean_tilde(ex.keywords)}~")
            if ex.distance:
                out.append(f"Distance  {ex.distance}")
            if ex.pull:
                out.append(f"Pull      {ex.pull}")
            if ex.pulltype:
                out.append(f"Pulltype  {ex.pulltype}")
            if ex.description:
                out.append(f"Desc      {_clean_tilde(ex.description)}\n~")
            out.append("#ENDEXIT\n")

        for ed in room.extra_descs:
            out.append("#EXDESC")
            out.append(f"ExDescKey    {_clean_tilde(ed.keywords)}~")
            out.append(f"ExDesc       {_clean_tilde(ed.description)}\n~")
            out.append("#ENDEXDESC")

        for res in room.resets:
            out.append(f"Reset    {res.command} {res.extra} {res.arg1} {res.arg2} {res.arg3}")

        for mp in room.mudprogs:
            out.append("#MUDPROG")
            out.append(f"Progtype  {_clean_tilde(mp.type)}~")
            out.append(f"Arglist   {_clean_tilde(mp.arglist)}~")
            out.append(f"Comlist   {_clean_tilde(mp.comlist)}\n~")
            out.append("#ENDPROG")

        out.append("#ENDROOM\n")

    out.append("#$")
    return "\n".join(out) + "\n"
