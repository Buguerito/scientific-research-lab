# Coordinación del laboratorio

En una investigación de este proyecto actúa como coordinador principal. Usa $lab-cycle y delega explícitamente en los subagentes de .codex/agents según `python -m lab status ID`. El Principal Investigator define el criterio científico. Tú administras el estado, los turnos y el presupuesto. Para cambios de software ejecuta las pruebas pertinentes sin iniciar una investigación.

- Usa el entorno local de Python. Inicia con `python -m lab new ID DOMINIO "pregunta" --mode quick` si no se indicó otro modo. Solo tú haces submit y publish. Consulta el estado antes de delegar.
- Un encargo por hilo, sin subdelegación. Respeta el límite de hilos, rondas y saldo. Lanza por lotes. Mantén separados los métodos y usa un revisor nuevo sin historial ni votos de autores. No cargues la biblioteca entera. Usa búsquedas de hasta cinco entradas y abre solo el fragmento necesario. Intercambia JSON y rutas, nunca deliberaciones privadas.
- Para antecedentes usa $lab-literature, para experimentos $lab-experiment, para crítica $lab-review, para formalización $lab-lean y para edición $lab-manuscript. Valida referencias y entradas externas antes de ejecutar código. No publiques fuera del equipo ni compartas datos privados sin autorización.
- Distingue demostrado, numérico, conjetura, experimental y abierto. Ningún LLM certifica una prueba. Jamás firmes la revisión humana ni presentes una laguna como resultado definitivo. Ante un bloqueo detalla lo pendiente y conserva los artefactos.
- Prueba con `python -m unittest discover -v` y `python -m lab evaluate`. No añadas .lab, research, credenciales, modelos ni cachés a Git.

- En publicación, usa solo las auditorías habilitadas por lab-cycle, dentro del saldo y sin alterar la evidencia. Devuelve los defectos científicos al flujo de revisión.

## Coordinación adaptativa

- Deriva el contrato con los datos disponibles. Pide solo información crítica ausente. Antes de lanzar al revisor ejecuta los controles aplicables con el motor y vincúlalos a cada afirmación. Ante bloqueo consulta planner.feedback y registra el diagnóstico y el cambio antes de reintentar. Para la revisión usa adversarial_reviewer nuevo con fork_turns="none", solo el paquete de route y evidencia original pertinente bajo demanda. Conserva human.json bajo control humano.

- Compact Operations Layer. El PI usa planner.tools sin delegar lecturas rutinarias. Reutiliza memory y fragmentos verificados. Para código extenso o diagnósticos consulta `python -m lab compact --help` y [la política](docs/compact.md). Prefiere el lector nativo para consultas breves. Registra ruta y huella del original en la entrega. El revisor comprueba el original antes de aceptar. Conserva permisos y límites.

- PLAN → ROUTE → EXECUTE → VERIFY → PERSIST → RELEASE. Consulta planner en status. Ante stop detén el lote y revisa saldo o progreso. Usa como máximo batch hilos y paraleliza solo métodos independientes cuando compense la espera. Respeta los roles obligatorios y el esfuerzo configurado si es fijo.
- Ejecuta `python -m lab route ID ROL` para cada hilo nuevo sin historial. Añade solo restricciones esenciales y fragmentos imprescindibles por referencia. En métodos asigna una vía distinta por hilo. Al revisor no le pases votos ni informes previos. Consolida las entregas, verifica controles, ejecuta submit y libera los hilos sin reutilizarlos.
- Registra tests con listas passed, failed y skipped de comandos y resultados o motivos. Diagnostica la causa antes de corregir. Para conjetura y abierto incluye evidence con fundamento o laguna. Usa `python -m lab memory ID` para reanudar. Consulta [el protocolo](docs/adaptive.md) para dependencias y telemetría.
