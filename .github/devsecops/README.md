# Integración DevSecOps

El workflow de PR ejecuta el escáner SEMMA con un modelo y una revisión
fijados. Analiza los archivos modificados del resultado de integración,
registra el SHA y adjunta el JSON al run. Los resultados 1 y 2 hacen fallar
`Scan changed files` y, por tanto, el control requerido `DevSecOps gate (<rama>)`.
La política bloquea alertas de control de acceso, inyección o autenticación
de las categorías A01, A05, API1 y API2 a partir de 0,80.

## Activación en GitHub

Un administrador debe aplicar las reglas de
[`branch-protection.json`](branch-protection.json) a `dev`, `test` y `main`,
una vez registrado el check de GitHub Actions. Cada rama tiene su propio
check, para que un resultado de otra promoción no lo pueda satisfacer.
El administrador puede aplicar la política desde la raíz con:

```bash
python3 .github/devsecops/protect.py
```

Confirmar que el check de cada rama aparezca como obligatorio y con
GitHub Actions como origen esperado. El
archivo CODEOWNERS requiere la revisión del propietario para cambios a
workflows, política, notificación y el pin del modelo.

La notificación se ejecuta en un workflow aparte, con el código de la
rama predeterminada. Lee el reporte como datos y nunca ejecuta el contenido
del PR. Los valores `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID` se configuran
como secretos de Actions del repositorio. Esta es la configuración
actual. Si el equipo reduce su alcance al entorno `devsecops-telegram`,
primero debe restringir el entorno a `main` y mover allí ambos secretos.
Un fallo en el envío queda en el run de notificación y el check de
integración sigue fallando.

## Promoción

Los PR se abren en el mismo repositorio y deben seguir
`feature/* → dev → test → main`. Para las promociones de `dev` a `test`
y de `test` a `main`, conserva la historia mediante merge commit. La fase de
pruebas usa PostgreSQL temporal y credenciales exclusivas para fixtures.

La regla usa `strict: false` porque las promociones conservan el merge
commit de la rama destino. Exigir que ese commit esté previamente en
la rama de origen obligaría a incorporar cambios en sentido inverso.
El workflow comprueba el resultado de integración generado para cada PR.
