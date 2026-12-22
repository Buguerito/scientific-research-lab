# Informe de resultados · Phase 3

Se integró el [grafo de evidencia](evidence.md) en el laboratorio local mediante SQLite y FTS5 de Python 3.12. La consulta se sincroniza bajo demanda. No se añadieron paquetes, servicios ni agentes. El trabajo se realizó sobre el árbol local con las fases 1 y 2 presentes. La fase 4 no se inició.

| Control ejecutado con uv | Resultado |
|---|---|
| uv lock --check | Bloqueo vigente, 13 entradas resueltas |
| uv run --locked --group test python -m pytest -q -p no:cacheprovider | 48 superadas, 33,93 s |
| uv run --locked --group test python -m unittest discover -v | 46 superadas, 42,733 s |
| uv run --locked --group test python -m lab evaluate | 4/4 controles verificados, 4/4 reproducibilidad, 5/5 errores detectados y 8/8 controles bibliográficos simulados |
| uv run --locked --group test python -m examples.evidence_graph .lab/phase3-final-f | Benchmark F superado. 14 entidades, 15 relaciones |
| Consultas de CLI links y memory sobre el piloto aislado | Cinco enlaces en la primera página. La conjetura conservó accepted=false y reusable=false |

Las suites se solapan. Diez pruebas del grafo cubren búsqueda paginada y alteración de notas, integridad referencial, lotes inválidos y ciclos, idempotencia, reconstrucción y exportación reproducible, separación de controles y pruebas, fallos posteriores, aprobación humana ausente, sustituciones, versiones desconocidas, lecturas concurrentes e informes sin destino. Las primeras ejecuciones detectaron una conexión de prueba abierta en Windows y un error de validación de informes alterados. Tras cerrar explícitamente la conexión y comprobar primero la huella, las dos suites completas pasaron.

## Benchmark F

Se creó un expediente sintético aislado para la hipótesis de conservación de norma bajo multiplicación por i. La evaluación en 3+4i produjo PASSED con tolerancia cero. Se recuperaron la hipótesis, el supuesto de componentes finitas, la derivación, el resultado puntual y un posible problema de desbordamiento. Ese problema se registró como asociación, sin refutación automática. El impacto del supuesto alcanzó exactamente las dos afirmaciones dependientes. La conjetura permaneció pendiente. No se creó aprobación ni se publicó el expediente.

Los registros locales están en .lab/phase3-final-pytest.log, .lab/phase3-final-unittest.log, .lab/phase3-final-eval.json y .lab/phase3-final-f/result.json. Este último contiene rutas relativas a la raíz aislada y huellas de los artefactos. El índice, las fuentes y las vistas se conservan fuera de Git. Para repetir el ejemplo, usar otro directorio vacío aún inexistente.

## Límites

Un proceso por proyecto puede actualizar el índice a la vez. Se probaron consultas concurrentes dentro de un proceso, sin prueba de carga distribuida. La comparación de configuraciones no certifica equivalencia científica. La revisión de contenido sigue siendo responsabilidad del investigador. No se realizaron verificaciones bibliográficas en vivo, pruebas sobre expedientes privados ni validación de rendimiento a gran escala. No se modificaron KINDS, workflow.submit, workflow.render ni el contrato de human.json.
