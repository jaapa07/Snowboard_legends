# ASSET_LICENSES — Snowboard Legends 3D

Procedência e licença de todo arquivo distribuído. Nada foi baixado de bancos de assets; não há URLs inventadas.
O inventário arquivo a arquivo (com método de produção, hash e estado) está em `assets.manifest.json` / `ASSET_STATUS.md`,
gerados por `python3 tools/build_manifest.py`, que **rejeita licença desconhecida** (o build de release roda `--check`).

## 1. Conteúdo original do projeto (`project-original`)

Produzido dentro deste repositório pelos scripts em `tools/` (autoria por modelagem/síntese programada, versionada e
regenerável). Não há material de terceiros nesses arquivos e nada foi copiado do jogo de referência (sem modelos, mapas,
músicas, nomes, logotipos ou interface do original).

| Grupo | Arquivos | Ferramenta / fonte editável |
|---|---|---|
| 9 pilotos rigados, 27 clips cada | `assets/models/riders/*.glb`, `assets/textures/riders/*.png` | desenhos e formas gerados aqui, a partir de descrições próprias, com modelos abertos (FLUX.2 klein 4B e TripoSG; seção 3): `tools/tripo/` → `source_art/tripo/*.npz`; esqueleto, pesos, detalhes e animações: `tools/blender/build_riders.py`, `tripo_rider.py` → `source_art/blend/rider_*.blend` |
| 12 pranchas | `assets/models/boards/boards.glb` | `tools/blender/build_boards.py` → `source_art/blend/boards.blend` |
| Props, vegetação, teleférico, edifícios | `assets/models/props/props.glb` | `tools/blender/build_props.py` → `source_art/blend/props.blend` |
| 10 itens, moeda, 2 estações | `assets/models/items/items.glb` | `tools/blender/build_props.py` → `source_art/blend/items.blend` |
| 9 pistas + dados, com um marco próprio cada; sombras gravadas | `assets/models/tracks/*.glb`, `assets/data/tracks/*.json`, `assets/textures/shade/*.png` | `tools/blender/build_tracks.py`, `landmarks.py`, `bake_shade.py`, `tools/track_defs.py` → `source_art/blend/track_*.blend` |
| Público, animais, bandeirolas, balões | `assets/models/props/life.glb` | `tools/blender/build_life.py` → `source_art/blend/life.blend` |
| Faixas e placas de patrocinadores (todas as marcas são inventadas) | `assets/textures/life/banners.png` | `tools/gen_banners.py` |
| Retratos (9) | `assets/sprites/portraits/*.png` | fotos dos modelos do jogo: `tests/view_models.tscn -- --portraits` |
| Fotos das pistas (9) | `assets/sprites/courses/*.jpg` | tiradas de corridas reais no jogo: `tools/gen_postcards.sh` |
| Ícones de itens (10 + moeda), thumbnails de pranchas (12) | `assets/sprites/items/*.png`, `assets/sprites/boards/*.png` | render Cycles: `tools/blender/render_objects.py` |
| Neve da pista e rocha dos barrancos (albedo + normal) | `assets/textures/snow_piste_*.png`, `assets/textures/rock_face.png` | `tools/gen_snow.py`, `tools/gen_rock.py` |
| Sprites FX, medalhas, mapas, logo, ícone, atlas + JSON | `assets/sprites/{fx,maps,ui}/*` | `tools/gen_sprites.py` |
| Cadeados de UI | `assets/sprites/ui/lock.png`, `unlock.png` | `tools/gen_ui_icons.py` |
| 12 músicas (loop), 46 efeitos, 9 ambientes de pista (loop) | `assets/audio/music/*.ogg`, `assets/audio/sfx/*.wav`, `assets/audio/ambience/*.ogg` | `tools/gen_audio.py` — composição, arranjo e desenho de som próprios; instrumentos acústicos/elétricos e bateria tocados com amostras gravadas CC0 (seção 2; lista exata em `source_art/audio_samples/index.json`), vozes eletrônicas sintetizadas em numpy; partitura de cada música em `source_art/audio/*.json` |
| Tema de UI | `assets/ui/theme.tres` | escrito à mão |

Titularidade: do(a) dono(a) deste repositório. **Nenhuma licença pública foi escolhida para esse conteúdo** — essa decisão é
do(a) titular; até lá, o conteúdo segue com todos os direitos reservados. (Registrado como pendência de decisão do titular,
não como bloqueio técnico.)

Kaito, o 9º piloto secreto, é um personagem original deste projeto (paleta, rosto, acessórios e animação de vitória próprios,
definidos em `tools/blender/build_riders.py`); não representa personagem de terceiros.

## 2. Terceiros

| Componente | Arquivos | Autor | Fonte | Licença | Alterações |
|---|---|---|---|---|---|
| Fonte Inter 4.0 (Bold, Black, SemiBold) | `assets/fonts/Inter-*.otf` | The Inter Project Authors | https://github.com/rsms/inter (obtida do pacote Debian/Ubuntu `fonts-inter` 4.0+ds-1) | SIL Open Font License 1.1 — texto completo em `assets/fonts/OFL-Inter.txt` | nenhuma |
| Godot Engine 4.4.1-stable (templates de exportação, embutidos nos executáveis) | `builds/*` | Godot Engine contributors; Juan Linietsky, Ariel Manzur | https://godotengine.org | MIT — `GODOT_LICENSE.txt` e avisos de componentes de terceiros do motor em `GODOT_THIRDPARTY.txt`, gerados por `tests/dump_licenses.gd` e incluídos no ZIP | nenhuma |

| Textura “metal_plate_02” (albedo neutralizado, normal GL, rugosidade, 1K) | `assets/textures/cc0/metal_plate_*.jpg` | Poly Haven | https://polyhaven.com/a/metal_plate_02 | CC0 1.0 | redimensionada 1K; albedo com cor média removida (`neutral`) |
| Textura “rocks_ground_04” (albedo neutralizado, normal GL, rugosidade, 1K) | `assets/textures/cc0/rock_cliff_*.jpg` | Poly Haven | https://polyhaven.com/a/rocks_ground_04 | CC0 1.0 | redimensionada 1K; albedo com cor média removida (`neutral`) |
| Textura “dark_rock_02” (albedo neutralizado, normal GL, rugosidade, 1K) | `assets/textures/cc0/rock_dark_*.jpg` | Poly Haven | https://polyhaven.com/a/dark_rock_02 | CC0 1.0 | redimensionada 1K; albedo com cor média removida (`neutral`) |
| Textura “snow_02” (albedo neutralizado, normal GL, rugosidade, 1K) | `assets/textures/cc0/snow_groomed_*.jpg` | Poly Haven | https://polyhaven.com/a/snow_02 | CC0 1.0 | redimensionada 1K; albedo com cor média removida (`snow`) |
| Textura “snow_01” (albedo neutralizado, normal GL, rugosidade, 1K) | `assets/textures/cc0/snow_powder_*.jpg` | Poly Haven | https://polyhaven.com/a/snow_01 | CC0 1.0 | redimensionada 1K; albedo com cor média removida (`snow`) |
| Textura “brown_planks_03” (albedo neutralizado, normal GL, rugosidade, 1K) | `assets/textures/cc0/wood_planks_*.jpg` | Poly Haven | https://polyhaven.com/a/brown_planks_03 | CC0 1.0 | redimensionada 1K; albedo com cor média removida (`neutral`) |
| Textura “Ice002” (1K-JPG) | `assets/textures/cc0/ice_*.jpg` | ambientCG (Lennart Demes) | https://ambientcg.com/view?id=Ice002 | CC0 1.0 | albedo com cor média removida |
| Céu HDRI “kloofendal_48d_partly_cloudy_puresky” (2K .hdr) | `assets/sky/sky_day.jpg` | Poly Haven | https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky | CC0 1.0 | tone mapping ACES, exposição -0.3 EV, grade (1.0, 1.0, 1.0), metade inferior esmaecida para a cor do horizonte |
| Céu HDRI “kloppenheim_06_puresky” (2K .hdr) | `assets/sky/sky_forest.jpg` | Poly Haven | https://polyhaven.com/a/kloppenheim_06_puresky | CC0 1.0 | tone mapping ACES, exposição +0.0 EV, grade (1.0, 1.0, 1.0), metade inferior esmaecida para a cor do horizonte |
| Céu HDRI “syferfontein_18d_clear_puresky” (2K .hdr) | `assets/sky/sky_ice.jpg` | Poly Haven | https://polyhaven.com/a/syferfontein_18d_clear_puresky | CC0 1.0 | tone mapping ACES, exposição +0.0 EV, grade (0.95, 1.0, 1.05), metade inferior esmaecida para a cor do horizonte |
| Céu HDRI “qwantani_night_puresky” (2K .hdr) | `assets/sky/sky_night.jpg` | Poly Haven | https://polyhaven.com/a/qwantani_night_puresky | CC0 1.0 | tone mapping ACES, exposição -2.6 EV, grade (0.55, 0.7, 1.35), metade inferior esmaecida para a cor do horizonte |
| Céu HDRI “qwantani_dusk_2_puresky” (2K .hdr) | `assets/sky/sky_sky.jpg` | Poly Haven | https://polyhaven.com/a/qwantani_dusk_2_puresky | CC0 1.0 | tone mapping ACES, exposição -0.7 EV, grade (1.12, 0.86, 1.18), metade inferior esmaecida para a cor do horizonte |
| Céu HDRI “kloofendal_28d_misty_puresky” (2K .hdr) | `assets/sky/sky_station.jpg` | Poly Haven | https://polyhaven.com/a/kloofendal_28d_misty_puresky | CC0 1.0 | tone mapping ACES, exposição +0.0 EV, grade (0.97, 0.99, 1.02), metade inferior esmaecida para a cor do horizonte |
| Céu HDRI “kloofendal_overcast_puresky” (2K .hdr) | `assets/sky/sky_storm.jpg` | Poly Haven | https://polyhaven.com/a/kloofendal_overcast_puresky | CC0 1.0 | tone mapping ACES, exposição +0.0 EV, grade (0.95, 0.98, 1.04), metade inferior esmaecida para a cor do horizonte |
| Céu HDRI “belfast_sunset_puresky” (2K .hdr) | `assets/sky/sky_volcano.jpg` | Poly Haven | https://polyhaven.com/a/belfast_sunset_puresky | CC0 1.0 | tone mapping ACES, exposição -0.4 EV, grade (1.25, 0.86, 0.68), metade inferior esmaecida para a cor do horizonte |
| Amostras de orquestra, piano, marimba, glockenspiel e percussão (VSCO 2: Community Edition 1.1.0) | misturadas em `assets/audio/music/*.ogg` e `assets/audio/sfx/*.wav` | Versilian Studios (Sam Gossner), Ivy Audio (Simon Dalzell) | https://github.com/sgossner/vsco-2-ce (commit 4403009) | CC0 1.0 (arquivo `LICENSE`); o `Readme.txt` permite uso “for ANY purpose” e pede crédito e que as amostras não sejam vendidas diretamente | só o som renderizado é distribuído (afinado, cortado, mixado); os arquivos crus não vão para o repositório nem para o jogo |
| Amostras de bateria (Virtuosity Drums) | idem | Virtuosity Musical Instruments / Austin McMahon, SFZ Instruments | https://github.com/sfzinstruments/virtuosity_drums (commit 9f04cf9) | CC0 1.0 (arquivo `LICENSE`) | só o som renderizado é distribuído (afinado, cortado, mixado); os arquivos crus não vão para o repositório nem para o jogo |
| Amostras de baixo elétrico (Black And Blue Basses) | `assets/audio/music/*.ogg` | Karoryfer Lecolds | https://github.com/sfzinstruments/karoryfer.black-and-blue-basses (commit 6e7d674) | CC0 1.0 (arquivo `license`) | só o som renderizado é distribuído (afinado, cortado, mixado); os arquivos crus não vão para o repositório nem para o jogo |
| Amostras de guitarra elétrica (Black And Green Guitars) | `assets/audio/music/*.ogg` | Karoryfer Lecolds, Brian Wood | https://github.com/sfzinstruments/karoryfer.black-and-green-guitars (commit b3b3249) | CC0 1.0 (arquivo `LICENSE`); o `readme.txt` diz “Royalty-free for all commercial and non-commercial use” | só o som renderizado é distribuído (afinado, cortado, mixado); os arquivos crus não vão para o repositório nem para o jogo |
| Animações “Skateboarding”, “Knocked Down”, “Getting Up”, “Jogging Stumble” (captura de movimento, só esqueleto) | clips `push`; `fall`/`recover` de Mika, Luna, Boro e Zed; `hit` dentro de `assets/models/riders/*.glb` | Mixamo (Adobe) | https://www.mixamo.com — arquivo fornecido pelo titular do projeto | Termos de uso do Mixamo/Adobe (uso em jogos permitido; o FBX bruto não é redistribuído — `source_art/anim_import/` fica fora do git) | espelhada (base goofy), movimento relativo aplicado sobre a pose autoral, quadril e pé de trás relativos ao pé da frente, 24 fps, fechamento de loop |
| Capturas de movimento: danças/comemorações (AirGuitar, MacarenaDance, Dancing_Marching, Dance02_FlappyDance, InflatableTubeManDance, Dancing02, Emote_Celebrate, Emote_JumpforJoy, SillyDance_Short), esperas (Idle, Idle_01/02/03, Idle_Conversation, Idle_CharacterLoading01/02) e queda (Falling) | clips `victory`, `idle`, `fall`, `recover` dentro de `assets/models/riders/*.glb` | Rokoko (pacote “Free Mocap”) — creditado na tela Opções → Créditos | arquivos fornecidos pelo titular do projeto (o pacote só traz READ_ME_FIRST apontando para youtube.com/rokokomotion) | **Termos não verificados** — o pacote não inclui texto de licença; crédito dado por decisão do titular; FBX brutos fora do git | trecho escolhido automaticamente (queda e levantar: trechos fixos, 2× mais rápidos), transferido para o esqueleto próprio, virado para a frente do piloto, pés fixos na prancha, 24 fps, fechamento de loop |

Os arquivos CC0 são baixados e convertidos por `tools/fetch_cc0.py`; URLs e MD5 dos originais ficam em `source_art/cc0/sources.json`. CC0 não exige atribuição; os créditos acima são cortesia.

## 3. Ferramentas usadas apenas na produção (não distribuídas)

Modelos abertos que geraram os pilotos (rodaram neste ambiente; nenhuma imagem foi enviada a serviços externos; os pesos não acompanham o jogo nem o repositório):

| Modelo | Uso | Versão | Licença |
|---|---|---|---|
| FLUX.2 klein 4B (Black Forest Labs) | desenho de cada piloto e pintura das costas e dos lados, a partir de texto escrito para este projeto | https://huggingface.co/black-forest-labs/FLUX.2-klein-4B, revisão `e7b7dc2` | Apache-2.0 |
| TripoSG (VAST-AI) | forma 3D a partir do desenho | https://huggingface.co/VAST-AI/TripoSG, revisão `2c1c516`; código https://github.com/VAST-AI-Research/TripoSG, commit `a2fce33` | MIT |
| DINOv2 (Meta), codificador de imagem dentro do TripoSG | idem | incluído no TripoSG | Apache-2.0 |

Duas partes opcionais do TripoSG com licença não comercial **não** foram usadas: o extrator `diso` (trocado por marching cubes do scikit-image) e o removedor de fundo `RMBG-1.4` (trocado por `tools/tripo/cut.py`).

Blender 5.0.1 como módulo Python (`bpy`, GPL — usado como ferramenta; os arquivos gerados não herdam a GPL), Python 3,
NumPy, Pillow, FFmpeg/libvorbis (codificação OGG), Mesa lavapipe + Xvfb (renderização por software das capturas).
