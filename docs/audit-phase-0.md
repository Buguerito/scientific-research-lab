# Auditoría inicial del laboratorio

Fase 0 sobre 8819c69, rama codex/princeton-editorial-skills. El árbol versionado estaba limpio. Los proyectos locales sin seguimiento quedaron fuera. No se abrió una investigación ni se modificaron expedientes. El control previo con el Python de .venv dio passed=true en lab evaluate. Salida local en `.lab/phase01/before.json`.

## Inventario contrastado con el código

| Área | Estado y límites |
|---|---|
| Coordinación | AGENTS.md y seis skills del proyecto cubren ciclo, literatura, experimento, crítica, Lean y manuscrito. Los diez perfiles en .codex/agents asignan al PI la pregunta y el criterio falsable, a literatura las fuentes, a matemáticas, física, IA y finanzas los métodos de dominio, a computación los experimentos, al revisor la crítica independiente, al verificador la correspondencia formal y al redactor el manuscrito. Son instrucciones. La CLI no lanza esos agentes. |
| Planificación | lab/workflow.py aplica roles, rondas, saldo, huellas y revisión. lab/adaptive.py calcula recommend, filtra con route y reconstruye memory y recall. El coste es heurístico. Las pruebas declaradas son opcionales. La proyección de campos no impide el acceso al disco. |
| Evidencia | lab/store.py crea JSON exclusivos por versión. workflow.state comprueba seal y parent. Las rutas de claims identifican posición en una fase y ronda. depends_on admite referencias anteriores de la misma ronda. Aceptación documental, comprobación Lean y juicio humano son distintos. No existe grafo general ni propagación de invalidaciones entre proyectos. |
| Operaciones | lab/compact.py conserva originales y SHA-256, contrasta líneas y ofrece recuperación y alternativa nativa. La copia COPS local pasó cops_install.verify(). No se reinstaló. Los logs de .lab no son por sí mismos evidencia vinculada a un claim. |
| Biblioteca | lab/library.py implementa snapshot, search con SQLite FTS5 y límite predeterminado de cinco, lookup para arXiv, OpenAlex y Crossref, y verify de metadatos DOI. fetch limita tiempo a 20 s y lectura a 4 MB. No se probaron servicios vivos. Falta ADS y una resolución unificada de versiones y duplicados. El índice de artículos no almacena relaciones científicas. |
| Verificación | lab/examples.py y evaluation.py aportan controles concretos, repetición de huellas, bibliografía simulada y detección de errores. formal.py ya comprueba tipo y axiomas con Lean externo. tests/ cubre ciclo, almacenamiento, control formal, planificación, vistas compactas y pilotos editoriales. No hay motor general de residuos espectrales, informes uniformes ni pruebas con Hypothesis. El ejemplo QEP de compact_trial es un caso de evaluación aislado. |

## Contrato que se conserva

La fuente de verdad sigue siendo el expediente sellado. Las etiquetas siguientes son las únicas de KINDS. La columna derecha documenta correspondencias conceptuales para una revisión futura, sin conversiones ni escrituras.

| kind | Interpretación y límite |
|---|---|
| conjetura | CONJECTURE. Conservar fundamento o laguna en evidence. |
| abierto | OPEN. No convertir automáticamente una prueba inconclusa en un problema abierto. |
| numérico | Evidencia numérica. NUMERICALLY_VERIFIED requiere un control reproducible con tolerancia, supuestos y alcance. |
| experimental | Resultado empírico bajo condiciones registradas. No tiene equivalente exacto en la lista propuesta. Mantenerlo explícito. |
| demostrado | Exige complete verdadero, proof no vacío y gaps vacío. DERIVED por sí solo no basta. FORMALLY_PROVEN tampoco se deduce de la etiqueta. Requiere comprobación formal vinculada y revisión de correspondencia para publicación. |

LITERATURE_SUPPORTED, PARTIALLY_SUPPORTED, CONTRADICTED, REFUTED e INCONCLUSIVE describen aspectos adicionales. No son sustitutos de kind. PASSED, FAILED, INCONCLUSIVE, NOT_APPLICABLE y NOT_RUN son posibles estados de una ejecución. No elevan el estatus científico. Una lista vacía o un control omitido no acredita éxito.

Para publicación con demostrado o checks formales, workflow.submit exige `research/ID/vN/human.json` con parent idéntico a la huella previa a publication, reviewer no vacío y proof_and_translation_checked exactamente true. render vuelve a comprobar la aprobación para demostrado contra publication.parent. validate_check exige una declaración demostrada coincidente. Es un control de campos y vínculo, sin autenticar la identidad. Solo el humano puede otorgar la conformidad. No se generaron ni editaron aprobaciones de investigación.

## Interfaces y redundancias

Conservar CLI, workflow.submit, adaptive.memory/recall, library.lookup/verify y formal.check. Una futura verificación debería referenciar proyecto, versión, fase, índice de claim, huella y artefactos. Un índice derivado se debería poder reconstruir desde los expedientes, sin modificar el FTS bibliográfico ni mantener otro diario. Una ampliación bibliográfica debería despachar explícitamente el proveedor antes de la ruta por defecto de Crossref. No se implementa ninguna de estas ampliaciones.

## Dependencias iniciales

Windows x64, CPython 3.12.13, uv 0.11.20. Antes de la migración solo existía requirements.txt en la raíz. El README era su único consumidor versionado. No se encontró requirements-dev.txt, lock de raíz ni pipeline CI versionado. Se conserva la interfaz pip por posibles consumidores externos.

Imports directos del laboratorio y versiones instaladas coincidentes con las fijadas: NumPy 2.5.5, SciPy 1.18.1, SymPy 1.14.0 y mpmath 1.3.0. SciPy requiere NumPy y SymPy requiere mpmath. Los cuatro se importan en examples.py, incluso en una prueba individual de ese módulo. El núcleo, la biblioteca y unittest usan la biblioteca estándar. El entorno previo contiene además torch 2.15.0+cpu, filelock, fsspec, Jinja2, MarkupSafe, networkx, PyYAML, setuptools y typing_extensions. Su presencia no los convierte en requisitos base. Torch se importa bajo demanda en el ejemplo de IA y el piloto compacto. No se detectó una dependencia CUDA en la configuración raíz. Lean y Mathlib conservan su gestión externa. Riesgo principal: la sincronización exacta sobre .venv podría retirar extras de uso local.
