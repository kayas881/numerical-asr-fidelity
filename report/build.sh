#!/bin/sh
# Build the report with a TeX distribution on PATH (tested with MiKTeX, pdfTeX).
# Required packages: lmodern, microtype, geometry, amsmath, booktabs, tabularx,
# xcolor, caption, subcaption, pgfplots (1.18), natbib, enumitem, titlesec, hyperref.
set -e
cd "$(dirname "$0")"
pdflatex -interaction=nonstopmode main.tex >/dev/null
bibtex main >/dev/null
pdflatex -interaction=nonstopmode main.tex >/dev/null
pdflatex -interaction=nonstopmode main.tex >/dev/null
pdflatex -interaction=nonstopmode figures_standalone.tex >/dev/null
echo "built main.pdf and figures_standalone.pdf"
