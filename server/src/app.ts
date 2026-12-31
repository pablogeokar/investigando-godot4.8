import cors from '@fastify/cors';
import websocket from '@fastify/websocket';
import Fastify, { type FastifyInstance } from 'fastify';
import { ZodError } from 'zod';
import { authenticate } from './auth.js';
import type { Config } from './config.js';
import type { Db } from './db/client.js';
import { Board } from './game/board.js';
import { AppError } from './net/errors.js';
import { Hub, type Connection } from './net/hub.js';
import { RoomService } from './net/lobby.js';
import { MatchManager } from './net/matches.js';
import { clientMessage, type ClientMessage } from './net/protocol.js';

const AUTH_TIMEOUT_MS = 5000;
const HEARTBEAT_MS = 20_000;
const MAX_PAYLOAD = 16 * 1024;
const BUCKET_SIZE = 40;
const REFILL_PER_SEC = 20;
const WAITING_ROOM_GRACE_MS = 20_000;

export interface AppContext {
  app: FastifyInstance;
  hub: Hub;
  rooms: RoomService;
  matches: MatchManager;
}

export async function buildApp(config: Config, db: Db): Promise<AppContext> {
  const app = Fastify({
    logger: { level: config.LOG_LEVEL },
  });
  await app.register(cors, { origin: true });
  await app.register(websocket, { options: { maxPayload: MAX_PAYLOAD } });

  const board = Board.load(config.BOARD_LAYOUT_PATH);
  const hub = new Hub();
  let rooms!: RoomService;
  const matches = new MatchManager({
    db,
    hub,
    board,
    graceMs: config.DISCONNECT_GRACE_MS,
    log: app.log,
    notifyRoom: (roomId) => rooms.broadcast(roomId),
  });
  rooms = new RoomService(db, hub, matches);
  const leaveTimers = new Map<string, NodeJS.Timeout>();

  app.get('/health', async () => ({ status: 'ok', online: hub.all().length }));
  app.get('/rooms', async () => ({ rooms: await rooms.list() }));

  app.get('/ws', { websocket: true }, (socket) => {
    const conn: Connection = {
      socket,
      playerId: null,
      name: '',
      alive: true,
      tokens: BUCKET_SIZE,
      lastRefill: Date.now(),
    };
    const authTimer = setTimeout(() => {
      if (!conn.playerId) socket.close(4001, 'auth timeout');
    }, AUTH_TIMEOUT_MS);
    const heartbeat = setInterval(() => {
      if (!conn.alive) return socket.terminate();
      conn.alive = false;
      socket.ping();
    }, HEARTBEAT_MS);
    socket.on('pong', () => {
      conn.alive = true;
    });

    const reply = (id: ClientMessage['id'], extra: Record<string, unknown> = {}): void =>
      hub.sendTo(conn, { type: 'ok', ...(id !== undefined ? { id } : {}), ...extra });
    const fail = (id: unknown, code: string, message: string): void =>
      hub.sendTo(conn, { type: 'error', ...(id !== undefined ? { id } : {}), code, message });

    // Mensagens de um mesmo cliente são processadas em ordem.
    let queue: Promise<void> = Promise.resolve();
    socket.on('message', (data, isBinary) => {
      queue = queue.then(() => onMessage(data, isBinary)).catch((error) => app.log.error({ err: error }));
    });

    async function onMessage(data: unknown, isBinary: boolean): Promise<void> {
      if (isBinary) return fail(undefined, 'bad_message', 'Somente texto JSON é aceito.');
      const now = Date.now();
      conn.tokens = Math.min(BUCKET_SIZE, conn.tokens + ((now - conn.lastRefill) / 1000) * REFILL_PER_SEC);
      conn.lastRefill = now;
      if (conn.tokens < 1) return fail(undefined, 'rate_limited', 'Muitas mensagens. Desacelere.');
      conn.tokens -= 1;

      let msg: ClientMessage;
      let rawId: unknown;
      try {
        const json: unknown = JSON.parse(String(data));
        rawId = (json as { id?: unknown } | null)?.id;
        msg = clientMessage.parse(json);
      } catch (error) {
        const detail = error instanceof ZodError ? error.issues[0]?.message ?? 'inválida' : 'JSON inválido';
        return fail(rawId, 'bad_message', `Mensagem inválida: ${detail}`);
      }
      try {
        await route(msg);
      } catch (error) {
        if (error instanceof AppError) return fail(msg.id, error.code, error.message);
        app.log.error({ err: error }, 'erro ao tratar mensagem');
        fail(msg.id, 'internal', 'Erro interno do servidor.');
      }
    }

    async function route(msg: ClientMessage): Promise<void> {
      if (msg.type === 'ping') return void hub.sendTo(conn, { type: 'pong', ...(msg.id !== undefined ? { id: msg.id } : {}) });
      if (msg.type === 'auth') return login(msg);
      const playerId = conn.playerId;
      if (!playerId) throw new AppError('unauthenticated', 'Envie "auth" primeiro.');

      switch (msg.type) {
        case 'lobby.list':
          hub.sendTo(conn, { type: 'rooms', rooms: await rooms.list() });
          return reply(msg.id);
        case 'room.create':
          await rooms.create(playerId, msg.name, msg.config);
          return reply(msg.id);
        case 'room.join':
          await rooms.join(playerId, msg.code);
          return reply(msg.id);
        case 'room.leave':
          await rooms.leave(playerId);
          return reply(msg.id);
        case 'room.ready':
          await rooms.setReady(playerId, msg.ready);
          return reply(msg.id);
        case 'room.suspect':
          await rooms.setSuspect(playerId, msg.suspect_id);
          return reply(msg.id);
        case 'room.config':
          await rooms.setConfig(playerId, msg.config);
          return reply(msg.id);
        case 'room.start':
          await rooms.start(playerId);
          return reply(msg.id);
        case 'match.sync':
          await matches.resume(playerId);
          return reply(msg.id);
        default:
          await matches.handle(playerId, msg);
          return reply(msg.id);
      }
    }

    async function login(msg: Extract<ClientMessage, { type: 'auth' }>): Promise<void> {
      if (conn.playerId) throw new AppError('already_authenticated', 'Conexão já autenticada.');
      const identity = await authenticate(db, msg.token, msg.name);
      clearTimeout(authTimer);
      conn.name = identity.name;
      const previous = hub.attach(conn, identity.id);
      if (previous) previous.socket.close(4000, 'replaced');
      const pending = leaveTimers.get(identity.id);
      if (pending) {
        clearTimeout(pending);
        leaveTimers.delete(identity.id);
      }
      const roomId = await rooms.roomOf(identity.id);
      hub.sendTo(conn, {
        type: 'hello',
        ...(msg.id !== undefined ? { id: msg.id } : {}),
        player: { id: identity.id, name: identity.name },
        ...(identity.token ? { token: identity.token } : {}),
        room: roomId ? await rooms.view(roomId) : null,
      });
      if (roomId) {
        await matches.resume(identity.id);
        if (hub.get(identity.id) !== conn) return;
        await matches.onPresence(identity.id, true);
        await rooms.broadcast(roomId);
      }
    }

    socket.on('close', () => {
      clearTimeout(authTimer);
      clearInterval(heartbeat);
      const playerId = conn.playerId;
      if (!playerId || !hub.detach(conn)) return;
      void (async () => {
        const roomId = await rooms.roomOf(playerId);
        // O jogador pode ter aberto outro socket durante a consulta ao banco.
        if (!roomId || hub.isOnline(playerId)) return;
        if (matches.hasLive(roomId)) {
          await matches.onPresence(playerId, false);
          return;
        }
        // Sala em espera: mantém o lugar por pouco tempo para permitir reconexão.
        await rooms.broadcast(roomId);
        const timer = setTimeout(() => {
          leaveTimers.delete(playerId);
          if (!hub.isOnline(playerId)) void rooms.leave(playerId).catch((e) => app.log.error({ err: e }));
        }, WAITING_ROOM_GRACE_MS);
        timer.unref();
        leaveTimers.set(playerId, timer);
      })().catch((error) => app.log.error({ err: error }, 'falha ao tratar desconexão'));
    });
  });

  app.addHook('onClose', async () => {
    matches.stopTicker();
    for (const timer of leaveTimers.values()) clearTimeout(timer);
  });

  return { app, hub, rooms, matches };
}

export { authenticate };
