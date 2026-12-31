# Flujos

[← Arquitectura](README.md)

## Render

```mermaid
flowchart TD
    CFG["toml_config.load_piece: capas TOML, argumentos y narración"] --> N["midi.read_midi: notas y pedal"]
    N --> A{"audio.source"}
    A -->|synth| FS["FluidSynth: MIDI a WAV"]
    A -->|file| DEC["ffmpeg decodifica y se estima desfase y escala"]
    FS --> H["manos según style.hands.split"]
    DEC --> H
    H --> SC["notas y pedal escalados al reloj de la grabación"]
    SC --> T["timeline.plan_timeline"]
    T --> O["overlay.build_overlay: dónde va el texto"]
    O --> ASS["ass.write_ass"]
    ASS --> MV["MidiVisualizer: MIDI con canales + config, cuadros crudos por una tubería a ffmpeg"]
    MV --> F{"render o preview"}
    F -->|render| V["ffmpeg: audio colocado, ganancia constante, texto, BT.709, MP4"]
    V --> T2["miniatura (ver abajo)"]
    F -->|preview| S["ffmpeg: último cuadro + texto, PNG"]
```

`preview` solo pide a MIDIVisualizer los 3 s anteriores al cuadro, para que los efectos se vean como en el video.

## Miniatura

```mermaid
flowchart LR
    N["notas con manos, reloj del MIDI"] --> B["thumbnail.busiest_time: momento con más notas"]
    B --> MV["MidiVisualizer: 3 s a 1080p hasta ese momento"]
    MV --> J["ffmpeg: último cuadro a 1280×720 + portada ASS, JPG"]
```

La usan `render` (al terminar el video) y `thumbnail` (sola, sin preparar el audio). Como no usa la escala de la grabación, los dos dan la misma imagen.

## Relojes

Hay tres, y todos se relacionan por una suma:

- **MIDI escalado:** segundos del MIDI × `scale` (la velocidad de la grabación).
- **Audio:** `MIDI escalado + offset`.
- **Video:** `MIDI escalado + preroll`. El `preroll` es la opción de MIDIVisualizer con el mismo nombre.

Por lo tanto el audio empieza en el video en `preroll − offset`. Si es positivo se agrega silencio; si es negativo se recorta el principio de la grabación, que todavía no tiene notas.

La primera nota suena en `3.5 s + max(tiempo de caída, lo que se adelante una tarjeta)`. El tiempo de caída es `2 × (1 − keyboard-size) / time-scale`: 3.2 s con los valores del canal, así que la primera nota suena a los 6.7 s y la portada ya se fue cuando las notas entran en pantalla.

La duración cubre el audio, la última nota más 2 s y la última tarjeta.

## Manos

```mermaid
flowchart LR
    O{"style.hands.split"} -->|off| U["sin separar: todo al canal 0"]
    O -->|auto, pitch o smart| S{"¿la pieza nombra partitura?"}
    S -->|no| F{"¿split?"}
    S -->|sí| E{"¿existe?"}
    E -->|no| ERR["error de configuración"]
    E -->|sí| M["Parangonar empareja partitura y MIDI"]
    M -->|no se puede usar| F
    M --> C["pentagrama 2: canal 1 (izquierda); resto: canal 0 (derecha)"]
    F -->|auto| U
    F -->|pitch| P["por altura"]
    F -->|smart| E2["estimada con lo tocado"]
```

Al no poder usar la partitura se avisa; sin partitura también. Las notas sin pareja de un emparejamiento usable se separan por altura (en `smart`, se estiman). Después, las secciones `[[style.hands.section]]` corrigen el resultado, salvo con `off`. MIDIVisualizer colorea por canal. La comprobación de que la partitura existe la hace `load_piece`, con cualquier valor de `split`.

## Estimación del desfase

`domain/alignment.py` compara los ataques del audio con los inicios de las notas: una correlación sobre toda la pieza para hallar desfase y escala (±3 %), luego por ventanas de unos 10 s para afinar y medir el residuo. Con confianza menor de 0.2 o residuo mayor de 50 ms el render falla.
