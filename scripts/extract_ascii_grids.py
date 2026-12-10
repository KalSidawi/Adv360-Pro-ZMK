#!/usr/bin/env python3
import re
import argparse
import sys
import os

# Map application aliases to their respective ZMK layer names
APP_LAYERS = {
    "freecad": ["PartDesign", "Sketcher", "Constraints"],
    "vscode": ["VisualStudioCode"],
    "kicad": ["KiCad", "KiCadOps"],
    "base": ["Base", "Kp", "SYM", "Fn", "Mod"],
    "base_only": ["Base"],
    "wiki": ["Wiki"]
}

KICAD_LEGEND_MD = r"""\newpage

## KiCad Layer — Acronym Legend (`SCH 1x_2x | PCB 1x_2x`)

> **Reading rule:** Left of `|` = **Schematic (`eeschema`)**, Right of `|` = **PCB (`pcbnew`)**, no `|` = **shared by both**. Within each side, `1x_2x` = single-tap / double-tap.

| Key | Visual Label | SCH 1× Tap | SCH 2× Tap | PCB 1× Tap | PCB 2× Tap |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`1`** | `&\|zfl_zunfl` | — | — | `zfl`: Fill All Zones | `zunfl`: Unfill All Zones |
| **`2`** | `&uppcb_upsch` | `uppcb`: Update PCB (`F8`) | `upsch`: Update Schematic | `uppcb`: Update PCB (`F8`) | `upsch`: Update Schematic |
| **`3`** | `&annot_cvpcb\|` | `annot`: Annotate Schematic | `cvpcb`: Assign Footprints | — | — |
| **`4`** | `&erc\|drc_chk` | `erc`: Run ERC | — | `drc`: Run DRC | `chk`: Check Connections |
| **`5`** | `&\|art_rtsel` | — | — | `art`: Autoroute Board | `rtsel`: Route Selected |
| **`Q`** | `&prop_val` | `prop`: Properties (`E`) | `val`: Move Value | `prop`: Properties (`E`) | `val`: Move Value |
| **`W`** | `&mir\|flp_swp` | `mir`: Mirror X/Y | — | `flp`: Flip Footprint | `swp`: Swap Side / Mirror |
| **`E`** | `&rotccw_cw` | `rotccw`: Rotate CCW (`R`) | `cw`: Rotate CW (`Shift+R`) | `rotccw`: Rotate CCW (`R`) | `cw`: Rotate CW (`Shift+R`) |
| **`R`** | `&mov_drag` | `mov`: Move (`M`) | `drag`: Drag (`G`) | `mov`: Move (`M`) | `drag`: Drag (`D`) |
| **`T`** | `&dup_rep` | `dup`: Duplicate (`Ctrl+D`) | `rep`: Repeat Last | `dup`: Duplicate (`Ctrl+D`) | `rep`: Repeat Last |
| **`Inner 2`** | `&kp LC(G)` | Search Panel (`Ctrl+G`) | — | Search Panel (`Ctrl+G`) | — |
| **`A`** | `&sht\|zon_rul` | `sht`: Add Hier. Sheet | — | `zon`: Add Filled Zone | `rul`: Add Rule/Keepout Area |
| **`S`** | `&lbl_g\|txt_b` | `lbl`: Local Net Label | `g`: Global Net Label | `txt`: Add Text | `b`: Add Text Box |
| **`D`** | `&jnc_nc\|via_a` | `jnc`: Place Junction | `nc`: Place No-Connect | `via`: Place Standalone Via | `a`: Place Grid/Drill Anchor |
| **`F`** | `&wir_bs\|rt_df` | `wir`: Draw Wire | `bs`: Draw Bus | `rt`: Route Single Track | `df`: Route Diff Pair |
| **`G`** | `&add_pw\|fp_ln` | `add`: Add Symbol (`A`) | `pw`: Add Power Symbol | `fp`: Add Footprint (`A`) | `ln`: Draw Graphic Line |
| **`Z`** | `&\|segbk_cnt` | — | — | `segbk`: Undo Last Segment | `cnt`: Continue Routing |
| **`X`** | `&\|post_rnd` | — | — | `post`: Flip Track Posture (`/`) | `rnd`: Round / Fillet Corner |
| **`C`** | `&\|wup_wdn` | — | — | `wup`: Track Width Up | `wdn`: Track Width Down |
| **`V`** | `&\|rtvia_rtlv` | — | — | `rtvia`: Insert Via Mid-Route | `rtlv`: Place Layer/Micro Via |
| **`B`** | `&\|rtmd_rtcfg` | — | — | `rtmd`: Toggle Shove/Walk | `rtcfg`: Router Settings |
"""

def extract_block(keymap_content, layer_name, side="left"):
    pattern = rf"display-name = \"{layer_name}\";\n(.*?)bindings ="
    match = re.search(pattern, keymap_content, re.DOTALL)
    if not match:
        return ""
    
    lines = match.group(1).splitlines()
    ascii_lines = []
    for line in lines:
        if line.strip().startswith("// "):
            raw = line.replace("// ", "", 1)
            if raw.startswith("      "):
                raw = raw[6:]
            clean_line = raw[:140].rstrip() if side == "left" else raw[140:].rstrip()
            clean_line = clean_line.replace("__", "|")
            # Drop the empty spacer row inside Row 3 so all layers fit cleanly on 1 landscape page
            if clean_line and set(clean_line.strip()) <= {"║", " "}:
                continue
            ascii_lines.append(clean_line)
    return "\n".join(ascii_lines)

def generate_markdown(app_name, layers, keymap_path, out_dir):
    with open(keymap_path, 'r') as f:
        keymap = f.read()

    both_halves = app_name.lower() == "base_only"
    if app_name.lower() == "freecad":
        display_app = "FreeCAD"
    elif app_name.lower() == "kicad":
        display_app = "KiCad"
    elif app_name.lower() == "base_only":
        display_app = "Base"
    else:
        display_app = app_name.capitalize()
    half_label = "Left & Right Halves" if both_halves else "Left Half"
    footer_half = "left & right" if both_halves else "left-hand"
    md_content = f"""---
title: {display_app} ZMK Visual Layouts ({half_label})
categories: [hardware-config, ai-reference]
tags: [{app_name.lower()}, zmk, adv360]
status: stable
---

<!-- pdf-header: {display_app} ZMK Visual Layouts ({half_label}) -->

<!-- pdf-footer: Raw ASCII grid extractions for {display_app}-specific {footer_half} layers (Adv360-Pro-ZMK) -->

"""
    found_any = False
    for layer in layers:
        if both_halves:
            left_block = extract_block(keymap, layer, side="left")
            right_block = extract_block(keymap, layer, side="right")
            if left_block:
                md_content += f"## {layer} Layer (Left Half)\n\n```text\n{left_block}\n```\n\n"
                found_any = True
            if left_block and right_block:
                md_content += "\\noindent\\makebox[\\linewidth]{\\leaders\\hbox to 7pt{\\hss\\rule{4pt}{0.6pt}\\hss}\\hfill}\\par\\vspace{1.2\\baselineskip}\n\n"
            if right_block:
                md_content += f"## {layer} Layer (Right Half)\n\n```text\n{right_block}\n```\n\n"
                found_any = True
        else:
            block = extract_block(keymap, layer, side="left")
            if block:
                md_content += f"## {layer} Layer\n\n```text\n{block}\n```\n\n"
                found_any = True

    if not found_any:
        print(f"Error: Could not find any visual blocks for {app_name}.")
        return False

    if app_name.lower() == "kicad":
        md_content += KICAD_LEGEND_MD + "\n"

    out_file = os.path.join(out_dir, f"{app_name.lower()}_zmk_visual_blocks.md")
    with open(out_file, 'w') as f:
        f.write(md_content)
    
    print(f"Successfully generated: {out_file}")
    return True

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract left-half ZMK ASCII blocks for specific applications.")
    parser.add_argument("app", choices=list(APP_LAYERS.keys()) + ["all"], 
                        help="The application to extract layers for (e.g., freecad, vscode).")
    parser.add_argument("--keymap", default="/home/kal/Projects/Adv360-Pro-ZMK/config/adv360.keymap",
                        help="Path to adv360.keymap")
    parser.add_argument("--outdir", default="/home/kal/Dropbox/wiki/Projects/keyboards/Adv360-Pro-ZMK",
                        help="Output directory for the generated markdown files")
    
    args = parser.parse_args()

    apps_to_process = APP_LAYERS.keys() if args.app == "all" else [args.app]

    for app in apps_to_process:
        generate_markdown(app, APP_LAYERS[app], args.keymap, args.outdir)
