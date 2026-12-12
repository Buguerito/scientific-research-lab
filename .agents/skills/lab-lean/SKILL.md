---
name: lab-lean
description: Verifica una prueba Lean 4 contra una especificación científica independiente.
---

Congela primero statement.json como en formal/parity. Un segundo autor escribe Result.lean. Revisa los archivos antes de ejecutarlos. Lanza `python -m lab lean formal/parity` sustituyendo la ruta. Compara natural y formal punto por punto, incluidos conjuntos vacíos, totalización de divisiones y cuantificadores. Conserva la salida y hash. Si no compila o hay divergencia, detén la promoción. Una prueba del tipo formal no valida automáticamente la traducción. Solo el usuario emite la conformidad final.
