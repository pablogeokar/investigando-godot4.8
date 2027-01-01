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

Em `CutscenePlayer`, selecione `intro_sequence`. A trilha `elapsed` sincroniza o elenco, as câmeras e os textos. A trilha `gate_angle` controla os portões. Para acrescentar som, crie trilhas de áudio nos marcadores de chuva, passos, rangido, queda e música. O jogo mantém a ambiência existente.

Ajuste as trajetórias em `scripts/cutscenes/intro_photography.gd` e os textos em `scripts/cutscenes/intro_overlay.gd`. A configuração atual de compatibilidade usa neblina por distância e halos. O renderizador Forward+ também ativa neblina volumétrica e profundidade de campo.
