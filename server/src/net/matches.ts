import { randomInt } from 'node:crypto';
import { and, desc, eq, inArray } from 'drizzle-orm';
import type { FastifyBaseLogger } from 'fastify';
import type { Db } from '../db/client.js';
import { matchEvents, matches, roomMembers, rooms } from '../db/schema.js';
import type { Board } from '../game/board.js';
import { Match } from '../game/engine.js';
import type { GameEvent, MatchSnapshot, Result } from '../game/types.js';
import { AppError } from './errors.js';
import type { Hub } from './hub.js';
import { KeyedMutex } from './mutex.js';
import type { ClientMessage } from './protocol.js';

type RoomRow = typeof rooms.$inferSelect;

interface LiveMatch {
  id: string;
  roomId: string;
  match: Match;
  /** playerId por índice de assento. */
  seats: string[];
  /** Assentos cujo jogador saiu da sala. Não recebem mais eventos. */
  left: Set<number>;
  disconnectedAt: Map<number, number>;
  seq: number;
}

export interface MatchManagerOptions {
  db: Db;
  hub: Hub;
  board: Board;
  graceMs: number;
  log: FastifyBaseLogger;
  /** Reenvia o estado da sala aos membros após mudanças feitas pelo gerenciador de partidas. */
  notifyRoom: (roomId: string) => Promise<void>;
}

export class MatchManager {
  private readonly live = new Map<string, LiveMatch>(); // por roomId
  private readonly byPlayer = new Map<string, string>(); // playerId -> roomId
  private readonly lock = new KeyedMutex();
  private timer: NodeJS.Timeout | null = null;

  constructor(private readonly o: MatchManagerOptions) {}

  // ------------------------------------------------------------ ciclo de vida

  startTicker(intervalMs = 2000): void {
    this.timer = setInterval(() => {
      void this.tick().catch((error) => this.o.log.error({ err: error }, 'falha no tick das partidas'));
    }, intervalMs);
    this.timer.unref();
  }

  stopTicker(): void {
    if (this.timer) clearInterval(this.timer);
    this.timer = null;
  }

  /** Recarrega as partidas em andamento após um reinício do servidor. */
  async restoreAll(): Promise<number> {
    const rows = await this.o.db.select().from(matches).where(eq(matches.status, 'playing'));
    let count = 0;
    for (const row of rows) {
      const members = await this.o.db
        .select({ playerId: roomMembers.playerId })
        .from(roomMembers)
        .where(eq(roomMembers.roomId, row.roomId));
      if (members.length === 0) {
        await this.o.db.update(matches).set({ status: 'abandoned', finishedAt: new Date() }).where(eq(matches.id, row.id));
        continue;
      }
      const present = new Set(members.map((m) => m.playerId));
      const [lastEvent] = await this.o.db
        .select({ seq: matchEvents.seq })
        .from(matchEvents)
        .where(eq(matchEvents.matchId, row.id))
        .orderBy(desc(matchEvents.seq))
        .limit(1);
      const live: LiveMatch = {
        id: row.id,
        roomId: row.roomId,
        match: Match.restore(this.o.board, row.state as MatchSnapshot),
        seats: row.seats,
        left: new Set(row.seats.flatMap((pid, i) => (present.has(pid) ? [] : [i]))),
        disconnectedAt: new Map(row.seats.map((_, i) => [i, Date.now()])),
        seq: lastEvent?.seq ?? 0,
      };
      this.register(live);
      count++;
    }
    return count;
  }

  private register(live: LiveMatch): void {
    this.live.set(live.roomId, live);
    live.seats.forEach((playerId, i) => {
      if (!live.left.has(i)) this.byPlayer.set(playerId, live.roomId);
    });
  }

  drop(roomId: string): void {
    const live = this.live.get(roomId);
    if (!live) return;
    live.seats.forEach((playerId) => {
      if (this.byPlayer.get(playerId) === roomId) this.byPlayer.delete(playerId);
    });
    this.live.delete(roomId);
  }

  hasLive(roomId: string): boolean {
    return this.live.has(roomId);
  }

  // ------------------------------------------------------------ início

  async start(
    room: RoomRow,
    members: { playerId: string; name: string; suspectId: string }[],
  ): Promise<void> {
    const seed = randomInt(1, 0xffffffff);
    const { match, events } = Match.create(
      this.o.board,
      room.config,
      members.map((m) => ({ playerId: m.playerId, name: m.name, suspectId: m.suspectId })),
      seed,
    );
    const snapshot = match.snapshot();
    const seats = members.map((m) => m.playerId);
    const matchId = await this.o.db.transaction(async (tx) => {
      const [row] = await tx
        .insert(matches)
        .values({ roomId: room.id, state: snapshot, seats, turnNumber: snapshot.turnNumber })
        .returning({ id: matches.id });
      await tx.update(rooms).set({ status: 'playing' }).where(eq(rooms.id, room.id));
      return row!.id;
    });
    const live: LiveMatch = {
      id: matchId,
      roomId: room.id,
      match,
      seats,
      left: new Set(),
      disconnectedAt: new Map(),
      seq: 0,
    };
    this.register(live);
    const order = events.find((e) => e.type === 'order_determined');
    live.seq = 1;
    seats.forEach((playerId, index) => {
      this.o.hub.send(playerId, {
        type: 'match_started',
        match_id: matchId,
        seq: live.seq,
        state: match.viewFor(index),
        order: order?.data.order ?? [],
        rolls: order?.data.rolls ?? {},
      });
    });
    await this.o.db.insert(matchEvents).values({
      matchId,
      seq: live.seq,
      type: 'match_started',
      payload: { order: order?.data.order, rolls: order?.data.rolls },
    });
  }

  // ------------------------------------------------------------ ações

  /**
   * Reenvia o estado da partida a quem (re)conectou. Roda sob o lock da partida para que o retrato e o
   * `seq` correspondam exatamente aos eventos já entregues; o cliente descarta eventos com seq menor ou igual.
   */
  async resume(playerId: string): Promise<void> {
    const roomId = this.byPlayer.get(playerId);
    const live = roomId ? this.live.get(roomId) : undefined;
    if (!live) return;
    await this.lock.run(live.id, async () => {
      const seat = live.seats.indexOf(playerId);
      if (seat < 0 || live.left.has(seat) || !this.live.has(live.roomId)) return;
      this.o.hub.send(playerId, {
        type: 'match_resumed',
        match_id: live.id,
        seq: live.seq,
        state: live.match.viewFor(seat),
      });
    });
  }

  async onPresence(playerId: string, connected: boolean): Promise<void> {
    const roomId = this.byPlayer.get(playerId);
    const live = roomId ? this.live.get(roomId) : undefined;
    if (!live) return;
    const seat = live.seats.indexOf(playerId);
    if (seat < 0) return;
    if (connected) live.disconnectedAt.delete(seat);
    else live.disconnectedAt.set(seat, Date.now());
    this.broadcast(live, [{ type: 'player_connection', data: { player_index: seat, connected } }]);
  }

  async handle(playerId: string, msg: ClientMessage): Promise<void> {
    const roomId = this.byPlayer.get(playerId);
    const live = roomId ? this.live.get(roomId) : undefined;
    if (!live) throw new AppError('no_match', 'Você não está em uma partida.');
    await this.lock.run(live.id, async () => {
      if (!this.live.has(live.roomId)) throw new AppError('no_match', 'A partida terminou.');
      const seat = live.seats.indexOf(playerId);
      if (seat < 0 || live.left.has(seat)) throw new AppError('no_match', 'Você não está nesta partida.');
      const before = live.match.snapshot();
      const result = this.dispatch(live, seat, msg);
      if (!result.ok) throw new AppError('illegal_action', result.error);
      await this.commitOrRollback(live, before, result.events);
    });
  }

  private dispatch(live: LiveMatch, seat: number, msg: ClientMessage): Result {
    const m = live.match;
    switch (msg.type) {
      case 'game.roll_dice':
        return m.rollDiceAction(seat);
      case 'game.move_to':
        if (msg.cell) return m.moveTo(seat, { cell: msg.cell });
        if (msg.room) return m.moveTo(seat, { room: msg.room });
        return { ok: false, error: 'Destino ausente.' };
      case 'game.secret_passage':
        return m.secretPassage(seat);
      case 'game.stay_suggest':
        return m.staySuggest(seat);
      case 'game.skip_suggestion':
        return m.skipSuggestion(seat);
      case 'game.suggest':
        return m.suggest(seat, msg.suspect, msg.weapon);
      case 'game.refute':
        return m.refute(seat, msg.card);
      case 'game.accuse':
        return m.accuse(seat, { suspect: msg.suspect, weapon: msg.weapon, room: msg.room });
      case 'game.end_turn':
        return m.endTurn(seat);
      default:
        return { ok: false, error: 'Ação desconhecida.' };
    }
  }

  async forfeitPlayer(roomId: string, playerId: string): Promise<void> {
    const live = this.live.get(roomId);
    if (!live) return;
    const seat = live.seats.indexOf(playerId);
    if (seat < 0) return;
    await this.lock.run(live.id, async () => {
      live.left.add(seat);
      this.byPlayer.delete(playerId);
      if (!this.live.has(roomId)) return;
      const before = live.match.snapshot();
      const result = live.match.forfeit(seat);
      await this.commitOrRollback(live, before, result.ok ? result.events : []);
    });
  }

  /** Se a gravação falhar, o motor volta ao estado anterior e nenhum evento é entregue. */
  private async commitOrRollback(live: LiveMatch, before: MatchSnapshot, events: GameEvent[]): Promise<void> {
    const seq = live.seq;
    try {
      await this.commit(live, events);
    } catch (error) {
      live.match = Match.restore(this.o.board, before);
      live.seq = seq;
      this.o.log.error({ err: error, matchId: live.id }, 'falha ao gravar a partida; ação desfeita');
      throw new AppError('internal', 'Não foi possível registrar a jogada. Tente novamente.');
    }
  }

  /** Persiste, entrega os eventos e resolve contestações automáticas e fim de jogo. */
  private async commit(live: LiveMatch, initial: GameEvent[]): Promise<void> {
    const events = [...initial];
    for (let guard = 0; guard < 16; guard++) {
      const s = live.match.s;
      if (s.phase !== 'REFUTATION_WAITING' || !s.pending) break;
      const refuter = s.pending.refuterIndex;
      if (refuter < 0 || !s.seats[refuter]?.abandoned) break;
      const auto = live.match.autoRefute(refuter);
      if (!auto.ok) break;
      events.push(...auto.events);
    }
    if (events.length === 0) return;
    const snapshot = live.match.snapshot();
    const base = live.seq;
    live.seq += events.length;
    await this.o.db.transaction(async (tx) => {
      await tx
        .update(matches)
        .set({ state: snapshot, turnNumber: snapshot.turnNumber, updatedAt: new Date() })
        .where(eq(matches.id, live.id));
      await tx.insert(matchEvents).values(
        events.map((e, i) => ({ matchId: live.id, seq: base + i + 1, type: e.type, payload: e.data })),
      );
    });
    this.broadcast(live, events, base);
    if (live.match.over) {
      // Os eventos já foram entregues: uma falha aqui não pode desfazer a jogada.
      await this.finalize(live).catch((error) =>
        this.o.log.error({ err: error, matchId: live.id }, 'falha ao encerrar a partida'),
      );
    }
  }

  private broadcast(live: LiveMatch, events: GameEvent[], baseSeq?: number): void {
    events.forEach((event, i) => {
      live.seats.forEach((playerId, seat) => {
        if (live.left.has(seat)) return;
        const extra = event.private?.seats.includes(seat) ? event.private.extra : {};
        this.o.hub.send(playerId, {
          type: 'game_event',
          name: event.type,
          // Presença não é persistida e não pode consumir a próxima sequência da partida.
          seq: baseSeq === undefined ? 0 : baseSeq + i + 1,
          data: { ...event.data, ...extra },
        });
      });
    });
  }

  private async finalize(live: LiveMatch): Promise<void> {
    const s = live.match.s;
    const winnerId = s.winnerIndex >= 0 ? live.seats[s.winnerIndex] : undefined;
    const present = live.seats.filter((_, i) => !live.left.has(i));
    await this.o.db.transaction(async (tx) => {
      await tx
        .update(matches)
        .set({ status: 'finished', winnerPlayerId: winnerId ?? null, finishedAt: new Date() })
        .where(eq(matches.id, live.id));
      await tx.update(rooms).set({ status: 'waiting' }).where(eq(rooms.id, live.roomId));
      if (present.length > 0) {
        await tx
          .update(roomMembers)
          .set({ ready: false })
          .where(and(eq(roomMembers.roomId, live.roomId), inArray(roomMembers.playerId, present)));
      }
    });
    this.drop(live.roomId);
    await this.o.notifyRoom(live.roomId);
  }

  // ------------------------------------------------------------ ausência

  async tick(now = Date.now()): Promise<void> {
    for (const live of [...this.live.values()]) {
      await this.lock.run(live.id, async () => {
        if (!this.live.has(live.roomId) || live.match.over) return;
        const actor = live.match.pendingActor();
        if (actor < 0) return;
        const since = live.disconnectedAt.get(actor);
        if (since === undefined || now - since < this.o.graceMs || this.o.hub.isOnline(live.seats[actor]!)) return;
        const refuting = live.match.phase === 'REFUTATION_WAITING';
        const before = live.match.snapshot();
        const result = refuting ? live.match.autoRefute(actor) : live.match.forfeit(actor);
        if (result.ok) await this.commitOrRollback(live, before, result.events);
      });
    }
  }
}
