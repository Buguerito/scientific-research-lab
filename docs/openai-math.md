# Lectura del repositorio de referencia

El análisis se fija en [0a7d702ba75db81ba09de7600adeefcd637588c1](https://github.com/openai/math/tree/0a7d702ba75db81ba09de7600adeefcd637588c1), unión del PR 8, posterior al cambio 2c4c41b. La [introducción](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/README.md) advierte de estados de verificación heterogéneos. Se estudió una publicación de artefactos. De ella no se puede inferir el orquestador interno, sus prompts, modelos concretos, coste o número de agentes.

## Edición del 12 de diciembre de 2026

La [entrada del historial](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/history.md#december-12-2026) anuncia doce manuscritos con carpetas fechadas el día 11. Es importante distinguir fecha de edición, fecha de anuncio y commit. El [mapa de familias](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/CONTENTS.md#family-382) agrupa piezas con dependencias conceptuales.

| Familia | Piezas | Qué atribuye el anuncio a los manuscritos |
|---|---:|---|
| 382 | 8 | Extensión de geometría tensorial a problemas de trascendencia, entre ellos Schanuel y su versión p-ádica |
| 383 | 3 | Problemas diofánticos, entre ellos abc, Vojta y Zilber–Pink |
| 384 | 1 | Hipótesis extendida de Riemann para funciones zeta de Dedekind |

Las doce rutas aparecen en el catálogo de fuentes Lean. El laboratorio **no certifica** estas afirmaciones ni ha recompilado sus formalizaciones. Ni la presencia en el catálogo ni el resumen de una familia cuantifican cuántos lemas de cada manuscrito se formalizaron.

## Correspondencia matemática

El [TeX sobre Schanuel](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/preprints/Schanuels-conjecture-December-11-2026/build/main.tex) enuncia una cota por el rango racional de una tupla arbitraria. La [declaración Lean](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/lean/OAI/NumberTheory/Transcendence/Schanuel.lean) consultada supone independencia lineal y acota el grado de trascendencia por la longitud de esa tupla. Para pasar de esa forma al enunciado impreso hay que elegir una subtupla base del espacio generado y usar la monotonía del grado de trascendencia bajo inclusión de los cuerpos generados, incluidas las exponenciales seleccionadas. El caso de rango cero merece control separado. Este puente explica por qué conservar un mapa explícito de hipótesis es útil.

[formalization.yaml](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/lean/formalization.yaml) distingue fuentes, declaraciones, archivos y configuraciones. El [desafío de Schanuel](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/lean/ComparatorChallenges/Schanuel.json) separa módulo del reto y solución, fija el nombre y permite propext, Quot.sound y Classical.choice. Las [instrucciones de Comparator](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/lean/ComparatorChallenges/README.md) requieren herramientas adicionales. Aquí se usa un control más pequeño, local, sobre código de confianza. No se proclama equivalencia con Comparator.

## Decisiones de diseño

- El catálogo local conserva título, familia, enlace inmutable y presencia en la lista de fuentes. Se extrajeron 748 rutas únicas en 379 familias, con 197 coincidencias de ruta en el catálogo Lean. El porcentaje de coincidencias por PDF tiene denominador distinto de la cobertura por resultados principales indicada por el repositorio. El [texto de licencia](../library/LICENSE-openai-math.txt) acompaña estos metadatos derivados y reorganizados de OpenAI.
- La [ficha del manuscrito de la familia 384](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/README.md) enlaza PDF, construcción y datos de cita. El ejemplo del laboratorio conserva fuente, bibliografía, script y PDF junto al código experimental.
- El [resumen seleccionado de Vlasov–Maxwell](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/reasoning_traces/relativistic-vlasov-maxwell.pdf) explicita convenciones, datos y objetivo de regularidad. Una selección abreviada no da una traza de ejecución reproducible. El laboratorio pide resúmenes verificables de hipótesis, decisiones, controles y lagunas.
- El historial también registra retiradas y efectos sobre trabajos dependientes. Conservar la edición anterior y enlazar una sucesora con motivo y huella evita corregir en silencio. Antes de reutilizar una conclusión comprueba el historial vigente y vuelve a revisar las dependencias afectadas.

## Reproducir el índice

Desde la raíz, en un directorio de destino nuevo, ejecuta lo siguiente. El comando snapshot lee objetos Git de la revisión fija, sin ejecutar código del repositorio externo.

```powershell
git clone --filter=blob:none --no-checkout https://github.com/openai/math .lab/math
python -m lab snapshot .lab/math --out .lab/check.json
git diff --no-index library/math.json .lab/check.json
```

Para otra edición, conserva el JSON anterior, revisa el formato y los recuentos y cambia REV, el control de cardinalidad y sus pruebas en una rama. Crea un índice SQLite nuevo antes de usar la nueva edición.
