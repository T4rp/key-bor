#!/bin/sh

rm -r gerber/
mkdir gerber
kicad-cli pcb export gerbers key-bor.kicad_pcb -o gerber/
zip gerber.zip ./gerber/*
