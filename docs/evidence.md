# Research Evidence Graph · Fase 3

El grafo se consulta por expediente. La identidad global es el par (ID de proyecto, ID local). Un expediente sucesor conserva la referencia al proyecto padre y su huella en question. Los recorridos no atraviesan otros proyectos. No se necesita un servidor, un LLM ni nuevas dependencias.

## Operación

Desde la raíz con el [entorno de uv](environment.md) seleccionado, sustituye caso por un ID existente. En PowerShell usa comillas para las rutas de afirmaciones con #.

~~~powershell
uv run --locked python -m lab graph caso sync
uv run --locked python -m lab graph caso search "convergencia"
uv run --locked python -m lab graph caso pending
uv run --locked python -m lab graph caso show 'v1/derivation.json#/claims/0'
uv run --locked python -m lab graph caso links 'v1/derivation.json#/claims/0'
uv run --locked python -m lab graph caso impact note/regularidad
uv run --locked python -m lab graph caso equivalent run/ID_DE_VERIFICACION
uv run --locked python -m lab graph caso export
~~~

Las consultas sincronizan el índice bajo demanda. search utiliza una frase literal FTS5. links devuelve ambos sentidos. impact recorre dependencias transitivas. Las listas devuelven hasta cinco filas. Añade --offset 5 para la página siguiente. show recupera una entidad completa. Consulta la ruta source para detalles de la fase. Revisa los enlaces VERIFIED_BY por ID y la evidencia original antes de afirmar que hay respaldo. Un resultado de búsqueda negativo solo describe el proyecto consultado. No cargues el Markdown completo como contexto inicial.

Antes de repetir una verificación, localiza el control previo. equivalent recibe su ID o firma y compara método, entradas, supuestos, dominio, precisión, tolerancias, código del motor, dependencias, Python y plataforma. Es una coincidencia de configuración registrada, no prueba equivalencia física, del código externo, BLAS, GPU o datos implícitos. Revisa estado, huella, validez y pertinencia del original. Para experimentos sin informe estructurado, consulta por texto y contrasta manualmente comando y parámetros.

## Anotaciones y revisiones

El coordinador puede registrar un lote explícito mediante `uv run --locked python -m lab graph caso add lote.json`. Ejemplo para una derivación ya registrada:

~~~json
{
  "entities": [
    {"id":"regularidad","type":"assumption","body":"Se supone $u \\in C^2$."},
    {"id":"malla","type":"dataset","body":"Malla de referencia, versión 1."}
  ],
  "relationships": [
    ["v1/derivation.json#/claims/0","ASSUMES","note/regularidad"],
    ["v1/derivation.json#/claims/0","DEPENDS_ON","v1/hypotheses.json"],
    ["v1/experiment.json","USES_DATASET","note/malla"]
  ]
}
~~~

Los ID de nota empiezan por letra minúscula y admiten letras minúsculas ASCII, números, guion y subrayado hasta 64 caracteres. El archivo JSON de entrada no se ejecuta. Las anotaciones se conservan por huella en research/ID/graph. Repetir el mismo lote es idempotente. Para corregir, usa un nuevo ID y una relación del nuevo al anterior de tipo SUPERSEDES. Los lotes no permiten declarar claims, controles formales, cambios de kind ni aprobaciones. Las notas aceptan assumption, definition, dataset, model, hypothesis, counterexample, decision, limitation, open_problem, reference, derivation, experiment y note. El texto del cuerpo admite Markdown y LaTeX. No abras recursos incrustados de procedencia desconocida.

Los enlaces salen del primer ID y llegan al tercero. DEPENDS_ON, DERIVED_FROM, ASSUMES y USES_DATASET propagan impacto hacia quien depende. SUPPORTS, CONTRADICTS, REFUTES y SUPERSEDES señalan el objeto afectado. Una objeción declarada o sustitución obliga a revisar el objeto y sus dependientes. El sentido contrario no se presume. RELATED_TO, CITES, REPRODUCES, GENERALIZES, EXTENDS y EQUIVALENT_TO no implican dependencia lógica. Un candidato a contraejemplo se registra como RELATED_TO hasta justificar un enlace más fuerte. CITES no equivale a verificación documental. Las relaciones de las fases con la pregunta son temáticas. No se inventan supuestos, citas o refutaciones individuales a partir de una coincidencia textual. Los ciclos lógicos y los extremos desconocidos se rechazan.

## Evidencia y autorización

El [motor](verification.md) guarda JSON y huellas .sha256. VERIFIED_BY exige que coincidan las huellas del informe y de la fase que contiene claim_id. El vínculo registra un control, incluso NOT_RUN. Los informes antiguos sin vínculo verificable quedan como consultas independientes. FAILED e INCONCLUSIVE alertan a los dependientes. Un reintento vinculado y modificado conserva el original mediante RELATED_TO. Comprueba su alcance antes de aceptar la corrección. La [puerta de aceptación](adaptive.md) consulta las alertas del grafo. Ante objeciones pendientes, detén la publicación y corrige en un sucesor.

El campo kind de los JSON sellados manda. conjetura y abierto conservan CONJECTURE y OPEN. experimental conserva su naturaleza empírica. numérico y experimental se presentan de forma conservadora como PARTIALLY_SUPPORTED. El indicador NUMERICALLY_VERIFIED solo se calcula para numérico aceptado sin alertas, dominio y supuestos explícitos coincidentes, controles numéricos o espectrales vinculados y todos PASSED. No verifica que el control sea suficiente para el enunciado. demostrado queda como DERIVED salvo correspondencia formal no ambigua revalidada, expediente completado, conformidad humana y ausencia de alertas. Las señales contradictorias se exponen por separado. Ni una etiqueta de nota ni una cita convierten una afirmación en teorema. No se crean nuevas etiquetas en el contrato del laboratorio.

memory mantiene accepted como historial y añade reusable, review_required y status. memory --claim rechaza resultados marcados para revisión. La recuperación de resultados demostrados en expedientes finalizados vuelve a exigir human.json, con parent previo a publicación, reviewer y proof_and_translation_checked verdadero. No se crea ni se firma el archivo. Los checks formales siguen pasando por los controles existentes de Lean en expedientes de confianza. Las huellas detectan cambios respecto de las referencias conservadas. No autentican autores.

## Almacenamiento, respaldo y recuperación

- Fuentes canónicas: entregas JSON selladas y human.json en research/ID, notas identificadas por contenido, informes y recibos en .lab/verification/ID y artefactos originales citados. Conservar también formalizaciones y versiones del código. No añadir expedientes privados a Git.
- Índice derivado: .lab/graphs/ID/evidence.sqlite. SQLite user_version 1, claves foráneas, índices, FTS5, WAL, espera de 15 s y BEGIN IMMEDIATE. projects registra revisión y huella del flujo. entities distingue tipos, texto, procedencia, hash y metadatos. relationships tiene clave compuesta. verification_runs indexa firma y estado. Referencias, experimentos, pruebas y evidencia son tipos de entidad. No duplica el catálogo bibliográfico. La inicialización de 0 a 1 crea tablas sin borrar el historial. Se rechazan versiones desconocidas. Las escrituras por proyecto se serializan. Cada consulta vuelve a contrastar los archivos, incluidos los informes. No es una solución para millones de registros.
- Vista legible: export genera graph.md y graph.json en research/ID/exports/REVISION. Incluye texto, relaciones, identificadores, metadatos y rutas relativas. La misma revisión conserva los mismos bytes y se rechaza una exportación alterada. Los archivos exportados son vistas, no sustituyen los originales. Los textos científicos largos externos se conservan en los artefactos referenciados.
- Respaldo: detener escrituras, copiar juntos los originales y recibos anteriores en almacenamiento privado y verificar huellas. Si se necesita copia de SQLite en activo, usar sqlite3.Connection.backup. Nunca copiar solo el archivo principal con WAL activo. Para recuperar, restaurar fuentes, comprobar sus huellas, conservar la carpeta antigua del índice aparte y ejecutar sync y export. Comparar los hashes de la vista de la misma revisión. No reconstruir sobre fuentes sospechosas para silenciar avisos. Las operaciones SQLite y el sistema de archivos no son una única transacción. Tras interrupción, revisar archivos .pending antes de repetir el lote.
- Para deshacer la integración, conservar fuentes e informes, retirar las rutas de consulta y restaurar el código anterior desde una copia de la fase 2. No borrar expedientes ni reescribir entregas. No se ha cambiado el esquema de la biblioteca.
