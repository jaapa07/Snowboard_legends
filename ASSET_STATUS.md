# ASSET_STATUS — Snowboard Legends 3D

Gerado por `python3 tools/build_manifest.py` a partir dos arquivos presentes (não editar à mão).
Estados: `missing` (arquivo ausente), `in_progress` (presente mas reprovado na validação), `integrated` (presente, validado e referenciado pelo jogo),
`verified` (além disso carregado por teste automatizado e/ou visível em captura real). O build de release roda `--check` e falha com `missing`/`in_progress`.

| Tipo | Qtd | missing | in_progress | integrated | verified | Verificação |
|---|---:|---:|---:|---:|---:|---|
| rider_model | 9 | 0 | 0 | 0 | 9 | tests/run_all unit content + races; docs/screenshots/riders |
| texture | 34 | 0 | 0 | 34 | 0 | validação de arquivo/formato |
| portrait | 9 | 0 | 0 | 0 | 9 | tests/run_all content check; HUD/results captures |
| board_library | 1 | 0 | 0 | 1 | 0 | validação de arquivo/formato |
| board_thumbnail | 12 | 0 | 0 | 12 | 0 | validação de arquivo/formato |
| item_library | 1 | 0 | 0 | 1 | 0 | validação de arquivo/formato |
| item_icon | 13 | 0 | 0 | 0 | 13 | tests/run_all content check |
| ui_sprite | 17 | 0 | 0 | 17 | 0 | validação de arquivo/formato |
| prop_library | 2 | 0 | 0 | 2 | 0 | validação de arquivo/formato |
| shader | 14 | 0 | 0 | 14 | 0 | validação de arquivo/formato |
| light_map | 9 | 0 | 0 | 9 | 0 | validação de arquivo/formato |
| track_scene | 9 | 0 | 0 | 0 | 9 | tests/run_all AI races on every course; docs/screenshots/tracks |
| track_data | 9 | 0 | 0 | 0 | 9 | tests/run_all checkpoint spacing + AI races |
| map | 9 | 0 | 0 | 0 | 9 | tests/run_all content check; menu captures |
| music | 12 | 0 | 0 | 0 | 12 | tests/run_all content check (course music) |
| ambience | 9 | 0 | 0 | 0 | 9 | tests/run_all unit: sound |
| course_photo | 9 | 0 | 0 | 9 | 0 | validação de arquivo/formato |
| sfx | 46 | 0 | 0 | 46 | 0 | validação de arquivo/formato |
| sky_panorama | 8 | 0 | 0 | 8 | 0 | validação de arquivo/formato |
| sky_metadata | 1 | 0 | 0 | 1 | 0 | validação de arquivo/formato |
| fx_sprite | 6 | 0 | 0 | 6 | 0 | validação de arquivo/formato |
| atlas_metadata | 1 | 0 | 0 | 1 | 0 | validação de arquivo/formato |
| app_icon | 12 | 0 | 0 | 12 | 0 | validação de arquivo/formato |
| ui_theme | 1 | 0 | 0 | 1 | 0 | validação de arquivo/formato |
| font | 3 | 0 | 0 | 3 | 0 | validação de arquivo/formato |
| license_text | 1 | 0 | 0 | 1 | 0 | validação de arquivo/formato |

## Detalhe

| id | arquivo | estado | método de produção | licença | observações |
|---|---|---|---|---|---|
| rider_model:niko | `assets/models/riders/niko.glb` | verified | shape generated with TripoSG (MIT) from an original character drawing made with FLUX.2 klein 4B (Apache-2.0), then remeshed, rigged and animated by script (tools/tripo, tools/blender/build_riders.py) | project-original | 27 clips, 1 meshes |
| rider_texture:niko | `assets/textures/riders/niko.png` | integrated | character drawing and its painted back and sides projected onto the model (tools/tripo/tex.py) | project-original | 1024x1024 |
| portrait:niko | `assets/sprites/portraits/niko.png` | verified | picture of the model in the game (tests/view_models.tscn --portraits) | project-original | 256x256 |
| rider_model:mika | `assets/models/riders/mika.glb` | verified | shape generated with TripoSG (MIT) from an original character drawing made with FLUX.2 klein 4B (Apache-2.0), then remeshed, rigged and animated by script (tools/tripo, tools/blender/build_riders.py) | project-original | 27 clips, 1 meshes |
| rider_texture:mika | `assets/textures/riders/mika.png` | integrated | character drawing and its painted back and sides projected onto the model (tools/tripo/tex.py) | project-original | 1024x1024 |
| portrait:mika | `assets/sprites/portraits/mika.png` | verified | picture of the model in the game (tests/view_models.tscn --portraits) | project-original | 256x256 |
| rider_model:taro | `assets/models/riders/taro.glb` | verified | shape generated with TripoSG (MIT) from an original character drawing made with FLUX.2 klein 4B (Apache-2.0), then remeshed, rigged and animated by script (tools/tripo, tools/blender/build_riders.py) | project-original | 27 clips, 1 meshes |
| rider_texture:taro | `assets/textures/riders/taro.png` | integrated | character drawing and its painted back and sides projected onto the model (tools/tripo/tex.py) | project-original | 1024x1024 |
| portrait:taro | `assets/sprites/portraits/taro.png` | verified | picture of the model in the game (tests/view_models.tscn --portraits) | project-original | 256x256 |
| rider_model:luna | `assets/models/riders/luna.glb` | verified | shape generated with TripoSG (MIT) from an original character drawing made with FLUX.2 klein 4B (Apache-2.0), then remeshed, rigged and animated by script (tools/tripo, tools/blender/build_riders.py) | project-original | 27 clips, 1 meshes |
| rider_texture:luna | `assets/textures/riders/luna.png` | integrated | character drawing and its painted back and sides projected onto the model (tools/tripo/tex.py) | project-original | 1024x1024 |
| portrait:luna | `assets/sprites/portraits/luna.png` | verified | picture of the model in the game (tests/view_models.tscn --portraits) | project-original | 256x256 |
| rider_model:boro | `assets/models/riders/boro.glb` | verified | shape generated with TripoSG (MIT) from an original character drawing made with FLUX.2 klein 4B (Apache-2.0), then remeshed, rigged and animated by script (tools/tripo, tools/blender/build_riders.py) | project-original | 27 clips, 1 meshes |
| rider_texture:boro | `assets/textures/riders/boro.png` | integrated | character drawing and its painted back and sides projected onto the model (tools/tripo/tex.py) | project-original | 1024x1024 |
| portrait:boro | `assets/sprites/portraits/boro.png` | verified | picture of the model in the game (tests/view_models.tscn --portraits) | project-original | 256x256 |
| rider_model:yuki | `assets/models/riders/yuki.glb` | verified | shape generated with TripoSG (MIT) from an original character drawing made with FLUX.2 klein 4B (Apache-2.0), then remeshed, rigged and animated by script (tools/tripo, tools/blender/build_riders.py) | project-original | 27 clips, 1 meshes |
| rider_texture:yuki | `assets/textures/riders/yuki.png` | integrated | character drawing and its painted back and sides projected onto the model (tools/tripo/tex.py) | project-original | 1024x1024 |
| portrait:yuki | `assets/sprites/portraits/yuki.png` | verified | picture of the model in the game (tests/view_models.tscn --portraits) | project-original | 256x256 |
| rider_model:zed | `assets/models/riders/zed.glb` | verified | shape generated with TripoSG (MIT) from an original character drawing made with FLUX.2 klein 4B (Apache-2.0), then remeshed, rigged and animated by script (tools/tripo, tools/blender/build_riders.py) | project-original | 27 clips, 1 meshes |
| rider_texture:zed | `assets/textures/riders/zed.png` | integrated | character drawing and its painted back and sides projected onto the model (tools/tripo/tex.py) | project-original | 1024x1024 |
| portrait:zed | `assets/sprites/portraits/zed.png` | verified | picture of the model in the game (tests/view_models.tscn --portraits) | project-original | 256x256 |
| rider_model:pippa | `assets/models/riders/pippa.glb` | verified | shape generated with TripoSG (MIT) from an original character drawing made with FLUX.2 klein 4B (Apache-2.0), then remeshed, rigged and animated by script (tools/tripo, tools/blender/build_riders.py) | project-original | 27 clips, 1 meshes |
| rider_texture:pippa | `assets/textures/riders/pippa.png` | integrated | character drawing and its painted back and sides projected onto the model (tools/tripo/tex.py) | project-original | 1024x1024 |
| portrait:pippa | `assets/sprites/portraits/pippa.png` | verified | picture of the model in the game (tests/view_models.tscn --portraits) | project-original | 256x256 |
| rider_model:kaito | `assets/models/riders/kaito.glb` | verified | shape generated with TripoSG (MIT) from an original character drawing made with FLUX.2 klein 4B (Apache-2.0), then remeshed, rigged and animated by script (tools/tripo, tools/blender/build_riders.py) | project-original | 27 clips, 1 meshes |
| rider_texture:kaito | `assets/textures/riders/kaito.png` | integrated | character drawing and its painted back and sides projected onto the model (tools/tripo/tex.py) | project-original | 1024x1024 |
| portrait:kaito | `assets/sprites/portraits/kaito.png` | verified | picture of the model in the game (tests/view_models.tscn --portraits) | project-original | 256x256 |
| boards | `assets/models/boards/boards.glb` | integrated | scripted modelling in Blender (tools/blender/build_boards.py) | project-original | 12 meshes |
| board_thumb:starter | `assets/sprites/boards/board_starter.png` | integrated | Cycles render (tools/blender/render_objects.py board) | project-original | 256x256 |
| board_thumb:carver | `assets/sprites/boards/board_carver.png` | integrated | Cycles render (tools/blender/render_objects.py board) | project-original | 256x256 |
| board_thumb:float | `assets/sprites/boards/board_float.png` | integrated | Cycles render (tools/blender/render_objects.py board) | project-original | 256x256 |
| board_thumb:rocket | `assets/sprites/boards/board_rocket.png` | integrated | Cycles render (tools/blender/render_objects.py board) | project-original | 256x256 |
| board_thumb:grip | `assets/sprites/boards/board_grip.png` | integrated | Cycles render (tools/blender/render_objects.py board) | project-original | 256x256 |
| board_thumb:twin | `assets/sprites/boards/board_twin.png` | integrated | Cycles render (tools/blender/render_objects.py board) | project-original | 256x256 |
| board_thumb:powder | `assets/sprites/boards/board_powder.png` | integrated | Cycles render (tools/blender/render_objects.py board) | project-original | 256x256 |
| board_thumb:rail | `assets/sprites/boards/board_rail.png` | integrated | Cycles render (tools/blender/render_objects.py board) | project-original | 256x256 |
| board_thumb:alpine | `assets/sprites/boards/board_alpine.png` | integrated | Cycles render (tools/blender/render_objects.py board) | project-original | 256x256 |
| board_thumb:aurora | `assets/sprites/boards/board_aurora.png` | integrated | Cycles render (tools/blender/render_objects.py board) | project-original | 256x256 |
| board_thumb:comet | `assets/sprites/boards/board_comet.png` | integrated | Cycles render (tools/blender/render_objects.py board) | project-original | 256x256 |
| board_thumb:legend | `assets/sprites/boards/board_legend.png` | integrated | Cycles render (tools/blender/render_objects.py board) | project-original | 256x256 |
| items | `assets/models/items/items.glb` | integrated | scripted modelling in Blender (tools/blender/build_props.py) | project-original | 21 meshes |
| item_icon:snowball | `assets/sprites/items/snowball.png` | verified | Procedural drawing (tools/gen_power_icons.py) | project-original | 256x256 |
| item_icon:icemine | `assets/sprites/items/icemine.png` | verified | Procedural drawing (tools/gen_power_icons.py) | project-original | 256x256 |
| item_icon:penguin | `assets/sprites/items/penguin.png` | verified | Procedural drawing (tools/gen_power_icons.py) | project-original | 256x256 |
| item_icon:fog | `assets/sprites/items/fog.png` | verified | Procedural drawing (tools/gen_power_icons.py) | project-original | 256x256 |
| item_icon:wave | `assets/sprites/items/wave.png` | verified | Procedural drawing (tools/gen_power_icons.py) | project-original | 256x256 |
| item_icon:gust | `assets/sprites/items/gust.png` | verified | Procedural drawing (tools/gen_power_icons.py) | project-original | 256x256 |
| item_icon:shield | `assets/sprites/items/shield.png` | verified | Procedural drawing (tools/gen_power_icons.py) | project-original | 256x256 |
| item_icon:spring | `assets/sprites/items/spring.png` | verified | Procedural drawing (tools/gen_power_icons.py) | project-original | 256x256 |
| item_icon:magnet | `assets/sprites/items/magnet.png` | verified | Procedural drawing (tools/gen_power_icons.py) | project-original | 256x256 |
| item_icon:repair | `assets/sprites/items/repair.png` | verified | Procedural drawing (tools/gen_power_icons.py) | project-original | 256x256 |
| item_icon:comet | `assets/sprites/items/comet.png` | verified | Procedural drawing (tools/gen_power_icons.py) | project-original | 256x256 |
| item_icon:whirl | `assets/sprites/items/whirl.png` | verified | Procedural drawing (tools/gen_power_icons.py) | project-original | 256x256 |
| ui:target | `assets/sprites/items/target.png` | integrated | Cycles render of the target model (tools/blender/render_objects.py item) | project-original | 256x256 |
| ui:special_flake | `assets/sprites/items/special_flake.png` | integrated | Cycles render of the model (tools/blender/render_objects.py item) | project-original | 256x256 |
| ui:special_crystal | `assets/sprites/items/special_crystal.png` | integrated | Cycles render of the model (tools/blender/render_objects.py item) | project-original | 256x256 |
| ui:special_box | `assets/sprites/items/special_box.png` | integrated | Cycles render of the model (tools/blender/render_objects.py item) | project-original | 256x256 |
| ui:special_bigcoin | `assets/sprites/items/special_bigcoin.png` | integrated | Cycles render of the model (tools/blender/render_objects.py item) | project-original | 256x256 |
| ui:snowman | `assets/sprites/items/snowman.png` | integrated | Cycles render of the model (tools/blender/render_objects.py item) | project-original | 256x256 |
| item_icon:coin | `assets/sprites/items/coin.png` | verified | Cycles render (tools/blender/render_objects.py item) | project-original | 256x256 |
| props | `assets/models/props/props.glb` | integrated | scripted modelling in Blender (tools/blender/build_props.py) | project-original | 65 meshes |
| life | `assets/models/props/life.glb` | integrated | scripted modelling in Blender (tools/blender/build_life.py): spectators, animals, balloons, arches, boards, flags | project-original | 12 meshes |
| life:banners | `assets/textures/life/banners.png` | integrated | drawn with Pillow (tools/gen_banners.py); every brand on the boards is fictional | project-original | 1024x1024 |
| shader:aurora | `assets/shaders/aurora.gdshader` | integrated | hand-written Godot shader | project-original |  |
| shader:boost | `assets/shaders/boost.gdshader` | integrated | hand-written Godot shader | project-original |  |
| shader:cloth | `assets/shaders/cloth.gdshader` | integrated | hand-written Godot shader | project-original |  |
| shader:dust | `assets/shaders/dust.gdshader` | integrated | hand-written Godot shader | project-original |  |
| shader:firework | `assets/shaders/firework.gdshader` | integrated | hand-written Godot shader | project-original |  |
| shader:fog_bank | `assets/shaders/fog_bank.gdshader` | integrated | hand-written Godot shader | project-original |  |
| shader:halo | `assets/shaders/halo.gdshader` | integrated | hand-written Godot shader | project-original |  |
| shader:ice | `assets/shaders/ice.gdshader` | integrated | hand-written Godot shader | project-original |  |
| shader:life | `assets/shaders/life.gdshader` | integrated | hand-written Godot shader | project-original |  |
| shader:shield | `assets/shaders/shield.gdshader` | integrated | hand-written Godot shader | project-original |  |
| shader:smoke | `assets/shaders/smoke.gdshader` | integrated | hand-written Godot shader | project-original |  |
| shader:snow | `assets/shaders/snow.gdshader` | integrated | hand-written Godot shader | project-original |  |
| shader:snow_wave | `assets/shaders/snow_wave.gdshader` | integrated | hand-written Godot shader | project-original |  |
| shader:whirl | `assets/shaders/whirl.gdshader` | integrated | hand-written Godot shader | project-original |  |
| track_shade:vale_pinheiros | `assets/textures/shade/vale_pinheiros.png` | integrated | sun and contact shading of the course traced from its own models (tools/blender/bake_shade.py) | project-original | 804x839 |
| track_scene:vale_pinheiros | `assets/models/tracks/vale_pinheiros.glb` | verified | authored course built in Blender from the course definition (tools/blender/build_tracks.py) | project-original | 37 meshes |
| track_data:vale_pinheiros | `assets/data/tracks/vale_pinheiros.json` | verified | exported with the course (spline, widths, checkpoints, zones, lift) | project-original |  |
| map:vale_pinheiros | `assets/sprites/maps/vale_pinheiros.png` | verified | top-down Cycles render of the authored course (tools/blender/render_maps.py) + overlay from course data (tools/gen_maps.py) | project-original | 768x512 |
| music:vale_pinheiros | `assets/audio/music/track_vale_pinheiros.ogg` | verified | original composition played with CC0 instrument samples (see ASSET_LICENSES.md) plus synthesis, seamless loop, 44.1 kHz stereo Vorbis q4 (tools/gen_audio.py) | project-original |  |
| ambience:vale_pinheiros | `assets/audio/ambience/vale_pinheiros.ogg` | verified | original sound bed made by synthesis, seamless loop, 44.1 kHz stereo Vorbis q2 (tools/gen_audio.py --ambience) | project-original |  |
| photo:vale_pinheiros | `assets/sprites/courses/vale_pinheiros.jpg` | integrated | picture of a real race on the course (tools/gen_postcards.sh) | project-original |  |
| track_shade:lago_cristal | `assets/textures/shade/lago_cristal.png` | integrated | sun and contact shading of the course traced from its own models (tools/blender/bake_shade.py) | project-original | 454x1503 |
| track_scene:lago_cristal | `assets/models/tracks/lago_cristal.glb` | verified | authored course built in Blender from the course definition (tools/blender/build_tracks.py) | project-original | 36 meshes |
| track_data:lago_cristal | `assets/data/tracks/lago_cristal.json` | verified | exported with the course (spline, widths, checkpoints, zones, lift) | project-original |  |
| map:lago_cristal | `assets/sprites/maps/lago_cristal.png` | verified | top-down Cycles render of the authored course (tools/blender/render_maps.py) + overlay from course data (tools/gen_maps.py) | project-original | 768x512 |
| music:lago_cristal | `assets/audio/music/track_lago_cristal.ogg` | verified | original composition played with CC0 instrument samples (see ASSET_LICENSES.md) plus synthesis, seamless loop, 44.1 kHz stereo Vorbis q4 (tools/gen_audio.py) | project-original |  |
| ambience:lago_cristal | `assets/audio/ambience/lago_cristal.ogg` | verified | original sound bed made by synthesis, seamless loop, 44.1 kHz stereo Vorbis q2 (tools/gen_audio.py --ambience) | project-original |  |
| photo:lago_cristal | `assets/sprites/courses/lago_cristal.jpg` | integrated | picture of a real race on the course (tools/gen_postcards.sh) | project-original |  |
| track_shade:pico_vulcanico | `assets/textures/shade/pico_vulcanico.png` | integrated | sun and contact shading of the course traced from its own models (tools/blender/bake_shade.py) | project-original | 836x1495 |
| track_scene:pico_vulcanico | `assets/models/tracks/pico_vulcanico.glb` | verified | authored course built in Blender from the course definition (tools/blender/build_tracks.py) | project-original | 34 meshes |
| track_data:pico_vulcanico | `assets/data/tracks/pico_vulcanico.json` | verified | exported with the course (spline, widths, checkpoints, zones, lift) | project-original |  |
| map:pico_vulcanico | `assets/sprites/maps/pico_vulcanico.png` | verified | top-down Cycles render of the authored course (tools/blender/render_maps.py) + overlay from course data (tools/gen_maps.py) | project-original | 768x512 |
| music:pico_vulcanico | `assets/audio/music/track_pico_vulcanico.ogg` | verified | original composition played with CC0 instrument samples (see ASSET_LICENSES.md) plus synthesis, seamless loop, 44.1 kHz stereo Vorbis q4 (tools/gen_audio.py) | project-original |  |
| ambience:pico_vulcanico | `assets/audio/ambience/pico_vulcanico.ogg` | verified | original sound bed made by synthesis, seamless loop, 44.1 kHz stereo Vorbis q2 (tools/gen_audio.py --ambience) | project-original |  |
| photo:pico_vulcanico | `assets/sprites/courses/pico_vulcanico.jpg` | integrated | picture of a real race on the course (tools/gen_postcards.sh) | project-original |  |
| track_shade:festival_boreal | `assets/textures/shade/festival_boreal.png` | integrated | sun and contact shading of the course traced from its own models (tools/blender/bake_shade.py) | project-original | 459x1432 |
| track_scene:festival_boreal | `assets/models/tracks/festival_boreal.glb` | verified | authored course built in Blender from the course definition (tools/blender/build_tracks.py) | project-original | 39 meshes |
| track_data:festival_boreal | `assets/data/tracks/festival_boreal.json` | verified | exported with the course (spline, widths, checkpoints, zones, lift) | project-original |  |
| map:festival_boreal | `assets/sprites/maps/festival_boreal.png` | verified | top-down Cycles render of the authored course (tools/blender/render_maps.py) + overlay from course data (tools/gen_maps.py) | project-original | 768x512 |
| music:festival_boreal | `assets/audio/music/track_festival_boreal.ogg` | verified | original composition played with CC0 instrument samples (see ASSET_LICENSES.md) plus synthesis, seamless loop, 44.1 kHz stereo Vorbis q4 (tools/gen_audio.py) | project-original |  |
| ambience:festival_boreal | `assets/audio/ambience/festival_boreal.ogg` | verified | original sound bed made by synthesis, seamless loop, 44.1 kHz stereo Vorbis q2 (tools/gen_audio.py --ambience) | project-original |  |
| photo:festival_boreal | `assets/sprites/courses/festival_boreal.jpg` | integrated | picture of a real race on the course (tools/gen_postcards.sh) | project-original |  |
| track_shade:floresta_gigante | `assets/textures/shade/floresta_gigante.png` | integrated | sun and contact shading of the course traced from its own models (tools/blender/bake_shade.py) | project-original | 422x1801 |
| track_scene:floresta_gigante | `assets/models/tracks/floresta_gigante.glb` | verified | authored course built in Blender from the course definition (tools/blender/build_tracks.py) | project-original | 38 meshes |
| track_data:floresta_gigante | `assets/data/tracks/floresta_gigante.json` | verified | exported with the course (spline, widths, checkpoints, zones, lift) | project-original |  |
| map:floresta_gigante | `assets/sprites/maps/floresta_gigante.png` | verified | top-down Cycles render of the authored course (tools/blender/render_maps.py) + overlay from course data (tools/gen_maps.py) | project-original | 768x512 |
| music:floresta_gigante | `assets/audio/music/track_floresta_gigante.ogg` | verified | original composition played with CC0 instrument samples (see ASSET_LICENSES.md) plus synthesis, seamless loop, 44.1 kHz stereo Vorbis q4 (tools/gen_audio.py) | project-original |  |
| ambience:floresta_gigante | `assets/audio/ambience/floresta_gigante.ogg` | verified | original sound bed made by synthesis, seamless loop, 44.1 kHz stereo Vorbis q2 (tools/gen_audio.py --ambience) | project-original |  |
| photo:floresta_gigante | `assets/sprites/courses/floresta_gigante.jpg` | integrated | picture of a real race on the course (tools/gen_postcards.sh) | project-original |  |
| track_shade:estacao_abandonada | `assets/textures/shade/estacao_abandonada.png` | integrated | sun and contact shading of the course traced from its own models (tools/blender/bake_shade.py) | project-original | 521x1635 |
| track_scene:estacao_abandonada | `assets/models/tracks/estacao_abandonada.glb` | verified | authored course built in Blender from the course definition (tools/blender/build_tracks.py) | project-original | 40 meshes |
| track_data:estacao_abandonada | `assets/data/tracks/estacao_abandonada.json` | verified | exported with the course (spline, widths, checkpoints, zones, lift) | project-original |  |
| map:estacao_abandonada | `assets/sprites/maps/estacao_abandonada.png` | verified | top-down Cycles render of the authored course (tools/blender/render_maps.py) + overlay from course data (tools/gen_maps.py) | project-original | 768x512 |
| music:estacao_abandonada | `assets/audio/music/track_estacao_abandonada.ogg` | verified | original composition played with CC0 instrument samples (see ASSET_LICENSES.md) plus synthesis, seamless loop, 44.1 kHz stereo Vorbis q4 (tools/gen_audio.py) | project-original |  |
| ambience:estacao_abandonada | `assets/audio/ambience/estacao_abandonada.ogg` | verified | original sound bed made by synthesis, seamless loop, 44.1 kHz stereo Vorbis q2 (tools/gen_audio.py --ambience) | project-original |  |
| photo:estacao_abandonada | `assets/sprites/courses/estacao_abandonada.jpg` | integrated | picture of a real race on the course (tools/gen_postcards.sh) | project-original |  |
| track_shade:tempestade_polar | `assets/textures/shade/tempestade_polar.png` | integrated | sun and contact shading of the course traced from its own models (tools/blender/bake_shade.py) | project-original | 808x1826 |
| track_scene:tempestade_polar | `assets/models/tracks/tempestade_polar.glb` | verified | authored course built in Blender from the course definition (tools/blender/build_tracks.py) | project-original | 38 meshes |
| track_data:tempestade_polar | `assets/data/tracks/tempestade_polar.json` | verified | exported with the course (spline, widths, checkpoints, zones, lift) | project-original |  |
| map:tempestade_polar | `assets/sprites/maps/tempestade_polar.png` | verified | top-down Cycles render of the authored course (tools/blender/render_maps.py) + overlay from course data (tools/gen_maps.py) | project-original | 768x512 |
| music:tempestade_polar | `assets/audio/music/track_tempestade_polar.ogg` | verified | original composition played with CC0 instrument samples (see ASSET_LICENSES.md) plus synthesis, seamless loop, 44.1 kHz stereo Vorbis q4 (tools/gen_audio.py) | project-original |  |
| ambience:tempestade_polar | `assets/audio/ambience/tempestade_polar.ogg` | verified | original sound bed made by synthesis, seamless loop, 44.1 kHz stereo Vorbis q2 (tools/gen_audio.py --ambience) | project-original |  |
| photo:tempestade_polar | `assets/sprites/courses/tempestade_polar.jpg` | integrated | picture of a real race on the course (tools/gen_postcards.sh) | project-original |  |
| track_shade:cume_celestial | `assets/textures/shade/cume_celestial.png` | integrated | sun and contact shading of the course traced from its own models (tools/blender/bake_shade.py) | project-original | 713x2130 |
| track_scene:cume_celestial | `assets/models/tracks/cume_celestial.glb` | verified | authored course built in Blender from the course definition (tools/blender/build_tracks.py) | project-original | 75 meshes |
| track_data:cume_celestial | `assets/data/tracks/cume_celestial.json` | verified | exported with the course (spline, widths, checkpoints, zones, lift) | project-original |  |
| map:cume_celestial | `assets/sprites/maps/cume_celestial.png` | verified | top-down Cycles render of the authored course (tools/blender/render_maps.py) + overlay from course data (tools/gen_maps.py) | project-original | 768x512 |
| music:cume_celestial | `assets/audio/music/track_cume_celestial.ogg` | verified | original composition played with CC0 instrument samples (see ASSET_LICENSES.md) plus synthesis, seamless loop, 44.1 kHz stereo Vorbis q4 (tools/gen_audio.py) | project-original |  |
| ambience:cume_celestial | `assets/audio/ambience/cume_celestial.ogg` | verified | original sound bed made by synthesis, seamless loop, 44.1 kHz stereo Vorbis q2 (tools/gen_audio.py --ambience) | project-original |  |
| photo:cume_celestial | `assets/sprites/courses/cume_celestial.jpg` | integrated | picture of a real race on the course (tools/gen_postcards.sh) | project-original |  |
| track_shade:parque_manobras | `assets/textures/shade/parque_manobras.png` | integrated | sun and contact shading of the course traced from its own models (tools/blender/bake_shade.py) | project-original | 249x902 |
| track_scene:parque_manobras | `assets/models/tracks/parque_manobras.glb` | verified | authored course built in Blender from the course definition (tools/blender/build_tracks.py) | project-original | 49 meshes |
| track_data:parque_manobras | `assets/data/tracks/parque_manobras.json` | verified | exported with the course (spline, widths, checkpoints, zones, lift) | project-original |  |
| map:parque_manobras | `assets/sprites/maps/parque_manobras.png` | verified | top-down Cycles render of the authored course (tools/blender/render_maps.py) + overlay from course data (tools/gen_maps.py) | project-original | 768x512 |
| music:parque_manobras | `assets/audio/music/track_parque_manobras.ogg` | verified | original composition played with CC0 instrument samples (see ASSET_LICENSES.md) plus synthesis, seamless loop, 44.1 kHz stereo Vorbis q4 (tools/gen_audio.py) | project-original |  |
| ambience:parque_manobras | `assets/audio/ambience/parque_manobras.ogg` | verified | original sound bed made by synthesis, seamless loop, 44.1 kHz stereo Vorbis q2 (tools/gen_audio.py --ambience) | project-original |  |
| photo:parque_manobras | `assets/sprites/courses/parque_manobras.jpg` | integrated | picture of a real race on the course (tools/gen_postcards.sh) | project-original |  |
| music:menu | `assets/audio/music/menu.ogg` | verified | original composition played with CC0 instrument samples (see ASSET_LICENSES.md) plus synthesis, seamless loop, 44.1 kHz stereo Vorbis q4 (tools/gen_audio.py) | project-original |  |
| music:results | `assets/audio/music/results.ogg` | verified | original composition played with CC0 instrument samples (see ASSET_LICENSES.md) plus synthesis, seamless loop, 44.1 kHz stereo Vorbis q4 (tools/gen_audio.py) | project-original |  |
| music:victory | `assets/audio/music/victory.ogg` | verified | original composition played with CC0 instrument samples (see ASSET_LICENSES.md) plus synthesis, seamless loop, 44.1 kHz stereo Vorbis q4 (tools/gen_audio.py) | project-original |  |
| sfx:boost | `assets/audio/sfx/boost.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:buy | `assets/audio/sfx/buy.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:buy_fail | `assets/audio/sfx/buy_fail.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:carve_loop | `assets/audio/sfx/carve_loop.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:cheer | `assets/audio/sfx/cheer.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:coin | `assets/audio/sfx/coin.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:count | `assets/audio/sfx/count.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:count_go | `assets/audio/sfx/count_go.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:crash | `assets/audio/sfx/crash.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:crowd_loop | `assets/audio/sfx/crowd_loop.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:finish | `assets/audio/sfx/finish.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:firework | `assets/audio/sfx/firework.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:fog | `assets/audio/sfx/fog.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:gate | `assets/audio/sfx/gate.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:grind | `assets/audio/sfx/grind.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:hit | `assets/audio/sfx/hit.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:ice_burst | `assets/audio/sfx/ice_burst.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:ice_loop | `assets/audio/sfx/ice_loop.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:jump | `assets/audio/sfx/jump.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:land | `assets/audio/sfx/land.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:land_hard | `assets/audio/sfx/land_hard.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:lap | `assets/audio/sfx/lap.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:last_lap | `assets/audio/sfx/last_lap.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:lift | `assets/audio/sfx/lift.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:magnet | `assets/audio/sfx/magnet.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:mine_drop | `assets/audio/sfx/mine_drop.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:mission | `assets/audio/sfx/mission.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:overtake | `assets/audio/sfx/overtake.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:penguin | `assets/audio/sfx/penguin.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:perfect | `assets/audio/sfx/perfect.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:repair | `assets/audio/sfx/repair.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:shield | `assets/audio/sfx/shield.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:shield_break | `assets/audio/sfx/shield_break.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:snow_loop | `assets/audio/sfx/snow_loop.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:spring | `assets/audio/sfx/spring.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:throw | `assets/audio/sfx/throw.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:thunder | `assets/audio/sfx/thunder.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:tick | `assets/audio/sfx/tick.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:turbo | `assets/audio/sfx/turbo.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:ui_back | `assets/audio/sfx/ui_back.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:ui_move | `assets/audio/sfx/ui_move.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:ui_ok | `assets/audio/sfx/ui_ok.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:ui_open | `assets/audio/sfx/ui_open.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:unlock | `assets/audio/sfx/unlock.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:wave | `assets/audio/sfx/wave.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| sfx:wind_loop | `assets/audio/sfx/wind_loop.wav` | integrated | layered synthesis plus CC0 percussion samples, 44.1 kHz mono (tools/gen_audio.py) | project-original |  |
| texture:rock_face | `assets/textures/rock_face.png` | integrated | stylised rock drawn with numpy (tools/gen_rock.py) | project-original | 512x512 |
| texture:snow_piste_albedo | `assets/textures/snow_piste_albedo.png` | integrated | procedural PBR texture synthesis (tools/gen_snow.py) | project-original | 512x512 |
| texture:snow_piste_normal | `assets/textures/snow_piste_normal.png` | integrated | procedural PBR texture synthesis (tools/gen_snow.py) | project-original | 512x512 |
| texture_cc0:metal_plate_albedo | `assets/textures/cc0/metal_plate_albedo.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:metal_plate_normal | `assets/textures/cc0/metal_plate_normal.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:metal_plate_rough | `assets/textures/cc0/metal_plate_rough.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:rock_cliff_albedo | `assets/textures/cc0/rock_cliff_albedo.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:rock_cliff_normal | `assets/textures/cc0/rock_cliff_normal.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:rock_cliff_rough | `assets/textures/cc0/rock_cliff_rough.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:rock_dark_albedo | `assets/textures/cc0/rock_dark_albedo.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:rock_dark_normal | `assets/textures/cc0/rock_dark_normal.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:rock_dark_rough | `assets/textures/cc0/rock_dark_rough.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:snow_groomed_albedo | `assets/textures/cc0/snow_groomed_albedo.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:snow_groomed_normal | `assets/textures/cc0/snow_groomed_normal.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:snow_groomed_rough | `assets/textures/cc0/snow_groomed_rough.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:snow_powder_albedo | `assets/textures/cc0/snow_powder_albedo.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:snow_powder_normal | `assets/textures/cc0/snow_powder_normal.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:snow_powder_rough | `assets/textures/cc0/snow_powder_rough.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:wood_planks_albedo | `assets/textures/cc0/wood_planks_albedo.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:wood_planks_normal | `assets/textures/cc0/wood_planks_normal.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:wood_planks_rough | `assets/textures/cc0/wood_planks_rough.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:ice_albedo | `assets/textures/cc0/ice_albedo.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:ice_normal | `assets/textures/cc0/ice_normal.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| texture_cc0:ice_rough | `assets/textures/cc0/ice_rough.jpg` | integrated | CC0 photo texture, converted by tools/fetch_cc0.py | CC0-1.0 |  |
| sky:day | `assets/sky/sky_day.jpg` | integrated | CC0 HDRI tone-mapped by tools/fetch_cc0.py | CC0-1.0 |  |
| sky:forest | `assets/sky/sky_forest.jpg` | integrated | CC0 HDRI tone-mapped by tools/fetch_cc0.py | CC0-1.0 |  |
| sky:ice | `assets/sky/sky_ice.jpg` | integrated | CC0 HDRI tone-mapped by tools/fetch_cc0.py | CC0-1.0 |  |
| sky:night | `assets/sky/sky_night.jpg` | integrated | CC0 HDRI tone-mapped by tools/fetch_cc0.py | CC0-1.0 |  |
| sky:sky | `assets/sky/sky_sky.jpg` | integrated | CC0 HDRI tone-mapped by tools/fetch_cc0.py | CC0-1.0 |  |
| sky:station | `assets/sky/sky_station.jpg` | integrated | CC0 HDRI tone-mapped by tools/fetch_cc0.py | CC0-1.0 |  |
| sky:storm | `assets/sky/sky_storm.jpg` | integrated | CC0 HDRI tone-mapped by tools/fetch_cc0.py | CC0-1.0 |  |
| sky:volcano | `assets/sky/sky_volcano.jpg` | integrated | CC0 HDRI tone-mapped by tools/fetch_cc0.py | CC0-1.0 |  |
| sky:meta | `assets/sky/sky_meta.json` | integrated | sun position per sky (tools/fetch_cc0.py) | project-original |  |
| fx:confetti_strip | `assets/sprites/fx/confetti_strip.png` | integrated | drawn with Pillow (tools/gen_sprites.py) | project-original | 256x64 |
| fx:flake | `assets/sprites/fx/flake.png` | integrated | drawn with Pillow (tools/gen_sprites.py) | project-original | 64x64 |
| fx:puff | `assets/sprites/fx/puff.png` | integrated | drawn with Pillow (tools/gen_sprites.py) | project-original | 64x64 |
| fx:shard | `assets/sprites/fx/shard.png` | integrated | drawn with Pillow (tools/gen_sprites.py) | project-original | 64x64 |
| fx:sparkle | `assets/sprites/fx/sparkle.png` | integrated | drawn with Pillow (tools/gen_sprites.py) | project-original | 64x64 |
| fx:star | `assets/sprites/fx/star.png` | integrated | drawn with Pillow (tools/gen_sprites.py) | project-original | 64x64 |
| ui:atlas | `assets/sprites/ui/atlas.png` | integrated | drawn with Pillow (tools/gen_sprites.py) | project-original | 1024x1024 |
| ui:logo | `assets/sprites/ui/logo.png` | integrated | drawn with Pillow (tools/gen_sprites.py) | project-original | 1200x420 |
| ui:icon | `assets/sprites/ui/icon.png` | integrated | drawn with Pillow (tools/gen_sprites.py) | project-original | 256x256 |
| ui:medal_bronze | `assets/sprites/ui/medal_bronze.png` | integrated | drawn with Pillow (tools/gen_sprites.py) | project-original | 128x160 |
| ui:medal_silver | `assets/sprites/ui/medal_silver.png` | integrated | drawn with Pillow (tools/gen_sprites.py) | project-original | 128x160 |
| ui:medal_gold | `assets/sprites/ui/medal_gold.png` | integrated | drawn with Pillow (tools/gen_sprites.py) | project-original | 128x160 |
| ui:warning | `assets/sprites/ui/warning.png` | integrated | drawn with Pillow (tools/gen_sprites.py) | project-original | 128x128 |
| ui:arrow_left | `assets/sprites/ui/arrow_left.png` | integrated | drawn with Pillow (tools/gen_sprites.py) | project-original | 128x128 |
| ui:arrow_right | `assets/sprites/ui/arrow_right.png` | integrated | drawn with Pillow (tools/gen_sprites.py) | project-original | 128x128 |
| ui:lock | `assets/sprites/ui/lock.png` | integrated | drawn with Pillow (tools/gen_ui_icons.py) | project-original | 128x128 |
| ui:unlock | `assets/sprites/ui/unlock.png` | integrated | drawn with Pillow (tools/gen_ui_icons.py) | project-original | 128x128 |
| ui:atlas_json | `assets/sprites/ui/atlas.json` | integrated | generated with the atlas (tools/gen_sprites.py) | project-original |  |
| ios_icon:1024 | `assets/ios/icon_1024.png` | integrated | Cycles portrait of Niko over the emblem (tools/gen_app_icons.py) | project-original | 1024x1024 |
| ios_icon:180 | `assets/ios/icon_180.png` | integrated | Cycles portrait of Niko over the emblem (tools/gen_app_icons.py) | project-original | 180x180 |
| ios_icon:167 | `assets/ios/icon_167.png` | integrated | Cycles portrait of Niko over the emblem (tools/gen_app_icons.py) | project-original | 167x167 |
| ios_icon:152 | `assets/ios/icon_152.png` | integrated | Cycles portrait of Niko over the emblem (tools/gen_app_icons.py) | project-original | 152x152 |
| ios_icon:120 | `assets/ios/icon_120.png` | integrated | Cycles portrait of Niko over the emblem (tools/gen_app_icons.py) | project-original | 120x120 |
| ios_icon:87 | `assets/ios/icon_87.png` | integrated | Cycles portrait of Niko over the emblem (tools/gen_app_icons.py) | project-original | 87x87 |
| ios_icon:80 | `assets/ios/icon_80.png` | integrated | Cycles portrait of Niko over the emblem (tools/gen_app_icons.py) | project-original | 80x80 |
| ios_icon:76 | `assets/ios/icon_76.png` | integrated | Cycles portrait of Niko over the emblem (tools/gen_app_icons.py) | project-original | 76x76 |
| ios_icon:60 | `assets/ios/icon_60.png` | integrated | Cycles portrait of Niko over the emblem (tools/gen_app_icons.py) | project-original | 60x60 |
| ios_icon:58 | `assets/ios/icon_58.png` | integrated | Cycles portrait of Niko over the emblem (tools/gen_app_icons.py) | project-original | 58x58 |
| ios_icon:40 | `assets/ios/icon_40.png` | integrated | Cycles portrait of Niko over the emblem (tools/gen_app_icons.py) | project-original | 40x40 |
| ios_launch | `assets/ios/launch_2048.png` | integrated | logo on gradient (tools/gen_app_icons.py) | project-original | 2048x2048 |
| ui:theme | `assets/ui/theme.tres` | integrated | hand-written Godot theme | project-original |  |
| font:Inter-Bold | `assets/fonts/Inter-Bold.otf` | integrated | third-party font, unmodified | OFL-1.1 |  |
| font:Inter-Black | `assets/fonts/Inter-Black.otf` | integrated | third-party font, unmodified | OFL-1.1 |  |
| font:Inter-SemiBold | `assets/fonts/Inter-SemiBold.otf` | integrated | third-party font, unmodified | OFL-1.1 |  |
| font:license | `assets/fonts/OFL-Inter.txt` | integrated | license text shipped with the font | OFL-1.1 |  |
