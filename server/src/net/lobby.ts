import { randomInt } from 'node:crypto';
import { and, asc, eq, sql } from 'drizzle-orm';
import type { Db } from '../db/client.js';
import { roomMembers, rooms, players, type RoomConfig } from '../db/schema.js';
import { allowedSuspects, CARD_BY_ID, MIN_PLAYERS, maxPlayers } from '../game/catalog.js';
import { AppError } from './errors.js';
import type { Hub } from './hub.js';
import type { MatchManager } from './matches.js';
import { KeyedMutex } from './mutex.js';
import type { RoomConfigPatch } from './protocol.js';

export const DEFAULT_CONFIG: RoomConfig = {
  diceCount: 2,
  useEightSuspects: true,
  allowStayIfSummoned: true,
  requireHallForAccusation: false,
  autoMarkNotepad: true,
  preventRepeatSuggestion: true,
  rosaStarts: false,
};

const CODE_ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';

function makeCode(): string {
  let code = '';
  for (let i = 0; i < 5; i++) code += CODE_ALPHABET[randomInt(CODE_ALPHABET.length)];
  return code;
}

export function applyConfigPatch(base: RoomConfig, patch: RoomConfigPatch): RoomConfig {
  return {
    diceCount: patch.dice_count ?? base.diceCount,
    useEightSuspects: patch.use_eight_suspects ?? base.useEightSuspects,
    allowStayIfSummoned: patch.allow_stay_if_summoned ?? base.allowStayIfSummoned,
    requireHallForAccusation: patch.require_hall_for_accusation ?? base.requireHallForAccusation,
    autoMarkNotepad: patch.auto_mark_notepad ?? base.autoMarkNotepad,
    preventRepeatSuggestion: patch.prevent_repeat_suggestion ?? base.preventRepeatSuggestion,
    rosaStarts: patch.rosa_starts ?? base.rosaStarts,
  };
}

function configToWire(c: RoomConfig): Record<string, unknown> {
  return {
    dice_count: c.diceCount,
    use_eight_suspects: c.useEightSuspects,
    allow_stay_if_summoned: c.allowStayIfSummoned,
    require_hall_for_accusation: c.requireHallForAccusation,
    auto_mark_notepad: c.autoMarkNotepad,
    prevent_repeat_suggestion: c.preventRepeatSuggestion,
    rosa_starts: c.rosaStarts,
  };
}

export class RoomService {
  private readonly lock = new KeyedMutex();

  constructor(
    private readonly db: Db,
    private readonly hub: Hub,
    private readonly matches: MatchManager,
  ) {}

  // ------------------------------------------------------------ consultas

  async roomOf(playerId: string): Promise<string | null> {
    const [row] = await this.db
      .select({ roomId: roomMembers.roomId })
      .from(roomMembers)
      .where(eq(roomMembers.playerId, playerId));
    return row?.roomId ?? null;
  }

  async view(roomId: string): Promise<Record<string, unknown> | null> {
    const [room] = await this.db.select().from(rooms).where(eq(rooms.id, roomId));
    if (!room) return null;
    const members = await this.db
      .select({
        playerId: roomMembers.playerId,
        name: players.name,
        suspectId: roomMembers.suspectId,
        ready: roomMembers.ready,
        joinedAt: roomMembers.joinedAt,
      })
      .from(roomMembers)
      .innerJoin(players, eq(players.id, roomMembers.playerId))
      .where(eq(roomMembers.roomId, roomId))
      .orderBy(asc(roomMembers.joinedAt), asc(roomMembers.playerId));
    const readyCount = members.filter((m) => m.ready || m.playerId === room.hostId).length;
    return {
      id: room.id,
      code: room.code,
      name: room.name,
      status: room.status,
      host_id: room.hostId,
      config: configToWire(room.config),
      min_players: MIN_PLAYERS,
      max_players: maxPlayers(room.config.useEightSuspects),
      ready_count: readyCount,
      can_start: room.status === 'waiting' && readyCount >= MIN_PLAYERS,
      members: members.map((m) => ({
        player_id: m.playerId,
        name: m.name,
        suspect_id: m.suspectId,
        ready: m.ready || m.playerId === room.hostId,
        is_host: m.playerId === room.hostId,
        connected: this.hub.isOnline(m.playerId),
      })),
    };
  }

  async list(): Promise<Record<string, unknown>[]> {
    const rows = await this.db
      .select({
        id: rooms.id,
        code: rooms.code,
        name: rooms.name,
        config: rooms.config,
        hostName: players.name,
        count: sql<number>`(select count(*)::int from ${roomMembers} where ${roomMembers.roomId} = ${rooms.id})`,
      })
      .from(rooms)
      .innerJoin(players, eq(players.id, rooms.hostId))
      .where(eq(rooms.status, 'waiting'))
      .orderBy(asc(rooms.createdAt))
      .limit(50);
    return rows.map((r) => ({
      id: r.id,
      code: r.code,
      name: r.name,
      host_name: r.hostName,
      players: r.count,
      max_players: maxPlayers(r.config.useEightSuspects),
      config: configToWire(r.config),
    }));
  }

  async broadcast(roomId: string): Promise<void> {
    const view = await this.view(roomId);
    if (!view) return;
    const members = view.members as { player_id: string }[];
    for (const m of members) this.hub.send(m.player_id, { type: 'room_state', room: view });
  }

  // ------------------------------------------------------------ comandos

  async create(playerId: string, name: string | undefined, patch: RoomConfigPatch | undefined): Promise<string> {
    if (await this.roomOf(playerId)) throw new AppError('already_in_room', 'Você já está em uma sala.');
    const config = applyConfigPatch(DEFAULT_CONFIG, patch ?? {});
    const [host] = await this.db.select({ name: players.name }).from(players).where(eq(players.id, playerId));
    if (!host) throw new AppError('unknown_player', 'Jogador desconhecido.');
    const suspect = allowedSuspects(config.useEightSuspects)[0]!;
    for (let attempt = 0; attempt < 8; attempt++) {
      try {
        const roomId = await this.db.transaction(async (tx) => {
          const [room] = await tx
            .insert(rooms)
            .values({
              code: makeCode(),
              name: name ?? `Sala de ${host.name}`.slice(0, 40),
              hostId: playerId,
              config,
            })
            .returning({ id: rooms.id });
          await tx
            .insert(roomMembers)
            .values({ roomId: room!.id, playerId, suspectId: suspect, ready: true });
          return room!.id;
        });
        await this.broadcast(roomId);
        return roomId;
      } catch (error) {
        if (!isUniqueViolation(error, 'rooms_code_unique') && !isUniqueViolation(error, 'rooms_code')) throw error;
      }
    }
    throw new AppError('internal', 'Não foi possível gerar o código da sala.');
  }

  async join(playerId: string, rawCode: string): Promise<string> {
    const code = rawCode.trim().toUpperCase();
    const [found] = await this.db.select({ id: rooms.id }).from(rooms).where(eq(rooms.code, code));
    if (!found) throw new AppError('room_not_found', 'Sala não encontrada.');
    const roomId = found.id;
    await this.lock.run(roomId, async () => {
      const current = await this.roomOf(playerId);
      if (current === roomId) return;
      if (current) throw new AppError('already_in_room', 'Você já está em outra sala.');
      const [room] = await this.db.select().from(rooms).where(eq(rooms.id, roomId));
      if (!room) throw new AppError('room_not_found', 'Sala não encontrada.');
      if (room.status !== 'waiting') throw new AppError('room_started', 'A partida desta sala já começou.');
      const members = await this.db.select().from(roomMembers).where(eq(roomMembers.roomId, roomId));
      if (members.length >= maxPlayers(room.config.useEightSuspects)) {
        throw new AppError('room_full', 'A sala está cheia.');
      }
      const taken = new Set(members.map((m) => m.suspectId));
      const suspect = allowedSuspects(room.config.useEightSuspects).find((id) => !taken.has(id));
      if (!suspect) throw new AppError('room_full', 'A sala está cheia.');
      await this.db.insert(roomMembers).values({ roomId, playerId, suspectId: suspect, ready: false });
    });
    await this.broadcast(roomId);
    return roomId;
  }

  /** Sai da sala. Durante a partida o assento é abandonado. */
  async leave(playerId: string): Promise<void> {
    const roomId = await this.roomOf(playerId);
    if (!roomId) return;
    await this.lock.run(roomId, async () => {
      await this.matches.forfeitPlayer(roomId, playerId);
      await this.db
        .delete(roomMembers)
        .where(and(eq(roomMembers.roomId, roomId), eq(roomMembers.playerId, playerId)));
      const remaining = await this.db
        .select()
        .from(roomMembers)
        .where(eq(roomMembers.roomId, roomId))
        .orderBy(asc(roomMembers.joinedAt), asc(roomMembers.playerId));
      if (remaining.length === 0) {
        this.matches.drop(roomId);
        await this.db.delete(rooms).where(eq(rooms.id, roomId));
        return;
      }
      const [room] = await this.db.select().from(rooms).where(eq(rooms.id, roomId));
      if (room && room.hostId === playerId) {
        const next = remaining[0]!;
        await this.db.update(rooms).set({ hostId: next.playerId }).where(eq(rooms.id, roomId));
        await this.db
          .update(roomMembers)
          .set({ ready: true })
          .where(and(eq(roomMembers.roomId, roomId), eq(roomMembers.playerId, next.playerId)));
      }
    });
    this.hub.send(playerId, { type: 'left_room' });
    await this.broadcast(roomId);
  }

  private async requireWaitingRoom(playerId: string): Promise<{ roomId: string; room: typeof rooms.$inferSelect }> {
    const roomId = await this.roomOf(playerId);
    if (!roomId) throw new AppError('not_in_room', 'Você não está em uma sala.');
    const [room] = await this.db.select().from(rooms).where(eq(rooms.id, roomId));
    if (!room) throw new AppError('room_not_found', 'Sala não encontrada.');
    if (room.status !== 'waiting') throw new AppError('room_started', 'A partida já começou.');
    return { roomId, room };
  }

  async setReady(playerId: string, ready: boolean): Promise<void> {
    const { roomId } = await this.requireWaitingRoom(playerId);
    await this.db
      .update(roomMembers)
      .set({ ready })
      .where(and(eq(roomMembers.roomId, roomId), eq(roomMembers.playerId, playerId)));
    await this.broadcast(roomId);
  }

  async setSuspect(playerId: string, suspectId: string): Promise<void> {
    const { roomId, room } = await this.requireWaitingRoom(playerId);
    const card = CARD_BY_ID.get(suspectId);
    if (!card || card.category !== 'suspect' || (!room.config.useEightSuspects && !card.classicSix)) {
      throw new AppError('invalid_suspect', 'Suspeito inválido para esta sala.');
    }
    await this.lock.run(roomId, async () => {
      const [taken] = await this.db
        .select()
        .from(roomMembers)
        .where(and(eq(roomMembers.roomId, roomId), eq(roomMembers.suspectId, suspectId)));
      if (taken && taken.playerId !== playerId) {
        throw new AppError('suspect_taken', 'Esse suspeito já foi escolhido.');
      }
      await this.db
        .update(roomMembers)
        .set({ suspectId })
        .where(and(eq(roomMembers.roomId, roomId), eq(roomMembers.playerId, playerId)));
    });
    await this.broadcast(roomId);
  }

  async setConfig(playerId: string, patch: RoomConfigPatch): Promise<void> {
    const { roomId, room } = await this.requireWaitingRoom(playerId);
    if (room.hostId !== playerId) throw new AppError('not_host', 'Apenas quem criou a sala pode mudar as regras.');
    const next = applyConfigPatch(room.config, patch);
    await this.lock.run(roomId, async () => {
      const members = await this.db
        .select()
        .from(roomMembers)
        .where(eq(roomMembers.roomId, roomId))
        .orderBy(asc(roomMembers.joinedAt));
      if (members.length > maxPlayers(next.useEightSuspects)) {
        throw new AppError('too_many_players', 'Há jogadores demais para o modo clássico (máximo de 6).');
      }
      await this.db.transaction(async (tx) => {
        if (!next.useEightSuspects) {
          // Quem escolheu um suspeito exclusivo do modo completo recebe outro livre.
          const allowed = allowedSuspects(false);
          const used = new Set(members.filter((m) => allowed.includes(m.suspectId)).map((m) => m.suspectId));
          for (const member of members) {
            if (allowed.includes(member.suspectId)) continue;
            const replacement = allowed.find((id) => !used.has(id))!;
            used.add(replacement);
            await tx
              .update(roomMembers)
              .set({ suspectId: replacement })
              .where(and(eq(roomMembers.roomId, roomId), eq(roomMembers.playerId, member.playerId)));
          }
        }
        await tx.update(rooms).set({ config: next }).where(eq(rooms.id, roomId));
      });
    });
    await this.broadcast(roomId);
  }

  async start(playerId: string): Promise<void> {
    const { roomId } = await this.requireWaitingRoom(playerId);
    await this.lock.run(roomId, async () => {
      const [room] = await this.db.select().from(rooms).where(eq(rooms.id, roomId));
      if (!room || room.status !== 'waiting') throw new AppError('room_started', 'A partida já começou.');
      if (room.hostId !== playerId) throw new AppError('not_host', 'Apenas quem criou a sala pode iniciar a partida.');
      const members = await this.db
        .select({
          playerId: roomMembers.playerId,
          suspectId: roomMembers.suspectId,
          ready: roomMembers.ready,
          name: players.name,
        })
        .from(roomMembers)
        .innerJoin(players, eq(players.id, roomMembers.playerId))
        .where(eq(roomMembers.roomId, roomId))
        .orderBy(asc(roomMembers.joinedAt), asc(roomMembers.playerId));
      const ready = members.filter((m) => m.ready || m.playerId === room.hostId);
      if (ready.length < MIN_PLAYERS) {
        throw new AppError('not_enough_ready', `São necessários ao menos ${MIN_PLAYERS} jogadores prontos.`);
      }
      const offline = ready.find((m) => !this.hub.isOnline(m.playerId));
      if (offline) throw new AppError('player_offline', `${offline.name} está desconectado.`);
      // Quem não ficou pronto sai da sala antes do início.
      const excluded = members.filter((m) => !ready.includes(m));
      for (const m of excluded) {
        await this.db
          .delete(roomMembers)
          .where(and(eq(roomMembers.roomId, roomId), eq(roomMembers.playerId, m.playerId)));
      }
      await this.matches.start(room, ready);
      for (const m of excluded) this.hub.send(m.playerId, { type: 'left_room', reason: 'not_ready' });
    });
    await this.broadcast(roomId);
  }
}

function isUniqueViolation(error: unknown, constraint: string): boolean {
  const e = error as { code?: string; constraint?: string; cause?: { code?: string; constraint?: string } };
  const source = e.cause ?? e;
  return source.code === '23505' && (source.constraint ?? '').includes(constraint);
}
