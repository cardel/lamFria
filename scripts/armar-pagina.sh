#!/usr/bin/env bash
# Reúne en una carpeta la página de web/, la librería de src/ y las redes que ofrece.
# Uso: scripts/armar-pagina.sh [destino]   (por defecto build/pagina)
set -euo pipefail
cd "$(dirname "$0")/.."
destino="${1:-build/pagina}"
mkdir -p "$destino/lamfria" "$destino/redes"
cp web/*.{html,css,js,py} "$destino/"
cp src/lamfria/*.py "$destino/lamfria/"
cp datos/redes/{karate.net,lesmis.net,football.net,celegans.gml} "$destino/redes/"
