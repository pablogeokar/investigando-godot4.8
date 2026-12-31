import { resolve } from 'node:path';
import pg from 'pg';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import WebSocket from 'ws';
import { buildApp, type AppContext } from '../src/app.js';
import { loadConfig } from '../src/config.js';
import { createDb } from '../src/db/client.js';
import { runMigrations } from '../src/db/migrate.js';

const ADMIN_URL = process.env.TEST_ADMIN_URL ?? 'postgres://postgres:postgres@localhost:5432/postgres';
const TEST_DB = 'investigando_test';
const TEST_URL = ADMIN_URL.replace(/\/[^/]*$/, `/${TEST_DB}`);

type Msg = Record<string, any>;

class Client {
  socket!: WebSocket;
  inbox: Msg[] = [];
  waiters: { pred: (m: Msg) => boolean; resolve: (m: Msg) => void }[] = [];
  nextId = 1;
  token?: string;
  playerId = '';
  state: Msg | null = null; // visão da partida
  room: Msg | null = null;

  constructor(
    private url: string,
    public name: string,
  ) {}

  async open() {
    this.socket = new WebSocket(this.url);
    this.socket.on('message', (raw) => {
      const m = JSON.parse(String(raw));
      if (m.type === 'room_state') this.room = m.room;
      if (m.type === 'match_started' || m.type === 'match_resumed') this.state = m.state;
      const i = this.waiters.findIndex((w) => w.pred(m));
      if (i >= 0) this.waiters.splice(i, 1)[0]!.resolve(m);
      else this.inbox.push(m);
    });
    await new Promise((r) => this.socket.once('open', r));
  }

  async connect(token?: string) {
    await this.open();
    const hello = await this.request({ type: 'auth', name: this.name, ...(token ? { token } : {}) }, 'hello');
    this.token = hello.token ?? token;
    this.playerId = hello.player.id;
    return hello;
  }

  waitFor(pred: (m: Msg) => boolean, timeout = 5000): Promise<Msg> {
    const i = this.inbox.findIndex(pred);
    if (i >= 0) return Promise.resolve(this.inbox.splice(i, 1)[0]!);
    return new Promise((resolve, reject) => {
      const t = setTimeout(() => reject(new Error(`timeout esperando mensagem (${this.name}); recebidas: ${this.inbox.map((m) => m.type + ':' + (m.name ?? '')).join(',')}`)), timeout);
      this.waiters.push({ pred, resolve: (m) => (clearTimeout(t), resolve(m)) });
    });
  }

  async request(msg: Msg, expectType = 'ok'): Promise<Msg> {
    const id = this.nextId++;
    this.socket.send(JSON.stringify({ ...msg, id }));
    const m = await this.waitFor((x) => x.id === id);
    if (m.type === 'error') throw Object.assign(new Error(m.message), { code: m.code });
    expect(m.type).toBe(expectType);
    return m;
  }

  close() {
    this.socket.close();
  }
}

let ctx: AppContext;
const liveOf = (x: Client) =>
  [...(ctx.matches as any).live.values()].find((l: any) => l.seats.includes(x.playerId));
let url = '';
let pool: ReturnType<typeof createDb>['pool'];

beforeAll(async () => {
  const admin = new pg.Client({ connectionString: ADMIN_URL });
  await admin.connect();
  await admin.query(`DROP DATABASE IF EXISTS ${TEST_DB} WITH (FORCE)`);
  await admin.query(`CREATE DATABASE ${TEST_DB}`);
  await admin.end();
  const config = {
    ...loadConfig({ DATABASE_URL: TEST_URL, LOG_LEVEL: 'silent', DISCONNECT_GRACE_MS: '1000' } as NodeJS.ProcessEnv),
    BOARD_LAYOUT_PATH: resolve(import.meta.dirname, '../../data/board/board_layout.json'),
  };
  const created = createDb(config.DATABASE_URL);
  pool = created.pool;
  await runMigrations(created.db);
  ctx = await buildApp(config, created.db);
  await ctx.app.listen({ port: 0, host: '127.0.0.1' });
  const address = ctx.app.server.address() as { port: number };
  url = `ws://127.0.0.1:${address.port}/ws`;
  ctx.matches.startTicker(200);
});

afterAll(async () => {
  await ctx.app.close();
  await pool.end();
});

describe('lobby', () => {
  it('rejeita mensagens antes da autenticação e entradas inválidas', async () => {
    const c = new Client(url, 'Anon');
    await c.open();
    c.socket.send(JSON.stringify({ type: 'lobby.list', id: 1 }));
    const err = await c.waitFor((m) => m.id === 1);
    expect(err.code).toBe('unauthenticated');
    c.socket.send('isto não é json');
    expect((await c.waitFor((m) => m.type === 'error')).code).toBe('bad_message');
    c.close();
  });

  it('cria sala, entra, pronto, e só inicia com 3 prontos', async () => {
    const host = new Client(url, 'Anfitrião');
    const b = new Client(url, 'Bia');
    const c = new Client(url, 'Caio');
    const d = new Client(url, 'Duda');
    for (const x of [host, b, c, d]) await x.connect();

    await host.request({ type: 'room.create', name: 'Mansão' });
    const room = (await host.waitFor((m) => m.type === 'room_state')).room;
    expect(room.members).toHaveLength(1);
    expect(room.members[0].ready).toBe(true);
    await expect(host.request({ type: 'room.create' })).rejects.toMatchObject({ code: 'already_in_room' });

    const listing = await b.request({ type: 'lobby.list' });
    expect(listing.type).toBe('ok');
    const rooms = (await b.waitFor((m) => m.type === 'rooms')).rooms;
    expect(rooms.find((r: Msg) => r.code === room.code)).toBeTruthy();

    await b.request({ type: 'room.join', code: room.code.toLowerCase() });
    await expect(host.request({ type: 'room.start' })).rejects.toMatchObject({ code: 'not_enough_ready' });
    await expect(b.request({ type: 'room.start' })).rejects.toMatchObject({ code: 'not_host' });
    await c.request({ type: 'room.join', code: room.code });
    await b.request({ type: 'room.ready', ready: true });
    await expect(host.request({ type: 'room.start' })).rejects.toMatchObject({ code: 'not_enough_ready' });

    // Suspeito repetido e inválido.
    const bSuspect = (await b.waitFor((m) => m.type === 'room_state' && m.room.members.length === 3)).room;
    const hostSuspect = bSuspect.members.find((m: Msg) => m.is_host).suspect_id;
    await expect(b.request({ type: 'room.suspect', suspect_id: hostSuspect })).rejects.toMatchObject({ code: 'suspect_taken' });
    await expect(b.request({ type: 'room.suspect', suspect_id: 'faca' })).rejects.toMatchObject({ code: 'invalid_suspect' });
    // Só o anfitrião muda regras.
    await expect(b.request({ type: 'room.config', config: { dice_count: 1 } })).rejects.toMatchObject({ code: 'not_host' });
    await host.request({ type: 'room.config', config: { dice_count: 1, use_eight_suspects: false } });

    // Jogador não pronto (Caio) é removido ao iniciar; Duda não entra depois de iniciada.
    await host.request({ type: 'room.ready', ready: true });
    await host.request({ type: 'room.start' }).catch((e) => expect(e.code).toBe('not_enough_ready'));
    await c.request({ type: 'room.ready', ready: true });
    await d.request({ type: 'room.join', code: room.code });
    await host.request({ type: 'room.start' });

    const started = await Promise.all([host, b, c].map((x) => x.waitFor((m) => m.type === 'match_started')));
    for (const m of started) {
      expect(m.state.players).toHaveLength(3);
      expect(m.state.config.dice_count).toBe(1);
      expect(m.state.envelope).toBeNull();
      expect(m.state.hand.length).toBeGreaterThan(0);
      expect(JSON.stringify(m)).not.toContain('"hand":[{');
    }
    const left = await d.waitFor((m) => m.type === 'left_room');
    expect(left.reason).toBe('not_ready');
    const e = new Client(url, 'Eva');
    await e.connect();
    await expect(e.request({ type: 'room.join', code: room.code })).rejects.toMatchObject({ code: 'room_started' });

    // Mãos diferentes entre jogadores, sem sobreposição.
    const hands = started.map((m) => m.state.hand as string[]);
    expect(new Set(hands.flat()).size).toBe(hands.flat().length);
    for (const x of [host, b, c, d, e]) x.close();
  });
});

describe('partida completa', () => {
  it('3 jogadores jogam até o fim via protocolo, com contestações privadas', async () => {
    const clients = [new Client(url, 'A'), new Client(url, 'B'), new Client(url, 'C')];
    for (const x of clients) await x.connect();
    await clients[0]!.request({ type: 'room.create', config: { use_eight_suspects: false } });
    const code = (await clients[0]!.waitFor((m) => m.type === 'room_state')).room.code;
    for (const x of clients.slice(1)) {
      await x.request({ type: 'room.join', code });
      await x.request({ type: 'room.ready', ready: true });
    }
    await clients[0]!.request({ type: 'room.start' });
    for (const x of clients) await x.waitFor((m) => m.type === 'match_started');

    const seatOf = (x: Client) => x.state!.you as number;
    const byseat = [...clients].sort((p, q) => seatOf(p) - seatOf(q));
    const gameOver = Promise.all(clients.map((x) => x.waitFor((m) => m.type === 'game_event' && m.name === 'game_over', 60_000)));
    const privacyViolations: string[] = [];

    // Cada cliente reage somente ao que recebe, como um cliente real.
    const view = new Map<Client, { phase: string; current: number; matching: string[]; room: string }>();
    for (const x of clients) {
      view.set(x, { phase: x.state!.phase, current: x.state!.current_index, matching: [], room: '' });
    }
    let accusations = 0;
    const envelopeGuess = { suspect: 'srta_rosa', weapon: 'faca', room: 'cozinha' };
    for (const x of clients) {
      x.socket.on('message', async (raw) => {
        const m = JSON.parse(String(raw));
        const v = view.get(x)!;
        const me = seatOf(x);
        if (m.type !== 'game_event') return;
        const d = m.data;
        if (m.name === 'turn_started') {
          v.phase = 'TURN_START';
          v.current = d.player_index;
          if (v.current === me) {
            const action = liveOf(x).match.actions().can_roll ? 'game.roll_dice' : 'game.end_turn';
            await x.request({ type: action });
          }
        } else if (m.name === 'dice_rolled' && d.player_index === me) {
          if (d.no_moves) {
            v.phase = 'ACCUSATION_PHASE';
            void x.request({ type: 'game.end_turn' }).catch(() => undefined);
          } else {
            // Tenta uma casa vizinha da origem: o servidor decide se é válida.
            void tryMove(x, me);
          }
        } else if (m.name === 'pawn_moved' && d.player_index === me) {
          if (d.entered) {
            try {
              await x.request({ type: 'game.suggest', suspect: 'dra_verde', weapon: ['faca', 'corda', 'punhal'][accusations++ % 3]! });
            } catch (error) {
              if (!(error instanceof Error) || !error.message.includes('repetir')) throw error;
              await x.request({ type: 'game.skip_suggestion' });
              await endOrAccuse(x);
            }
          } else void endOrAccuse(x);
        } else if (m.name === 'refutation_requested') {
          if (d.refuter_index === me) {
            if (!Array.isArray(d.matching_cards) || d.matching_cards.length === 0) privacyViolations.push('refuter sem cartas');
            void x.request({ type: 'game.refute', card: d.matching_cards[0] }).catch(() => undefined);
          } else if ('matching_cards' in d) privacyViolations.push('cartas vazaram no evento');
        } else if (m.name === 'refutation_completed') {
          const r = d.record;
          const involved = r.suggester_index === me || r.refuter_index === me;
          if (!involved && r.shown_card_id) privacyViolations.push('carta mostrada vazou');
          if (involved && r.refuter_index >= 0 && !r.shown_card_id) privacyViolations.push('envolvido sem carta');
          if (r.suggester_index === me) void endOrAccuse(x);
        }
      });
    }
    async function tryMove(x: Client, me: number) {
      const live = liveOf(x);
      const t = live.match.targets as { corridorPaths: Map<string, number[][]>; roomEntries: Map<string, number[][]> };
      const rooms = [...t.roomEntries.keys()];
      if (rooms.length) await x.request({ type: 'game.move_to', room: rooms[0] }).catch(() => undefined);
      else {
        const path = [...t.corridorPaths.values()][0]!;
        await x.request({ type: 'game.move_to', cell: path.at(-1) }).catch(() => undefined);
      }
      void me;
    }
    async function endOrAccuse(x: Client) {
      // Duas rodadas completas, sem depender do sorteio de uma acusação.
      const state = liveOf(x).match.s;
      if (state.turnNumber >= clients.length * 2) {
        await x.request({ type: 'game.accuse', ...state.envelope });
      } else {
        await x.request({ type: 'game.end_turn' });
      }
    }
    void envelopeGuess;
    void byseat;

    const first = byseat[(clients[0]!.state!.current_index as number)]!;
    await first.request({ type: 'game.roll_dice' });
    const overs = await gameOver;
    expect(privacyViolations).toEqual([]);
    for (const o of overs) {
      expect(o.data.winner_index).toBeGreaterThanOrEqual(0);
      expect(o.data.solution.suspect).toBeTruthy();
    }
    // Sala volta a esperar, com todos fora do estado de pronto (exceto o anfitrião).
    const back = await clients[1]!.waitFor(
      (m) => m.type === 'room_state' && m.room.status === 'waiting' && m.room.members.length === 3 && m.room.members.filter((x: Msg) => x.ready).length === 1,
      5000,
    );
    expect(back.room.members).toHaveLength(3);
    expect(back.room.members.filter((m: Msg) => m.ready).length).toBe(1);
    for (const x of clients) x.close();
  });
});

describe('reconexão e abandono', () => {
  it('retoma a contestação na piscina, mantém a prova privada e libera o próximo turno', async () => {
    const a = new Client(url, 'Mariana');
    const b = new Client(url, 'Claudia');
    const c = new Client(url, 'Rui');
    const again = new Client(url, b.name);
    try {
      for (const x of [a, b, c]) await x.connect();
      await a.request({ type: 'room.create' });
      const code = (await a.waitFor((m) => m.type === 'room_state')).room.code;
      for (const x of [b, c]) {
        await x.request({ type: 'room.join', code });
        await x.request({ type: 'room.ready', ready: true });
      }
      await a.request({ type: 'room.start' });
      for (const x of [a, b, c]) await x.waitFor((m) => m.type === 'match_started');

      // Reproduz o turno 22 sem depender das cartas sorteadas ou da ordem inicial.
      const live = liveOf(a);
      const s = live.match.s;
      s.turnNumber = 22;
      s.currentIndex = a.state!.you;
      s.phase = 'SUGGESTION_PHASE';
      const pawn = s.seats[s.currentIndex].suspectId;
      delete s.pawnCells[pawn];
      s.pawnRooms[pawn] = 'area_da_piscina';
      s.seats[b.state!.you].hand = ['cachimbo'];
      s.seats[c.state!.you].hand = ['faca'];
      await a.request({ type: 'game.suggest', suspect: 'madame_violeta', weapon: 'cachimbo' });
      const ask = await b.waitFor((m) => m.name === 'refutation_requested');
      expect(ask.data.matching_cards).toEqual(['cachimbo']);
      b.close();
      await a.waitFor((m) => m.name === 'player_connection' && !m.data.connected);
      await again.connect(b.token);
      const resumed = await again.waitFor((m) => m.type === 'match_resumed');
      expect(resumed.state).toMatchObject({
        phase: 'REFUTATION_WAITING', turn_number: 22, matching_cards: ['cachimbo'],
        pending: { refuter_index: b.state!.you, room_id: 'area_da_piscina' },
      });
      // Mesmo que a notificação do socket antigo atrase, a nova conexão já está ativa.
      live.disconnectedAt.set(b.state!.you, Date.now() - 2000);
      await ctx.matches.tick();
      await again.request({ type: 'game.refute', card: 'cachimbo' });
      for (const player of [a, again, c]) {
        const result = await player.waitFor((m) => m.name === 'refutation_completed');
        expect(result.seq).toBe(ask.seq + 1);
        expect(result.data.record.shown_card_id || '').toBe(player === c ? '' : 'cachimbo');
      }
      await a.request({ type: 'game.end_turn' });
      for (const player of [a, again, c]) {
        expect((await player.waitFor((m) => m.name === 'turn_started')).data.turn_number).toBe(23);
      }
    } finally {
      for (const x of [a, b, c, again]) x.socket?.close();
    }
  });

  it('ressincroniza ao reconectar e elimina quem some além da tolerância', async () => {
    const a = new Client(url, 'RA');
    const b = new Client(url, 'RB');
    const c = new Client(url, 'RC');
    for (const x of [a, b, c]) await x.connect();
    await a.request({ type: 'room.create' });
    const code = (await a.waitFor((m) => m.type === 'room_state')).room.code;
    for (const x of [b, c]) {
      await x.request({ type: 'room.join', code });
      await x.request({ type: 'room.ready', ready: true });
    }
    await a.request({ type: 'room.start' });
    for (const x of [a, b, c]) await x.waitFor((m) => m.type === 'match_started');
    const starter = [a, b, c].find((x) => x.state!.current_index === x.state!.you)!;
    const others = [a, b, c].filter((x) => x !== starter);

    // Queda entre os dados e a escolha da casa: a retomada deve permitir o movimento.
    await starter.request({ type: 'game.roll_dice' });
    const roll = await starter.waitFor((m) => m.type === 'game_event' && m.name === 'dice_rolled');
    const handBefore = starter.state!.hand;
    const token = starter.token;
    starter.close();
    const away = await others[0]!.waitFor((m) => m.type === 'game_event' && m.name === 'player_connection' && m.data.connected === false);
    expect(away.seq).toBe(0);
    const again = new Client(url, starter.name);
    await again.connect(token);
    const resumed = await again.waitFor((m) => m.type === 'match_resumed');
    expect(resumed.state.hand).toEqual(handBefore);
    expect(resumed.state.current_index).toBe(starter.state!.current_index);
    expect(again.playerId).toBe(starter.playerId);
    expect(resumed.state.phase).toBe('SELECTING_MOVE');
    expect(resumed.state.dice).toEqual(roll.data.values);
    expect(resumed.seq).toBe(roll.seq);
    const presence = await again.waitFor((m) => m.type === 'game_event' && m.name === 'player_connection' && m.data.connected);
    expect(presence.seq).toBe(0);
    const cell = liveOf(again).match.targets.corridorPaths.values().next().value.at(-1);
    await again.request({ type: 'game.move_to', cell });
    for (const x of [again, ...others]) {
      const moved = await x.waitFor((m) => m.type === 'game_event' && m.name === 'pawn_moved');
      expect(moved.seq).toBe(roll.seq + 1);
      expect(moved.data.path.at(-1)).toEqual(cell);
    }

    // Cai de novo e não volta: após a tolerância é eliminado e a vez passa.
    again.close();
    const out = await others[0]!.waitFor((m) => m.type === 'game_event' && m.name === 'player_eliminated', 8000);
    expect(out.data.abandoned).toBe(true);
    const next = await others[0]!.waitFor((m) => m.type === 'game_event' && m.name === 'turn_started', 3000);
    expect(next.data.player_index).not.toBe(starter.state!.you);
    for (const x of others) x.close();
  });

  it('sair da sala durante a partida abandona o assento e transfere o anfitrião', async () => {
    const a = new Client(url, 'SA');
    const b = new Client(url, 'SB');
    const c = new Client(url, 'SC');
    for (const x of [a, b, c]) await x.connect();
    await a.request({ type: 'room.create' });
    const code = (await a.waitFor((m) => m.type === 'room_state')).room.code;
    for (const x of [b, c]) {
      await x.request({ type: 'room.join', code });
      await x.request({ type: 'room.ready', ready: true });
    }
    await a.request({ type: 'room.start' });
    for (const x of [a, b, c]) await x.waitFor((m) => m.type === 'match_started');
    await a.request({ type: 'room.leave' });
    await b.waitFor((m) => m.type === 'game_event' && m.name === 'player_eliminated');
    const rs = await b.waitFor((m) => m.type === 'room_state' && m.room.members.length === 2 && !m.room.members.some((x: Msg) => x.name === 'SA'));
    expect(rs.room.members.find((m: Msg) => m.is_host).name).toBe('SB');
    // A saída não deixa o antigo jogador receber eventos da partida.
    a.inbox.length = 0;
    await a.request({ type: 'room.create' });
    await new Promise((r) => setTimeout(r, 200));
    expect(a.inbox.filter((m) => m.type === 'game_event')).toEqual([]);
    for (const x of [a, b, c]) x.close();
  });

  it('o estado persiste no banco e a partida é restaurada após reinício', async () => {
    const rows = await pool.query("select room_id from matches where status = 'playing'");
    expect(rows.rows.length).toBeGreaterThan(0);
    const events = await pool.query('select count(*)::int as n from match_events');
    expect(events.rows[0].n).toBeGreaterThan(0);
    const manager = ctx.matches as any;
    const before = new Map<string, unknown>();
    for (const [roomId, live] of manager.live) before.set(roomId, { s: live.match.snapshot(), seq: live.seq });
    expect(before.size).toBeGreaterThan(0);
    // Simula um reinício: esquece as partidas em memória e recarrega do banco.
    for (const roomId of [...manager.live.keys()]) manager.drop(roomId);
    expect(manager.live.size).toBe(0);
    await ctx.matches.restoreAll();
    for (const [roomId, expected] of before) {
      const live = manager.live.get(roomId);
      expect(live, roomId).toBeDefined();
      expect({ s: live.match.snapshot(), seq: live.seq }).toEqual(expected);
    }
  });
});
