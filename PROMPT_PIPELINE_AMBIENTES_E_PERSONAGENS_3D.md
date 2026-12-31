# Prompt de Pipeline 3D: Personagens e Cenas Modulares de Ambiente — *Investigando* (Godot 4.8)

> **Propósito:** Especificar a arquitetura de **carregamento sob demanda por ambiente** (*streaming* assíncrono durante a animação de abertura da porta) e o **contrato de importação do render externo (ex: Blender → `.glb`/`.gltf`)** para os **8 personagens**, as **8 armas** e os **11 ambientes 3D separados**.

---

## PROMPT PARA A IA / ARTISTA 3D (COPIE A PARTIR DAQUI)

O jogo **"Investigando"** na **Godot 4.8** utiliza uma **arquitetura 3D em duas camadas** para unir **imersão máxima**, **leveza de execução** e **produção incremental (ambiente por ambiente)**:

1. **Camada Externa — Tabuleiro 3D (`res://scenes/board3d/board_world.tscn`):**
   - Mantém sempre carregados os corredores `28 × 28`, a moldura de nogueira/latão, a bandeja `ENVELOPE CONFIDENCIAL`, os 8 medalhões de partida, as **16 portas 3D animáveis** (com dobradiça e maçaneta) e as **maquetes externas leves** dos 11 cômodos (fachadas + telhado/cobertura estilizada + placa com nome + *badges* dos suspeitos/armas presentes lá dentro).
   - **Não** carrega mobília pesada interna de nenhum cômodo ao mesmo tempo!
2. **Camada Interna — 11 Cenas Modulares de Ambiente (`res://scenes/rooms/<room_id>.tscn`):**
   - Cada local é uma **cena 3D independente e altamente detalhada**, carregada dinamicamente **somente quando o jogador abre a porta para entrar** (ou usa uma passagem secreta para saltar direto de uma cena de ambiente para outra!).
   - Permite modelar, iluminar, testar e otimizar **1 cômodo por vez** sem impactar o resto do jogo (enquanto um cômodo não tiver arte final, usa automaticamente um *greybox/placeholder*).

---

### 1. Contrato de Exportação (Render Externo / Blender → Godot 4.8)

Use **`.glb` (glTF 2.0 Binary)** com texturas embutidas (ou pasta `textures/` compartilhada em PBR) e siga estas regras rígidas:

| Parâmetro | Padrão Obrigatório |
|---|---|
| **Unidade de escala** | `1 unidade = 1,0 metro` (escala aplicada: `1, 1, 1`). |
| **Eixos** | `+Y` para cima, frente do modelo voltada para **`-Z`** (padrão Godot). |
| **Pivô dos personagens** | Exatamente entre os pés, em `(0, 0, 0)`. Altura realista: **`~1,70 m – 1,80 m`**. |
| **Pivô das armas** | No centro da base de apoio (ou ponto de pega em pedestal), em `(0, 0, 0)`. |
| **Pivô das portas** | No **eixo da dobradiça** (para rotacionar suavemente de `0°` a `±95°` via `Tween`!). |
| **Materiais PBR** | `BaseColor`, `Roughness`, `Metallic`, `NormalMap` (opcional `Emission`). Evite *shaders* proprietários do Blender que não exportam para glTF. |
| **Nomenclatura de nós** | Somente ASCII em `snake_case` ou `UPPER_SNAKE` (sem acentos nem espaços). |

#### Reaproveitamento Inteligente (Zero Modelagem Duplicada!)
Os **mesmos 8 arquivos `.glb` dos personagens** são empacotados em `res://scenes/characters/<suspect_id>.tscn` e usados em **dois contextos**:
- **No Tabuleiro 3D (`board_world.tscn`):** instanciados com escala de peão/miniatura (ex: `scale = 0.58` + base circular opcional de latão na cor do suspeito para destaque imediato à distância).
- **Dentro das Cenas de Ambiente (`rooms/<room_id>.tscn`):** instanciados em **escala real `1.0`** (ou escala de cena compatível), sem base de tabuleiro, posicionados nos `Marker3D` internos!

O mesmo vale para as **8 armas** em `res://scenes/weapons/<weapon_id>.tscn` (`scale` reduzida/pedestal no tabuleiro; escala real sobre mesas/suportes/chão dentro dos ambientes).

---

### Integração do tabuleiro e dos ambientes (Fase 4)

Abra [Personagens.blend](tools/blender/Personagens.blend) no Blender 5.3 para editar os oito suspeitos, com texturas e animações incorporadas. O Godot usa os GLB exportados em `assets/models/characters/`. Ao editar manualmente o arquivo Blender, exporte os modelos alterados e versione o `.blend` junto com os GLB. O gerador `suspects.py` recria os GLB a partir do código e pode sobrescrever ajustes manuais.

As oito cenas em `scenes/characters/` instanciam os modelos de `assets/models/characters/`. O gerador `tools/blender/suspects.py` usa [fotos_3x4.jpeg](assets/images/suspeitos/fotos_3x4.jpeg) para criar uma textura de 512 × 512 por rosto. Em `suspect_faces.py`, os pontos de referência e as medidas de cada cabeça seguem a ordem dos retratos na imagem. O módulo `suspect_hair.py` modela os penteados, o chapéu e a tiara e gera a textura dos fios. O módulo `suspect_fabrics.py` gera as tramas dos tecidos e `suspect_tailoring.py` acrescenta as costuras, as insígnias e os adornos. Mantenha o material `_portrait` restrito à cabeça para que as roupas e os objetos usem suas cores e texturas próprias.

Para regenerar os GLB, execute `blender -b --factory-startup --python-exit-code 1 -P tools/blender/suspects.py` na raiz com Blender 5.3. Acrescente `-- --save-blend` apenas se também quiser substituir o arquivo editável. Depois execute `godot --headless --editor --import`. Mantenha os arquivos `.glb.import` para preservar as texturas embutidas e a pose de repouso. O `Pawn3D` aplica a escala de tabuleiro, cria a base e procura os clipes no `AnimationPlayer`. A posição lógica do peão dentro de uma sala é representada por um pino na placa.

Para verificar a modelagem após a exportação, execute `blender -b --factory-startup --python-exit-code 1 -P tools/blender/check_deformation.py`. O teste reimporta os oito GLB, confere a continuidade entre o tronco e os antebraços, verifica os pesos dos dedos e mede o estiramento da malha em 13 instantes de cada uma das sete animações. Revise também as poses no Godot para conferir o contato entre mãos e acessórios.

`BoardWorld` recebe o caminho de `GameController`. O último ponto de uma entrada é a célula interna da porta. Após a caminhada até a casa externa, `door_approached(room_id, door)` sinaliza o início da abertura. Nesse momento o carregamento em segundo plano já foi solicitado. Aguarde o término da animação e o estado `THREAD_LOAD_LOADED` antes de obter o recurso. Aguarde `presentation_finished` antes do próximo comando de jogo.

As 11 cenas herdam de `_room_base.tscn`. O controlador `RoomSceneController` usa `RoomArchitecture` e `RoomFurnishings` para gerar a geometria em execução. As oito armas em `scenes/weapons/` também usam modelos nativos provisórios. Para instalar arte externa, preserve a raiz, o ID, os marcadores, as câmeras e as dobradiças. Defina `procedural = false` quando a nova cena contiver sua própria geometria e iluminação. Os modelos definitivos continuam seguindo o contrato de exportação abaixo.

O `RoomTransitionManager` resolve os caminhos por ID e permite substituições via `scene_paths`. Um arquivo ausente, uma falha de carregamento, um pedido inválido, uma espera superior a 15 segundos ou uma hierarquia incompatível aciona `_room_placeholder.tscn`. O substituto conserva o ID, a carta, os ocupantes e qualquer passagem definida no mapa. A sala anterior sai de `ActiveRoomContainer` antes da nova instância. A iluminação e a câmera do tabuleiro voltam ao sair. Os ambientes usam `Camera3D.environment` para evitar conflitos entre dois `WorldEnvironment` no mesmo viewport.

Em visita livre, apenas a apresentação muda. Durante uma partida, o motor atualiza o estado antes de emitir o movimento. Ao apresentar uma convocação, mantenha os ocupantes nos marcadores já atribuídos e use os próximos livres. A interface recebe apenas o anúncio público do palpite. Para verificar o fluxo, execute `tests/rooms.tscn` ou `./tests/run_all.sh`.

### 2. Especificação dos 8 Personagens 3D (`res://scenes/characters/`)

Cada cena `res://scenes/characters/<suspect_id>.tscn` deve conter:
- `Skeleton3D` + `MeshInstance3D` (baseado fielmente na carta correspondente em `res://assets/images/suspeitos/`).
- `AnimationPlayer` com os nomes exatos de clipes abaixo (fazer *fallback* elegante se algum opcional faltar ainda durante o protótipo):

| Clipe (`AnimationPlayer`) | Loop | Uso |
|---|---|---|
| `Idle` | Sim | Respiração/postura discreta no tabuleiro e dentro do ambiente. |
| `Walk` | Sim | Caminhada ladrilho por ladrilho nos corredores (e entrada no ambiente). |
| `OpenDoor` | Não | Estende a mão/empurra a porta ao entrar em um ambiente (`~0.8–1.2 s`). |
| `Suggest` | Não | Gesto de apontar/investigar ao anunciar um palpite dentro da sala. |
| `React` | Não | Gesto sutil ao contestar ou receber uma pista. |
| `Eliminated` | Não | Postura cabisbaixa ao errar uma acusação. |
| `Celebrate` | Sim | Vitória ao acertar o Envelope Confidencial. |

- **Arquivos esperados:** `srta_rosa.tscn`, `coronel_brandao.tscn`, `dona_branca.tscn`, `sr_marinho.tscn`, `madame_violeta.tscn`, `delegado_moura.tscn`, `professor_lima.tscn`, `dra_verde.tscn`.

---

### 3. Contrato Obrigatório de Cada Cena de Ambiente (`res://scenes/rooms/<room_id>.tscn`)

**Toda** cena de ambiente — seja *greybox* inicial ou render final detalhado — deve herdar/anexar o script **`room_scene_controller.gd`** e expor esta hierarquia mínima de nós (que pode ser exportada direto como *Empties* do Blender!):

```text
RoomRoot (Node3D + room_scene_controller.gd)
├── Geometry/                  # Paredes, piso, teto (interno fechado!), móveis e props
├── Lighting/                  # WorldEnvironment local opcional + luzes quentes/frias
├── DoorExit/                  # Porta 3D interna de saída + HingePivot + SFX trigger
│   └── HingePivot (Node3D)    # Rotaciona Y em -90°..+90° na abertura/fechamento
├── SecretHatch/               # (Apenas nos quatro locais com secret_passage) Alçapão/passagem secreta clicável
│   └── HingePivot (Node3D)
├── Cameras/
│   ├── CAM_ENTRY (Camera3D)      # Enquadramento dramático logo ao entrar pela porta
│   ├── CAM_OVERVIEW (Camera3D)   # Câmera principal estável de investigação dentro da sala
│   └── CAM_SUGGESTION (Camera3D) # Enquadramento destacando suspeito + arma do palpite
├── CharacterSlots/
│   ├── SLOT_CHAR_01 (Marker3D)   # 8 posições seguras, orientadas para o centro da cena
│   ├── ...
│   └── SLOT_CHAR_08 (Marker3D)
└── WeaponSlots/
    ├── SLOT_WEAPON_01 (Marker3D) # 8 apoios visíveis (mesas, aparadores, chão livre)
    ├── ...
    └── SLOT_WEAPON_08 (Marker3D)
```

> **Dica de Ouro para o Artista:** Exportar os `Marker3D` (`SLOT_CHAR_01..08`, `SLOT_WEAPON_01..08`, `CAM_*`) diretamente como *Empties* no Blender garante que a IA na Godot não precise adivinhar posições onde móveis ficam!

#### Checklist das 11 Cenas Modulares (Produção Ambiente por Ambiente)
1. `res://scenes/rooms/jardim_de_inverno.tscn` *(+ `SecretHatch` Âmbar ⇄ `escritorio`)*
2. `res://scenes/rooms/salao_de_festas.tscn`
3. `res://scenes/rooms/sala_de_musica.tscn`
4. `res://scenes/rooms/area_da_piscina.tscn` *(+ `SecretHatch` Turquesa ⇄ `adega`)*
5. `res://scenes/rooms/sala_de_jantar.tscn`
6. `res://scenes/rooms/adega.tscn` *(+ `SecretHatch` Turquesa ⇄ `area_da_piscina`)*
7. `res://scenes/rooms/quarto_principal.tscn`
8. `res://scenes/rooms/biblioteca.tscn`
9. `res://scenes/rooms/escritorio.tscn` *(+ `SecretHatch` Âmbar ⇄ `jardim_de_inverno`)*
10. `res://scenes/rooms/cozinha.tscn`
11. `res://scenes/rooms/hall_central.tscn`

*(O `RoomTransitionManager` deve sempre verificar `ResourceLoader.exists(path)`: se o `.tscn` definitivo ainda não existir, instancie automaticamente `res://scenes/rooms/_room_placeholder.tscn` com a carta do local exibida na parede + placa com o nome — permitindo testar o jogo completo desde o dia 1!)*

---

### 4. Fluxo Exato da Transição de Abertura de Porta (Carregamento Assíncrono!)

Implemente um gerenciador dedicado **`RoomTransitionManager` (`res://scripts/board3d/room_transition_manager.gd`)** que coordena:

#### A. Entrada no Ambiente (Tabuleiro → Sala Interna)
1. **Movimento até a porta:** o personagem no tabuleiro caminha até a célula `outside` da porta oficial (`Walk`).
2. **Início do carregamento em *background* (sem congelar a tela!):**
   ```gdscript
   var path: String = "res://scenes/rooms/%s.tscn" % room_id
   ResourceLoader.load_threaded_request(path, "PackedScene")
   ```
3. **Animação simultânea de abertura da porta (~0.9 s – 1.3 s):**
   - Câmera do tabuleiro aproxima suavemente atrás/ao lado do personagem diante da porta.
   - Personagem toca `OpenDoor` (enquanto a maçaneta gira e o SFX de madeira/trinco toca).
   - `HingePivot` da porta 3D externa abre `90°`, revelando um **brilho acolhedor ou azulado** (cor característica da sala!) e disparando um *cross-fade* suave / *light bloom* controlado na tela.
4. **Espera segura (somente se ainda carregando):**
   - Checa `ResourceLoader.load_threaded_get_status(path)` a cada frame.
   - Se demorar mais que a animação da porta, mantém a fresta iluminada aberta com um ícone sutil de lupa girando (zero congelamento!).
5. **Troca instantânea e leve de cena (sem descarregar o tabuleiro!):**
   - `var packed: PackedScene = ResourceLoader.load_threaded_get(path)`
   - Instancia em `ActiveRoomContainer` (nó irmão de `BoardRoot`).
   - Desativa visibilidade/processo visual do tabuleiro (`board_root.visible = false`), **mantendo todo o estado lógico e posições intactas** na memória!
   - Ativa o ambiente local da câmera e `CAM_ENTRY` da sala carregada.
   - Popula os `SLOT_CHAR_*` com os personagens atualmente dentro daquele cômodo e os `SLOT_WEAPON_*` com as armas atualmente ali.
6. **Entrada cinematográfica na sala:**
   - *Fade-in* suave revelando o interior 3D + movimento curto de câmera de `CAM_ENTRY` → `CAM_OVERVIEW` + personagem recém-chegado dá 2 passos para dentro e para em `Idle`.
   - Abre automaticamente o controle de **Palpite** / inspeção do ambiente!

#### B. Uso de Passagem Secreta (Sala Interna A → Sala Interna B)
1. Dentro de uma sala com passagem definida no JSON (ou diretamente pelo tabuleiro se preferir atalho), o jogador clica no **`SecretHatch`**.
2. Dispara `ResourceLoader.load_threaded_request(target_room_scene_path)`.
3. Animação do alçapão/passagem abrindo + som de pedra/túnel + *fade* colorido (Âmbar ou Turquesa).
4. Libera a sala anterior (`queue_free()`) e instancia diretamente a **nova sala de destino**, sem precisar voltar ao tabuleiro no meio!

#### C. Saída do Ambiente (Sala Interna → Tabuleiro 3D)
1. No próximo turno do jogador, após confirmar a saída e o caminho pelo motor (ou ao encerrar a visualização da sala no fim do palpite para passar a vez a outro jogador que está lá fora):
2. Animação curta na porta interna / *fade* rápido.
3. Reativa `board_root.visible = true` e a `Camera3D` do tabuleiro (posicionada no peão ou no próximo jogador!).
4. Libera a cena interna com `active_room.queue_free()` — ou opcionalmente mantém **apenas 1 cena** em cache *LRU* caso seja comum voltar logo em seguida.

---

### 5. Sincronização de Palpites e Presença Dentro do Ambiente

- **Quando o jogador A faz um palpite `(Suspeito B, Arma W, Sala R)` estando dentro da cena `R`:**
  - O `RoomSceneController` da sala `R` anima **a porta interna abrindo** (ou *fade* rápido) e **instancia/posiciona imediatamente o personagem `B` e a arma `W`** nos próximos slots livres (`SLOT_CHAR_*`, `SLOT_WEAPON_*`), enquadrando `CAM_SUGGESTION` neles!
  - Quando a sala for descarregada, o `MatchState` já guarda oficialmente que `B` e `W` estão em `R`, então na próxima vez que qualquer jogador entrar em `R`, ambos estarão lá!
- **No Tabuleiro 3D (quando ninguém está dentro da cena interna):**
  - A maquete externa de cada um dos 11 cômodos exibe discretos **retratos circulares flutuantes / pinos coloridos** acima do telhado indicando quem está dentro daquela sala (e contagem de armas), para que o tabuleiro continue 100% legível taticamente!

---

### 6. Orçamento de Memória e Performance (Godot 4.8)

- **No máximo 1 cena interna ativa por vez** (+ tabuleiro externo oculto quando dentro da sala → GPU só renderiza 1 cena por frame!).
- **Texturas comprimidas** (VRAM-friendly: `Basis Universal` / `VRAM Compressed` em `import`), resoluções recomendadas `1024×1024` para props e `2048×2048` apenas para piso/paredes principais da sala.
- **Sombra limpa em `GL Compatibility`:** 1 `DirectionalLight3D` (quando houver janela/exterior) + até 4–6 luzes pontuais principais com sombra suave dentro de cada sala; demais arandelas/velas com luz sem sombra + *emission*.
- **Carregamento seguro:** sempre checar `THREAD_LOAD_FAILED` e `THREAD_LOAD_INVALID_RESOURCE`, fazendo *fallback* limpo para `_room_placeholder.tscn` sem nunca travar a partida!
