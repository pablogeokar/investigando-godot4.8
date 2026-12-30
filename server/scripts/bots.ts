// Jogadores automáticos para testes do cliente Godot: entram na primeira sala aberta e jogam.
import { resolve } from 'node:path';
import WebSocket from 'ws';
import { Board, key, type Cell } from '../src/game/board.js';

const url = process.argv[2] ?? 'ws://127.0.0.1:3055/ws';
const count = Number(process.argv[3] ?? 2);
const board = Board.load(resolve(import.meta.dirname, '../../data/board/board_layout.json'));
const suspects = ['srta_rosa', 'dra_verde', 'dona_branca', 'sr_marinho', 'professor_lima', 'coronel_brandao'];
const weapons = ['faca', 'corda', 'punhal', 'veneno', 'revolver', 'castical', 'cachimbo', 'chave_inglesa'];
const rooms = [...board.rooms.keys()];
const pick = <T>(items: T[]): T => items[Math.floor(Math.random() * items.length)]!;

type Msg = Record<string, any>;

function runBot(name: string): void {
  const ws = new WebSocket(url);
  let id = 1;
  const sent = new Map<number, string>();
  const send = (m: Msg) => {
    sent.set(id, m.type);
    if (process.env.BOT_DEBUG) console.log(name, '->', m.type);
    ws.send(JSON.stringify({ ...m, id: id++ }));
  };
  let me = -1;
  let current = -1;
  let turn = 0;
  let playersCount = 3;
  let cells: Record<string, Cell> = {};
  let pawnRooms: Record<string, string> = {};
  let suspectOf: string[] = [];
  let total = 0;
  let joined = false;

  ws.on('open', () => send({ type: 'auth', name }));
  ws.on('message', (raw) => {
    const m: Msg = JSON.parse(String(raw));
    if (m.type === 'error' && process.env.BOT_DEBUG) console.log(name, 'erro', m.code, m.message, sent.get(m.id));
    if (m.type === 'hello') {
      setInterval(() => {
        if (!joined) send({ type: 'lobby.list' });
      }, 700).unref();
    } else if (m.type === 'rooms' && !joined) {
      const room = (m.rooms as Msg[]).find((r) => r.host_name === (process.env.BOT_HOST ?? 'Godot') && r.players < r.max_players);
      if (room) {
        joined = true;
        send({ type: 'room.join', code: room.code });
        setTimeout(() => send({ type: 'room.ready', ready: true }), 400);
      }
    } else if (m.type === 'match_started' || m.type === 'match_resumed') {
      me = m.state.you;
      current = m.state.current_index;
      cells = m.state.pawn_cells;
      pawnRooms = m.state.pawn_rooms;
      suspectOf = m.state.players.map((p: Msg) => p.suspect_id);
      playersCount = m.state.players.length;
      if (current === me) setTimeout(() => send({ type: 'game.roll_dice' }), 300);
    } else if (m.type === 'error' && m.code === 'illegal_action') {
      // Portas bloqueadas ou palpite repetido: segue o fluxo da regra.
      const what = sent.get(m.id);
      if (current !== me) return;
      if (what === 'game.roll_dice') setTimeout(() => send({ type: 'game.end_turn' }), 200);
      else if (what === 'game.suggest') {
        setTimeout(() => send({ type: 'game.skip_suggestion' }), 200);
        setTimeout(() => send({ type: 'game.end_turn' }), 500);
      }
    } else if (m.type === 'game_event') {
      onEvent(m.name, m.data);
    }
  });

  function onEvent(nameOf: string, d: Msg): void {
    const later = (fn: () => void): void => void setTimeout(fn, 150 + Math.random() * 250);
    switch (nameOf) {
      case 'turn_started':
        current = d.player_index;
        turn = d.turn_number;
        if (current === me) later(() => send({ type: 'game.roll_dice' }));
        break;
      case 'dice_rolled':
        total = d.total;
        if (d.player_index !== me) break;
        if (d.no_moves) return later(endOrAccuse);
        later(() => {
          const occupied = new Set(Object.entries(cells).filter(([id]) => id !== suspectOf[me]).map(([, c]) => key(c)));
          const room = pawnRooms[suspectOf[me]!] ?? '';
          const cell = cells[suspectOf[me]!] ?? [-1, -1];
          const r = board.reachable(room, cell as Cell, total, occupied, room);
          const entries = [...r.roomEntries.keys()];
          if (entries.length) send({ type: 'game.move_to', room: pick(entries) });
          else {
            const paths = [...r.corridorPaths.values()];
            send({ type: 'game.move_to', cell: pick(paths).at(-1) });
          }
        });
        break;
      case 'pawn_moved': {
        const sid = d.suspect_id as string;
        if (d.entered) {
          delete cells[sid];
          pawnRooms[sid] = d.entered;
        } else {
          delete pawnRooms[sid];
          cells[sid] = d.path.at(-1);
        }
        if (d.player_index === me) later(() => (d.entered ? suggest() : endOrAccuse()));
        break;
      }
      case 'secret_passage':
        pawnRooms[d.suspect_id] = d.to;
        if (d.player_index === me) later(suggest);
        break;
      case 'suggestion':
        delete cells[d.record.suspect_id];
        pawnRooms[d.record.suspect_id] = d.record.room_id;
        break;
      case 'refutation_requested':
        if (d.refuter_index === me) later(() => send({ type: 'game.refute', card: d.matching_cards[0] }));
        break;
      case 'refutation_completed':
        if (d.record.suggester_index === me) {
          later(endOrAccuse);
        }
        break;
      case 'game_over':
        setTimeout(() => ws.close(), 500);
        break;
    }
  }

  /** Depois de algumas rodadas o bot arrisca uma acusação para a partida terminar. */
  function endOrAccuse(): void {
    if (turn > playersCount * 4) send({ type: 'game.accuse', suspect: pick(suspects), weapon: pick(weapons), room: pick(rooms) });
    else send({ type: 'game.end_turn' });
  }

  function suggest(): void {
    send({ type: 'game.suggest', suspect: pick(suspects), weapon: pick(weapons) });
  }
}

for (let i = 0; i < count; i++) runBot(`Bot ${i + 1}`);
setTimeout(() => process.exit(0), 240_000).unref();
