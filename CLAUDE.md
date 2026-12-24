# Snowboard Legends 3D — contexto para o Claude Code

Spec obrigatória: `docs/SPEC_MASTER_V3.md` (seções 18–24 prevalecem). Status real: `IMPLEMENTATION_STATUS.md`.

## Stack fixada
- Godot **4.4.1-stable** (Forward+; screenshots em ambiente sem GPU usam `--rendering-method gl_compatibility`), GDScript tipado.
- Templates de exportação 4.4.1 (Windows x64 e Linux x64).
- Blender **5.0.1** como módulo Python (`bpy` 5.0.1, exige Python 3.11): `uv venv -p 3.11 tools/blenv && uv pip install bpy==5.0.1 numpy`.
- Áudio/sprites/texturas: Python 3 + numpy + Pillow + ffmpeg (libvorbis).

## Pipeline de assets (tudo regenerável, determinístico)
```
python3 tools/gen_snow.py                         # neve penteada da pista (albedo+normal)
python3 tools/gen_rock.py                         # rocha dos barrancos e montanhas
python3 tools/gen_banners.py                      # faixas e placas de patrocinadores FICTICIOS (atlas)
<blenv>/python tools/blender/build_props.py       # props.glb + items.glb (termina com bake_origins())
<blenv>/python tools/blender/build_life.py        # publico, animais, bandeirolas, baloes (life.glb)
<blenv>/python tools/blender/build_riders.py [ids] # 9 pilotos rigados + 27 clips cada (corpo do TripoSG se existir source_art/tripo/<id>.npz)
<blenv>/python tools/blender/build_boards.py      # 12 pranchas
<blenv>/python tools/blender/build_tracks.py [ids] # 9 pistas (GLB + JSON); marcos de cada pista em tools/blender/landmarks.py
<blenv>/python tools/blender/bake_shade.py <ids>  # sombra e oclusao gravadas na cor dos vertices: rodar DEPOIS de mudar pista, props ou life
python3 tools/gen_resources.py                    # .tres tipados (riders/boards/tracks/items)
python3 tools/gen_sprites.py                      # FX, medalhas, mapas, logo, atlas+JSON
python3 tools/audio_samples.py fetch              # ~5 min: baixa amostras CC0 (não versionadas) usadas pela música
python3 tools/gen_audio.py [--sfx|--music|--ambience] [nomes]   # 46 SFX + 12 músicas + 9 ambientes de pista (OGG em loop)
godot ... --rendering-method gl_compatibility res://tests/view_models.tscn -- --portraits <dir> [--only niko] [--size 256]   # retratos (xvfb-run), a partir dos modelos do jogo
python3 tools/gen_app_icons.py <niko --size 900>  # icones do app, da janela e da aba do navegador
<blenv>/python tools/blender/render_objects.py <blend> <outdir> 256 board|item <names...>  # thumbnails/ícones
<blenv>/python tools/blender/render_maps.py /tmp/mapraw 960 <track ids...>   # render ortográfico das pistas
python3 tools/gen_maps.py /tmp/mapraw            # mapas ilustrados (rodar DEPOIS de gen_sprites.py, que tem mapas antigos)
tools/gen_postcards.sh [paralelo] [id:segundo:piloto]   # fotos das pistas (menu de pistas e tela de carregamento), tiradas de corridas reais
python3 tools/gen_ui_icons.py                     # cadeados de UI
python3 tools/gen_power_icons.py                  # icones desenhados dos 12 poderes (rodar DEPOIS de render_objects.py item, que grava por cima)
python3 tools/build_manifest.py [--check]         # assets.manifest.json + ASSET_STATUS.md; --check falha com missing/in_progress
```
`source_art/`, `tools/`, `docs/`, `builds/` têm `.gdignore` (o Godot não importa .blend).

Pilotos gerados: `tools/tripo/` (desenho com FLUX.2 klein 4B -> forma com TripoSG -> malha leve, textura e juntas), passo a passo em `tools/tripo/README.md`.
O corpo entra no jogo por `tools/blender/tripo_rider.py`; textura em `assets/textures/riders/<id>.png`, material `trip_<id>` ligado por `scripts/core/vc_import.gd`.

## Comandos Godot
```
godot --headless --path . --import
godot --headless --path . --fixed-fps 60 -- --race vale_pinheiros --laps 5 --autoplay --seed 99   # imprime RACE_RESULT {json}
godot --headless --path . --fixed-fps 60 res://tests/debug_slide.tscn
```
Testes devem rodar como **cena** (não `--script`), senão os autoloads (Registry, Save, Inputs, Audio, Game — nesta ordem) não carregam.
`--check-only --script` acusa falsos positivos "Identifier not found: Registry/Game/Audio".
```
godot --headless --path . --fixed-fps 60 res://tests/run_all.tscn -- [--suite unit,integration,e2e,ai] [--part k/n] [--only _u_x,_i_y] [--ai-races N] [--ai-laps L] [--tracks a,b] [--report path]
```
`--part 1/4` … `4/4` em 4 processos: ~1 min no total. Classe nova (`class_name`) exige `--import` antes. A janela headless é quadrada: o teste define `get_window().size`.
Sai com código 1 se algo falhar; usa `user://test_save.json` (nunca o save do jogador); intercepta trocas de cena via `Game.set_meta("test_hold")`.

Capturas reais (sem GPU): Forward+ via Mesa lavapipe (`apt install mesa-vulkan-drivers`), `VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json`
+ `xvfb-run`. O renderer Compatibility no llvmpipe estoura a neve (não usar para evidência).
```
xvfb-run -a -s "-screen 0 1280x720x24" godot --fixed-fps 60 --resolution 1280x720 --path . -- --race <id> --autoplay --screenshot out.png --shots "18,46" [--spectate] [--opponents a,b,c]
xvfb-run ... godot --path . -- --menu rider|garage|options|... --screenshot out.png --at 2
... -- --race <id> --laps 1 --autoplay --show-results --screenshot out.png --warp-results --at 3     # tela de resultados
... -- --race <id> --benchmark 30                                                                     # FPS / p95 / memória
```
`--nohud` e `--cam "direita,altura,atras[,mira[,fov]]"` (só com `--shots`) servem para fotos; `--coach` força o tutorial; `--fast` acelera menus.
Poderes: `res://tests/view_powers.tscn -- --phone --touch --out <dir> [--only fog,wave,hit] [--frames 8,24]` usa cada um numa corrida e fotografa. Visual deles: `scripts/fx/power_fx.gd` (névoa, onda, redemoinho, escudo) e `GlowHalo.floor_at()` (brilho não pode ser cortado pela neve).
Telas soltas: `res://tests/view_ui.tscn -- --ui cover|pause`; cenário de perto: `res://tests/view_spots.tscn -- --track <id> --spots "s,lat;..."`.
`--warp` simula sem desenhar até o instante pedido (render por software é lento); a simulação é o loop normal.

## Arquitetura
- `scripts/race/track_runtime.gd`: carrega GLB+JSON da pista, materiais, ambiente, colisores de features, MultiMesh de vegetação, moedas, estações, teleférico; `project()` / `point_at()` sobre a spline.
- `scripts/rider/rider_controller.gd`: CharacterBody3D, física arcade; velocidade no solo integrada internamente (`_vf/_vl`) — **não** ler de volta `velocity` após `move_and_slide` (isso travava os pilotos a ~3,7 m/s). Qualquer alteração externa de velocidade deve usar `_scale_speed()` / `push()` / `_seed_speed()`.
- `scripts/ai/ai_driver.gd`: FSM, atraso de reação 450/250/120 ms, rotas, estações, manobras, itens.
- `scripts/race/race_manager.gd`: fases, checkpoints, ranking 10 Hz, `LiftSystem` (FIFO, 1,2 s, 3 s), chegada, ghost, slalom.
- Coordenadas: modelos Blender ficam de frente para +Z no Godot; `RiderVisual` gira 180°. Frente da corrida = -Z, `yaw` com forward = (-sin, 0, -cos).

- `scripts/ui/main_menu.gd` (todas as telas do front-end, `go()`/`back()`), `results_screen.gd` (pódio 3D, aplica `Game.process_results()` uma vez),
  `preview_stage.gd` (SubViewport com World3D próprio para modelo giratório), `menu_backdrop.gd` (pista real ao fundo do título).
- Regras de progressão puras em `game.gd` (`place_points`, `race_credits`, `skill_medal`, `standings`) — testadas em `tests/run_all.gd`.
- Navegação de UI por gamepad é registrada em `input_router.gd` (o InputMap padrão deste Godot não liga D-pad/A/B aos `ui_*`).

- Missões (`scripts/core/missions.gd`) leem os números de `scripts/race/race_stats.gd` (o que o primeiro humano fez); aviso no HUD, no menu de pausa e nos resultados.
- `scripts/race/track_life.gd`: público, animais, bandeiras, fogos, céu de cada tema; torcida reage a manobras e chegadas. `Game.take_course()` entrega pista + vida para a tela de resultados (pódio na própria chegada).
- `scripts/ui/loading_cover.gd`: tela de carregamento; a corrida carrega em passos com `await Game.cover_step(x)`.
- UI: `MenuCard`, `UiKit.link(rows)` / `UiKit.link_grid(grid)` definem os vizinhos de foco (gamepad/teclado), `UiKit.glass()` é o painel escuro. Num Control já na árvore use `set_anchors_and_offsets_preset()`.
- Chão irregular: `TrackRuntime.ground_probe()`; botões de toque: `TouchControls.release_all()` ao pausar ou trocar de tela.

## Som
- `scripts/core/audio_manager.gd`: canais Master/Music/SFX/Voice criados de uma vez com `AudioServer.bus_count` — **nunca** `add_bus()`: na web ele embaralha a ordem e o jogo inteiro fica mudo (Godot 4.4.1).
- `Audio.play_ambience(track_id)` (fundo de cada pista), `Audio.music_tempo(1.08)` (última descida).
- **Toda exportação web** precisa de `python3 tools/patch_web.py builds/web/index.js` (cópias de áudio na memória, loops com corte, limitador). Peso do pacote por arquivo: `python3 -I tools/pck_sizes.py novo.pck [antigo.pck]`. Conferir com `node tools/audio_level.js <pagina> <s>` (volume na saída; -120 dB = mudo) e `node tools/audio_web.js <pagina> <s>` (memória).

## Visual e desempenho
- Shaders próprios em `assets/shaders/`: usar `OUTPUT_IS_SRGB ? cor : to_linear(cor)`; MultiMesh com dados por instância precisa também de `use_colors` (a web lê a cor ausente como preto). Terreno: RGB = tom gravado, A = mistura neve/rocha.
- Sombras dinâmicas só com `TrackRuntime.real_shadows(q)` (PC); no resto valem as sombras gravadas por `bake_shade.py`.
- A versão web/celular usa o renderer **Compatibility**, que soma luz em espaço sRGB: toda cena nova precisa de luz própria quando `TrackRuntime.is_compat()` (ver `_compat_light`, `preview_stage.gd`, `results_screen.gd`), senão a neve estoura.
- Modelos usam cor por vértice em sRGB (`Col`) + 3 a 5 materiais (`tools/blender/{sculpt,rider_mesh,nature}.py`); `scripts/core/vc_import.gd` liga as flags na importação.
- Celular/web: `scripts/race/warm_up.gd` desenha uma vez tudo o que a corrida pode mostrar, atrás da tela de carregamento (efeito novo criado no meio da corrida? incluir ali, senão trava ao compilar). Cenário fundido por célula de 70 m (`_build_props_merged`). `rendering/driver/depth_prepass/enable.web=false` corta metade dos desenhos.
- Perfil de celular no PC: argumento `--phone`. Contagem de desenhos por grupo: `res://tests/draws.tscn -- --phone --race <id> --at <m>`. Medição na web: `node tools/perf_web.js <pagina> <segundos> <throttle> <porta>` (Playwright, servidor local).
- `Registry.prop_mesh`/`mesh_of` ignoram a transformação do nó: `build_props.py` precisa terminar com `bake_origins()`.
- `scripts/race/perf_guard.gd`: qualidade automática (desligada com `--screenshot`/`--benchmark`).
- Equilíbrio dos pilotos: `res://tests/balance.tscn -- --tracks a,b --rounds N --report x.json` (mudou atributo ou física? rodar de novo).

## Regras
Não inventar resultados de testes. Commits pequenos por marco. Atualizar `IMPLEMENTATION_STATUS.md` com evidência (arquivo, teste, captura).
