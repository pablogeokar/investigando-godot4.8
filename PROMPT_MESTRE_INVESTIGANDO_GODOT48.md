# Prompt Mestre de Implementação — *Investigando* (Godot 4.8 / 3D)

> **Como usar este arquivo:** Este é o **prompt mestre** autocontido para instruir uma IA de código a arquitetar e implementar o jogo **"Investigando"** do zero na **Godot 4.8** (GDScript tipado + renderização 3D imersiva do tabuleiro). Para aprofundar módulos específicos sem estourar janela de contexto, combine-o com os prompts complementares salvos na raiz do projeto:
> - [`PROMPT_MAPA_3D_RENDER_INVESTIGANDO.md`](./PROMPT_MAPA_3D_RENDER_INVESTIGANDO.md) — Especificação exata da grade `28×28`, coordenadas 3D do tabuleiro, portas animáveis, *shaders*, câmeras, peões, armas e dados físicos.
> - [`PROMPT_PIPELINE_AMBIENTES_E_PERSONAGENS_3D.md`](./PROMPT_PIPELINE_AMBIENTES_E_PERSONAGENS_3D.md) — **Arquitetura em 2 camadas (tabuleiro leve + 11 cenas de ambiente separadas carregadas na abertura da porta)**, contrato `.glb`/`.gltf` do render externo e reaproveitamento dos 8 personagens 3D.
> - [`PROMPT_MOTOR_REGRAS_E_IA_GODOT48.md`](./PROMPT_MOTOR_REGRAS_E_IA_GODOT48.md) — Máquina de estados, BFS de movimento, casos de borda, bloco lógico, IA dedutiva e plano de testes.
> - [`PROMPT_UI_UX_AUDIO_GODOT48.md`](./PROMPT_UI_UX_AUDIO_GODOT48.md) — Telas, HUD, bloco de notas interativo, cortina de privacidade *pass-and-play*, áudio e *game feel*.
> - [`prompt_tabuleiro_investigando.md`](./prompt_tabuleiro_investigando.md) — Referência prévia de geração 2D conceitual do tabuleiro (não faz parte do código do jogo).

---

## PROMPT PARA A IA (COPIE A PARTIR DAQUI)

Você é um(a) engenheiro(a) sênior de jogos especialista em **Godot 4.8**, **GDScript estaticamente tipado**, **arquitetura modular orientada a sinais/Resources** e **renderização 3D estilizada de jogos de tabuleiro (maquete/diorama imersivo)**.

Sua missão é implementar o jogo digital **"Investigando"**, inspirado fielmente nas regras clássicas do **Detetive da Estrela** (edição de 27 cartas: 8 suspeitos, 8 armas, 11 locais), usando uma **arquitetura 3D modular em duas camadas**:
1. **Tabuleiro 3D externo leve (`board_world.tscn`):** corredores `28×28`, fachadas/maquetes dos 11 locais com **16 portas 3D animáveis**, bandeja do **Envelope Confidencial**, dados físicos 3D e os **8 personagens 3D modelados no render externo** (em escala de tabuleiro).
2. **11 Cenas 3D separadas de ambiente (`res://scenes/rooms/<room_id>.tscn`):** cada cômodo é modelado em uma cena própria de alto detalhe e **carregado assincronamente (`ResourceLoader.load_threaded_request`) durante a animação do personagem abrindo a porta** (e trocado diretamente nas passagens secretas!). Isso mantém o jogo leve, imersivo e fácil de produzir ambiente por ambiente.

Veja os detalhes completos dessa transição e do contrato `.glb`/`.gltf` em [`PROMPT_PIPELINE_AMBIENTES_E_PERSONAGENS_3D.md`](./PROMPT_PIPELINE_AMBIENTES_E_PERSONAGENS_3D.md).

---

### 1. Contexto Técnico e Configuração Existente (`project.godot`)

O projeto já existe na raiz com `config/features=PackedStringArray("4.8", "GL Compatibility")`, `config/name="Investigando"`, `3d/physics_engine="Jolt Physics"` e `renderer/rendering_method="gl_compatibility"`.

**Regras técnicas obrigatórias:**
1. **Engine:** **Godot 4.8** (não use APIs removidas do Godot 3 nem invente nós inexistentes).
2. **Linguagem:** GDScript 2.0 com **tipagem estática estrita** em variáveis, parâmetros e retornos (`var cells: Array[Vector2i] = []`, `func can_move() -> bool:`).
3. **Física 3D:** Aproveite **Jolt Physics** já habilitado no `project.godot` para a rolagem física real dos dados 3D (`RigidBody3D`) em bandeja/corredor.
4. **Renderizador (`GL Compatibility` vs `Forward+`):**
   - Mantenha compatibilidade limpa para rodar imediatamente no `gl_compatibility` já configurado.
   - Recomende e suporte opcionalmente um *preset* desktop `Forward+` (`forward_plus`) com `Glow`, `SSAO`, `SSR` e `SDFGI` leves (ver detalhes no prompt de render 3D).
   - **Nunca** dependa de recursos exclusivos de `Forward+` para que a lógica ou a legibilidade do tabuleiro funcionem (iluminação, setas de entrada, destaque de casas e passagens secretas devem funcionar em ambos os renderizadores).
5. **Idioma da UI e dos logs:** **Português do Brasil (PT-BR)**, respeitando exatamente a acentuação oficial das cartas. Identificadores de código, nós e arquivos `.gd`/`.tscn` em inglês (`snake_case` para arquivos/funções, `PascalCase` para classes/nós).

---

### 2. Inventário Exato de Assets Existentes (`res://assets/images/`)

Use **diretamente** as texturas reais do projeto para cartas, retratos, miniaturas de UI, *splash* e logo. Não invente nomes diferentes.

#### 2.1 Imagens Principais (`res://assets/images/`)
| Arquivo | Uso no Jogo |
|---|---|
| `res://assets/images/logo.png` | Logo principal no menu inicial e créditos. |
| `res://assets/images/splash.jpeg` | Fundo da tela de *splash* / carregamento. |
| `res://assets/images/arte_conceitual.jpeg` | Referência de estilo geral, *moodboard* de UI e paleta escura/dourada. |
| `res://assets/images/tabuleiro_conceitual.jpeg` | Referência de composição do tabuleiro (anel xadrez ao redor do Hall Central). |
| `res://assets/images/tabuleiro_conceitual2.jpg` | Referência principal de arquitetura, **11 locais**, **passagens secretas nas extremidades**, **bandeja "ENVELOPE CONFIDENCIAL"** e **grade clara de corredores**. |

> **⚠️ ATENÇÃO — Divergências nos Assets Conceituais (tratar explicitamente!):**
> 1. **`logo.png`, `splash.jpeg` e `arte_conceitual.jpeg`** trazem o subtítulo antigo *"UM CRIME. SEIS SUSPEITOS. UMA VERDADE."*, mas a pasta **`suspeitos/` possui 8 cartas reais** e **`armas/` possui 8 cartas reais** (edição completa de **27 cartas**). **A lógica do jogo DEVE usar os 8 suspeitos, 8 armas e 11 locais reais** (com suporte opcional a um modo clássico "6 Suspeitos" na tela de configuração, usando os 6 originais da arte conceitual).
> 2. **`tabuleiro_conceitual.jpeg` e `tabuleiro_conceitual2.jpg`** contêm pequenos erros de grafia gerados por IA (`"ADEOA"`, `"AREGA"`, `"JARDIM DE MIVERNO"`, `"ESCBITÓRIO"`) e apenas 4–6 medalhões de partida. **No tabuleiro 3D da Godot, todos os nomes, placas, 8 medalhões de partida e 16 setas direcionais devem ser renderizados nativamente via geometria/`Label3D`/`SubViewport`**, com grafia impecável.
> 3. Existem arquivos `.import` órfãos soltos em `res://assets/images/` (ex: `carta_castiçal.jpeg.import`, `tabuleiro_coneito.jpeg.import`). **Ignore-os** e aponte sempre para os subdiretórios corretos (`armas/`, `locais/`, `suspeitos/`).

#### 2.2 Os 8 Suspeitos (`res://assets/images/suspeitos/`)
| ID interno | Nome Exato | Arquivo | Cor do Peão | Spawn (`gx, gz`) |
|---|---|---|---|---|
| `srta_rosa` | **Srta. Rosa** | `carta_suspeito_srta_rosa.jpeg` | Vermelho Carmim (`#A62B35`) | `(8, 0)` |
| `coronel_brandao` | **Coronel Brandão** | `carta_suspeito_coronel_brandao.jpeg` | Verde-Oliva Militar (`#5D633A`) | `(19, 0)` |
| `dona_branca` | **Dona Branca** | `carta_suspeito_dona_branca.jpeg` | Marfim Pérola (`#EAE3D2`) | `(0, 6)` |
| `sr_marinho` | **Sr. Marinho** | `carta_suspeito_sr_marinho.jpeg` | Azul-Marinho (`#233754`) | `(27, 6)` |
| `madame_violeta` | **Madame Violeta** | `carta_suspeito_madame_violeta.jpeg` | Violeta Ameixa (`#5F346B`) | `(27, 12)` |
| `delegado_moura` | **Delegado Moura** | `carta_suspeito_delegado_moura.jpeg` | Cáqui/Âmbar Bege (`#B59461`) | `(18, 27)` |
| `professor_lima` | **Professor Lima** | `carta_suspeito_prof_lima.jpeg` | Marrom Tweed/Mustard (`#8B673D`) | `(9, 27)` |
| `dra_verde` | **Dra. Verde** | `carta_suspeito_dra_verde.jpeg` | Verde Esmeralda (`#1E6B52`) | `(0, 21)` |

#### 2.3 As 8 Armas (`res://assets/images/armas/`)
| ID interno | Nome Exato | Arquivo |
|---|---|---|
| `cachimbo` | **Cachimbo** | `carta_cachimbo.jpeg` |
| `castical` | **Castiçal** | `carta_castical.jpeg` |
| `chave_inglesa` | **Chave Inglesa** | `carta_chave_inglesa.jpeg` |
| `corda` | **Corda** | `carta_corda.jpeg` |
| `faca` | **Faca** | `carta_faca.jpeg` |
| `punhal` | **Punhal** | `carta_punhal.jpeg` |
| `revolver` | **Revólver** | `carta_revolver.jpeg` |
| `veneno` | **Veneno** | `carta_veneno.jpeg` |

*(Nota: o arquivo é `carta_revolver.jpeg` sem acento, mas na UI exiba `"Revólver"`.)*

#### 2.4 Os 11 Locais (`res://assets/images/locais/`)
| ID interno | Nome Exato | Arquivo | Entradas | Passagem Secreta |
|---|---|---|---|---|
| `jardim_de_inverno` | **Jardim de Inverno** | `carta_jardim_de_inverno.jpeg` | 1 | `⇄ escritorio` (Par **A — Âmbar**) |
| `salao_de_festas` | **Salão de Festas** | `carta_salao_de_festas.jpeg` | 2 | — |
| `sala_de_musica` | **Sala de Música** | `carta_sala_de_musica.jpeg` | 2 | — |
| `area_da_piscina` | **Área da Piscina** | `carta_area_piscina.jpeg` | 1 | `⇄ adega` (Par **B — Turquesa**) |
| `sala_de_jantar` | **Sala de Jantar** | `carta_sala_jantar.jpeg` | 2 | — |
| `adega` | **Adega** | `carta_adega.jpeg` | 1 | `⇄ area_da_piscina` (Par **B — Turquesa**) |
| `quarto_principal` | **Quarto Principal** | `carta_quarto_principal.jpeg` | 1 | — |
| `biblioteca` | **Biblioteca** | `carta_biblioteca.jpeg` | 2 | — |
| `escritorio` | **Escritório** | `carta_escritorio.jpeg` | 1 | `⇄ jardim_de_inverno` (Par **A — Âmbar**) |
| `cozinha` | **Cozinha** | `carta_cozinha.jpeg` | 1 | — |
| `hall_central` | **Hall Central** | `carta_hall_central.jpeg` | 2 | — |

---

### 3. Regras Completas do Jogo (Baseadas no *Detetive* da Estrela)

O motor de regras (`GameController` / `RulesEngine`) deve ser **puro, determinístico quando semeado (`RandomNumberGenerator`), e 100% desacoplado da renderização 3D e da UI**.

#### 3.1 Objetivo e Composição do Baralho (27 Cartas)
- Total: **27 cartas** divididas em 3 baralhos independentes: **8 Suspeitos**, **8 Armas** e **11 Locais**.
- **Envelope Confidencial (a Solução):** no início de toda partida, sorteie secretamente **1 carta de Suspeito + 1 de Arma + 1 de Local** e coloque-as trancadas no `ConfidentialEnvelope` (visível fisicamente como bandeja de veludo/latão na borda Sul da moldura 3D do tabuleiro).
- **Distribuição:** embaralhe as **24 cartas restantes** juntas e distribua em sentido horário, uma por uma, entre todos os jogadores ativos (`3` a `8` jogadores).
  - 3 jogadores: `8, 8, 8`
  - 4 jogadores: `6, 6, 6, 6`
  - 5 jogadores: `5, 5, 5, 5, 4`
  - 6 jogadores: `4, 4, 4, 4, 4, 4`
  - 7 jogadores: `4, 4, 4, 3, 3, 3, 3`
  - 8 jogadores: `3, 3, 3, 3, 3, 3, 3, 3`
  - *(Se o usuário quiser jogar sozinho, preencha os demais assentos com IAs — mínimo obrigatório: 3 participantes totais, padrão: 6.)*
- **Posicionamento inicial:**
  - Os **8 peões** (mesmo os não controlados por jogadores, para que possam ser convocados em palpites!) começam em seus **8 medalhões de partida** nas bordas dos corredores.
  - As **8 miniaturas de armas** começam distribuídas aleatoriamente em **8 locais distintos** (nenhuma repetida no setup inicial).
- **Bloco de Notas:** com `auto_mark_notepad` ativo, cada jogador inicia com as cartas da própria mão marcadas como `✓ TENHO`.

#### 3.2 Ordem de Jogo
- Antes do primeiro turno, todos os jogadores ativos rolam os dados para definir quem começa (maior soma inicia; empates re-rolam apenas entre os empatados). *Opção rápida na configuração: "Ordem clássica / Srta. Rosa começa".*
- A ordem segue sempre no **sentido horário** ao redor da mesa/lista de jogadores.

#### 3.3 Fluxo do Turno (Máquina de Estados)
Estados obrigatórios:
1. `SETUP` → Prepara envelope, baralho, spawns, armas e bloco.
2. `ROLL_FOR_ORDER` → Define ordem inicial.
3. `TURN_START` → Jogador ativo escolhe sua ação:
   - **Jogar dados** (padrão: `2d6` para ritmo ágil no tabuleiro `28×28`; opção configurável `1d6` clássico).
   - **Usar Passagem Secreta** (somente se **começou** o turno dentro de `Jardim de Inverno`, `Escritório`, `Área da Piscina` ou `Adega`). Consome o movimento inteiro e leva o peão diretamente ao local oposto, habilitando imediatamente um **Palpite**.
   - **Fazer Palpite no Local Atual** *(regra clássica de suspeito convocado)*: se o jogador foi **puxado** para este local pelo palpite de outro jogador desde o seu último turno, ele pode optar por ficar ali e palpitar sem rolar os dados.
   - **Fazer Acusação Final** (disponível uma única vez por jogador antes de ser eliminado).
4. `ROLLING_DICE` → Anima os dados físicos 3D (`Jolt Physics`) e congela o resultado.
5. `SELECTING_MOVE` → O motor calcula via **BFS** todas as casas alcançáveis (incluindo portas de entrada) com até `N` passos.
   - Destaca visualmente as casas válidas no tabuleiro 3D.
   - Clicar/tocar em uma casa move o peão ao longo do menor caminho válido passo a passo.
6. `MOVING_PAWN` → Animação de caminhada/salto suave ladrilho por ladrilho + SFX de passo por material de piso.
7. `SUGGESTION_PHASE` → Opcional (o jogador escolhe palpitar ou passar) **somente ao entrar em um local** (por porta ou passagem secreta) ou ao usar o direito de suspeito convocado.
   - O **Local** do palpite é **travado automaticamente** no local em que o jogador está.
   - O jogador escolhe **1 Suspeito** (entre os suspeitos do modo ativo) e **1 Arma** (entre as 8).
   - O peão do suspeito citado (se estiver em outro lugar) e a miniatura da arma citada são **transportados visualmente** para dentro do local do palpite.
   - *Regra de segurança:* **não** é possível palpitar sobre um local em que o peão não esteja.
8. `REFUTATION_CYCLE` → Percorre os demais jogadores **estritamente em sentido horário**, a partir do jogador imediatamente à esquerda de quem palpitou:
   - Cada jogador verifica se possui **ao menos 1** das 3 cartas citadas (`suspeito`, `arma`, `local`).
   - Se **não** possuir nenhuma: o jogo registra publicamente `"X não pôde contestar."` e passa ao próximo.
   - Se possuir **1 ou mais**: **deve** mostrar **exatamente 1** dessas cartas **em segredo** apenas para quem fez o palpite.
     - Se houver 2 ou 3 cartas compatíveis: humano escolhe qual mostrar; IA escolhe estrategicamente (preferindo carta que já mostrou antes para aquele mesmo jogador!).
     - Em modo local (*pass-and-play*): exibe uma **cortina de privacidade** ("Passe o dispositivo para [Nome] — Toque para revelar") antes e depois de exibir a carta.
   - **A contestação para imediatamente no primeiro jogador que mostrar uma carta.** Todos os demais sabem *quem* contestou, mas **não** qual carta foi mostrada.
   - Se **ninguém** contestar: todos os jogadores veem no registro público `"Ninguém contestou o palpite!"` (pista valiosíssima!).
9. `ACCUSATION_PHASE` → Jogador pode declarar **Acusação Final** no seu turno (mesmo fora de um local — regra clássica flexível; com opção configurável *"Exigir presença no Hall Central"*).
   - Jogador escolhe livremente **1 Suspeito + 1 Arma + 1 Local** (não precisa estar no local).
   - O sistema compara contra o `ConfidentialEnvelope`:
     - **Acertou os 3:** **VITÓRIA IMEDIATA!** Animação cinematográfica de abertura do Envelope Confidencial e reconstituição do crime.
     - **Errou 1 ou mais:** O jogador é **ELIMINADO** (não pode mais se mover, palpitar ou acusar). **Porém, ele permanece sentado na partida exclusivamente para contestar palpites futuros com suas cartas**, preservando a consistência lógica!
       - *Sigilo:* em partidas com 3+ jogadores, o jogador eliminado não revela a solução verdadeira aos outros (exibe aviso privado de erro e opcionalmente permite conferir o envelope em segredo, desativando apenas se estiver no mesmo dispositivo compartilhado ou via tela protegida).
     - Se **todos** os jogadores forem eliminados: fim de jogo com derrota geral e revelação dramática do Envelope Confidencial (*"O crime ficou sem solução."*).
10. `END_TURN` → Avança para o próximo jogador **não eliminado**. (Ignora eliminados no movimento, mas **nunca** os ignora no `REFUTATION_CYCLE`.)

#### 3.4 Regras Específicas de Movimentação e Tabuleiro
- **Apenas ortogonal:** cima, baixo, esquerda, direita (4 vizinhos). **Sem diagonais.**
- **Colisão de peões nos corredores:** um peão **não pode atravessar** nem **terminar o turno** em uma casa de corredor já ocupada por outro peão.
- **Portas oficiais:** só se entra ou sai de um local atravessando uma das **16 portas oficiais** (marcadas com soleira e seta direcional iluminada). Não é possível atravessar paredes.
- **Parada obrigatória ao entrar:** entrar em um local **encerra imediatamente** o restante dos passos do dado naquele turno (pontos sobrando são descartados).
- **Saída de um local:** no turno seguinte, cada saída conta 1 passo para a casa de corredor adjacente à porta (se não estiver ocupada por outro peão).
- **Múltiplos peões/armas dentro de um local:** peões e armas **podem** compartilhar o mesmo local sem bloqueio; cada sala possui **8 slots `Marker3D` para peões** e **8 slots `Marker3D` para armas** para nunca se sobreporem em 3D.
- **Bloqueio de porta:** se todas as portas de um local estiverem ocupadas por peões no corredor, o jogador **não** pode sair por porta naquele turno (pode usar passagem secreta se houver passagem no local, fazer acusação, ou encerrar o turno, respeitando as variantes ativas). Para minimizar travamentos, os 5 locais de maior fluxo (`Salão de Festas`, `Sala de Música`, `Sala de Jantar`, `Biblioteca`, `Hall Central`) têm **2 entradas**.
- **Proibição de reentrada imediata:** um jogador que saiu de um local **não** pode entrar novamente no mesmo local no **mesmo** turno.
- **Passar se não houver movimentos:** se o jogador estiver cercado por peões sem casas adjacentes livres nem passagem secreta, o sistema notifica `"Sem movimentos disponíveis"` e permite encerrar o turno ou acusar.

#### 3.5 Variantes Configuráveis na Tela de Nova Partida
- `dice_count`: `2` (padrão recomendado para `28×28`) ou `1` (clássico estrito).
- `use_eight_suspects`: `true` (padrão de 27 cartas) ou `false` (clássico, sem Delegado Moura e Madame Violeta). No clássico, use 6 peões, 3 a 6 participantes e 25 cartas. Distribua 22 após separar o envelope. A tabela da seção 3.1 vale para o modo completo.
- `allow_stay_if_summoned`: `true` (padrão: pode palpitar sem rolar se puxado ao local).
- `require_hall_for_accusation`: `false` (padrão: pode acusar de qualquer lugar) ou `true` (precisa estar no `Hall Central`).
- `auto_mark_notepad`: `true` (marca automaticamente cartas vistas e próprias) ou `false` (dedução manual pura).
- `prevent_repeat_suggestion`: `true` por padrão. Impede repetir a mesma combinação do último palpite do jogador.
- `rosa_starts`: `false` por padrão. Quando ativo, exige a Srta. Rosa entre os participantes e dispensa o sorteio inicial.
- `seed_value`: zero para sorteio aleatório ou inteiro positivo para reprodução de uma partida com as mesmas escolhas.
- `players`: lista de `PlayerSetup` com nome, suspeito exclusivo, indicador de IA e dificuldade (0 a 2).

---

### 4. Arquitetura de Código Recomendada (Godot 4.8)

Organize o projeto de forma limpa, modular e testável:

```text
res://
├── project.godot
├── assets/
│   ├── images/                     # JÁ EXISTE (armas, locais, suspeitos, logo, splash)
│   ├── audio/                      # SFX & ambiência (criar/integrar)
│   └── shaders/                    # Shaders de piso, água, passagem secreta, highlight
├── data/
│   ├── cards/                      # Resources .tres (8 suspeitos, 8 armas, 11 locais)
│   ├── board/
│   │   └── board_layout.json       # Fonte única de verdade da grade 28×28
│   └── themes/
│       └── investigando_theme.tres # Tema UI (nogueira, latão, pergaminho)
├── scripts/
│   ├── autoload/
│   │   ├── event_bus.gd            # Sinais globais desacoplados
│   │   ├── asset_registry.gd       # Carrega/indexa todas as cartas .tres e texturas
│   │   ├── audio_manager.gd        # Bus de SFX, ambiência e música adaptativa
│   │   └── scene_router.gd         # Transições entre Splash / Menu / Setup / Partida
│   ├── core/
│   │   ├── game_rules.gd           # Validações puras de movimento, palpite e acusação
│   │   ├── board_graph.gd          # Grade 28×28, BFS de caminhos, portas e passagens
│   │   ├── match_state.gd          # Estado serializável da partida (turnos, mãos, envelope)
│   │   ├── game_controller.gd      # Máquina de estados principal (Node desacoplado de 3D)
│   │   ├── deduction_notepad.gd    # Matriz lógica 27 × jogadores
│   │   └── ai_detective.gd         # IA por satisfação de restrições (Novato/Detetive/Mestre)
│   ├── board3d/
│   │   ├── board_builder_3d.gd     # Constrói o tabuleiro 3D leve a partir do board_layout.json
│   │   ├── room_exterior_3d.gd     # Fachada/maquete externa + porta 3D dobradiça + badges internos
│   │   ├── room_transition_manager.gd # Load assíncrono na animação de abertura da porta / passagem secreta
│   │   ├── room_scene_controller.gd   # Controla cada cena de ambiente (slots, câmeras, palpite ao vivo)
│   │   ├── camera_rig_3d.gd        # Câmera orbital, zoom, isométrica 45° e foco na porta
│   │   ├── pawn_3d.gd              # Wrapper dos 8 personagens .glb (escala tabuleiro ou sala 1:1)
│   │   ├── weapon_prop_3d.gd       # Wrapper das 8 armas .glb reutilizadas no tabuleiro e nas salas
│   │   ├── dice_tray_3d.gd         # Dados físicos RigidBody3D (Jolt) + snap determinístico
│   │   └── tile_highlighter_3d.gd  # MultiMeshInstance3D para casas válidas e rota BFS
│   └── ui/
│       ├── main_menu.gd
│       ├── match_setup.gd
│       ├── game_hud.gd
│       ├── notepad_panel.gd
│       ├── card_hand_fan.gd
│       ├── suggestion_modal.gd
│       ├── refutation_modal.gd
│       ├── privacy_curtain.gd
│       └── reveal_ending.gd
└── scenes/
    ├── main/ (splash.tscn, main_menu.tscn, match_setup.tscn, game_world.tscn)
    ├── characters/                 # Os 8 personagens 3D importados do render (.glb -> .tscn)
    ├── weapons/                    # As 8 armas 3D importadas do render (.glb -> .tscn)
    ├── rooms/                      # 11 cenas independentes + _room_placeholder.tscn
    ├── board3d/ (board_world.tscn, door_3d.tscn, dice_pair.tscn)
    └── ui/ (game_hud.tscn, notepad_panel.tscn, modals/*.tscn)
```

---

### 5. Roadmap de Implementação em Fases (Ordem Obrigatória)

1. **Fase 1 — Fundação & Dados:** Carregar os 27 recursos `CardData` e o mapa existente em `data/board/board_layout.json` conforme o [`PROMPT_MAPA_3D_RENDER_INVESTIGANDO.md`](./PROMPT_MAPA_3D_RENDER_INVESTIGANDO.md).
2. **Fase 2 — Motor de Regras & IA (Headless):** Implementar `BoardGraph` (BFS), `MatchState`, `GameController`, `DeductionNotepad` e `AIDetective`. Validar todas as regras com testes automatizados antes de acoplar visuais complexos.
3. **Fase 3 — Tabuleiro 3D Externo & Portas Animáveis:** Construir `BoardBuilder3D` com os corredores `28×28`, fachadas/maquetes leves dos 11 locais, **16 portas 3D com dobradiça**, bandeja do Envelope Confidencial, 8 medalhões de partida, *badges* de ocupação, os 8 personagens 3D importados (ou *placeholders* até os `.glb` chegarem) e `CameraRig3D` suave.
4. **Fase 4 — Streaming de Ambientes & Transição de Porta:** Implementar `RoomTransitionManager` (`load_threaded_request`), `RoomSceneController` padrão, `_room_placeholder.tscn` e a animação completa de **abrir a porta → carregar sala → entrar no ambiente → sair de volta ao tabuleiro** (e transição direta nas passagens secretas!). Depois, substituir cada *placeholder* pelas 11 cenas modeladas no render, uma por uma.
5. **Fase 5 — Dados Físicos 3D & Interface:** Implementar `DiceTray3D` (Jolt Physics), `TileHighlighter3D`, tema nogueira/latão/pergaminho, cartas reais `.jpeg`, bloco de notas, modais e cortina de privacidade *pass-and-play*.
6. **Fase 6 — Áudio, Atmosfera e Polimento:** Adicionar partículas (lareiras, poeira, brilho das portas e alçapões), SFX de passos por tipo de piso, maçaneta/range de porta, dados e trilha *noir*.

---

#### Contrato e verificação da Fase 1

- O autoload `AssetRegistry` publica `cards` por ID e `board` após validar os recursos. Use `get_deck(config.use_eight_suspects)` para obter uma lista independente. As cartas são compartilhadas e devem ser tratadas como somente leitura.
- `MatchConfig.validate(AssetRegistry.cards)` devolve texto vazio em caso de sucesso ou uma mensagem em português. O motor da Fase 2 deve validar antes de iniciar a partida.
- `BoardLayout` lê o JSON existente. `board.rooms` contém objetos `RoomData` por ID e `board.spawns` contém posições por suspeito. No modo clássico, use apenas as posições dos suspeitos ativos. As posições das armas são sorteadas na Fase 2.
- Cada par `[gx, gz]` corresponde a `Vector2i(gx, gz)`. Os limites do JSON são inclusivos. A porta fica dentro da sala e `outside = cell + normal` fica no corredor. Use `BoardLayout.grid_to_world` e `BoardLayout.world_to_grid` para conversão.
- Na raiz do projeto, execute com a Godot 4.8 disponível no PATH. A cena de teste é independente da futura cena principal.

```sh
godot --headless --editor --import
godot --headless tests/foundation.tscn
```

### 6. Critérios de Aceitação (Definition of Done)

- [x] Todos os **27 assets reais** carregam sem erros e com grafia/acentuação correta em PT-BR.
- [ ] É possível jogar uma partida completa **do início ao fim** em modo solo (1 humano + IAs) e local (*pass-and-play* de 3 a 8 humanos).
- [ ] Tabuleiro 3D exibe **todos os 11 locais** reconhecíveis em relação às cartas, **16 portas exatas**, **8 spawns balanceados** e **2 pares de passagens secretas** funcionais e visualmente óbvios.
- [ ] Nenhum peão atravessa paredes ou outros peões; entrar em sala para o movimento; palpitar move peão e arma para a sala; contestação respeita sigilo e ordem horária; jogador eliminado continua contestando.
- [ ] Acusação correta vence imediatamente com cena cinematográfica de abertura do Envelope Confidencial; acusação errada elimina corretamente.
- [ ] Projeto abre e executa limpo na **Godot 4.8** sem *warnings* críticos de tipagem ou *leaks* de sinal.
