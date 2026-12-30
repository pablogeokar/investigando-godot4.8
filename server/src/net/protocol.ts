import { z } from 'zod';

/**
 * Protocolo WebSocket (JSON, uma mensagem por frame de texto).
 *
 * Cliente -> servidor: `{ type, id?, ...campos }`. O servidor responde com `ok` ou `error` repetindo `id`.
 * Servidor -> cliente: `hello`, `rooms`, `room_state`, `left_room`, `match_started`, `match_resumed`,
 * `game_event`, `player_connection`, `pong`, `ok`, `error`.
 */

const name = z
  .string()
  .transform((v) => v.replace(/[\u0000-\u001f\u007f]/g, '').replace(/\s+/g, ' ').trim())
  .pipe(z.string().min(1).max(22));

const roomName = z
  .string()
  .transform((v) => v.replace(/[\u0000-\u001f\u007f]/g, '').replace(/\s+/g, ' ').trim())
  .pipe(z.string().min(1).max(40));

const id = z.string().min(1).max(40);
const cardId = z.string().min(1).max(32).regex(/^[a-z_]+$/);
const msgId = z.union([z.string().max(40), z.number()]).optional();

export const roomConfigPatch = z
  .object({
    dice_count: z.union([z.literal(1), z.literal(2)]),
    use_eight_suspects: z.boolean(),
    allow_stay_if_summoned: z.boolean(),
    require_hall_for_accusation: z.boolean(),
    auto_mark_notepad: z.boolean(),
    prevent_repeat_suggestion: z.boolean(),
    rosa_starts: z.boolean(),
  })
  .partial();
export type RoomConfigPatch = z.infer<typeof roomConfigPatch>;

const cell = z.tuple([z.number().int().min(0).max(27), z.number().int().min(0).max(27)]);

export const clientMessage = z.discriminatedUnion('type', [
  z.object({ type: z.literal('auth'), id: msgId, token: z.string().min(16).max(128).optional(), name }),
  z.object({ type: z.literal('ping'), id: msgId }),
  z.object({ type: z.literal('lobby.list'), id: msgId }),
  z.object({ type: z.literal('room.create'), id: msgId, name: roomName.optional(), config: roomConfigPatch.optional() }),
  z.object({ type: z.literal('room.join'), id: msgId, code: z.string().trim().min(4).max(8) }),
  z.object({ type: z.literal('room.leave'), id: msgId }),
  z.object({ type: z.literal('room.ready'), id: msgId, ready: z.boolean() }),
  z.object({ type: z.literal('room.suspect'), id: msgId, suspect_id: cardId }),
  z.object({ type: z.literal('room.config'), id: msgId, config: roomConfigPatch }),
  z.object({ type: z.literal('room.start'), id: msgId }),
  z.object({ type: z.literal('match.sync'), id: msgId }),
  z.object({ type: z.literal('game.roll_dice'), id: msgId }),
  z.object({
    type: z.literal('game.move_to'),
    id: msgId,
    cell: cell.optional(),
    room: id.optional(),
  }),
  z.object({ type: z.literal('game.secret_passage'), id: msgId }),
  z.object({ type: z.literal('game.stay_suggest'), id: msgId }),
  z.object({ type: z.literal('game.skip_suggestion'), id: msgId }),
  z.object({ type: z.literal('game.suggest'), id: msgId, suspect: cardId, weapon: cardId }),
  z.object({ type: z.literal('game.refute'), id: msgId, card: cardId }),
  z.object({ type: z.literal('game.accuse'), id: msgId, suspect: cardId, weapon: cardId, room: cardId }),
  z.object({ type: z.literal('game.end_turn'), id: msgId }),
]);
export type ClientMessage = z.infer<typeof clientMessage>;

export function sanitizeName(raw: string): string | null {
  const parsed = name.safeParse(raw);
  return parsed.success ? parsed.data : null;
}
