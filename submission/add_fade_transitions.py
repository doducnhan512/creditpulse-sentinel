"""Embed the supplied template fonts and add restrained native slide fades."""
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
PKG = "{http://schemas.openxmlformats.org/package/2006/relationships}"
CT = "{http://schemas.openxmlformats.org/package/2006/content-types}"
SLIDE = re.compile(r"ppt/slides/slide\d+\.xml$")
FONTS = [
    ("font19.fntdata", "Poppins Semi-Bold", "00000700000000000000", "rIdCreditPulsePoppins"),
    ("font21.fntdata", "Open Sans", "00000000000000000000", "rIdCreditPulseOpenSans"),
]

ET.register_namespace("p", P[1:-1])
ET.register_namespace("a", A[1:-1])
ET.register_namespace("r", R[1:-1])


def add_transition(root, slide_number):
    if root.find(P + "transition") is not None:
        return
    transition = ET.Element(P + "transition", {"spd": "med", "advClick": "1"})
    if slide_number in (3, 7):
        ET.SubElement(transition, P + "wipe", {"dir": "r"})
    elif slide_number == 9:
        ET.SubElement(transition, P + "push", {"dir": "l"})
    else:
        ET.SubElement(transition, P + "fade")
    insert_at = next((i for i, child in enumerate(root)
                      if child.tag in (P + "timing", P + "extLst")), len(root))
    root.insert(insert_at, transition)


def set_title_font(root):
    for shape in root.findall(".//" + P + "sp"):
        props = shape.find("./" + P + "nvSpPr/" + P + "cNvPr")
        if props is None or props.get("name") != "Title":
            continue
        tx_body = shape.find(P + "txBody")
        if tx_body is None:
            continue
        for prop in tx_body.iter():
            if prop.tag not in (A + "rPr", A + "defRPr", A + "endParaRPr"):
                continue
            latin = prop.find(A + "latin")
            if latin is None:
                latin = ET.SubElement(prop, A + "latin")
            latin.set("typeface", "Poppins Semi-Bold")
            east_asian = prop.find(A + "ea")
            if east_asian is None:
                east_asian = ET.SubElement(prop, A + "ea")
            east_asian.set("typeface", "Microsoft YaHei")


def add_embedded_font_list(root):
    root.set("embedTrueTypeFonts", "1")
    root.set("saveSubsetFonts", "1")
    font_list = root.find(P + "embeddedFontLst")
    if font_list is None:
        font_list = ET.Element(P + "embeddedFontLst")
        insert_at = next((i for i, child in enumerate(root) if child.tag == P + "defaultTextStyle"), len(root))
        root.insert(insert_at, font_list)
    for filename, family, panose, rel_id in FONTS:
        if any(item.find(P + "font") is not None and item.find(P + "font").get("typeface") == family
               for item in font_list.findall(P + "embeddedFont")):
            continue
        font = ET.SubElement(font_list, P + "embeddedFont")
        ET.SubElement(font, P + "font", {"typeface": family, "charset": "1", "panose": panose})
        ET.SubElement(font, P + "regular", {R + "id": rel_id})


def add_font_relationships(root):
    present = {item.get("Id") for item in root.findall(PKG + "Relationship")}
    for filename, _, _, rel_id in FONTS:
        if rel_id not in present:
            ET.SubElement(root, PKG + "Relationship", {
                "Id": rel_id,
                "Target": f"fonts/{filename}",
                "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/font",
            })


def set_theme_fonts(root):
    elements = root.find(A + "themeElements")
    if elements is None:
        return
    for role, family in (("majorFont", "Poppins Semi-Bold"), ("minorFont", "Open Sans")):
        spec = elements.find(A + "fontScheme/" + A + role)
        if spec is None:
            continue
        latin = spec.find(A + "latin")
        if latin is not None:
            latin.set("typeface", family)
        east_asian = spec.find(A + "ea")
        if east_asian is not None:
            east_asian.set("typeface", "Microsoft YaHei")
        for script in spec.findall(A + "font"):
            if script.get("script") == "Hans":
                script.set("typeface", "Microsoft YaHei")


def add_font_content_type(root):
    if not any(item.tag == CT + "Default" and item.get("Extension", "").lower() == "fntdata"
               for item in root):
        ET.SubElement(root, CT + "Default", {
            "Extension": "fntdata", "ContentType": "application/x-fontdata",
        })


def transform(path, font_dir):
    font_dir = Path(font_dir)
    font_bytes = {f"ppt/fonts/{name}": (font_dir / name).read_bytes() for name, *_ in FONTS}
    if any(not data for data in font_bytes.values()):
        raise ValueError("Template font asset is empty")
    directory = os.path.dirname(os.path.abspath(path))
    fd, temporary = tempfile.mkstemp(prefix="creditpulse-pptx-", suffix=".pptx", dir=directory)
    os.close(fd)
    try:
        with zipfile.ZipFile(path, "r") as source, zipfile.ZipFile(temporary, "w") as target:
            members = set(source.namelist())
            for member in source.infolist():
                name = member.filename
                if name in font_bytes:
                    continue
                data = source.read(name)
                slide_match = SLIDE.fullmatch(name)
                if slide_match:
                    root = ET.fromstring(data)
                    add_transition(root, int(re.search(r"slide(\d+)\.xml$", name).group(1)))
                    set_title_font(root)
                    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
                elif name == "ppt/presentation.xml":
                    root = ET.fromstring(data)
                    add_embedded_font_list(root)
                    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
                elif name == "ppt/_rels/presentation.xml.rels":
                    ET.register_namespace("", PKG[1:-1])
                    root = ET.fromstring(data)
                    add_font_relationships(root)
                    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
                elif name.startswith("ppt/") and re.search(r"(?:^|/)theme\d+\.xml$", name):
                    root = ET.fromstring(data)
                    set_theme_fonts(root)
                    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
                elif name == "[Content_Types].xml":
                    ET.register_namespace("", CT[1:-1])
                    root = ET.fromstring(data)
                    add_font_content_type(root)
                    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
                target.writestr(member, data)
            for name, data in font_bytes.items():
                target.writestr(name, data, compress_type=zipfile.ZIP_DEFLATED)
            missing = set(font_bytes) & members
            if missing:
                raise ValueError(f"Expected font parts to be absent from candidate: {sorted(missing)}")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


if __name__ == "__main__":
    transform(sys.argv[1], sys.argv[2])
