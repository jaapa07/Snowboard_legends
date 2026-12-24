# IMPLEMENTATION_STATUS — Snowboard Legends 3D

Legenda: ✅ feito e verificado (evidência citada) · 🟡 implementado, verificação parcial · ❌ não feito / bloqueado

Relatórios: `docs/test_reports/suite_{unit,integration_1,integration_2,integration_3,e2e}.json` + `ai_v2_*.json` (595 verificações, 0 falhas em 24/12/2026),
`docs/test_reports/ai_<pista>.json` (100 corridas × 9 pistas), `docs/test_reports/benchmark_*.json`.
Capturas reais: `docs/screenshots/`.

## Revisão completa (v3)
Relatórios desta revisão: `docs/test_reports/`; capturas: `docs/screenshots/v3/`.
- ✅ **Pilotos novos (TripoSG)**: os 9 refeitos a partir de desenhos originais, com esqueleto, 27 clips, cerca de 10 mil triângulos e textura própria (rosto com nitidez 2,5× maior), retratos do menu e ícone do app tirados dos modelos — passo a passo em `tools/tripo/README.md`, licenças em `ASSET_LICENSES.md`; capturas `elenco.jpg`, `poses.jpg`, `menu_pilotos.jpg`, `web_corrida.jpg`.
- ✅ **Poderes refeitos** (`scripts/fx/power_fx.gd`, `assets/shaders/{fog_bank,snow_wave,whirl,shield,halo}.gdshader`): a Névoa cobria a tela inteira de quem a usava e a Onda tampava a pista; os brilhos eram cortados pela neve em linha reta. Agora a névoa se abre em volta da câmera, a onda é uma crista baixa em anel, o escudo é transparente no meio, a mina brilha em vermelho. 12 ícones desenhados (`tools/gen_power_icons.py`) — captura `poderes.jpg`, visualizador `tests/view_powers.tscn`.
- ✅ **HUD**: nomes dos adversários não se sobrepõem, aviso de poder abaixo do piloto, velocidade zerada no teleférico.
- ✅ **Câmera mais perto em velocidade**: a suavização ficava 2,4 m para trás do ponto pedido (`LAG_LEAD` em `scripts/camera/chase_camera.gd`); distância real de ~7,8 → ~6 m (a spec permite 5 a 8 m).
- ✅ **Testes**: 595 passaram, 0 falharam (unit 249, integração 180, e2e 130, IA 36 com 18 corridas nas 9 pistas).
- ✅ **Desempenho da versão publicada** (`tools/perf_web.js`, sem GPU real): Vale 6,5–7,7 ms de CPU por quadro (mediana), pior quadro no meio da corrida 29 ms (medido com os poderes novos); Festival 7,9–8,9 ms, pior 28 ms (medido antes deles); 0 efeitos compilados durante a corrida; 129–289 desenhos e 75–159 mil triângulos por quadro. ❌ FPS em iPhone real ainda não medido.
- ✅ **Pacote web** 50 → 60,8 MB (texturas dos pilotos, fotos das pistas, som de fundo) — conferir com `python3 -I tools/pck_sizes.py novo.pck [antigo.pck]`.
- ✅ **Fotos das pistas** de corridas reais, um piloto diferente em cada (`tools/gen_postcards.sh`).
- ✅ **Linux**: corrida completa a partir do ZIP em pasta limpa. 🟡 **Windows**: exportado, `.exe` não executado (sem Windows aqui).
- ✅ **Corrida mais viva**: turbo por manobra (em níveis), vácuo atrás de adversário, largada perfeita — unit: turbo; integração: slipstream and turbo start.
- ✅ **Pistas com vida**: público que reage, animais, faixas e placas (marcas fictícias), bandeirolas, balões, fogos, um marco próprio por pista, rocha nos barrancos, sombras longas gravadas (`scripts/race/track_life.gd`, `tools/blender/build_life.py`, `bake_shade.py`).
- ✅ **HUD do celular**: minimapa, moedas e velocidade de volta, botões com ícone e legenda, dicas sem cobrir as manobras.
- ✅ **Menus em cartões** com foto da pista, setas do teclado/controle alcançam todos os itens de todas as telas — e2e: menu flow. No formato do iPhone 13 cada botão de cada tela recebe um toque de teste — e2e: phone menus by tapping.
- ✅ **Resultados na própria pista**: pódio na chegada, ganhos somando linha a linha, missões avançando — unit: results add up; e2e: grand prix results flow.
- ✅ **Missões e nível de carreira** (`scripts/core/missions.gd`), aviso na corrida, no menu de pausa e nos resultados — unit: missions and ranks; integração: numbers for the missions. Pousos tortos dão pontos, mas não contam para as missões de "acerte manobras".
- ✅ **Tela de carregamento** com foto e dados da pista; menu de pausa novo.
- ✅ **Som da versão web**: estava totalmente muda desde a primeira publicação (medido na saída: −120 dB o tempo todo); agora −11 a −20 dB em corrida — `node tools/audio_level.js`. Memória de áudio decodificado em corrida: 385 → 55 MB na versão publicada (`node tools/audio_web.js`).
- ✅ **Som novo**: fundo próprio de cada pista (9), aviso de última descida e música 8 % mais rápida nela, público, aviso de missão — unit: sound. 🟡 Não avaliado de ouvido.
- ✅ Corrigido: ações de cartões de uma tela já fechada (erro encontrado pelo teste de toque).

## Revisão visual e de jogo (v2)
- ✅ Pilotos, árvores, casas, montanhas e neve refeitos; luz própria para o renderer web — `docs/screenshots/v2/` (`ms_phone_*` são da versão web em Chromium com perfil de iPhone 13).
- ✅ Contador de FPS e ajuste automático de resolução (`perf_guard.gd`) — unit: automatic quality. ❌ Ganho de FPS não medido em celular real.
- ✅ Pacote web `index.pck`: 67,6 → 50 MB.
- ✅ Equilíbrio (144 chegadas por medição, prancha igual, sem itens): diferença média entre o mais rápido e o mais lento 12,7 → 5,2 pontos percentuais — `tests/balance.tscn`. Margem de erro por piloto de cerca de ±2 pontos.
- ✅ IA após a mudança: 18 corridas, 9 pistas, 72/72 chegadas, 0 travamentos — `docs/test_reports/ai_v2_*.json`. (As 100 corridas × pista em `ai_<pista>.json` são anteriores a esta física.)
- 🟡 Câmera (pouso, curva, impulso), linhas de velocidade, agarradas de bico/cauda/method, spray lateral: implementados; sensação só pode ser julgada jogando.
- 🟡 Música com instrumentos gravados CC0: medida (volume, corte, loop), não avaliada de ouvido.

## Ambiente
- ✅ Godot 4.4.1-stable + templates (Windows/Linux x64); Blender 5.0.1 (`bpy`, Python 3.11 em `tools/blenv`); Pillow, NumPy, FFmpeg.
- ✅ Captura sem GPU: Forward+ via Mesa lavapipe + Xvfb (`CLAUDE.md`). Compatibility (o mesmo da versão web) agora tem luz própria e serve de evidência.
- ✅ Bloqueio encontrado na verificação inicial e corrigido: `boot.gd` tinha `_capture` duplicado (erro de parse; o jogo não iniciava).

## Assets (`ASSET_STATUS.md`, `assets.manifest.json` — 253 entradas, 0 missing/in_progress; `--check` bloqueia release)
- ✅ 9 pilotos rigados (8 + Kaito, original e secreto), 27 clips cada (validados no GLB pelo manifesto). ~10 mil triângulos cada.
- ✅ Clip `push` (remada com o pé de trás) por transferência de movimento de captura Mixamo ("Skateboarding"), espelhado para base goofy, aplicado aos 9 pilotos — `tools/blender/mixamo_retarget.py`; FBX original não versionado (termos da Adobe), fallback para o clip autoral sem ele. O clip "andando parado" foi testado para `glide` e descartado (< 3° de movimento).
- 🟡 Clips de captura Rokoko: `victory` (9 comemorações diferentes), `idle` (esperas variadas por piloto), `fall` + `recover` (queda presa à prancha e levantar; 2 variantes: Rokoko Falling e Mixamo Knocked Down/Getting Up), `hit` (Mixamo Jogging Stumble) — `mixamo_retarget.transfer_abs`; crédito à Rokoko em Opções → Créditos (termos do pacote não verificados: não há texto de licença no download).
- ✅ 12 pranchas, props/vegetação/teleférico, 12 itens (10 + cometa caçador + redemoinho), moeda, 2 estações, alvo de desafio.
- ✅ 9 pistas GLB + dados; checkpoints a cada 60 m (teste de conteúdo); descidas por pista (3–9).
- ✅ Retratos (9) e ícones de itens (12 + moeda + alvo) renderizados em Cycles (`tools/blender/render_rider.py`, `render_objects.py`).
- ✅ Mapas ilustrados a partir do render ortográfico real de cada pista + sobreposição de rota (`tools/blender/render_maps.py`, `tools/gen_maps.py`).
- ✅ Texturas PBR, sprites FX/UI, atlas+JSON, cadeados (`tools/gen_ui_icons.py`), fonte Inter (OFL-1.1).
- ✅ 37 SFX em camadas + 12 músicas arranjadas (intro/refrão/pausa; bateria, baixo, acordes, melodia; OGG estéreo, 42–90 s) — `tools/gen_audio.py --verify` (sem clipping, volume uniforme). Loops de vento/atrito importados sem compressão (antes repetiam só 0,4 s). ⚠ síntese procedural, sem vozes.
- ✅ Texturas fotográficas e céus HDRI CC0 (Poly Haven, ambientCG) — `tools/fetch_cc0.py`, origem e MD5 em `source_art/cc0/sources.json`, linhas em `ASSET_LICENSES.md`.
- ✅ `ASSET_LICENSES.md` (conteúdo original: licença pública ainda não escolhida pelo titular; terceiros: Inter OFL-1.1, Godot MIT).

## Gameplay (testes em `tests/run_all.gd`)
- ✅ Física arcade (24/29/35 m/s, salto carregado 4–8 m/s, coyote 100 ms, buffer 120 ms, pouso avaliado, queda 0,8–1,4 s) — unit: physics/speed/jump/tricks.
- ✅ Corrida com teleférico FIFO (1 cabine/1,2 s, viagem 3 s, invulnerável) — unit: lift FIFO; integração: corrida completa 5 descidas/4 pilotos.
  O cabo passa pelas torres com 9 m de folga sobre a pista (antes cortava a pista em Lago Cristal).
- ✅ Descidas por pista (Vale 5, Lago 4, Pico 4, Festival 5, Floresta 4, Estação 4, Tempestade 4, Cume 3, Parque 9): corridas de 3:04–3:54 com o vencedor de IA.
- ✅ Manobras, combos (teto 3×), repetição −30 %, moedas por manobra (5/100 pts, máx. 30), saldo máx. 200, estação 20 — unit: tricks/coins.
- ✅ Manobra-assinatura por piloto (Q, E, Shift no ar) — unit: sequência, queda se pousar antes, pontuação; a IA usa em saltos longos.
- ✅ 12 itens com efeitos, cooldown de dano 2 s, projéteis expiram em 4 s, telegraph — integração: cada item; unit: cooldown/escudo.
- ✅ Sorteio ponderado por posição e seed — unit: RNG.
- ✅ Reset fora da pista (2 s + penalidade) — integração; recuo para checkpoint com embalo antes de fendas (corrigido após falha em 41/100 corridas no Pico).
- ✅ Rotas alternativas: as duas rotas de cada bifurcação das 8 pistas são percorríveis e contam checkpoints — integração (32 verificações).
- ✅ IA: 100 corridas × 9 pistas (2 descidas, teleférico), **900/900 concluídas, 3600/3600 pilotos**, 0 checkpoints pulados, 0 NaN, sem piloto preso — `docs/test_reports/ai_*.json`.
  Correções feitas a partir da bateria: oscilação da direção (atraso de reação) e loop de reset na fenda.
- ✅ Assistência de IA ≤5 %, sob o teto físico, desligável — unit (antes era uma opção sem efeito).
- ✅ HUD (posição, descida x/N, tempo, velocidade, moedas, 2 slots, barra vertical de retratos a 10 Hz, minimapa, avisos) — capturas `docs/screenshots/tracks/`.
- ✅ Pausa (Esc/Start), retomar, reiniciar — e2e.
- ✅ Queda em buraco: reaparece 8 m após a fenda já rolando (≥10 m/s, 0,8 s), com flash e dica — integração `_i_pit_respawn`; IA 6×2 descidas nas 7 pistas com fenda: 168/168 concluíram, 0 checkpoints pulados.
- ✅ Poderes legíveis: projéteis maiores com halo aditivo (`scripts/fx/glow_halo.gd`), auras no piloto (ímã/turbo/acerto), faixas "Novo poder", "Atingido por X", "O escudo bloqueou" (`race_hud.gd`).

## Modos e progressão
- ✅ Grand Prix: 4 copas × 2 pistas, pontos 10/7/4/2, créditos 100/70/40/25 + bônus ≤50, medalhas, desbloqueios — unit + integração + e2e (corrida 1 → próxima → final da copa → ouro → desbloqueios → menu).
- ✅ Corrida rápida (pista, descidas padrão ou 1–9, dificuldade, itens).
- ✅ Contra o relógio com fantasma (amostras de transformação) e recordes por pista/prancha — integração.
- ✅ Trick Attack 2 min no Parque — integração. ✅ Desafios: slalom, pousos limpos, corrida das moedas, tiro ao alvo — integração.
- ✅ Garagem/loja: prévia 3D, comparação de atributos, confirmação, cobrança única, equipar, upgrades de prancha (3 níveis, teto ±12 %) — unit + e2e.
- ✅ Save com schema, migração, backup, exportar/importar validado — unit.
- ✅ Multiplayer local 2–4 em tela dividida (horizontal / grade), dispositivo por vaga, entrada com START, tags J1–J4 — integração + e2e + capturas `docs/screenshots/multiplayer/`.

## Front-end
- ✅ `main_menu.tscn`: título com pista 3D animada, modos, participantes (4 vagas), piloto com modelo giratório e animação de confirmação, prancha, pista com mapa, copa, desafios, garagem, perfil, opções (volumes, qualidade, idioma PT/EN, acessibilidade), remapeamento — capturas `docs/screenshots/menus/`.
- ✅ `results.tscn`: pódio 3D animado, tempos, pontos, créditos, medalhas, desbloqueios — captura `docs/screenshots/results.png`; e2e.
- ✅ Navegação completa por teclado e gamepad com foco visível — e2e. (Corrigido: o InputMap padrão não ligava D-pad/A/B aos `ui_*`.)

## Visual
- ✅ MSAA 4x + FXAA, filtro anisotrópico, SSAO (média+), SSIL (alta), sombras suaves 4096, neblina de vale, precipitação por clima, animação polida (crossfades, inclinação, squash no pouso), noite mais legível — capturas.

## Idioma
- ✅ Escolha de idioma na tela inicial (PT-BR / English): no primeiro uso o título mostra só os dois botões e escolher já entra no jogo no idioma; depois fica um seletor compacto (também em Opções). Colocações em inglês (1st/2nd/3rd), mensagens de save traduzidas — e2e `first launch shows the language picker`; capturas web em EN (título, menu, piloto, corrida).

## Web / celular
- ✅ Export Web (GitHub Pages, branch `gh-pages`, PWA), texturas ETC2, PCK ~50 MB; modo `perf_low` (escala de viewport, vegetação reduzida).
- ✅ Controles de toque em PT-BR com legendas, fundo escuro, anel dourado + nome do poder pronto, dicas nas 3 primeiras corridas — verificado em emulação iPhone 13 paisagem (Playwright). 🟡 Sem teste em aparelho físico.

## Desempenho no celular (iPhone 13) — medido com `tools/perf_web.js` (Chromium com perfil de iPhone 13, GPU por software; não é FPS de aparelho)
- ✅ Efeitos compilados durante a corrida: ~38 → 0 (Vale dos Pinheiros e Festival Boreal); tudo é preparado atrás da tela de carregamento (`scripts/race/warm_up.gd`).
- ✅ Desenhos por quadro (médias de 5 s): 230–590 → 130–260; triângulos 140–330 mil → 87–152 mil (sem pré-passada de profundidade, cenário fundido por célula, cabo do teleférico em uma malha, botões e minimapa em uma textura).
- ✅ CPU por quadro (mediana): 12–13 ms → ~7,5 ms; pior quadro no meio da corrida: 118 ms → 47 ms.
- ✅ Resolução da tela limitada a 2× (era 3×) e escala 3D de 0,6 → 0,8; se baixar a resolução não ajuda (Modo Pouca Energia limita a 30 FPS), a nitidez é devolvida — unit `automatic quality`.
- 🟡 FPS em iPhone real não medido (Opções → Mostrar FPS).
- ✅ Corrigido: modelos perdiam o deslocamento de origem (pórtico 9 m para o lado e 3 m enterrado; placas, bandeiras, lanternas, cercas, casas e torres enterradas; moedas deitadas; tronco em pé) — `bake_origins()` em `build_props.py`; captura `docs/screenshots/v2/origens_corrigidas.jpg`.
- ✅ Noite do Festival menos azul, clarão no impacto dos poderes, tela de carregamento com dicas (PT/EN).

## Entrega
- ✅ `tests/run_all.tscn` (unit/integration/e2e/ai), sai com código 1 em falha.
- ✅ `export_presets.cfg`; builds Windows x64 e Linux x64 em `builds/` + ZIPs com licenças e instruções (não versionados: o `.exe` tem 137 MB).
- 🟡 ZIP Linux testado em pasta limpa (corrida completa OK). ZIP Windows: PCK validado com o motor 4.4.1; **o `.exe` não foi executado** (sem Windows; Wine aborta neste container).
- 🟡 Benchmark real registrado (README), mas **só em render por software** (sem GPU): 1,1–5,3 FPS. FPS em hardware com GPU não medido.
- ✅ README com controles, testes, benchmark, build e limitações.

## Pendências explícitas
1. Medir FPS/frame time em PC com GPU (meta 60 FPS) e executar o `.exe` no Windows.
2. Balanceamento entre pilotos (velocidade alta vence mais nas corridas de IA).
3. Pilotos abaixo do orçamento indicativo de triângulos; áudio sem qualidade de estúdio.
4. Escolha da licença pública do conteúdo original (decisão do titular).
