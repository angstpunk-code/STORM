[README.md](https://github.com/user-attachments/files/36466620/README.md)
# STORM — Smaug Toolkit for Objects, Rooms, & Mobs

**STORM** is a desktop area editor built in Python and PySide6 for **SmaugFUSS v1.9.9+** (`#FUSSAREA` `Version 1000` KEY'd format) with backward-compatible import support for legacy **SMAUG 1.4a / 1.8b** `.are` files.

---

## Key Features

### 1. Native `#FUSSAREA` Round-Tripping & Legacy Import
* **Full `#FUSSAREA` (`Version 1000`) Support:** Parses and serializes `#AREADATA` (Name, Author, VNUMs, Ranges, Economy, Climate, ResetMsg, Flags), `#MOBILE`, `#OBJECT`, `#ROOM`, `#EXIT`, `#EXDESC`, `#MUDPROG` ... `#ENDPROG`, single-line `ShopData` / multi-line `#SHOP`, single-line `RepairData` / multi-line `#REPAIR`, and `Reset` records with `latin-1` encoding and LF (`\n`) line endings.
* **Legacy SMAUG 1.4a / 1.8b Import:** Automatically converts classic `#AREA` files (including `S` and `C` complex mobiles, inline `>` MudProgs, `#OBJECTS`, `#ROOMS`, `#RESETS`, `#SHOPS`, `#REPAIRS`, and `#SPECIALS`) into clean `#FUSSAREA` format on save.


<img src="images/Shops.jpg" alt="Shops" width="800">


### 2. Interactive 2D World Map
* **Multi-Floor Orthogonal Grid Layout:** Automatically arranges rooms across Z-levels using BFS traversal, with manual drag-and-drop grid snapping persisted per area in `storm_map_layouts.json`.
* **Bi-Directional Tree & Walkthrough Sync:** Clicking a room on the map opens its Room Inspector; clicking any **Room**, **Mobile**, or **Object** in **Area Contents** (or walking between rooms in **Walkthrough Mode**) highlights and centers its room/spawn location on the map.
* **In-Map World Building:** Right-click any room node to dig a linked room in any cardinal/vertical direction (`N`, `E`, `S`, `W`, `U`, `D`) or delete a room with automatic exit cleanup.
* **Zoom-Only Scroll Wheel:** Moving the mouse wheel over the map zooms cleanly under the cursor (`0.15x`–`4.5x`); drag empty canvas space with the left mouse button to pan.

<img src="images/WorldMap.jpg" alt="Maps" width="800">


### 3. Walkthrough Playtest Mode (`F7`)
* **Live SmaugFUSS Terminal Simulation:** Walk through your zone as if playing in-game with full `&` / `^` ANSI color rendering, room title/description, `Exits:` placed directly beneath the room description (marking closed/locked doors in `[brackets]`), floor objects, and loaded mobiles.
* **Full Reset Execution (`M`, `O`, `G`, `E`, `P`, `D`):** Runs the area's reset table on startup or when clicking **Reset Area**, spawning mobiles with equipped (`E`) and carried (`G`) gear, loading container contents (`P`), and initializing door states (`D`).
* **Interactive Playtest Commands & Compass Controls:** Move with directional buttons or typed commands (`north`/`n`, `east`/`e`, `south`/`s`, `west`/`w`, `up`/`u`, `down`/`d`, `ne`, `nw`, `se`, `sw`), inspect rooms/mobs/items (`look <keyword>`), check container contents (`examine <container>`), and open/close doors (`open <dir/door>`, `close <dir/door>`).

<img src="images/Playtest.jpg" alt="Walkthrough" width="800">


### 4. Comprehensive Entity Inspectors & Quick Populate
* **Area Inspector:** Edit area metadata, VNUM range, level ranges (`Soft`/`Hard`), low/high economy, weather coordinates, reset message, and area flags, or shift all area VNUMs in bulk.
* **Room Inspector & Quick Populate:** Edit room title, description (with live SmaugFUSS `&` / `^` ANSI color preview), sector type, room flags, exits (with physics `Distance`/`Pull`/`Pulltype`), extra descriptions, and room resets (`M`, `O`, `G`, `E`, `P`, `D`, `T`). Includes **Quick Populate...** to spawn a mobile with equipped/inventory gear (`M -> E -> G`) or fill a container (`O -> P`) in one dialog.
* **Mobile Inspector:** Edit identity, custom race/class, `Stats1`–`Stats4`, `STR`–`LCK` attributes, 5 saving throws, attacks/defenses, RIS bitvectors, bodyparts, human-readable **Shopkeeper** (`ShopData`/`#SHOP` item-type dropdowns), **Repair Smith** (`RepairData`/`#REPAIR`), and inline **MudProgs**.
* **Object Inspector:** Context-aware `v0`–`v5` value editors (named spell dropdowns for potions/scrolls/pills/wands/staves/salves, weapon/liquid/container enums, local VNUM pickers, and inline bitmasks), wear/extra flags, clothing layers, and all 76 `APPLY_*` affect modifiers.
* **ANSI Color Editor & 70-Character Column Ruler:** Every description box features a fixed-width 70-column visual guide line, live ANSI-stripped visible character counter, selection wrapping (`&Rtext&d`), explicit **`&d Off`** / **`^d BG Off`** reset buttons, **`Strip`** color removal, and line-preserving **`Wrap 70`**.
* **Scroll Wheel Guard:** Unfocused spinboxes, dropdowns, and sliders ignore accidental mouse-wheel scrolling until clicked, while **Area Contents** scrolls smoothly per pixel.

<img src="images/RoomEditor.jpg" alt="Edits" width="800">

### 5. Server Data Integration, Validation & Balance Reports
* **MUD Root Scanner (`File -> Set MUD Root Folder...`):** Scans your MUD's `races/`, `classes/`, `system/skills.dat`, and `area/area.lst` (persisted in `editor_config.json`) to populate custom races, classes, spells, and cross-area VNUM lookups.
* **Pre-Save Area Validator (`F5`):** Checks VNUM bounds, duplicate VNUMs, broken exits/keys, and reset ordering (`M` before `G`/`E`, `O` before `P`). Double-clicking any warning jumps straight to the entity.
* **Area Balance & Loot Report (`F6`):** Sortable audit tables for **Mobiles & Difficulty**, **Objects & Loot**, and **Unreferenced / Orphan Entities** with double-click navigation and CSV export.

<img src="images/BalanceSheet.jpg" alt="Reports" width="800">

---

## 2D World Map Sector Color Legend

| ID | Sector Name | Map Color | Hex Code |
| :---: | :--- | :--- | :---: |
| `0` | Inside | Slate Gray | `#708090` |
| `1` | City | Cool Stone | `#95A5A6` |
| `2` | Field | Meadow Green | `#52BE80` |
| `3` | Forest | Deep Forest Green | `#1E8449` |
| `4` | Hills | Olive Ochre | `#B7950B` |
| `5` | Mountain | Granite Brown | `#7E5109` |
| `6` | Water (Swim) | Bright Blue | `#3498DB` |
| `7` | Water (No Swim) | Deep Navy | `#1B4F72` |
| `8` | Underwater | Teal Cyan | `#117A65` |
| `9` | Air | Sky Blue | `#85C1E9` |
| `10` | Desert | Sand Gold | `#F4D03F` |
| `11` | Unknown / Dunno | Charcoal | `#566573` |
| `12` | Ocean Floor | Dark Indigo | `#154360` |
| `13` | Underground | Dark Plum | `#512E5F` |

* **Gold Border / Glow:** Currently selected or focused room (including active room in Walkthrough Mode).
* **Solid Line / Arrow:** Two-way or one-way cardinal exit (`N`, `E`, `S`, `W`).
* **Up / Down Triangles (`▲` / `▼`):** Vertical exits (`Up` / `Down`) connecting Z-floors.

---

## Keyboard & Mouse Shortcuts

| Shortcut / Action | Function |
| :--- | :--- |
| `Ctrl+N` | Create a new blank `#FUSSAREA` zone |
| `Ctrl+O` | Open / Import an `.are` file (`#FUSSAREA` or SMAUG 1.4a) |
| `Ctrl+S` | Save current `.are` file |
| `Ctrl+Shift+S` | Save `.are` file as a new copy |
| `Ctrl+Z` / `Ctrl+Y` | Undo / Redo structural area edits |
| `Delete` | Delete selected Room, Mobile, or Object (with dangling link cleanup) |
| `F5` | Run Pre-Save Area Validation |
| `F6` | Open Area Balance & Loot Report |
| `F7` | Launch Walkthrough Playtest Mode |
| **Mouse Wheel** *(over 2D Map)* | Zoom map in / out under cursor |
| **Mouse Wheel** *(over Area Contents)* | Smooth per-pixel tree scrolling |
| **Mouse Wheel** *(over Inspector)* | Scrolls inspector pane safely without changing unfocused fields |
| **Left-Drag** *(empty map space)* | Pan 2D World Map |
| **Left-Drag** *(room node)* | Snap room node to custom grid coordinate |
| **Right-Click** *(room node)* | Dig new linked room (`N/E/S/W/U/D`) or delete room |

---

## Running from Source (Python)

### Prerequisites
* **Python 3.10+**
* **PySide6** (`pip install PySide6`)

### Launch Commands
```bash
cd STORM\src
pip install -r ..\requirements.txt
python main.py
```

---

## Compiling Standalone Executable (`STORM.exe`)

STORM includes `build_exe.py` to package all 19 Python modules and a generated multi-resolution icon (`storm.ico`) into a standalone single-file Windows executable using **PyInstaller**:

```bash
cd STORM\src
pip install pyinstaller
python build_exe.py
```

The compiled binary is written to `STORM\src\dist\STORM.exe` and runs on Windows without requiring Python or PySide6 to be installed.

---


## Standalone Executable (`STORM.exe`)

STORM.exe is a stand alone execucable for windows, and contains all needed packages compiled into a single .exe and runs on Windows without requiring Python or PySide6 to be installed. Because it includes everything, it is slightly larger and do to it's size of ~60MB, you must compile it yourself with the instructions above.

---

## Project Architecture (`src/`)

| Module | Responsibility |
| :--- | :--- |
| `main.py` | Main window, navigation tree, stacked inspectors, Undo/Redo, and menu/toolbar actions |
| `smaug_parser.py` | `#FUSSAREA` (`Version 1000`) & legacy SMAUG 1.4a parser, dataclasses, and serializer |
| `smaug_tables.py` | Bitvector flags, sector/item/weapon/liquid enums, `ITEM_VALUE_SCHEMAS`, and reset commands |
| `smaug_validator.py` | Pre-save VNUM, exit, key, reset-order, and cross-area validation checks |
| `smaug_helpers.py` | VNUM allocation, room digging/linking, entity cloning/deletion, and VNUM shifting |
| `smaug_dialogs.py` | Modal editors for Exits (`ExitEditorDialog`), Resets (`ResetEditorDialog`), and MudProgs |
| `smaug_populate.py` | `QuickPopulateDialog` for batch-generating `M -> E -> G` and `O -> P` room resets |
| `smaug_map.py` | `AreaMapWidget` multi-floor 2D world map, zoom/pan, grid snapping, and right-click digging |
| `smaug_walkthrough.py` | `WalkthroughDialog` (`F7`) live MUD playtest terminal with reset execution & map sync |
| `smaug_reports.py` | `AreaReportDialog` (`F6`) for Mobiles, Objects/Loot, and Orphan entity audits + CSV export |
| `smaug_advanced_widgets.py` | Mobile `Stats1`–`Stats4`, human-readable Shopkeeper editor, and Extra Descriptions |
| `smaug_affects.py` | Object `APPLY_*` affect list and modal affect editor |
| `smaug_combat_widgets.py` | Object combat stats/spell slots and Mobile attacks, defenses, and RIS flags |
| `smaug_extra_selectors.py` | Mobile attributes, saves, bodyparts, Repair Smith editor, clothing layers, and specfuns |
| `smaug_item_values.py` | Context-aware `v0`–`v5` item value controls (spell dropdowns, enums, VNUM pickers) |
| `smaug_color.py` | Live SmaugFUSS `&`/`^` ANSI color previewer, 70-char ruler, `&d`/`^d` reset, and `Wrap 70` |
| `smaug_mud_loader.py` | `MudContext` scanner for `races/`, `classes/`, `system/skills.dat`, and `area/area.lst` |
| `smaug_wheel_guard.py` | Application-wide event filter preventing unfocused wheel changes and enabling smooth tree scroll |
| `storm_icon.py` & `build_exe.py` | Programmatic `storm.ico` generator and PyInstaller single-file `.exe` build script |

---

## License & Attribution

**Copyright (c) 2026 Eric J. Stegner**

* **Non-Commercial Use Only:** Permission is granted to use, copy, and modify this software solely for personal, educational, or non-commercial MUD development purposes.
* **Preserve Attribution:** Original copyright notices and file headers must remain intact in all copies and derivative works.
* **Submit Modifications:** The author would like to hear from you. If you use this project, make 
modifications, have a bug to report or have suggestions for future updates, 
send an email to: angstpunk+STORM@gmail.com
