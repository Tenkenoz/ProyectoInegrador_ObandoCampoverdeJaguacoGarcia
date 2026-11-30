# Evidencias de integración continua

Los reportes de esta carpeta se descargaron de los artefactos de Actions.
Para que se puedan compartir, se normalizó la ruta del runner y se omitió
el texto de código de los hallazgos. Los artefactos originales están en
las ejecuciones enlazadas. Los PR con fixtures de fallo se mantienen como
borradores de evidencia.

| Escenario | Resultado observado | Evidencia |
| --- | --- | --- |
| **E01 · feature → dev** | Compilación, pruebas, análisis y gate exitosos. El merge requiere una aprobación. | [PR 2][pr2] · [Actions][r01] · [JSON](E01-scan-passed.json) |
| **E02 · Hallazgo bloqueante** | El modelo reportó un hallazgo bloqueante en un fixture aislado. Falló el check requerido y el equipo confirmó la recepción del aviso. | [PR 4][pr4] · [Actions][r02] · [JSON](E02-scan-blocked.json) · [Telegram][telegram] · [Captura](E02-telegram-received.png) |
| **E03 · feature → test** | El workflow rechazó el salto y falló el gate de `test`. | [PR 3][pr3] · [Actions][r03] |
| **E04 · feature → main** | El workflow rechazó el salto y falló el gate de `main`. | [PR 7][pr7] · [Actions][r04] |
| **E05 · dev → main** | La condición del workflow rechazó esta ruta en la prueba local. El PR remoto queda pendiente hasta que `dev` tenga un cambio integrado. | [Rutas comprobadas](branch-route-local.json) |
| **E06 · dev → test** | Ruta permitida en la prueba local. Falta integrar el PR a `dev` y ejecutar la promoción protegida. | [Rutas comprobadas](branch-route-local.json) |
| **E07 · test → main** | Ruta permitida en la prueba local. La ejecución remota depende de integrar `dev → test`. | [Rutas comprobadas](branch-route-local.json) |
| **E08 · Error del modelo** | Un fixture ilegible hizo que la CLI generara `result: error`. El gate falló aunque las pruebas pasaron. | [PR 5][pr5] · [Actions][r08] · [JSON](E08-scan-error.json) |
| **E09 · Prueba fallida** | Falló una aserción deliberada. El escáner pasó y el gate falló por la prueba unitaria. | [PR 6][pr6] · [Actions][r09] · [JSON](E09-scan-passed-tests-failed.json) |
| **E10 · Corrección y reejecución** | Se corrigió el fixture en el mismo PR. Se volvió a escanear el archivo TypeScript, hubo cero hallazgos bloqueantes y pasaron las pruebas y el gate. | [PR 4][pr4] · [Actions][r10] · [JSON](E10-after-correction.json) |
| **E11 · Push directo** | GitHub devolvió `GH006` y rechazó la actualización directa a `dev`. | [Respuesta de GitHub](E11-push-rejected.json) · [Protecciones](branches.json) |
| **E12 · Fallo de Telegram** | Se simuló localmente una respuesta HTTP 401 con el notificador real y el reporte E02. El gate remoto seguía fallido antes y después. | [Registro de la simulación](E12-telegram-failure-simulated.json) |

El [log de Telegram][telegram] muestra «Notificación enviada». La
[captura del chat](E02-telegram-received.png) confirma la recepción: muestra
un hallazgo bloqueante, las categorías A01:2025 y API1:2023 y el enlace a
la ejecución del escáner del PR 4.

[pr2]: https://github.com/Tenkenoz/ProyectoInegrador_ObandoCampoverdeJaguacoGarcia/pull/2
[pr3]: https://github.com/Tenkenoz/ProyectoInegrador_ObandoCampoverdeJaguacoGarcia/pull/3
[pr4]: https://github.com/Tenkenoz/ProyectoInegrador_ObandoCampoverdeJaguacoGarcia/pull/4
[pr5]: https://github.com/Tenkenoz/ProyectoInegrador_ObandoCampoverdeJaguacoGarcia/pull/5
[pr6]: https://github.com/Tenkenoz/ProyectoInegrador_ObandoCampoverdeJaguacoGarcia/pull/6
[pr7]: https://github.com/Tenkenoz/ProyectoInegrador_ObandoCampoverdeJaguacoGarcia/pull/7
[r01]: https://github.com/Tenkenoz/ProyectoInegrador_ObandoCampoverdeJaguacoGarcia/actions/runs/46344262719
[r02]: https://github.com/Tenkenoz/ProyectoInegrador_ObandoCampoverdeJaguacoGarcia/actions/runs/46350824164
[r03]: https://github.com/Tenkenoz/ProyectoInegrador_ObandoCampoverdeJaguacoGarcia/actions/runs/46344262316
[r04]: https://github.com/Tenkenoz/ProyectoInegrador_ObandoCampoverdeJaguacoGarcia/actions/runs/46350837659
[r08]: https://github.com/Tenkenoz/ProyectoInegrador_ObandoCampoverdeJaguacoGarcia/actions/runs/46350829276
[r09]: https://github.com/Tenkenoz/ProyectoInegrador_ObandoCampoverdeJaguacoGarcia/actions/runs/46350834327
[r10]: https://github.com/Tenkenoz/ProyectoInegrador_ObandoCampoverdeJaguacoGarcia/actions/runs/46351066071
[telegram]: https://github.com/Tenkenoz/ProyectoInegrador_ObandoCampoverdeJaguacoGarcia/actions/runs/46350971749
