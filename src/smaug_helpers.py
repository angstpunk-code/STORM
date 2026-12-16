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

from copy import deepcopy
from typing import List, Optional, Tuple
from smaug_parser import AreaFile, RoomData, ExitData

REVERSE_DIRECTIONS = {
    "north": "south",
    "south": "north",
    "east": "west",
    "west": "east",
    "up": "down",
    "down": "up",
    "northeast": "southwest",
    "southwest": "northeast",
    "northwest": "southeast",
    "southeast": "northwest",
}


def get_next_free_vnum(area: AreaFile, entity_type: str) -> Optional[int]:
    min_vnum, max_vnum = area.vnums
    if entity_type == "room":
        used = {r.vnum for r in area.rooms}
    elif entity_type == "mobile":
        used = {m.vnum for m in area.mobiles}
    elif entity_type == "object":
        used = {o.vnum for o in area.objects}
    else:
        raise ValueError(f"Unknown entity_type: {entity_type}")

    for vnum in range(min_vnum, max_vnum + 1):
        if vnum not in used:
            return vnum
    return None


def link_rooms(
    area: AreaFile,
    from_vnum: int,
    direction: str,
    to_vnum: int,
    two_way: bool = True,
    door_flags: Optional[list] = None,
    key_vnum: int = -1,
) -> Tuple[bool, str]:
    src = next((r for r in area.rooms if r.vnum == from_vnum), None)
    dst = next((r for r in area.rooms if r.vnum == to_vnum), None)

    if not src or not dst:
        return False, "Source or destination room VNUM not found in this area."

    if any(ex.direction == direction for ex in src.exits):
        return False, f"Room {from_vnum} already has an exit '{direction}'."

    flags = list(door_flags) if door_flags else []
    src.exits.append(ExitData(
        direction=direction,
        to_room=to_vnum,
        flags=flags,
        key=key_vnum,
    ))

    if two_way and direction in REVERSE_DIRECTIONS:
        rev_dir = REVERSE_DIRECTIONS[direction]
        if any(ex.direction == rev_dir for ex in dst.exits):
            return True, f"Linked {from_vnum} -> {to_vnum}, but {to_vnum} already had a '{rev_dir}' exit."
        dst.exits.append(ExitData(
            direction=rev_dir,
            to_room=from_vnum,
            flags=list(flags),
            key=key_vnum,
        ))

    return True, f"Linked room {from_vnum} ({direction}) to {to_vnum}."


def dig_room(
    area: AreaFile,
    from_vnum: int,
    direction: str,
    new_name: str = "An Empty Room",
    two_way: bool = True,
) -> Tuple[Optional[RoomData], str]:
    src = next((r for r in area.rooms if r.vnum == from_vnum), None)
    if not src:
        return None, f"Source room {from_vnum} does not exist."

    new_vnum = get_next_free_vnum(area, "room")
    if new_vnum is None:
        return None, "No free room VNUMs left in this area's range."

    new_room = RoomData(
        vnum=new_vnum,
        name=new_name,
        sector=src.sector,
        flags=list(src.flags),
    )
    area.rooms.append(new_room)
    area.rooms.sort(key=lambda r: r.vnum)

    ok, msg = link_rooms(area, from_vnum, direction, new_vnum, two_way=two_way)
    return (new_room if ok else None), msg


def clone_entity(area: AreaFile, entity_type: str, source_vnum: int) -> Tuple[Optional[object], str]:
    new_vnum = get_next_free_vnum(area, entity_type)
    if new_vnum is None:
        return None, f"No free {entity_type} VNUMs available."

    if entity_type == "mobile":
        src = next((m for m in area.mobiles if m.vnum == source_vnum), None)
        if not src:
            return None, f"Mobile {source_vnum} not found."
        clone = deepcopy(src)
        clone.vnum = new_vnum
        area.mobiles.append(clone)
        area.mobiles.sort(key=lambda m: m.vnum)
        return clone, f"Cloned mobile {source_vnum} to {new_vnum}."

    if entity_type == "object":
        src = next((o for o in area.objects if o.vnum == source_vnum), None)
        if not src:
            return None, f"Object {source_vnum} not found."
        clone = deepcopy(src)
        clone.vnum = new_vnum
        area.objects.append(clone)
        area.objects.sort(key=lambda o: o.vnum)
        return clone, f"Cloned object {source_vnum} to {new_vnum}."

    if entity_type == "room":
        src = next((r for r in area.rooms if r.vnum == source_vnum), None)
        if not src:
            return None, f"Room {source_vnum} not found."
        clone = deepcopy(src)
        clone.vnum = new_vnum
        clone.exits.clear()
        clone.resets.clear()
        area.rooms.append(clone)
        area.rooms.sort(key=lambda r: r.vnum)
        return clone, f"Cloned room {source_vnum} to {new_vnum}."

    return None, f"Unsupported entity type: {entity_type}"


def find_entity_references(area: AreaFile, entity_type: str, vnum: int) -> List[str]:
    refs: List[str] = []
    if entity_type == "room":
        for r in area.rooms:
            if r.vnum == vnum:
                continue
            for ex in r.exits:
                if ex.to_room == vnum:
                    refs.append(f"Room {r.vnum} ({r.name}) exit '{ex.direction}'")
    elif entity_type == "mobile":
        for r in area.rooms:
            for idx, res in enumerate(r.resets):
                if res.command.upper() == "M" and res.arg1 == vnum:
                    refs.append(f"Room {r.vnum} reset #{idx + 1} (M)")
    elif entity_type == "object":
        for r in area.rooms:
            for ex in r.exits:
                if ex.key == vnum:
                    refs.append(f"Room {r.vnum} exit '{ex.direction}' key")
            for idx, res in enumerate(r.resets):
                cmd = res.command.upper()
                if cmd in ("O", "G", "E", "P") and res.arg1 == vnum:
                    refs.append(f"Room {r.vnum} reset #{idx + 1} ({cmd})")
                elif cmd == "P" and res.arg3 == vnum:
                    refs.append(f"Room {r.vnum} reset #{idx + 1} (P container)")
    return refs


def delete_entity(area: AreaFile, entity_type: str, vnum: int, clean_references: bool = True) -> bool:
    if entity_type == "room":
        before = len(area.rooms)
        area.rooms = [r for r in area.rooms if r.vnum != vnum]
        if len(area.rooms) == before:
            return False
        if clean_references:
            for r in area.rooms:
                r.exits = [ex for ex in r.exits if ex.to_room != vnum]
        return True

    if entity_type == "mobile":
        before = len(area.mobiles)
        area.mobiles = [m for m in area.mobiles if m.vnum != vnum]
        if len(area.mobiles) == before:
            return False
        if clean_references:
            for r in area.rooms:
                r.resets = [res for res in r.resets if not (res.command.upper() == "M" and res.arg1 == vnum)]
        return True

    if entity_type == "object":
        before = len(area.objects)
        area.objects = [o for o in area.objects if o.vnum != vnum]
        if len(area.objects) == before:
            return False
        if clean_references:
            for r in area.rooms:
                for ex in r.exits:
                    if ex.key == vnum:
                        ex.key = -1
                r.resets = [
                    res for res in r.resets
                    if not (
                        (res.command.upper() in ("O", "G", "E", "P") and res.arg1 == vnum)
                        or (res.command.upper() == "P" and res.arg3 == vnum)
                    )
                ]
        return True

    return False


def shift_area_vnums(area: AreaFile, new_min_vnum: int) -> Tuple[bool, str]:
    """
    Shifts all local VNUMs in the area so that area.vnums[0] becomes new_min_vnum.
    Automatically updates all local room exits, keys, container/portal/switch values,
    and room resets while leaving external-area VNUMs untouched.
    """
    old_min, old_max = area.vnums
    delta = new_min_vnum - old_min
    if delta == 0:
        return True, "New starting VNUM is identical to the current starting VNUM."
    if new_min_vnum < 1:
        return False, "Starting VNUM must be at least 1."

    local_rooms = {r.vnum for r in area.rooms}
    local_mobs = {m.vnum for m in area.mobiles}
    local_objs = {o.vnum for o in area.objects}

    def map_room(v: int) -> int:
        return v + delta if v in local_rooms else v

    def map_mob(v: int) -> int:
        return v + delta if v in local_mobs else v

    def map_obj(v: int) -> int:
        return v + delta if v in local_objs else v

    def map_any(v: int) -> int:
        if v in local_rooms or v in local_mobs or v in local_objs:
            return v + delta
        return v

    area.vnums = (old_min + delta, old_max + delta)

    for mob in area.mobiles:
        mob.vnum += delta

    for obj in area.objects:
        obj.vnum += delta
        itype = obj.item_type.lower()
        if itype == "container" and len(obj.values) > 2:
            obj.values[2] = map_obj(obj.values[2])
        elif itype == "portal" and len(obj.values) > 3:
            obj.values[3] = map_room(obj.values[3])
        elif itype == "corpse" and len(obj.values) > 3:
            obj.values[3] = map_mob(obj.values[3])
        elif itype in ("switch", "lever", "pullchain", "button", "dial") and len(obj.values) > 1:
            obj.values[1] = map_any(obj.values[1])

    for room in area.rooms:
        room.vnum += delta
        for ex in room.exits:
            ex.to_room = map_room(ex.to_room)
            ex.key = map_obj(ex.key)
        for res in room.resets:
            cmd = res.command.upper()
            if cmd == "M":
                res.arg1 = map_mob(res.arg1)
                res.arg3 = map_room(res.arg3)
            elif cmd == "O":
                res.arg1 = map_obj(res.arg1)
                res.arg3 = map_room(res.arg3)
            elif cmd in ("G", "E"):
                res.arg1 = map_obj(res.arg1)
            elif cmd == "P":
                res.arg1 = map_obj(res.arg1)
                res.arg3 = map_obj(res.arg3)
            elif cmd in ("D", "R"):
                res.arg1 = map_room(res.arg1)

    return True, f"Shifted all local VNUMs by {delta:+d} (New range: {area.vnums[0]}-{area.vnums[1]})."
