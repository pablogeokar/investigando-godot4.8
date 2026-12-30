# Servidor multiplayer de Investigando

Node 22+, Fastify 5, `@fastify/websocket`, Drizzle ORM e PostgreSQL 17 (docker-compose desta pasta).

O servidor é a autoridade da partida: embaralha, distribui as cartas, rola os dados, valida cada jogada e só envia a cada jogador o que ele pode saber. O envelope e as mãos alheias nunca saem do servidor; a carta mostrada numa contestação só vai para quem palpitou e para quem contestou.

## Como rodar

```sh
docker compose up -d        # Postgres em localhost:5432
cp .env.example .env        # ajuste se necessário
npm install
npm run dev                 # aplica as migrações e sobe em ws://0.0.0.0:3000/ws
```

No jogo: **Menu principal → Multiplayer**, informe `ws://<ip-do-servidor>:3000/ws` e um nome.

| Script | O que faz |
| --- | --- |
| `npm run dev` / `npm start` | Sobe o servidor (com `AUTO_MIGRATE=true` aplica as migrações) |
| `npm run db:generate` | Gera uma migração a partir de `src/db/schema.ts` |
| `npm run db:migrate` | Aplica as migrações manualmente |
| `npm test` | Testes do motor e de ponta a ponta (cria o banco `investigando_test`) |
| `npm run typecheck` | Verificação de tipos |
| `../tests/run_multiplayer.sh` | Cliente Godot real contra o servidor e dois bots (`GODOT_BIN` aponta para o executável) |

## Fluxo da sala

1. Quem cria a sala vira anfitrião e já conta como pronto. A sala recebe um código de 5 letras.
2. Os outros entram pela lista ou pelo código, escolhem um suspeito livre e marcam **Estou pronto**.
3. Só o anfitrião muda as regras e inicia. O botão libera com **pelo menos 3 jogadores prontos** (máximo 8, ou 6 no modo clássico).
4. Quem não estiver pronto no início sai da sala. Depois de iniciada, ninguém entra.
5. No fim da partida a sala volta a esperar e todos precisam marcar pronto de novo.

Quedas de conexão: na sala de espera o lugar fica reservado por 20 s. Na partida, o jogador tem `DISCONNECT_GRACE_MS` (90 s) para voltar; ao reconectar recebe o estado completo. Se não voltar e for a vez dele, é eliminado (como numa acusação errada) e suas contestações passam a ser automáticas. Sair da sala durante a partida tem o mesmo efeito.

## Protocolo WebSocket

JSON, um objeto por frame de texto, em `/ws`. Mensagens do cliente podem levar `id`; o servidor responde `{"type":"ok","id"}` ou `{"type":"error","id","code","message"}`.

Cliente → servidor:

| type | campos |
| --- | --- |
| `auth` | `name`, `token?` (o primeiro `hello` devolve um token; guarde-o para manter a identidade) |
| `lobby.list` | — (resposta: `rooms`) |
| `room.create` | `name?`, `config?` |
| `room.join` | `code` |
| `room.leave` / `room.start` | — |
| `room.ready` | `ready` |
| `room.suspect` | `suspect_id` |
| `room.config` | `config` (parcial: `dice_count`, `use_eight_suspects`, `allow_stay_if_summoned`, `require_hall_for_accusation`, `auto_mark_notepad`, `prevent_repeat_suggestion`, `rosa_starts`) |
| `match.sync` | — (reenvia `match_resumed`) |
| `game.roll_dice`, `game.secret_passage`, `game.stay_suggest`, `game.skip_suggestion`, `game.end_turn` | — |
| `game.move_to` | `cell: [x, z]` ou `room` |
| `game.suggest` | `suspect`, `weapon` |
| `game.refute` | `card` |
| `game.accuse` | `suspect`, `weapon`, `room` |

Servidor → cliente: `hello`, `rooms`, `room_state`, `left_room`, `match_started` e `match_resumed` (com `state` visto pelo jogador e `seq`), e `game_event` (`name`, `data`, `seq`).

Eventos de jogo: `turn_started`, `dice_rolled`, `pawn_moved`, `secret_passage`, `phase_changed`, `suggestion`, `refutation_requested` (só o contestador recebe `matching_cards`), `refutation_step_passed`, `refutation_completed` (só os envolvidos recebem `shown_card_id`), `player_eliminated`, `game_over`, `player_connection`. O cliente descarta eventos com `seq` menor ou igual ao do último retrato.

## Banco

| Tabela | Conteúdo |
| --- | --- |
| `players` | Convidados (nome e hash SHA-256 do token) |
| `rooms` | Código, anfitrião, status e regras |
| `room_members` | Jogador, suspeito e pronto. Um jogador por sala e um suspeito por sala |
| `matches` | Estado completo e privado do motor (JSON). Partidas `playing` são restauradas quando o servidor reinicia |
| `match_events` | Registro público, em ordem, dos eventos de cada partida |

## Organização

- `src/game/`: motor de regras, porte de `scripts/core/game_controller.gd` e `board_graph.gd`, lendo `../data/board/board_layout.json`. O catálogo de cartas é conferido contra `data/cards/*.tres` nos testes.
- `src/net/`: protocolo (validação com zod), salas, partidas em memória com lock por partida, persistência e tolerância a quedas.
- `scripts/`: servidor de teste e bots usados pela integração com o Godot.
