# Introdução em tempo real

Abra `intro_cutscene.tscn` no Godot 4.8 e use F6 para assistir às quatro tomadas. A cena termina em `menu_start.tscn`. Para trocar o destino ao executar isoladamente, edite `next_scene_path` no inspetor. No jogo, `InvestigationApp` conecta `cutscene_finished` e reaproveita o tabuleiro e a sessão. Esc, Espaço e o botão **Pular** interrompem a animação e iniciam a saída de 0,4 s.

## Substituição dos modelos

Os arquivos ficam em `res://assets/models/intro/`. Mantenha as unidades em metros, o piso em Y = 0 e o movimento da raiz no espaço da garagem. Inclua a pele, as texturas e um AnimationPlayer importado com o clipe indicado. Cada clipe começa no tempo local zero.

| Arquivo GLB | Clipe | Entrada no jogo |
| --- | --- | --- |
| `garagem_mansao.glb` | Cenário estático com dobradiças em `Portao_D` e `Portao_E` | 0 s |
| `sr_rico.glb`, `assassino_anonimo.glb` | `perseguicao_arrasto` | 0 s, corte no quadro 301 do Blender |
| `madame_violeta.glb`, `delegado_moura.glb`, `dra_verde.glb`, `sr_marinho.glb` | `cerco` | 21 s |
| `coronel_brandao.glb`, `dona_branca.glb`, `professor_lima.glb`, `srta_rosa.glb` | `cerco` | 21 s |

Com um modelo ou clipe ausente, a cena usa uma representação provisória. A suíte de regressão exige os onze modelos finais.

## Reexportação pelo Blender

Na raiz do projeto, execute com o Blender 5.3 no PATH. Os comandos atualizam os GLBs sem salvar alterações no arquivo de origem. Depois, deixe o Godot reimportar os arquivos.

```sh
blender -b tools/blender/Investigando_Intro.blend --python-exit-code 1 -P tools/blender/export_intro_garage.py
blender -b tools/blender/Investigando_Intro.blend --python-exit-code 1 -P tools/blender/export_intro_actors.py
```

Os quadros 1 a 630 contêm a perseguição e o arrasto. A função `wide_cast` reposiciona os suspeitos para o arco de câmera da Godot nos quadros 631 a 960, preservando as reações individuais.

## Direção e som

Em `CutscenePlayer`, selecione `intro_sequence`. A trilha `elapsed` sincroniza o elenco, as câmeras e os textos. A trilha `gate_angle` controla os portões. Os marcadores **Som** indicam os contatos e os movimentos importantes para ajustar as sete trilhas de áudio. Os arquivos em `res://assets/audio/intro/` tocam uma vez.

As duas primeiras câmeras usam os enquadramentos de `data/cutscenes/intro_camera.json`. Os intervalos estão em quadros do Blender a 30 fps, contando a partir de 1. Cada par de posições usa metros em relação à projeção do quadril do Sr. Rico no chão, com Z para cima. O campo de visão horizontal está em graus. A câmera do Godot lê esses dados diretamente. No Blender, `intro.py` usa os mesmos dados ao criar as câmeras.

Conserve as expressões `Pavor`, `Folego` e `Olhos_fechados` no GLB do Sr. Rico. No quadro 301, as duas primeiras cessam e as pálpebras fecham. Para revisar a atuação, abra `Investigando_Intro.blend` nos quadros 71 (tropeço), 120 (olhar para trás), 298 (ombro), 440 (rosto no arrasto) e 508 (repouso).

| Trilha | Canal | Início dos clipes | Referência na cena |
| --- | --- | --- | --- |
| Musica | Music | 0 s | Suspense durante os 40 s da abertura |
| Chuva | Ambience | 0 s | Chuva no pátio, abafada no corte para a garagem aos 10 s |
| Folego | SFX | 0 s | Respiração ofegante do Sr. Rico até o corte aos 10 s |
| Passos | SFX | 0, 10 e 21,4 s | Perseguição, recuo e fuga, chegada dos oito suspeitos |
| Portoes | SFX | 0,2, 16,33 e 25,54 s | Rangidos da entrada, da saída e do retorno dos portões |
| Arrasto | SFX | 10 s | Atrito do corpo do Sr. Rico com o piso, acompanhando os puxões |
| Queda | SFX | 15,79 s | Soltura aos 15,93 s e impacto principal aos 16,467 s |

A música original e os novos efeitos foram criados com Sound. A mixagem também usa a chuva, a dobradiça e os passos em pedra e mármore do jogo. Os 160 contatos dos pés foram distribuídos em três clipes estéreo com direção e nível relativos à câmera. Se mudar o ritmo da caminhada ou inverter uma tomada, revise o clipe de passos correspondente.

O jogo prepara o primeiro enquadramento com a tela escura antes de iniciar o áudio. Durante a introdução, o `AudioManager` silencia a música e o ambiente do menu, preservando os volumes escolhidos pelo jogador. Ao pular, a imagem e o áudio desaparecem juntos em 0,4 s. O menu ou a partida volta a controlar o som ao sair da cena.

Ajuste as trajetórias em `scripts/cutscenes/intro_photography.gd` e os textos em `scripts/cutscenes/intro_overlay.gd`. A configuração atual de compatibilidade usa neblina por distância e halos. O renderizador Forward+ também ativa neblina volumétrica e profundidade de campo.
