# Pipeline DevSecOps

El pipeline verifica los cambios en los servicios AUTH y STEGO antes de
promoverlos. Usa un modelo supervisado entrenado con SEMMA y ajustado con
fragmentos de TypeScript. Cada hallazgo es un indicio para revisar.

## Instalación y ejecución local

Desde la raíz del monorepo, con Node.js 24, la versión de pnpm indicada en
`package.json` y Docker disponible para las suites que usan PostgreSQL:

```bash
pnpm install --frozen-lockfile
pnpm build
pnpm --filter user-service test
pnpm --filter ms-stego test
pnpm --filter user-service test:e2e
pnpm --filter ms-stego test:e2e
```

GitHub Actions levanta la base de prueba de AUTH y STEGO crea sus propios
contenedores para sus suites de integración. En las promociones a `test` y
`main` también se ejecutan los E2E de API, autenticación y autorización.
En `main` se validan, además, los contratos OpenAPI.

## Escaneo y decisión de integración

El [workflow](../../.github/workflows/devsecops.yml) analiza el resultado
de integración del PR. Pasa a la CLI el SHA base y el SHA de ese resultado.
El modelo y el escáner se cargan desde una
[revisión fija](https://github.com/Cotbert2/StaticSecurityScanner/tree/041fe1b62d5d549340b40ac2f9ca0403d9b5a1ab)
y se verifica el SHA-256 del modelo antes de abrirlo.

| Código | Resultado |
| --- | --- |
| 0 | El escáner terminó sin hallazgos bloqueantes. |
| 1 | Hay un hallazgo bloqueante. El control requerido falla. |
| 2 | El análisis no pudo completarse. El control requerido falla de forma preventiva. |

La política bloquea A01:2025, A05:2025, API1:2023, API2:2023 y API10:2023 con una
puntuación de al menos 0,80. El resto de los hallazgos permanece disponible
en el reporte. La puntuación expresa la señal del modelo y la severidad se
estima según la categoría. El artefacto `security-report` contiene
`analysis.json`, con el commit, los archivos analizados, la ubicación y
las categorías aplicables de ambos catálogos OWASP.

Para usar la CLI localmente, clona StaticSecurityScanner, cambia a la
revisión citada arriba y activa un entorno Python 3.13. Instala el paquete
con `python -m pip install -e . 'scikit-learn==1.9.1' 'joblib==1.6.0'`.
Luego, desde un checkout limpio del commit del proyecto que deseas evaluar:

```bash
static-security-scanner scan-pr . \
  --base "$(git merge-base HEAD origin/dev)" --head "$(git rev-parse HEAD)" \
  --model /ruta/al/escanner/models/ci-scanner.joblib \
  --output /tmp/devsecops-report
```

## Configuración de GitHub

El propietario protege las tres ramas con
[`protect.py`](../../.github/devsecops/protect.py) o desde Settings. Cada
rama exige su propio check de GitHub Actions, una revisión y las
condiciones de protección registradas en
[`branch-protection.json`](../../.github/devsecops/branch-protection.json).
Para promover cambios se abren PR internos de `feature/*` a `dev`,
de `dev` a `test` y de `test` a `main`.

El [workflow de Telegram](../../.github/workflows/telegram.yml) corre
después del análisis, con el código de la rama predeterminada. Usa
`TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID`, configurados como secretos en
GitHub para este repositorio. Lee el reporte como datos y envía un resumen
de hallazgos bloqueantes. Un fallo de entrega se registra en el workflow
de notificación y el resultado del check de integración se conserva.

El equipo mantiene los secretos a nivel de repositorio. Esa configuración
permite que otros workflows autorizados los referencien. El aislamiento
adicional mediante un entorno restringido a `main` queda disponible si
se decide reducir ese alcance.

## Resultados y límites

La [evaluación controlada de TypeScript](https://github.com/Cotbert2/StaticSecurityScanner/blob/041fe1b62d5d549340b40ac2f9ca0403d9b5a1ab/models/ci-typescript-assessment.json)
usó cuatro fragmentos reservados. Sirve para comprobar que la política
responde en esos casos. Los resultados de integración y los casos de
fallo se registran en la [matriz de evidencias](evidence/README.md).
