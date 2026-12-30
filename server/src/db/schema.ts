import {
  boolean,
  index,
  integer,
  jsonb,
  pgEnum,
  pgTable,
  primaryKey,
  serial,
  text,
  timestamp,
  uniqueIndex,
  uuid,
  varchar,
} from 'drizzle-orm/pg-core';

export const roomStatus = pgEnum('room_status', ['waiting', 'playing']);
export const matchStatus = pgEnum('match_status', ['playing', 'finished', 'abandoned']);

/** Jogadores convidados. O token em texto puro só existe no cliente; aqui fica o hash SHA-256. */
export const players = pgTable('players', {
  id: uuid('id').primaryKey().defaultRandom(),
  name: varchar('name', { length: 22 }).notNull(),
  tokenHash: text('token_hash').notNull().unique(),
  createdAt: timestamp('created_at', { withTimezone: true }).notNull().defaultNow(),
  lastSeenAt: timestamp('last_seen_at', { withTimezone: true }).notNull().defaultNow(),
});

export const rooms = pgTable('rooms', {
  id: uuid('id').primaryKey().defaultRandom(),
  code: varchar('code', { length: 6 }).notNull().unique(),
  name: varchar('name', { length: 40 }).notNull(),
  hostId: uuid('host_id')
    .notNull()
    .references(() => players.id),
  status: roomStatus('status').notNull().default('waiting'),
  config: jsonb('config').$type<RoomConfig>().notNull(),
  createdAt: timestamp('created_at', { withTimezone: true }).notNull().defaultNow(),
});

export const roomMembers = pgTable(
  'room_members',
  {
    roomId: uuid('room_id')
      .notNull()
      .references(() => rooms.id, { onDelete: 'cascade' }),
    playerId: uuid('player_id')
      .notNull()
      .references(() => players.id),
    suspectId: varchar('suspect_id', { length: 32 }).notNull(),
    ready: boolean('ready').notNull().default(false),
    joinedAt: timestamp('joined_at', { withTimezone: true }).notNull().defaultNow(),
  },
  (t) => [
    primaryKey({ columns: [t.roomId, t.playerId] }),
    // Um jogador participa de uma sala por vez e cada suspeito é único na sala.
    uniqueIndex('room_members_player_unique').on(t.playerId),
    uniqueIndex('room_members_suspect_unique').on(t.roomId, t.suspectId),
  ],
);

export const matches = pgTable(
  'matches',
  {
    id: uuid('id').primaryKey().defaultRandom(),
    roomId: uuid('room_id')
      .notNull()
      .references(() => rooms.id, { onDelete: 'cascade' }),
    status: matchStatus('status').notNull().default('playing'),
    /** Estado completo e privado do motor (inclui envelope e mãos). Nunca enviado aos clientes. */
    state: jsonb('state').$type<unknown>().notNull(),
    /** playerId por índice de assento. */
    seats: jsonb('seats').$type<string[]>().notNull(),
    winnerPlayerId: uuid('winner_player_id').references(() => players.id),
    turnNumber: integer('turn_number').notNull().default(0),
    startedAt: timestamp('started_at', { withTimezone: true }).notNull().defaultNow(),
    updatedAt: timestamp('updated_at', { withTimezone: true }).notNull().defaultNow(),
    finishedAt: timestamp('finished_at', { withTimezone: true }),
  },
  (t) => [index('matches_room_idx').on(t.roomId), index('matches_status_idx').on(t.status)],
);

export const matchEvents = pgTable(
  'match_events',
  {
    id: serial('id').primaryKey(),
    matchId: uuid('match_id')
      .notNull()
      .references(() => matches.id, { onDelete: 'cascade' }),
    seq: integer('seq').notNull(),
    type: varchar('type', { length: 40 }).notNull(),
    /** Somente dados públicos do evento. */
    payload: jsonb('payload').$type<unknown>().notNull(),
    createdAt: timestamp('created_at', { withTimezone: true }).notNull().defaultNow(),
  },
  (t) => [uniqueIndex('match_events_seq_unique').on(t.matchId, t.seq)],
);

export interface RoomConfig {
  diceCount: 1 | 2;
  useEightSuspects: boolean;
  allowStayIfSummoned: boolean;
  requireHallForAccusation: boolean;
  autoMarkNotepad: boolean;
  preventRepeatSuggestion: boolean;
  rosaStarts: boolean;
}
