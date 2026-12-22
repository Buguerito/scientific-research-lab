# Scientific Research Lab

Laboratorio multiagente para investigar problemas de matemáticas, física, inteligencia artificial y finanzas cuantitativas con Codex. Cada pregunta tiene un expediente local que vincula hipótesis, métodos, resultados, objeciones y evidencia. Diez perfiles especializados colaboran bajo un presupuesto explícito.

Puedes ejecutar ejemplos y pruebas con Python 3.12 sin una cuenta de API. La delegación requiere Codex. Lean 4 es opcional para los controles formales. El laboratorio mantiene la revisión humana de la correspondencia entre una prueba y su enunciado científico.

[Análisis de openai/math](docs/openai-math.md) · [Nota de física en PDF](examples/paper/main.pdf) · [Revisión adversarial](docs/revision-fisica.md) · [Evaluación de referencia](reports/evaluation.json)

## Qué puedes probar

| Función | Cómo se usa | Evidencia y límites |
|---|---|---|
| [Grafo de evidencia](docs/evidence.md) | `python -m lab graph ID pending`, `links`, `impact` y `export` | Índice SQLite por proyecto y vistas Markdown. Mantiene separadas la evidencia, la aceptación histórica y la reutilización. |
| [Verificación científica](docs/verification.md) | `uv run --locked python -m lab.verification control` | Registra controles simbólicos, numéricos y espectrales sin modificar afirmaciones ni aprobaciones humanas. |
| [Planificación adaptativa](docs/adaptive.md) | `status` recomienda presupuesto y concurrencia, `route` prepara el contexto de cada rol y `memory` recupera resultados | Los cuatro controles conservaron sus huellas. La simulación local no mide ahorro de tokens. |
| [Lecturas compactas](docs/compact.md) | `compact` guarda el original y verifica las líneas seleccionadas. COPS es opcional y tiene licencia de uso no comercial. | En seis tareas por grupo se obtuvieron 5/6 aciertos científicos con ambos métodos. La política final reserva COPS para fragmentos largos. |
| [Auditorías editoriales](docs/editorial-pilot.md) | Las dos candidatas se conservan fuera del directorio de skills activas | En 40 ejecuciones no mejoraron la detección de defectos y consumieron más tokens. |

## Instalación

Abre la raíz del repositorio en Codex. Revisa [AGENTS.md](AGENTS.md) y [.codex/config.toml](.codex/config.toml) antes de confiar en el proyecto. Comprueba que los modelos de los perfiles estén disponibles en tu cuenta. Para trabajar solo con Python puedes continuar en una terminal.

En una copia nueva usa Python 3.12 con SQLite FTS5 y Git. Los comandos siguientes utilizan uv. En Windows conviene una ruta corta para trabajar con Lake.

```powershell
git clone https://github.com/Buguerito/scientific-research-lab.git
Set-Location scientific-research-lab
uv sync --locked --python 3.12
uv run --locked python -m lab doctor
uv run --locked --group test python -m unittest discover -v
uv run --locked --group test python -m pytest -q
uv run --locked python -m lab evaluate
```

Si ya tienes paquetes adicionales en .venv, consulta [aislamiento y recuperación](docs/environment.md) antes de sincronizar. Los comandos posteriores suponen el entorno activo o el prefijo `uv run --locked`. Para pip se mantiene requirements.txt generado. Consulta la [auditoría inicial](docs/audit-phase-0.md).

## Demostración local sin llamadas a modelos

Con el entorno activo, ejecuta un experimento de la ecuación del calor y consulta su expediente simulado.

```powershell
python -m examples.cycle demo-calor
python -m lab memory demo-calor
python -m lab compact symbol lab/workflow.py submit --native
```

El primer comando genera `research/demo-calor/v1/manuscript.md`. Para repetir la demostración elige un identificador nuevo. Los directorios `research/` y `.lab/` quedan fuera de Git. Los pilotos que invocan Codex consumen tokens y se ejecutan por separado.

## Primera investigación

Pega este encargo en Codex desde la raíz del repositorio.

> Usa $lab-cycle en modo Deep Research. Investiga si el error de colocación de Fourier para la ecuación del calor periódica con dato exp(cos x) decrece al refinar la malla. Delega el análisis y la experimentación en hilos distintos. Contrasta con la expansión de Fourier–Bessel y busca un contraejemplo a la exactitud universal. Solicita una revisión adversarial independiente y publica solo el alcance justificado en local. Identificador calor-bessel, dominio physics.

El coordinador inicia el expediente y va consultando el siguiente rol. Para dirigirlo manualmente, empieza así, eligiendo un identificador nuevo.

```powershell
python -m lab new calor-bessel physics "¿Qué error introduce el plegamiento de frecuencias?" --mode deep
python -m lab status calor-bessel
python -m lab search "Fourier"
```

En cada fase guarda la entrega como JSON UTF-8 con los campos de [este contrato](.agents/skills/lab-cycle/references/contract.md). El coordinador registra el archivo y consulta la siguiente fase. Al llegar a done puede generar el manuscrito.

```powershell
python -m lab submit calor-bessel research/calor-bessel/entrega.json
python -m lab status calor-bessel
python -m lab publish calor-bessel
```

`new` y `submit` son operaciones locales. La invocación de agentes ocurre al trabajar dentro de Codex. Para ensayar las diez etapas sin gastar tokens, ejecuta `python -m examples.cycle` una vez. Usa respuestas predefinidas y un experimento real, claramente identificados en el documento.

## Arquitectura y presupuesto

| Modo | Tokens de planificación | Hilos simultáneos | Métodos | Rondas |
|---|---:|---:|---:|---:|
| Quick Research · quick | 80 000 | 1 | 2 secuenciales | 1 |
| Deep Research · deep | 220 000 | 2 | 2 | 3 |
| Frontier Research · frontier | 600 000 | 3 | 3 | 5 |

El coordinador es la sesión principal. [Perfiles TOML](.codex/agents) y [habilidades](.agents/skills) se descubren por proyecto. La consulta del índice usa cinco entradas como máximo por defecto. El coordinador abre solo los documentos relevantes y delega con datos mínimos.

| Función | Perfiles | Modelo configurado |
|---|---|---|
| Extracción, clasificación y edición | literature_researcher, scientific_writer | GPT-6 Luna |
| Dirección científica, cálculo, finanzas y aprendizaje | principal_investigator, computational_scientist, quantitative_researcher, ai_researcher | GPT-6.2 Sol |
| Pruebas, física teórica, Lean y crítica | mathematical_researcher, theoretical_physicist, formal_verifier, adversarial_reviewer | GPT-6.2 Astra, razonamiento alto |

Ajusta los TOML si tu cliente o plan ofrece otros modelos. El máximo nativo del proyecto es tres hilos de subagentes. Los límites menores por modo se aplican al coordinar los lotes. Los turnos no se interrumpen automáticamente a mitad de una llamada. Antes de delegar compara el saldo con el coste previsto. El registro contabiliza los tokens declarados, distingue medición de estimación y detiene nuevas fases por agotamiento. El tiempo de las pruebas se mide con reloj monotónico.

Para un registro JSONL generado con `codex exec --json`, usa `python -m lab usage eventos.jsonl`. Suma entrada y salida de turn.completed sin duplicar caché ni razonamiento. Puedes añadir `--events eventos.jsonl` a submit para contabilizar una fase completa. Evita reutilizar el mismo archivo. Si los eventos dejan fuera a un subagente, registra el total conservador como estimated. Los JSONL pueden contener datos privados. El contador no equivale a facturación ni mide automáticamente los chats de escritorio.

## Ciclo, evidencia y correcciones

El almacenamiento es `research/ID/problem.json` y `research/ID/vN/`. Cada fase conserva su resumen, roles, consumo y huella de la entrega anterior. La cadena permite detectar cambios accidentales. No autentica personas ni sustituye un registro firmado.

1. La pregunta fija el problema. Literatura documenta fuentes y límites. El investigador principal formula una hipótesis y su criterio de refutación.
2. Los métodos se desarrollan sin compartir respuestas. El especialista deriva, el científico computacional experimenta y un hilo busca contraejemplos. Los dominios disponibles son math, physics, finance y ai.
3. El [revisor independiente](.agents/skills/lab-review/references/review.md) recibe una huella específica. Una objeción o refutación impide aceptar. revise abre otra ronda si quedan recursos. Con escalate se conserva lo abierto para reconsiderar el alcance. Detén también el trabajo ante una objeción repetida sin progreso.
4. La fase formal documenta pruebas y límites de traducción. El escritor prepara la síntesis y publish crea un Markdown sin sustituir una edición existente. Para una corrección crea un sucesor con `--parent ID-anterior` y registra el error y sus consecuencias.

Las etiquetas válidas son **demostrado**, **numérico**, **conjetura**, **experimental** y **abierto**. Una prueba candidata necesita argumento íntegro y cero lagunas. Las afirmaciones numéricas o experimentales necesitan evidencia. El registro comprueba campos y consistencia. La validez científica del texto requiere revisión. Un juicio de otro LLM nunca constituye verificación formal.

Solo una persona que revisó la prueba y, si corresponde, su traducción crea `research/ID/vN/human.json` antes de la fase publication. Copia el parent de status de esa fase. El siguiente ejemplo está intencionalmente sin aprobar.

```json
{"parent":"huella de la fase actual","reviewer":"nombre del responsable","proof_and_translation_checked":false}
```

La conformidad requiere true. Si falta un paso lógico, clasifica el resultado como conjetura o abierto. Ningún agente debe crear una aprobación humana.

## Experimentación e integraciones

| Comando | Control |
|---|---|
| `python -m lab example math` | Suma de cuadrados por inducción simbólica y sumación independiente, con una fórmula falsa |
| `python -m lab example physics` | Calor periódico, FFT frente a serie de Bessel, error máximo y media |
| `python -m lab example finance` | Call europea sintética, fórmula cerrada, cuadratura, mpmath y Monte Carlo antitético |
| `python -m lab example ai` | Regresión logística en datos sintéticos con tres semillas, separación entrenamiento/prueba y control mayoritario |
| `python -m lab example torch` | Mismo experimento con autodiferenciación PyTorch en CPU |
| `wolframscript -file examples/squares.wls` | Comprobación simbólica alternativa con Wolfram |
| `python examples/paper/build.py` | Reconstruye la nota del ejemplo con pdfLaTeX y BibTeX |

Cada ejemplo admite `--seed 42 --out .lab/resultado.json` con un nombre nuevo. Guarda las versiones, tiempo y huellas. PyTorch es opcional. Se probó con `uv pip install torch==2.15.0+cpu --index https://download.pytorch.org/whl/cpu` en Windows. El ejemplo financiero usa parámetros ficticios. No consulta cuentas ni mercados.

### Biblioteca

```powershell
python -m lab search "Schanuel"
python -m lab lookup arxiv "spectral methods"
python -m lab lookup crossref "spectral methods"
python -m lab lookup openalex "spectral methods"
python -m lab verify library/references.json
```

search trabaja sin red sobre el [catálogo versionado](library/math.json) y genera un índice local SQLite. El indicador catalog solo indica que el PDF figura como fuente en formalization.yaml. Consulta la [nota de procedencia](docs/openai-math.md) antes de citar esas afirmaciones. Las consultas remotas envían los términos al proveedor. No incluyas datos confidenciales. OPENALEX_API_KEY es opcional y se lee del entorno. Espacia las llamadas a arXiv. verify comprueba título, año, DOI y primer apellido en Crossref. unknown significa que faltó información. not_found puede corresponder a otra agencia de registro. La pertinencia y las retractaciones se comprueban por separado.

### Lean 4 y Mathlib

En la copia local se detecta automáticamente `.lab/lean/bin`. En otras máquinas instala la herramienta oficial [elan](https://lean-lang.org/install/). El proyecto fija Lean 4.34.1 y la revisión de Mathlib. Desde la raíz:

```powershell
python -m lab lean formal/parity
Set-Location formal
lake build Mathlib.Data.Nat.Init
Set-Location ..
python -m lab lean formal/bound
```

En instalaciones con elan selecciona primero el toolchain desde la raíz con `elan toolchain install leanprover/lean4:v4.34.1` si aún no está disponible. El ejemplo parity solo necesita Lean. Para el segundo se compila el subconjunto indicado. El archivo statement.json contiene el texto original, tipo independiente, correspondencia y módulo. Result.lean admite una declaración labResult con cuerpo indentado. El control rechaza construcciones como sorry y admit, compila una aplicación al tipo esperado y exige una salida inequívoca de #print axioms. Se permiten únicamente propext, Quot.sound y Classical.choice. Conserva el hash devuelto en checks. La revisión semántica queda pendiente hasta comprobar hipótesis y conclusión. Ejecuta código Lean de confianza. El filtro no es una zona aislada para metaprogramación hostil.

### Evaluación

`python -m lab evaluate --out .lab/informe.json` mide cuatro controles matemáticos, repetibilidad de cuatro ejemplos, ocho casos bibliográficos en datos fijos y cinco errores deliberados. verified_controls cuenta ejemplos que pasan su criterio y se repiten con la misma huella. La comprobación Lean se informa aparte y queda en null si falta el ejecutable. Esta batería consume cero tokens de LLM. Mide los controles de software, no la exactitud de los modelos en problemas abiertos. La revisión de física es una prueba cualitativa independiente.

### Documentación de configuración

Se consultaron las guías oficiales de [subagentes](https://developers.openai.com/codex/subagents/), [habilidades](https://developers.openai.com/codex/skills/), [configuración](https://developers.openai.com/codex/config-reference/) y [ejecución JSONL](https://developers.openai.com/codex/noninteractive/). El proyecto usa HTTP y ejecutables locales donde bastan. No necesita servidores MCP adicionales ni cambios globales. Las fuentes externas incluyen [arXiv](https://info.arxiv.org/help/api/user-manual.html), [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/), [OpenAlex](https://help.openalex.org/api/authentication/) y la [referencia de axiomas de Lean](https://lean-lang.org/doc/reference/latest/Axioms/).
