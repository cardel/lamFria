#!/usr/bin/env bash
# Construye la imagen y la sube a Docker Hub desde esta máquina, con las
# etiquetas latest y el hash corto del commit. Se niega si hay cambios sin
# confirmar o si el commit no está en origin/main: la etiqueta tiene que
# corresponder a código publicado.
set -euo pipefail

IMAGEN="${IMAGEN:-cardel87/lamfria}"
cd "$(git rev-parse --show-toplevel)"

if [[ -n "$(git status --porcelain)" ]]; then
  echo "hay cambios sin confirmar; no se publica" >&2
  exit 1
fi
git fetch -q origin
if ! git merge-base --is-ancestor HEAD origin/main; then
  echo "HEAD no está en origin/main; primero hay que subir el commit" >&2
  exit 1
fi

sha="$(git rev-parse --short HEAD)"
docker build -t "$IMAGEN:$sha" -t "$IMAGEN:latest" .
docker run --rm "$IMAGEN:$sha" info /app/datos/redes/karate.net
docker push "$IMAGEN:$sha"
docker push "$IMAGEN:latest"
echo "publicada $IMAGEN:$sha y $IMAGEN:latest"
