"""Install Ports artwork and restore earlier metadata when removing the app."""
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

from batoplex.config import atomic_write

APP = Path("/userdata/system/batoplex")
PORTS = Path("/userdata/roms/ports")
ART = {"image": "cover", "thumbnail": "cover", "marquee": "logo"}
# Keep existing Ports paths so upgrades preserve custom metadata and uninstall history.
FILENAMES = {"cover": "BatoplexCRT-icon.png", "logo": "BatoplexCRT-logo.png"}


def update(app, ports, remove=False, *, source=None, write=atomic_write):
    listing = ports / "gamelist.xml"
    state = app / "ports-art.json"
    images = ports / "images"
    if listing.is_symlink() or images.is_symlink() or state.is_symlink():
        raise ValueError("Cannot manage linked Ports files")
    if remove and not state.exists():
        return
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True, insert_pis=True))
    root = ET.parse(listing, parser).getroot() if listing.exists() else ET.Element("gameList")
    if root.tag != "gameList":
        raise ValueError("Unexpected Ports list format")
    paths = {"Batoplex.sh", "./Batoplex.sh", str(ports / "Batoplex.sh")}
    matches = [g for g in root.findall("game") if g.findtext("path") in paths]
    if len(matches) > 1:
        raise ValueError("Duplicate Batoplex entries")
    game = matches[0] if matches else None
    old = json.loads(state.read_text()) if state.exists() else {"created": game is None, "fields": {}}
    files = {kind: images / name for kind, name in FILENAMES.items()}
    if not remove:
        images.mkdir(exist_ok=True)
        for kind, dest in files.items():
            if dest.is_symlink() or (dest.exists() and not state.exists()):
                raise ValueError("Ports image already exists: " + dest.name)
            if dest.exists() and dest.read_bytes() != (app / "art" / ("batoplex-" + kind + ".png")).read_bytes():
                raise ValueError("Ports image changed: " + dest.name)
        if game is None:
            game = ET.SubElement(root, "game")
            ET.SubElement(game, "path").text = "./Batoplex.sh"
            ET.SubElement(game, "name").text = "BatoplexCRT"
        elif old["created"] and game.findtext("name") == "Batoplex":
            game.find("name").text = "BatoplexCRT"
    if game is not None:
        for tag, kind in ART.items():
            value = "./images/" + files[kind].name
            node = game.find(tag)
            if remove:
                if node is None or node.text != value:
                    continue
                previous = old["fields"].get(tag)
                if previous is None:
                    game.remove(node)
                else:
                    node.text = previous
            else:
                if node is None or node.text != value:
                    old["fields"][tag] = None if node is None else node.text or ""
                if node is None:
                    node = ET.SubElement(game, tag)
                node.text = value
        if remove and old["created"] and not game.attrib and game.findtext("name") in ("Batoplex", "BatoplexCRT") \
                and [n.tag for n in game] == ["path", "name"]:
            root.remove(game)
    if not remove:
        write(str(state), json.dumps(old), mode=0o600)
        for kind, dest in files.items():
            write(str(dest), ((source or app) / "art" / ("batoplex-" + kind + ".png")).read_bytes(), mode=0o644)
    if game is not None:
        write(str(listing), ET.tostring(root, encoding="utf-8", xml_declaration=True))
    if remove:
        for kind, dest in files.items():
            source = app / "art" / ("batoplex-" + kind + ".png")
            if dest.is_file() and not dest.is_symlink() and source.is_file() and dest.read_bytes() == source.read_bytes():
                dest.unlink()
        state.unlink()


if __name__ == "__main__":
    try:
        update(APP, PORTS, remove=sys.argv[1:] == ["--remove"])
    except (OSError, ET.ParseError, ValueError) as error:
        sys.exit("Cannot update Ports artwork: " + str(error))
