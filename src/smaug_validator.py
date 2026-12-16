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

from dataclasses import dataclass
from typing import List, Optional
from smaug_parser import AreaFile
from smaug_mud_loader import MudContext


@dataclass
class ValidationIssue:
    severity: str   # "ERROR" or "WARNING"
    entity: str     # e.g., "Room 105", "Mobile 102", "Area Header"
    message: str


def validate_area(area: AreaFile, mud_ctx: Optional[MudContext] = None) -> List[ValidationIssue]:
    issues: List[ValidationIssue] = []
    min_vnum, max_vnum = area.vnums

    if min_vnum > max_vnum:
        issues.append(ValidationIssue(
            "ERROR", "Area Header",
            f"Min VNUM ({min_vnum}) is greater than Max VNUM ({max_vnum})."
        ))

    mob_vnums = set()
    obj_vnums = set()
    room_vnums = set()

    ext_rooms = mud_ctx.external_rooms if mud_ctx else {}
    ext_mobs = mud_ctx.external_mobiles if mud_ctx else {}
    ext_objs = mud_ctx.external_objects if mud_ctx else {}

    # 1. Check Mobiles
    for mob in area.mobiles:
        label = f"Mobile {mob.vnum}"
        if mob.vnum in mob_vnums:
            issues.append(ValidationIssue("ERROR", label, "Duplicate mobile VNUM."))
        mob_vnums.add(mob.vnum)

        if not (min_vnum <= mob.vnum <= max_vnum):
            issues.append(ValidationIssue(
                "ERROR", label,
                f"VNUM {mob.vnum} is outside area range ({min_vnum}-{max_vnum})."
            ))
        if not mob.keywords.strip():
            issues.append(ValidationIssue("WARNING", label, "Missing keywords."))
        if not mob.short_desc.strip():
            issues.append(ValidationIssue("WARNING", label, "Missing short description."))

    # 2. Check Objects
    for obj in area.objects:
        label = f"Object {obj.vnum}"
        if obj.vnum in obj_vnums:
            issues.append(ValidationIssue("ERROR", label, "Duplicate object VNUM."))
        obj_vnums.add(obj.vnum)

        if not (min_vnum <= obj.vnum <= max_vnum):
            issues.append(ValidationIssue(
                "ERROR", label,
                f"VNUM {obj.vnum} is outside area range ({min_vnum}-{max_vnum})."
            ))
        if len(obj.values) != 6:
            issues.append(ValidationIssue(
                "ERROR", label,
                f"Expected 6 values (v0-v5), found {len(obj.values)}."
            ))
        if not obj.keywords.strip():
            issues.append(ValidationIssue("WARNING", label, "Missing keywords."))

    # 3. Collect Room VNUMs
    for room in area.rooms:
        label = f"Room {room.vnum}"
        if room.vnum in room_vnums:
            issues.append(ValidationIssue("ERROR", label, "Duplicate room VNUM."))
        room_vnums.add(room.vnum)

        if not (min_vnum <= room.vnum <= max_vnum):
            issues.append(ValidationIssue(
                "ERROR", label,
                f"VNUM {room.vnum} is outside area range ({min_vnum}-{max_vnum})."
            ))

    # 4. Check Room Exits & Resets
    for room in area.rooms:
        label = f"Room {room.vnum}"
        seen_dirs = set()

        for ex in room.exits:
            if ex.direction in seen_dirs:
                issues.append(ValidationIssue(
                    "ERROR", label,
                    f"Duplicate exit direction '{ex.direction}'."
                ))
            seen_dirs.add(ex.direction)

            if ex.to_room != -1 and ex.to_room not in room_vnums:
                if min_vnum <= ex.to_room <= max_vnum:
                    issues.append(ValidationIssue(
                        "ERROR", label,
                        f"Exit '{ex.direction}' points to non-existent local room {ex.to_room}."
                    ))
                elif ex.to_room not in ext_rooms:
                    issues.append(ValidationIssue(
                        "WARNING", label,
                        f"Exit '{ex.direction}' links to external/unverified room {ex.to_room}."
                    ))

            if ex.key > 0 and ex.key not in obj_vnums and ex.key not in ext_objs:
                issues.append(ValidationIssue(
                    "WARNING", label,
                    f"Exit '{ex.direction}' requires key {ex.key}, which was not found in this area or loaded MUD files."
                ))

        last_mob = None
        last_obj = None

        for idx, r in enumerate(room.resets):
            cmd = r.command.upper()
            if cmd == "M":
                last_mob = r.arg1
                if r.arg1 not in mob_vnums and r.arg1 not in ext_mobs:
                    issues.append(ValidationIssue(
                        "WARNING", label,
                        f"Reset #{idx + 1} (M) spawns unverified mobile {r.arg1}."
                    ))
                if r.arg3 != room.vnum:
                    issues.append(ValidationIssue(
                        "ERROR", label,
                        f"Reset #{idx + 1} (M) targets room {r.arg3} instead of current room {room.vnum}."
                    ))

            elif cmd == "O":
                last_obj = r.arg1
                if r.arg1 not in obj_vnums and r.arg1 not in ext_objs:
                    issues.append(ValidationIssue(
                        "WARNING", label,
                        f"Reset #{idx + 1} (O) spawns unverified object {r.arg1}."
                    ))
                if r.arg3 != room.vnum:
                    issues.append(ValidationIssue(
                        "ERROR", label,
                        f"Reset #{idx + 1} (O) targets room {r.arg3} instead of current room {room.vnum}."
                    ))

            elif cmd in ("G", "E"):
                if last_mob is None:
                    issues.append(ValidationIssue(
                        "ERROR", label,
                        f"Reset #{idx + 1} ({cmd}) has no preceding 'M' mobile reset in this room."
                    ))
                if r.arg1 not in obj_vnums and r.arg1 not in ext_objs:
                    issues.append(ValidationIssue(
                        "WARNING", label,
                        f"Reset #{idx + 1} ({cmd}) references unverified object {r.arg1}."
                    ))

            elif cmd == "P":
                if last_obj is None:
                    issues.append(ValidationIssue(
                        "ERROR", label,
                        f"Reset #{idx + 1} (P) has no preceding 'O' container reset in this room."
                    ))

            elif cmd == "D":
                if r.arg1 != room.vnum:
                    issues.append(ValidationIssue(
                        "ERROR", label,
                        f"Reset #{idx + 1} (D) targets room {r.arg1} instead of current room {room.vnum}."
                    ))

    return issues
