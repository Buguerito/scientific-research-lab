# Coordinación adaptativa del laboratorio

## Formalización progresiva y aceptación

El comando new habitual basta. El expediente guarda los límites y la política en problem.json. El objetivo y el dominio proceden del problema. El criterio de refutación se incorpora al recibir hypotheses. El grafo proyecta el contrato efectivo y el dictamen aceptado guarda una copia y la huella de los informes. Los expedientes antiguos derivan los valores al leerlos, sin volver a sellar archivos. En una investigación en curso puede ser necesario vincular controles antes del siguiente dictamen.

Para un resultado central, un experimento costoso o un manuscrito se puede añadir `--contract ajustes.json` a new. Ejemplo de ajustes parciales para una investigación numérica de riesgo alto

```json
{"risk":"high","max_attempts":2,"token_limit":60000,"review_budget":9000,"verification_requirements":["NUMERICAL"]}
```

El modo fija los máximos. Por defecto se permiten rondas del modo más un intento por afirmación y tipo de evidencia, y hasta un quinto del límite de tokens por dictamen dentro del saldo global. El riesgo admite standard, high y critical. Añade assumptions y criteria como listas de textos justificados. Reserva missing_critical para lagunas que impiden proceder. Si el problema ya está sellado, corrige el alcance mediante un sucesor. No deduzcas condiciones de frontera, tolerancias ni supuestos físicos del presupuesto. Para exigir más controles solo a una afirmación, añade verification_requirements a esa entrada de claims. Los requisitos locales se suman a los globales.

1. **L0**. Tras la entrega del especialista, ejecuta los [controles aplicables](verification.md) con entradas justificadas y claim_id. Usa SymPy, mpmath, SciPy, pytest o Hypothesis según la tarea. Una afirmación numérica requiere NUMERICAL y una experimental admite además REGRESSION_TEST o PROPERTY_BASED_TEST. Un control simbólico se exige con SYMBOLIC cuando corresponda. Para FORMAL_PROOF usa checks de Lean en la entrega y la fase formal, solo con Lean disponible y correspondencia del enunciado. Un cálculo numérico nunca certifica una prueba.
2. **L1**. Consulta status antes de delegar. Un control obligatorio ausente, fallido, no ejecutado o inconcluso bloquea el envío. Examina el original indicado por feedback. Al repetir run aporta change con diagnóstico y modificación concreta y cambia entradas, método o información científica. El motor rechaza solicitudes idénticas. Conserva los intentos en el grafo. Una conjetura o cuestión abierta puede cerrar con incertidumbre explícita si el control inconcluso era opcional.
3. **L2**. Reserva la revisión independiente para el dictamen científico. Las operaciones rutinarias no requieren revisor. Usa un hilo nuevo y el paquete de route. Revisa supuestos físicos, interpretación matemática, consistencia, bibliografía, reproducción, limitaciones, claridad y originalidad si procede. Usa summary, reproduction, citations y objections, con assessment opcional. Registra incidencias críticas en critical_issues y supuestos injustificados en unjustified_assumptions. No aceptes hasta resolverlos. Un cambio de informes invalida el objetivo revisado.
4. **L3 y L4**. Reserva razonamiento avanzado disponible para dificultades críticas persistentes o formalización justificada. Agotados los intentos, conserva el bloqueo o la incertidumbre y eleva la decisión. Solo una persona firma human.json. Python comprueba vínculos, límites y estados. El coordinador garantiza el aislamiento del hilo y comprueba que el método, el alcance y los cambios sean científicamente pertinentes.

### Perfiles compartidos

| Trabajo | Perfiles existentes |
|---|---|
| Objetivos, criterios y antecedentes | principal_investigator, literature_researcher |
| Matemática, física y relatividad | mathematical_researcher, theoretical_physicist |
| Análisis numérico y reproducción | computational_scientist y el especialista de dominio |
| IA y finanzas cuantitativas | ai_researcher, quantitative_researcher, computational_scientist |
| Crítica independiente y comprobación formal | adversarial_reviewer, formal_verifier |
| Manuscrito y comunicación de límites | scientific_writer con evidencia revisada |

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
