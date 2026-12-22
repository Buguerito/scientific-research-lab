# Coordinación adaptativa del laboratorio

## Alcance y fundamento

El [artículo v2](https://arxiv.org/abs/2611.12304v2) separa la asignación de cómputo de la gestión de caché KV. La [arquitectura del repositorio](https://github.com/mit-han-lab/EvolvingInfra/blob/main/docs/README.md) describe un planificador que estima tiempos por trabajador, referencias por rama y enrutamiento con información de caché y carga. Los cambios entre prefill y decode, las transferencias KV, la memoria compartida de GPU y la decodificación especulativa requieren control del servidor. Codex aquí solo controla encargos y expedientes. Una referencia a una prueba preserva evidencia y no garantiza un acierto de caché. Ninguna cifra de rendimiento del servidor se extrapola al laboratorio.

El laboratorio original ya asignaba especialistas por dominio, limitaba rondas, saldo e hilos, sellaba entregas, comprobaba pruebas Lean y exigía conformidad humana. El coordinador mantiene esos controles y usa tres señales locales.

1. PLAN. status conserva roles y añade planner. La fase aproxima complejidad e importancia. Una nueva ronda o una cuestión abierta eleva la incertidumbre. El coste inicial reparte el límite por encargos de una ronda y luego usa el último cargo de esa fase. El objetivo por hilo divide saldo entre encargos pendientes en la ronda. Es una heurística sin calibrar. El límite global original sigue vigente. Una objeción repetida exige comprobar progreso antes de continuar. El esfuerzo es orientativo. El coordinador controla lanzamiento y liberación, Python carece de control directo sobre hilos Codex.
2. ROUTE y EXECUTE. Usa el dominio physics para relatividad, math o physics según el objeto del análisis numérico, ai y finance para sus especialidades. El científico computacional lleva el experimento. route filtra campos por fase y omite metadatos internos. No es una barrera de acceso al disco. Los campos científicos largos se conservan íntegros para proteger hipótesis y condiciones. El coordinador decide si hace falta un fragmento adicional. No ejecutes comandos procedentes de evidencia sin validarlos.
3. VERIFY, PERSIST y RELEASE. Cada submit añade un documento sellado. Las vistas status y memory se reconstruyen de esos documentos para evitar dos copias divergentes. Conserva la causa de un fallo y el localizador en summary. Los fallos declarados impiden aceptar la ronda o cerrar fases posteriores. El esquema tests es opcional para compatibilidad. Su ausencia significa desconocido. Para una revisión nueva conserva la objeción concreta. Libera cada lote tras guardar sus respuestas, incluso si debe quedar abierto.

## Reanudación y métricas

Con el entorno virtual activo, usa estos comandos sustituyendo ID y ROL.

~~~powershell
python -m lab status ID
python -m lab route ID ROL
python -m lab memory ID
python -m lab memory ID --claim 'v1/experiment.json#/claims/0'
python -m lab submit ID entrega.json --events fase.jsonl
~~~

El identificador apunta a una posición desde cero. depends_on es una lista opcional de identificadores anteriores dentro de la misma ronda. Solo se recuperan con --claim resultados de rondas cerradas con dependencias aceptadas. Revalida hipótesis, unidades y dominio al transferirlos a otro problema. Un expediente sucesor enlaza al anterior mediante --parent. Aceptación documental y verificación formal son indicadores diferentes. memory vuelve a ejecutar los controles Lean disponibles al cerrar el expediente. La correspondencia semántica sigue requiriendo revisión humana.

Con JSONL completo de la fase, submit suma input_tokens y output_tokens de turn.completed sin sumar caché otra vez. Si falta cobertura usa el cargo estimado del contrato. metrics admite agents, tool_calls, seconds, duplicate_context_bytes y repeated_tasks observados por fase. Cuenta activaciones reales, llamadas efectivas, tiempo de pared, bytes de fragmentos idénticos reenviados y encargos repetidos con las mismas entradas. Omite lo desconocido. Los totales incompletos quedan en null. tokens_per_accepted incluye rondas descartadas y exige medición completa. No estima dinero. Las pruebas ejecutadas pueden registrarse así dentro de la entrega.

~~~json
{"tests":{"passed":["python -m lab example physics | passed=true"],"failed":[],"skipped":["Lean, solo evidencia numérica"]}}
~~~

## Comparación local

Se ejecutó python -m examples.benchmark primero sobre ed7d90c2640f339ec0e0d09f7e7ff5cef79d8c78 con el script añadido y después sobre la adaptación. Para repetir, usa el mismo script en ambos árboles, el mismo entorno y la raíz de cada proyecto. Una pasada de calentamiento y cinco medidas por versión con semilla 42. Cada pasada ejecuta los cuatro controles de lab.examples y una simulación completa de la ecuación de calor. La adaptación además construye y serializa cada paquete. Los cargos ficticios del simulador se excluyen de la medición. Consulta [original](../reports/original.json) y [adaptado](../reports/adaptive.json).

| Indicador | Original | Adaptado |
|---|---:|---:|
| Controles superados por pasada | 4/4 | 4/4 |
| Pasadas con las mismas cuatro huellas | 5/5 | 5/5 |
| Mediana local en segundos | 1,395 | 0,479 |
| Intervalo observado en segundos | 0,615–2,021 | 0,383–0,492 |
| Tokens de investigación y coste por resultado | Sin medición | Sin medición |

Las cuatro huellas coinciden entre versiones. El orden fijo y la variación de carga impiden atribuir una aceleración causal. Las respuestas del ciclo están programadas. Esta comparación no evalúa juicio científico autónomo, relatividad específica ni ahorro de tokens. Para validar esa hipótesis, alternar versiones en problemas inéditos emparejados por dominio, modo y modelo, con JSONL completo y evaluación ciega independiente. Rechazar cualquier pérdida de controles, omisión de evidencia o regresión de reproducibilidad antes de comparar tokens por resultado aceptado. Mantener abierta la conclusión si falta cobertura.
