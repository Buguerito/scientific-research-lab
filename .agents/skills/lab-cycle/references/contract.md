# Contrato de entrega

Guarda la respuesta en un archivo temporal fuera de las fases selladas. El coordinador ejecuta `python -m lab submit ID entrega.json`. Copia literalmente stage, roles y parent de status. Añade summary, tokens (entero positivo de toda la fase), usage (estimated o measured) y los campos específicos mostrados en fields. Si hay JSONL completo de Codex, añade `--events RUTA` en vez de calcular su uso. No sumes caché o razonamiento por duplicado. Reserva también el contexto de los hilos. Estima conservadoramente si la telemetría no cubre todas las delegaciones.

- literature usa references como lista de citas con localizador y limitations.
- methods requiere methods, una lista en orden de roles con objetos role, approach y prediction. Ningún hilo recibe el otro método.
- derivation y experiment usan claims con statement y kind. Opciones exactas: demostrado, numérico, conjetura, experimental, abierto. Numérico y experimental requieren evidence con ruta y magnitud. Demostrado exige proof con el argumento íntegro, complete verdadero y gaps vacío. Si falta un lema usa conjetura o abierto. El estado es provisional hasta la publicación.
- review copia target de status y acepta solo con objections vacío. revise provoca otra ronda o escalamiento.
- formal usa checks con objetos folder y sha256 del comando lean, o [] y reason si no procede. Un fallo conocido requiere corregir o retirar la afirmación.
- publication solo resume las afirmaciones aceptadas. Con demostraciones, pide revisión humana sobre el parent actual, según README.

Cada fase se guarda una vez. No edites el pasado. Ante correcciones crea una nueva investigación con `--parent ID`.
