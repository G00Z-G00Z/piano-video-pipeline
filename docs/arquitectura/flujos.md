# Flujos

[← Arquitectura](README.md)

## Pipeline completo

```mermaid
flowchart TD
    CLI["cli.main"] --> CFG["config.load_piece: TOML, tema y narración"]
    CFG --> CMD{"comando"}
    CMD -->|validate| V["ok, o lista de archivos que faltan"]
    CMD -->|show| S["JSON en pantalla"]
    CMD -->|"render, preview"| MF["config.missing_files"]
    MF --> R["render.render"]
    R --> N["audio.read_notes: notas del MIDI"]
    N --> A["render._prepare_audio: WAV y alineación"]
    A --> L["calcular entrada, duración e instantes de cada cuadro"]
    L --> M{"video.mode"}
    M -->|tiles| T["render._tiles_frames: TilesRenderer"]
    M -->|score| SC["render._score_frames: ScoreEngraver"]
    T --> P{"preview?"}
    SC --> P
    P -->|sí| PNG["preview.png"]
    P -->|no| PAD["audio.pad_wav y video.true_peak"]
    PAD --> E["video.encode: ffmpeg"]
    E --> MP4["pieza.mp4"]
```

Los cuadros se generan uno por uno mientras ffmpeg los va leyendo.

## Dependencias entre módulos

Sale de los `import` del código. La línea punteada es un import dentro de una función (se carga solo cuando se usa).

```mermaid
flowchart LR
    cli --> config
    cli -.-> render
    config --> themes
    config -.-> narration
    narration --> config
    narration -.-> tiles
    narration -.-> text
    render --> audio
    render --> audio_sync
    render --> config
    render --> tiles
    render --> video
    render -.-> score
    render -.-> sync
    render -.-> text
    audio_sync --> audio
    video -.-> audio
    tiles --> arabesque
    tiles --> audio
    tiles --> narration
    tiles --> night
    tiles --> text
    tiles --> themes
```

Hay dos ciclos, evitados con imports dentro de funciones: `config` y `narration`, y `narration` y `tiles`.

## Configuración: orden de combinación

```mermaid
flowchart TD
    P["config/pipeline.toml"] --> M["config._merge: tabla por tabla, gana la capa de abajo"]
    Q["pieces/pieza/piece.toml"] --> M
    O["opciones de la línea de comandos: mode, audio, offset"] --> M
    M --> VAL["config._validate"]
    VAL --> ST["themes.resolve_style"]
    TH["themes/nombre.toml, el último theme nombrado"] --> ST
    ST --> ORD["orden: tema, style de pipeline, style de piece, style de overrides"]
    ORD --> PT["themes.parse_theme: valida y crea Theme"]
    PT --> NA["narration.load_narration"]
    NA --> OUT["Piece: directory, settings, narration, theme"]
```

Dos detalles:

- En `style`, si una capa da `colors` o `hue` a una mano, se borran los `colors`, `hue` y `accent` de las capas de abajo (`themes.merge_style`).
- La línea de comandos hoy no tiene opciones de estilo. Solo las pruebas usan esa capa.

## Audio y sincronía

```mermaid
flowchart TD
    Q{"audio.source"}
    Q -->|synth| FS["fluidsynth: MIDI a WAV"]
    FS --> ID["alineación fija: desfase 0, escala 1"]
    Q -->|file| DEC["ffmpeg: audio a WAV estéreo 48 kHz"]
    DEC --> OFF{"hay audio.offset?"}
    OFF -->|sí| MAN["alineación manual con offset y scale"]
    OFF -->|no| EST["audio_sync.estimate_alignment"]
    ID --> LEAD["render: entrada = lo que falte para la primera nota"]
    MAN --> LEAD
    EST --> LEAD
    LEAD --> APP["AudioAlignment.apply: notas en tiempo de video"]
    APP --> PAD["audio.pad_wav: silencio antes y después, fundidos cortos"]
    PAD --> PK["video.true_peak: ffmpeg ebur128"]
    PK --> ENC["video.encode: volumen constante y AAC"]
```

La entrada (`lead`) es la diferencia entre el momento en que debe sonar la primera nota y el momento en que suena en el audio, redondeada hacia arriba a un cuadro. La primera nota debe sonar:

- en `score`, a los 3.5 s como mínimo;
- en `tiles`, a los 3.5 s de portada más el mayor entre el tiempo de caída (unos 3 s en 1080p60) y lo que se adelante la primera tarjeta. En el Arabesque son 6.5 s.

### Estimación del desfase

```mermaid
flowchart TD
    W["muestras mono a 22050 Hz"] --> ENV["onset_envelope: flujo espectral"]
    MIDI["inicios y velocidades del MIDI"] --> G
    ENV --> G["búsqueda global: 121 escalas de 0.97 a 1.03, correlación por FFT"]
    G --> WIN["ventanas de unos 10 s: desfase local"]
    WIN --> FIT["ajuste de una recta: corrige desfase y escala"]
    FIT --> CHK{"confianza menor de 0.2 o residuo mayor de 50 ms?"}
    CHK -->|sí| ERR["AlignmentError"]
    CHK -->|no| AV["AudioAlignment con avisos"]
```

## Dibujo de cuadros en modo tiles

Al crear `TilesRenderer` se dibuja una sola vez lo que no se mueve: fondo, teclado, encabezado, portada, crédito y tarjetas. Luego `frame(t)` compone cada cuadro en este orden (`tiles.py:573`):

```mermaid
flowchart TD
    B["copia del fondo"] --> SKY["cielo: NightSky o ArabesqueSky, si hay decoración"]
    SKY --> BE["líneas de pulso"]
    BE --> BM["haces de luz, si effects.beams"]
    BM --> TI["notas que caen"]
    TI --> KB["teclado"]
    KB --> HI["línea de golpe, teclas encendidas, halo, chispas y ondas"]
    HI --> HD["título final, portada y crédito"]
    HD --> CA["tarjetas de narración"]
    CA --> PR["barra de progreso"]
    PR --> ARR["arreglo numpy RGB"]
```

Las imágenes pequeñas (teclas, notas, brillos, chispas) se guardan en caché con `lru_cache`. La luz del cielo se recalcula 15 veces por segundo.

## Dibujo de cuadros en modo score

```mermaid
flowchart TD
    X["MusicXML"] --> IDS["score.add_note_ids"]
    IDS --> AL["sync.align"]
    IDS --> EN["ScoreEngraver: páginas SVG y timemap de Verovio"]
    EN --> AN["ActiveNotes: qué suena en cada posición"]
    AL --> ST["por cada instante: página, compás y notas"]
    AN --> ST
    ST --> RL["video.run_lengths: agrupa estados iguales seguidos"]
    RL --> IM["una imagen por grupo: pintar SVG con lxml y pasarlo a PNG con cairosvg"]
    IM --> FR["pegar el encabezado y repetir la imagen los cuadros del grupo"]
```

## Alineación partitura y MIDI

La usan los dos modos. En `score` mueve la partitura. En `tiles` solo decide qué mano toca cada nota y dónde van las líneas de pulso.

```mermaid
flowchart TD
    A["score.musicxml"] --> B["agregar id a cada nota, en un archivo temporal"]
    B --> C["partitura: cargar y desplegar repeticiones"]
    M["MIDI"] --> D["partitura: cargar interpretación"]
    C --> E["parangonar AutomaticNoteMatcher"]
    D --> E
    E --> F["sync.build_time_map: segundos del MIDI a posición en negras"]
    E --> G["manos: pentagrama 2 es izquierda, el resto derecha"]
```

En `tiles` hay dos salidas de emergencia (`render.py:162-169`):

- Si la pieza no nombra partitura o el archivo no existe, las manos se separan por altura y no hay líneas de pulso. No sale ningún aviso.
- Si la alineación lanza `ValueError`, pasa lo mismo, pero con aviso.
