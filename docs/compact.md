# Compact Operations Layer

La capa reduce el texto visible de algunas lecturas. El planificador orienta la selección, route conserva los fragmentos científicos, compact guarda el original y comprueba la vista. El coordinador deposita ruta, SHA-256 y conclusión en la entrega de la fase. memory permite recuperar el resultado aceptado. Las vistas no certifican resultados ni sustituyen la revisión. No hay un segundo orquestador, un servidor ni una skill adicional.

## Instalación y alcance

Se probó en Windows NT 10.0.26300 con Codex CLI 0.179.0-alpha.5.1, Python 3.12.13 del entorno del proyecto y Git 2.49.0.windows.1. Se usa [COPS 38de3d36e21c68e9ea86b8c2d65e4d1d4b32e594](https://github.com/1337isnot1337/cops/tree/38de3d36e21c68e9ea86b8c2d65e4d1d4b32e594) en modalidad [Python portátil](https://github.com/1337isnot1337/cops/blob/38de3d36e21c68e9ea86b8c2d65e4d1d4b32e594/docs/portable.md), Python 3.11 o superior. Licencia [PolyForm Noncommercial 1.0.0](https://github.com/1337isnot1337/cops/blob/38de3d36e21c68e9ea86b8c2d65e4d1d4b32e594/LICENSE.md). Uso previsto para investigación no comercial. Revisar el permiso antes de cualquier uso comercial, incluida consultoría o finanzas comerciales. Se conservan LICENSE.md y NOTICE.

Desde la raíz, con el entorno virtual activo, ejecutar una vez si falta la instalación.

~~~powershell
python -m lab.cops_install
~~~

Solo este paso descarga el ZIP de GitHub. El instalador local extrae archivos explícitos y contrasta los identificadores de blob de Git con [el manifiesto](../lab/cops.lock.json). La copia vive en .lab/cops bajo el SHA. No se ejecutan instaladores remotos. No se actualiza sola ni sobrescribe una instalación alterada. Para actualizar, revisar cambios y renovar el manifiesto completo. La comprobación de contenido no acredita la identidad del autor.

Revisé [README](https://github.com/1337isnot1337/cops/blob/38de3d36e21c68e9ea86b8c2d65e4d1d4b32e594/README.md), [llms.txt](https://github.com/1337isnot1337/cops/blob/38de3d36e21c68e9ea86b8c2d65e4d1d4b32e594/llms.txt), [atajos](https://github.com/1337isnot1337/cops/blob/38de3d36e21c68e9ea86b8c2d65e4d1d4b32e594/SHORTCUTS.md), [referencia](https://github.com/1337isnot1337/cops/blob/38de3d36e21c68e9ea86b8c2d65e4d1d4b32e594/docs/reference.md) y rutas de código relevantes. El despachador admite procesos, comprobaciones, escrituras de recuperación, SSH, HTTP, GitHub y correo. El laboratorio solo construye 29 -r0 para un símbolo Python y 10 -F -C2 para una búsqueda literal en un archivo. Se usa Python aislado sin site ni bytecode, argumentos separados, entorno reducido y directorio propio. La segunda ruta puede lanzar rg local. No hay paso libre de opciones externas. Estas medidas no son un sandbox. No se habilitan trabajos remotos, publicación, API, edición, alias de shell, módulos Linux, parsers externos ni el complemento opcional de pytest (pytest >=8). No se cambia la configuración de Codex.

## Elección y recuperación

1. Consultar status y memory. Si ya existe un resultado válido, reutilizar su referencia. Preferir herramientas nativas y shell para una línea, Git sencillo o una consulta de JSON por clave. Para alta precisión conservar cadenas o decimales exactos. No cargar checkpoints ni ejecutar código externo para leer metadatos.
2. El PI coordina sin nuevos hilos. El científico computacional puede inspeccionar operadores y el investigador de IA definiciones de redes o registros. Las comprobaciones de matrices, residuos y convergencia corresponden al código determinista, cálculo simbólico o solver. El revisor lee el original completo antes de aceptar una afirmación.
3. Para símbolos o coincidencias extensas, la capa intenta COPS a partir de 24 líneas seleccionadas y hasta 6500 caracteres numerados. Solo conserva una vista si ahorra al menos 48 caracteres y coinciden exactamente los intervalos y el contenido línea a línea, normalizando terminadores. Son umbrales conservadores elegidos tras el piloto, sin calibración estadística. Ausencia, alteración, error, diagnósticos, demora superior a 12 segundos de subproceso o vista incompleta activan el lector convencional. Si el resultado supera el tope se pide acotar o abrir la copia. Usar --native para evitar el coste del proceso. Un símbolo debe ser unívoco. Usar find si el código es inválido.
4. tests ejecuta la suite unittest del proyecto, solo en un árbol de confianza y con el permiso habitual. git ejecuta diff --stat sin diffs externos ni textconv para cambios sin preparar. Se guardan los flujos combinados, el comando, el tiempo y el código de salida. Los fallos no se convierten en éxito. La captura se hace antes de resumir. No se ejecuta COPS sobre el comando. Los tests pueden ejecutar código del proyecto.
5. La primera línea muestra motor, ruta y, cuando procede, estado de salida. En .lab/evidence/ID se guardan los bytes originales y source.json con SHA-256. Para vistas parciales se añade preview.json y, si se lanzó COPS normalmente, stdout y stderr. recover contrasta la huella antes de mostrar el texto. Abrir el archivo indicado para los bytes exactos. Los manifiestos locales no están firmados. Registrar la huella en la entrega sellada y conservar ese directorio mientras se necesite reproducibilidad. No enviar a Git ni a servicios externos. La evidencia puede contener secretos. La retención es local y requiere espacio.

~~~powershell
python -m lab compact symbol lab/workflow.py submit
python -m lab compact find lab/workflow.py validate_check
python -m lab compact find lab/examples.py seed --native
python -m lab compact git
python -m lab compact tests
python -m lab compact full reports/compact-pilot.json
python -m lab compact recover ID
~~~

El último comando utiliza el nombre de carpeta de 32 caracteres que figura en la ruta. Para experimentos con salida grande usar primero el destino de archivo del solver. Inspeccionar después un archivo de texto autorizado del proyecto. El lector carga un archivo en memoria, carece de soporte de binarios y rechaza rutas ocultas, externas y redirigidas. La copia intacta incluye advertencias, metadatos, referencias, resultados negativos y toda la precisión disponible en el archivo. Conservar por separado los demás artefactos del experimento según lab-experiment.

## Evaluación

[Las mediciones originales](https://github.com/1337isnot1337/cops/blob/38de3d36e21c68e9ea86b8c2d65e4d1d4b32e594/benchmarks/workloads.md) dependen del flujo. El README informa de 67,4 % menos tokens en parches preparados pero solo 10,4 % menos excluyendo aciertos de caché. En otras tareas largas hubo 31 % más tokens. No se extrapolan esas cifras.

[Datos de las seis parejas](../reports/compact-pilot.json). Una sesión efímera de Codex por celda, gpt-6-luna medio, solo lectura, mismo enunciado y misma fuente por pareja, orden AB/BA alternado. A representa la selección convencional de líneas pertinentes numeradas. B ensaya COPS desde seis líneas antes de ajustar los umbrales. Se entregó únicamente la vista, sin la cabecera administrativa de la CLI. No se midió el ciclo multiagente completo. Las pruebas de matriz, QEP, red PyTorch y unittest se preparan localmente una sola vez. Los modos y el registro de una ejecución previa son sintéticos. La matriz para n=4 se contrasta con la derivada de un polinomio cúbico y para n=2 se piden nueve valores al modelo. La referencia QEP compara los autovalores escalares antes y después de corregir el signo.

| Medida | A | B |
|---|---:|---:|
| Entrada completa | 98237 | 98187 |
| Entrada en caché | 64512 | 69888 |
| Entrada sin caché | 33725 | 28299 |
| Salida, incluido razonamiento | 303 | 325 |
| Entrada más salida | 98540 | 98512 |
| Caracteres de vistas | 1573 | 1525 |
| Tiempo de preparación de vistas en segundos | 0,478 | 12,334 |
| Tiempo con CLI en segundos | 125,119 | 127,653 |
| Llamadas de herramienta del modelo | 0 | 0 |
| Lecturas locales del arnés | 6 | 6 |
| Procesos COPS adicionales | 0 | 6 |
| Respuestas científicamente correctas | 5/6 | 5/6 |

B volvió al lector local en el diagnóstico unittest. Hubo cero reintentos de modelo, una presentación por caso y grupo. No hay medida de trabajo cognitivo repetido. Ambas respuestas de Chebyshev son incorrectas en filas distintas. QEP, convergencia, 112 parámetros de PyTorch, método fallido y residuo histórico son correctos en ambos grupos. La puntuación inicial literal fue 3/6 y 4/6. Tras inspeccionar la discrepancia se normalizaron comillas de código y punto final por igual para ambos grupos. Las notas literales se preservan en correct y la segunda evaluación en scientific_ok. La diferencia de caché coincide con una sola pareja, PyTorch. No implica ahorro de cuota, dinero o tiempo garantizado.

La política final evita COPS en esos seis ejemplos pequeños. [Control adicional largo](../reports/compact-long.json) con la política final y una función sintética de 83 líneas. A y B acertaron 118. La vista pasó de 1734 a 1499 caracteres. Entrada 17001 y 15769, caché 15232 y 9856, sin caché 1769 y 5913, salida 8 y 8. El coste de preparación fue 0,009 y 0,490 segundos. Las diferencias de entrada global incluyen contexto del CLI y no se pueden atribuir íntegramente a la vista. En la función submit del laboratorio las 81 líneas pasaron de 5242 a 4934 caracteres conservando su contenido. Esta ventaja local justifica el uso selectivo. Una sola réplica no establece rendimiento general.

Recalcular sin llamadas externas con la primera orden. Las dos últimas órdenes lanzan sesiones nuevas de Codex con consumo real y datos sintéticos. Usar directorios nuevos para réplicas. La evidencia, prompts y eventos se conservan fuera de Git en .lab/evidence y los casos en .lab/compact-pilot.

~~~powershell
python -m examples.compact_report .lab/compact-pilot
python -m examples.compact_trial .lab/compact-replica
python -m examples.compact_long .lab/compact-long-replica
~~~
