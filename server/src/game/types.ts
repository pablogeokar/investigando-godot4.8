import type { RoomConfig } from '../db/schema.js';
import type { Cell } from './board.js';

export type { RoomConfig };

export const PHASES = [
  'IDLE',
  'SETUP',
  'ROLL_FOR_ORDER',
  'TURN_START',
  'ROLLING_DICE',
  'SELECTING_MOVE',
  'MOVING_PAWN',
  'SUGGESTION_PHASE',
  'REFUTATION_WAITING',
  'ACCUSATION_PHASE',
  'END_TURN',
  'GAME_OVER',
] as const;
export type Phase = (typeof PHASES)[number];

export interface Guess {
  suspect: string;
  weapon: string;
  room: string;
}

export interface SuggestionRecord {
  turnNumber: number;
  suggesterIndex: number;
  suspectId: string;
  weaponId: string;
  roomId: string;
  refuterIndex: number;
  passedPlayerIndices: number[];
  shownCardId: string;
}

export interface Seat {
  index: number;
  playerId: string;
  name: string;
  suspectId: string;
  hand: string[];
  eliminated: boolean;
  /** Saiu da partida ou ficou desconectado além da tolerância. Suas contestações são automáticas. */
  abandoned: boolean;
  wasSummonedToRoom: string;
  lastRoomLeftThisTurn: string;
  lastSuggestionKey: string;
}

/** Estado completo e privado da partida. Serializável em JSON. */
export interface MatchSnapshot {
  config: RoomConfig;
  seats: Seat[];
  envelope: Guess;
  pawnCells: Record<string, Cell>;
  pawnRooms: Record<string, string>;
  weapons: Record<string, string>;
  phase: Phase;
  turnNumber: number;
  currentIndex: number;
  dice: number[];
  history: SuggestionRecord[];
  pending: SuggestionRecord | null;
  winnerIndex: number;
  rngState: number;
}

/** Evento emitido pelo motor. `private` acrescenta campos para os assentos listados. */
export interface GameEvent {
  type: string;
  data: Record<string, unknown>;
  private?: { seats: number[]; extra: Record<string, unknown> };
}

export type Result = { ok: true; events: GameEvent[] } | { ok: false; error: string };

export type Destination = { cell: Cell } | { room: string };

export interface Actions {
  can_roll: boolean;
  can_secret_passage: boolean;
  secret_target: string;
  can_stay_suggest: boolean;
  can_accuse: boolean;
  doors_blocked: boolean;
}
