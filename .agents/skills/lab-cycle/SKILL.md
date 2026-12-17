---
name: lab-cycle
description: Coordina una investigación científica en Quick, Deep o Frontier con expedientes de este laboratorio.
---

Consulta `python -m lab status ID`. Lee [el contrato](references/contract.md) solo para preparar la entrega. Delega al rol indicado con pregunta, restricciones, huella y solo los artefactos indispensables. En methods reparte enfoques distintos en hilos independientes, por lotes de hasta concurrency. Junta las respuestas y libera los hilos. No propagues el historial del chat.
Si hay otra ronda, incorpora el defecto concreto de la revisión anterior. Si cambia la pregunta, crea un expediente sucesor. Interrumpe si faltan datos esenciales, si se agota el presupuesto, si se repite una objeción sin progreso o si el coste siguiente supera el saldo. Conserva el estado abierto.

## Auditoría editorial opcional

Habilitadas por evaluación: ninguna.

En publication, solo si está habilitada y hay material pertinente, encarga lab-figure-audit al redactor o al científico computacional y lab-writing-audit al redactor. Comparte únicamente los fragmentos y evidencias necesarios. Usa una ronda dentro del saldo, con objetivos máximos de 4000 y 6000 tokens respectivamente. Si hay un defecto científico, detén la publicación y remítelo al coordinador. Conserva los resultados sellados.
