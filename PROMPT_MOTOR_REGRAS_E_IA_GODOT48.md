# Prompt do Motor de Regras, Estado e IA Dedutiva — *Investigando* (Godot 4.8)

> **Propósito:** Prompt focado exclusivamente no **núcleo lógico desacoplado (*headless*)** do jogo **"Investigando"**: contratos GDScript tipados, máquina de estados completa, `BoardGraph` (BFS com regras oficiais), matriz de dedução, IA inteligente (3 níveis) e suíte de testes unitários para garantir zero *bugs* nas regras do *Detetive (Estrela)*.

---

## PROMPT PARA A IA DE LÓGICA / MOTOR DO JOGO (COPIE A PARTIR DAQUI)

Implemente o motor lógico de regras e a IA dedutiva de **"Investigando"** na **Godot 4.8** usando **GDScript estaticamente tipado**, totalmente **desacoplado** da cena 3D e da interface (nenhum script em `res://scripts/core/` pode depender de `Camera3D`, `Control`, `MeshInstance3D` ou `Input`).

A comunicação com o mundo 3D e com a UI ocorre **exclusivamente** via chamadas de comando ao `GameController` e sinais emitidos pelo `EventBus` (ou sinais próprios do controlador).

---

### 1. Recursos e Estruturas de Dados (`res://scripts/core/` e `data/`)

Defina `Resource`s / classes tipadas:

- **`CardData`** (`class_name CardData extends Resource`):
  - `enum Category { SUSPECT, WEAPON, ROOM }`
  - `id: StringName`
  - `display_name: String`
  - `category: Category`
  - `texture: Texture2D` (apontando para `res://assets/images/{suspeitos,armas,locais}/...`)
  - `accent_color: Color`
  - `classic_six: bool` (`false` apenas para `delegado_moura` e `madame_violeta`)

- **`MatchConfig`** (`class_name MatchConfig extends Resource`):
  - `dice_count: int = 2` (`1` ou `2`)
  - `use_eight_suspects: bool = true` (`false` → modo clássico 6 suspeitos / 25 cartas)
  - `allow_stay_if_summoned: bool = true`
  - `require_hall_for_accusation: bool = false`
  - `auto_mark_notepad: bool = true`
  - `prevent_repeat_suggestion: bool = true`
  - `rosa_starts: bool = false`
  - `seed_value: int = 0` (`0` = semente aleatória real; `> 0` = reproduzível para testes!)
  - `players: Array[PlayerSetup]` (de 3 a 8 no completo ou 3 a 6 no clássico: `name`, `suspect_id`, `is_ai`, `ai_difficulty`)

- **`PlayerState`** (`class_name PlayerState extends Resource`):
  - `index: int` (ordem na mesa)
  - `name: String`
  - `suspect_id: StringName`
  - `is_ai: bool`, `ai_difficulty: int` (`0=Novato, 1=Detetive, 2=Mestre`)
  - `hand: Array[StringName]` (IDs das cartas privadas)
  - `eliminated: bool = false`
  - `was_summoned_to_room: StringName = &""` (preenchido se outro jogador puxou este peão via palpite; limpo ao encerrar o próximo turno!)
  - `last_room_left_this_turn: StringName = &""` (evita reentrada imediata)
  - `last_suggestion_key: String = ""` (opcional se `prevent_repeat_suggestion == true`)
  - `notepad: DeductionNotepad`

- **`SuggestionRecord`** (`class_name SuggestionRecord extends Resource`):
  - `turn_number: int`
  - `suggester_index: int`
  - `suspect_id: StringName`
  - `weapon_id: StringName`
  - `room_id: StringName`
  - `refuter_index: int` (`-1` se ninguém contestou!)
  - `passed_player_indices: Array[int]` (todos que confirmaram **não** ter nenhuma das 3 cartas)
  - `shown_card_id: StringName` (**somente** preenchido/entregue ao `suggester_index` e ao `refuter_index` — nunca broadcast público!)

---

### 2. Grafo do Tabuleiro e BFS (`board_graph.gd`)

Usa `AssetRegistry.board`, carregado de `res://data/board/board_layout.json` (especificado em [`PROMPT_MAPA_3D_RENDER_INVESTIGANDO.md`](./PROMPT_MAPA_3D_RENDER_INVESTIGANDO.md)) e expõe:

- `is_walkable_corridor(cell: Vector2i) -> bool`
- `get_room_at(cell: Vector2i) -> StringName` (`&""` se corredor)
- `get_door_entries(room_id: StringName) -> Array[Dictionary]` (`{ "cell": Vector2i, "outside": Vector2i, "normal": Vector2i }`)
- `get_secret_target(room_id: StringName) -> StringName` (`&""` se o local não tiver passagem)
- `compute_reachable_targets(start_room: StringName, start_cell: Vector2i, steps: int, occupied_corridor_cells: Dictionary, forbidden_reenter_room: StringName) -> Dictionary`:
  - Retorna:
    - `"corridor_paths": Dictionary` (`Vector2i -> Array[Vector2i]` com menor caminho ortogonal de comprimento `≤ steps`)
    - `"room_entries": Dictionary` (`room_id -> Array[Vector2i]` com menor caminho até cada porta acessível de custo `≤ steps`, pois entrar no cômodo encerra imediatamente o movimento!)
- **Regras estritas do BFS:**
  1. Se o peão **está dentro de um local** (`start_room != &""`): a fila BFS começa simultaneamente a partir de todas as células `outside` de suas portas que **não** estejam em `occupied_corridor_cells`, já com custo `1`! (Se todas estiverem bloqueadas, nenhum caminho de saída é retornado.)
  2. Se o peão **está no corredor**: começa em `start_cell` com custo `0`.
  3. Expansão: apenas os 4 vizinhos ortogonais `(±1, 0)` e `(0, ±1)`.
  4. **Nunca** atravessa `occupied_corridor_cells` (não pula nem para sobre outro peão).
  5. Ao alcançar uma célula `outside` de uma porta de `room_id != forbidden_reenter_room` com `custo + 1 <= steps`, registra `room_id` como destino alcançável e **não** expande para dentro/através do cômodo.
  6. **Um mesmo cômodo** pode ser alcançado por portas diferentes; guarde o caminho de menor custo.
- `get_door_blocked_status(room_id: StringName, occupied_cells: Dictionary) -> bool` (útil para avisos na UI!).

---

### 3. Máquina de Estados e Contratos do `GameController`

Estados (`enum TurnPhase`):
```gdscript
enum TurnPhase {
    IDLE,
    SETUP,
    ROLL_FOR_ORDER,
    TURN_START,
    ROLLING_DICE,
    SELECTING_MOVE,
    MOVING_PAWN,
    SUGGESTION_PHASE,
    REFUTATION_WAITING,
    ACCUSATION_PHASE,
    END_TURN,
    GAME_OVER
}
```

#### Sinais Obrigatórios (`EventBus` ou `GameController`)
- `match_started(players: Array[PlayerState], initial_weapons: Dictionary)`
- `order_determined(order_indices: Array[int], rolls: Dictionary)`
- `turn_started(player_index: int, available_actions: Dictionary)`
  - `available_actions`: `{ "can_roll": bool, "can_secret_passage": bool, "secret_target": StringName, "can_stay_suggest": bool, "can_accuse": bool, "doors_blocked": bool }`
- `dice_rolled(player_index: int, values: Array[int], total: int)`
- `reachable_targets_ready(corridor_cells: Array[Vector2i], room_ids: Array[StringName])`
- `pawn_moved_along_path(suspect_id: StringName, path: Array[Vector2i], entered_room: StringName)` *(quando `entered_room != &""`, o `RoomTransitionManager` inicia `load_threaded_request` da cena separada do ambiente durante a animação de abertura da porta — ver [`PROMPT_PIPELINE_AMBIENTES_E_PERSONAGENS_3D.md`](./PROMPT_PIPELINE_AMBIENTES_E_PERSONAGENS_3D.md)!)*
- `pawn_teleported_secret(suspect_id: StringName, from_room: StringName, to_room: StringName)` *(troca direta entre cenas internas quando acionado de dentro de um cômodo!)*
- `pawn_and_weapon_summoned(suspect_id: StringName, weapon_id: StringName, room_id: StringName)`
- `suggestion_announced(record: SuggestionRecord)`
- `refutation_requested(refuter_index: int, matching_cards: Array[StringName], suggester_index: int)`
- `refutation_step_passed(player_index: int)`
- `refutation_completed(record: SuggestionRecord, revealed_card_to_suggester: StringName)`
- `player_eliminated(player_index: int, wrong_accusation: Dictionary)`
- `game_over(winner_index: int, solution: Dictionary, reason: String)` *(se `winner_index == -1`, todos foram eliminados!)*

- `no_moves_available(player_index: int)`

#### Sigilo e integração

Os sinais são públicos. Em `match_started`, cada jogador é uma cópia sem mão ou bloco. Os parâmetros `matching_cards` e `revealed_card_to_suggester` dos sinais ficam vazios por compatibilidade. Após identificar o jogador local na cortina de privacidade, consulte `matching_cards(index)` para o contestador e `suggestion_for(history_index, viewer)` para o histórico. O valor padrão de `viewer` é -1 (público). A identificação local depende da interface. Nunca entregue o estado privado à IA ou a outros clientes.

O controlador recebe `start_match(config)` e comandos síncronos. Use `roll_dice()`, `move_to(Vector2i ou StringName)`, `use_secret_passage()`, `stay_if_summoned()`, `suggest(suspect, weapon)`, `skip_suggestion()`, `refute(index, card)`, `accuse(suspect, weapon, room)` e `end_turn()`. A sala do palpite vem da posição atual. Chame `step_ai()` para uma única decisão, inclusive quando uma IA contesta o palpite de um humano. Aguarde o retorno do comando antes de iniciar o próximo. O caminho não inclui a origem e termina na célula interna da porta ao entrar.

`MatchState`, `PlayerState`, `SuggestionRecord` e `DeductionNotepad` são recursos serializáveis. Entre comandos, use `snapshot()` e `restore(saved)` para guardar e retomar uma partida privada, incluindo a sequência aleatória. Use apenas arquivos locais confiáveis.

#### Regras de Borda (Não Esqueça Nenhuma!)
1. **Mover suspeito convocado:** quando A palpita `(B, arma, sala)`, o peão de `B` é movido para `sala` (mesmo que `B` não seja controlado por nenhum jogador humano/IA). Se `B` for um jogador ativo **não eliminado** e **não** estava nessa sala, `B.was_summoned_to_room = sala`.
2. **E se o jogador `A` citar a si mesmo no palpite?** Permitido! Nenhum movimento extra é necessário e `was_summoned_to_room` **não** é marcado.
3. **E se `B` for eliminado e convocado?** O peão move normalmente para manter consistência visual; `B` continua sem turno próprio.
4. **Jogador eliminado no `REFUTATION_CYCLE`:** **OBRIGATORIAMENTE** continua sendo consultado na ordem horária e mostrando cartas normalmente!
5. **Re-embaralhamento e distribuição:** garanta invariante `3 + soma(mãos) == total_cartas` (27 no modo 8 suspeitos; 25 no modo 6).
6. **Impedir *deadlock* quando todos os vizinhos estão ocupados:** se `can_roll == true` mas após rolar `corridor_paths` e `room_entries` estiverem ambos vazios, emita `no_moves_available` e vá automaticamente para permitir `ACCUSATION` ou `END_TURN` (sem travar o turno!).
7. **Sem reentrada na mesma sala no mesmo turno:** se saiu de `Biblioteca` nesta rolagem, não pode entrar de novo na `Biblioteca` até o próximo turno.
8. **Saída por passagem secreta:** só permitida em `TURN_START` antes de rolar; nunca depois de rolar o dado!
9. **Um jogador erra a acusação no último turno quando é o único não eliminado:** encerra imediatamente com `winner_index = -1` e revela o envelope verdadeiro.

---

### 4. IA Dedutiva (`ai_detective.gd`)

A IA deve **jogar de forma inteligente e justa** — ela **nunca** lê o `ConfidentialEnvelope` nem a mão de outros jogadores diretamente!

#### Conhecimento Privado da IA
- `known_cards: Dictionary` (`card_id -> owner_player_index` ou `-2` para carta própria).
- `eliminated_from_player: Dictionary` (`player_index -> Set[card_id]`): populado sempre que `player_index` **passa** em um palpite `{S, W, R}` (logo ele **não** possui nenhuma das 3!).
- `positive_clauses: Array[Dictionary]`: sempre que `player_index` **contesta** `{S, W, R}` sem sabermos qual carta mostrou, adicione `{ "owner": player_index, "options": [S, W, R] }`.

#### Propagação Lógica (Constraint Propagation — repetir até ponto fixo!)
1. Remova de cada cláusula positiva qualquer carta já sabidamente pertencente a outro jogador ou em `eliminated_from_player[owner]`.
2. Se uma cláusula positiva ficar com **apenas 1 carta `c`**: conclua imediatamente `known_cards[c] = owner`!
3. Se em alguma categoria (`SUSPECT`, `WEAPON`, ou `ROOM`) **todas as cartas exceto 1** estiverem em `known_cards`: essa última carta está **100% no Envelope Confidencial**!
4. Quando ninguém contesta, apenas o autor conhece todas as cartas da própria mão e pode concluir diretamente que as demais cartas do palpite estão no envelope. Para terceiros, o autor ainda pode ter uma ou mais delas. Só conclua que uma carta está no envelope quando todos os possíveis donos tiverem sido excluídos ou por eliminação na categoria.
5. Descarte cláusulas já satisfeitas antes de reduzir as opções restantes. Nunca atribua a um jogador uma carta já deduzida no envelope.

#### Comportamento por Dificuldade
- **Novato (`0`):** usa apenas cartas próprias + cartas diretamente reveladas; faz palpites parcialmente aleatórios; acusa apenas quando conhece 3/3 (com pequena chance de erro para parecer humano).
- **Detetive (`1`):** usa propagação completa de cláusulas negativas e positivas; prefere ir para cômodos ainda desconhecidos; usa passagens secretas quando encurtam a rota; faz *blefe* leve (ocasionalmente inclui 1 carta própria para isolar outra!).
- **Mestre (`2`):** mantém rastreamento de **quem já viu qual carta sua** (para sempre mostrar cartas já reveladas ao mesmo oponente!), faz palpites táticos com 1 ou 2 cartas conhecidas para forçar dedução cirúrgica da única incógnita, evita desperdiçar turnos em salas já resolvidas e prioriza acusação imediata assim que tem `100%` de certeza!

---

### 5. Checklist de Testes Automatizados (Validação Obrigatória)

Escreva uma cena/script de teste headless (`res://scripts/tests/rules_self_test.gd`) cobrindo:
- [x] Invariante do baralho: `3 + sum(hands) == 27` (8 suspeitos) e `25` (6 suspeitos); envelope contém exatamente 1 de cada categoria.
- [x] Distribuição justa para `3, 4, 5, 6, 7 e 8` jogadores (diferença máxima de 1 carta entre mãos).
- [x] Todas as `341` casas de corredor são mutuamente alcançáveis no `BoardGraph`.
- [x] Todas as `16` portas conectam célula interna do cômodo ↔ célula de corredor válida.
- [x] BFS bloqueia passagem através de célula ocupada por outro peão.
- [x] BFS **para imediatamente** ao entrar em um cômodo (não atravessa cômodo como atalho).
- [x] Impede reentrada imediata no cômodo recém-deixado no mesmo turno.
- [x] Passagem secreta conecta corretamente `Jardim de Inverno ⇄ Escritório` e `Área da Piscina ⇄ Adega` e falha em outros cômodos.
- [x] Ciclo de contestação segue sentido horário e para no **primeiro** jogador que possui ≥1 carta.
- [x] Jogador eliminado **não** recebe turno de movimento, mas **continua** contestando palpites.
- [x] Simulação de 50 partidas IA vs IA (com sementes determinísticas) termina **sem travamentos / deadlocks / loops infinitos**.


### 6. Execução dos testes

Execute `./tests/run_all.sh` na raiz com Godot 4.8 no PATH ou configure `GODOT_BIN` com o caminho do executável. O script importa os recursos, executa a Fase 1 e roda a Fase 2 com 200 partidas determinísticas (50 mistas e 50 por nível). A cena `res://tests/rules_self_test.tscn` executada pelo editor usa as 50 mistas. O limite de 3.000 comandos por partida existe apenas no teste. Atingi-lo sem chegar a `GAME_OVER` é uma falha.
