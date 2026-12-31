# Plan: `smart`

**Spec**: [spec.md](spec.md) | **Tareas**: [tasks.md](tasks.md)

Todo es dominio puro, en [`domain/hands.py`](../../src/piano_video/domain/hands.py), sin librerías nuevas.

## Algoritmo

1. **Acordes.** Las notas que empiezan con menos de 45 ms de diferencia se tratan juntas.
2. **Opciones.** Cada acorde se corta en una parte grave (izquierda) y una aguda (derecha), incluso dejando una mano vacía. Las manos que dice la partitura se respetan.
3. **Costo** de cada opción, medido como "semitonos de movimiento":

   | Qué penaliza | Peso |
   | --- | --- |
   | Abrir la mano más de 7 semitonos, contando teclas aún sostenidas | 2 por semitono |
   | Pasar de una octava | 8 más por semitono |
   | Mover la mano desde donde tocó, menos cuanto más tiempo pasó (mitad a los 0.5 s) | distancia |
   | Irse al otro lado del do central | 0.05 por semitono |
   | Que la izquierda quede arriba de la derecha | 2 por semitono |

4. **Búsqueda.** En vez de decidir acorde por acorde, se conservan los 64 mejores repartos parciales (beam search) y al final gana el más barato. Así una nota se decide también por lo que viene después.

Las manos empiezan en do3 (48) y do5 (72).

## Correcciones

`override_hands` aplica las secciones al final. `_hands` en [`application/render.py`](../../src/piano_video/application/render.py) ordena: `off` gana; si no, partitura, luego modo, luego secciones. La validación está en [`domain/settings.py`](../../src/piano_video/domain/settings.py).

## Medición

[`tools/eval_hands.py`](../../tools/eval_hands.py) lee la partitura con partitura (ya es dependencia) y compara. Es para desarrollo: no va en la imagen ni en la CLI.
