#!/bin/sh
# Regenerates the drawings. Needs python3 and node with playwright.
set -e
cd "$(dirname "$0")"
T=$(mktemp -d)
python3 make_layouts.py "$T"
python3 make_schematics.py "$T"
cp "$T/gate_breadboard.svg" optical_gate_sim/breadboard_layout.svg
cp "$T/gate_schematic.svg" optical_gate_sim/schematic.svg
cp "$T/divider_breadboard.svg" bank_divider_sim/breadboard_layout.svg
cp "$T/divider_schematic.svg" bank_divider_sim/schematic.svg
node -e "
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{const b=await chromium.launch();
for(const f of process.argv.slice(1)){const src=path.resolve(f);const svg=fs.readFileSync(src,'utf8');
const w=+svg.match(/width=\"(\d+)\"/)[1],h=+svg.match(/height=\"(\d+)\"/)[1];
const p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:2});
await p.goto('file://'+src);await p.screenshot({path:src.replace('.svg','.png')});await p.close();}
await b.close();})();" optical_gate_sim/breadboard_layout.svg optical_gate_sim/schematic.svg bank_divider_sim/breadboard_layout.svg bank_divider_sim/schematic.svg
