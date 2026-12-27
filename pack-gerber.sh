#!/bin/sh

rm -r gerber/
mkdir gerber

kicad-cli pcb export gerbers \
	--layers "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts" \
	--subtract-soldermask \
	--output gerber/ \
	key-bor.kicad_pcb

kicad-cli pcb export drill \
	--excellon-separate-th \
	--generate-map \
	--map-format gerberx2 \
	--output gerber/ \
	key-bor.kicad_pcb

kicad-cli sch export bom \
	--fields "Value,Reference,Footprint,LCSC,\${QUANTITY}" \
	--labels "Comment,Designator,Footprint,LCSC,Quantity" \
	--group-by "Value,Footprint,LCSC" \
	--ref-range-delimiter "" \
	--output gerber/bom.csv \
	key-bor.kicad_sch

kicad-cli pcb export pos \
	--format csv \
	--units mm \
	--side both \
	--output gerber/cpl.csv \
	key-bor.kicad_pcb

zip gerber.zip ./gerber/*
