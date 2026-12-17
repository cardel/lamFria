# Calidad del código con SonarQube

El análisis estático corre con SonarQube Community sobre `src/`, con las pruebas de `tests/`. La configuración está en `sonar-project.properties` y el flujo automático en `.github/workflows/sonarqube.yml`, que levanta SonarQube como servicio del job, corre pytest con cobertura, analiza con `sonar-scanner` y publica la puerta de calidad y los hallazgos en el resumen del job.

## Resultado

Análisis local del 17 de diciembre de 2026, SonarQube Community, perfil Sonar way, una sola vuelta:

| Medida | Valor |
|---|---|
| Puerta de calidad | OK |
| Bugs | 1 |
| Vulnerabilidades | 0 |
| Code smells | 0 |
| Puntos sensibles de seguridad | 0 |
| Duplicación | 0,0 % |
| Cobertura (Python) | 100 % |
| Líneas de código analizadas | 1308 |
| Pruebas | 162 aprobadas, 3 marcadas como lentas y excluidas |

Hallazgo abierto: `python:S1244` (severidad mayor) en `src/lamfria/ajuste.py:49`, comparación de un flotante con `0.0` en `ss_tot == 0.0`. La comparación es deliberada: `ss_tot` es una suma de cuadrados y vale cero solo cuando todos los `y` son idénticos, caso en que el coeficiente de determinación se define como 1. Queda pendiente decidir si se corrige o se marca como aceptado.

## Alcance y límites

- `legacy/` y `salidas/` están excluidos del análisis.
- Las pruebas lentas (`-m lento`) no corren en el análisis, así que la cobertura es la de la suite rápida.
- La puerta de calidad es la de Sonar way sobre código nuevo; en el primer análisis todo el código cuenta como nuevo.

## Reproducir el análisis

Requisitos: Docker y el entorno `.venv` con `pip install -e '.[dev]'`.

```bash
docker run -d --name sonar-lamfria -p 9000:9000 sonarqube:community
# esperar a que http://localhost:9000/api/system/status diga UP

.venv/bin/python -m pytest          # genera coverage.xml

# cambiar la clave inicial de admin y crear un token (clave aleatoria, fuera del repositorio)
clave="Ci-$(openssl rand -hex 12)-9a!"
curl -fsS -u admin:admin -X POST localhost:9000/api/users/change_password \
  --data-urlencode login=admin --data-urlencode previousPassword=admin \
  --data-urlencode "password=$clave"
export SONAR_TOKEN=$(curl -fsS -u "admin:$clave" -X POST localhost:9000/api/user_tokens/generate \
  --data-urlencode name=local | jq -r .token)

docker run --rm --network host --user "$(id -u):$(id -g)" -w /usr/src \
  -e SONAR_HOST_URL=http://localhost:9000 -e SONAR_TOKEN -e SONAR_USER_HOME=/usr/src/.sonar \
  -v "$PWD:/usr/src" sonarsource/sonar-scanner-cli:latest \
  -Dsonar.projectBaseDir=/usr/src -Dsonar.working.directory=/usr/src/.scannerwork
```

Los resultados se leen en `http://localhost:9000` (proyecto `lamfria`) o por la API: `api/issues/search`, `api/hotspots/search?projectKey=...`, `api/qualitygates/project_status` y `api/measures/component`. Al terminar, `docker rm -f sonar-lamfria` y se borran `.scannerwork` y `.sonar`.
