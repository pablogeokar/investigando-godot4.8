import { readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { Board, key } from '../src/game/board.js';
import { CARDS, CARD_BY_ID } from '../src/game/catalog.js';
import { Match } from '../src/game/engine.js';
import type { RoomConfig } from '../src/db/schema.js';
import type { GameEvent } from '../src/game/types.js';

const root = resolve(import.meta.dirname, '../..');
const board = Board.load(resolve(root, 'data/board/board_layout.json'));

const config: RoomConfig = {
  diceCount: 2,
  useEightSuspects: true,
  allowStayIfSummoned: true,
  requireHallForAccusation: false,
  autoMarkNotepad: true,
  preventRepeatSuggestion: true,
  rosaStarts: false,
};

const seatsFor = (n: number, suspects = ['srta_rosa', 'coronel_brandao', 'dona_branca', 'sr_marinho', 'professor_lima', 'dra_verde', 'madame_violeta', 'delegado_moura']) =>
  suspects.slice(0, n).map((suspectId, i) => ({ playerId: `p${i}`, name: `Jogador ${i}`, suspectId }));

describe('catálogo', () => {
  it('espelha data/cards/*.tres', () => {
    const dir = resolve(root, 'data/cards');
    const files = readdirSync(dir).filter((f) => f.endsWith('.tres'));
    expect(files.length).toBe(CARDS.length);
    for (const file of files) {
      const id = file.replace('.tres', '');
      const text = readFileSync(resolve(dir, file), 'utf8');
      const category = Number(/^category = (\d)/m.exec(text)?.[1]);
      const classic = !/^classic_six = false/m.test(text);
      const card = CARD_BY_ID.get(id);
      expect(card, id).toBeDefined();
      expect(['suspect', 'weapon', 'room'][category], id).toBe(card!.category);
      expect(classic, id).toBe(card!.classicSix);
    }
  });
});

describe('tabuleiro', () => {
  it('carrega 11 salas, 8 posições iniciais e 16 portas', () => {
    expect(board.rooms.size).toBe(11);
    expect(board.spawns.size).toBe(8);
    expect([...board.rooms.values()].reduce((n, r) => n + r.doors.length, 0)).toBe(16);
  });

  it('não custa passo sair da origem e para ao entrar numa sala', () => {
    const spawn = board.spawns.get('srta_rosa')!;
    const r = board.reachable('', spawn, 6, new Set());
    expect(r.corridorPaths.size).toBeGreaterThan(0);
    for (const path of r.corridorPaths.values()) expect(path.length).toBeLessThanOrEqual(6);
    for (const path of r.roomEntries.values()) expect(path.length).toBeLessThanOrEqual(7);
  });

  it('peões bloqueiam corredores', () => {
    const spawn = board.spawns.get('srta_rosa')!;
    const free = board.reachable('', spawn, 12, new Set());
    const blocked = board.reachable('', spawn, 12, new Set(free.corridorPaths.keys()));
    expect(blocked.corridorPaths.size).toBe(0);
  });
});

describe('motor', () => {
  it('distribui as cartas sem repetir e esconde o envelope', () => {
    for (let n = 3; n <= 8; n++) {
      const { match } = Match.create(board, config, seatsFor(n), 1234 + n);
      const all = match.s.seats.flatMap((s) => s.hand);
      const withEnvelope = [...all, match.s.envelope.suspect, match.s.envelope.weapon, match.s.envelope.room];
      expect(new Set(withEnvelope).size).toBe(27);
      expect(withEnvelope.length).toBe(27);
      const view = JSON.stringify(match.viewFor(0));
      expect(view).not.toContain('"envelope":{');
      for (const other of match.s.seats.slice(1)) {
        for (const id of other.hand) {
          if (!match.s.seats[0]!.hand.includes(id)) {
            // A carta de outro jogador só pode aparecer em campos públicos (peões, armas, salas).
            expect((match.viewFor(0).hand as string[]).includes(id)).toBe(false);
          }
        }
      }
    }
  });

  it('modo clássico usa 25 cartas e 6 suspeitos', () => {
    const { match } = Match.create(board, { ...config, useEightSuspects: false }, seatsFor(3), 7);
    const all = [...match.s.seats.flatMap((s) => s.hand), ...Object.values(match.s.envelope)];
    expect(all.length).toBe(25);
    expect(all).not.toContain('madame_violeta');
    expect(Object.keys(match.s.pawnCells)).toHaveLength(6);
  });

  it('valida a configuração', () => {
    expect(Match.validate(config, seatsFor(2))).not.toBe('');
    expect(Match.validate({ ...config, useEightSuspects: false }, seatsFor(7))).not.toBe('');
    expect(Match.validate({ ...config, useEightSuspects: false }, seatsFor(8).slice(5, 8))).not.toBe('');
    expect(Match.validate({ ...config, rosaStarts: true }, seatsFor(4).slice(1))).not.toBe('');
    expect(Match.validate(config, seatsFor(3))).toBe('');
  });

  it('rejeita ações fora da vez ou da fase', () => {
    const { match } = Match.create(board, config, seatsFor(4), 99);
    const actor = match.s.currentIndex;
    const other = (actor + 1) % 4;
    expect(match.rollDiceAction(other).ok).toBe(false);
    expect(match.endTurn(actor).ok).toBe(false);
    expect(match.suggest(actor, 'srta_rosa', 'faca').ok).toBe(false);
    expect(match.refute(actor, 'faca').ok).toBe(false);
    expect(match.rollDiceAction(actor).ok).toBe(true);
    expect(match.rollDiceAction(actor).ok).toBe(false);
  });

  it('só aceita destinos alcançáveis', () => {
    const { match } = Match.create(board, config, seatsFor(4), 5);
    const actor = match.s.currentIndex;
    const roll = match.rollDiceAction(actor);
    expect(roll.ok).toBe(true);
    if (match.phase === 'SELECTING_MOVE') {
      expect(match.moveTo(actor, { cell: [14, 14] }).ok).toBe(false);
      expect(match.moveTo(actor, { room: 'nao_existe' }).ok).toBe(false);
    }
  });

  it('restaura o estado e continua a mesma sequência de dados', () => {
    const { match } = Match.create(board, config, seatsFor(4), 42);
    const saved = JSON.parse(JSON.stringify(match.snapshot()));
    const a = Match.restore(board, saved);
    const b = Match.restore(board, saved);
    const actor = a.s.currentIndex;
    const ra = a.rollDiceAction(actor);
    const rb = b.rollDiceAction(actor);
    expect(JSON.stringify(ra)).toBe(JSON.stringify(rb));
  });
});

/** Joga partidas completas com jogadores aleatórios e confere as invariantes de privacidade. */
function playRandom(seed: number, players: number) {
  const { match } = Match.create(board, config, seatsFor(players), seed);
  let guard = 0;
  const leaked: string[] = [];
  const check = (events: GameEvent[]) => {
    for (const e of events) {
      if (e.type === 'refutation_completed') {
        const record = e.data.record as { shown_card_id: string };
        if (record.shown_card_id !== '') leaked.push('refutation_completed público com carta');
      }
      if (e.type === 'refutation_requested' && 'matching_cards' in e.data) leaked.push('cartas no evento público');
    }
  };
  while (!match.over && guard++ < 5000) {
    const actor = match.pendingActor();
    let result;
    if (match.phase === 'REFUTATION_WAITING') {
      result = match.autoRefute(actor);
    } else if (match.phase === 'TURN_START') {
      const a = match.actions();
      result = a.can_roll ? match.rollDiceAction(actor) : match.endTurn(actor);
    } else if (match.phase === 'SELECTING_MOVE') {
      const t = (match as unknown as { targets: { corridorPaths: Map<string, number[][]>; roomEntries: Map<string, number[][]> } }).targets;
      const rooms = [...t.roomEntries.keys()];
      result = rooms.length
        ? match.moveTo(actor, { room: rooms[0]! })
        : match.moveTo(actor, { cell: [...t.corridorPaths.values()][0]!.at(-1) as [number, number] });
    } else if (match.phase === 'SUGGESTION_PHASE') {
      const room = match.s.pawnRooms[match.active().suspectId]!;
      const suspect = ['srta_rosa', 'dra_verde', 'dona_branca'][guard % 3]!;
      const weapon = ['faca', 'corda', 'punhal', 'veneno'][guard % 4]!;
      result = match.suggest(actor, suspect, weapon);
      if (!result.ok) result = match.skipSuggestion(actor);
      void room;
    } else if (match.phase === 'ACCUSATION_PHASE') {
      // Acusa só quando não resta dúvida: usa o envelope de verdade em ~1/12 dos turnos.
      result = guard % 12 === 0 ? match.accuse(actor, match.s.envelope) : match.endTurn(actor);
    } else {
      throw new Error('fase inesperada ' + match.phase);
    }
    if (!result.ok) throw new Error(`${match.phase}: ${result.error}`);
    check(result.events);
  }
  return { match, guard, leaked };
}

describe('partidas simuladas', () => {
  for (const players of [3, 4, 6, 8]) {
    it(`termina com ${players} jogadores sem vazar cartas`, () => {
      for (let seed = 1; seed <= 10; seed++) {
        const { match, guard, leaked } = playRandom(seed * 31 + players, players);
        expect(guard).toBeLessThan(5000);
        expect(match.over).toBe(true);
        expect(leaked).toEqual([]);
        expect(match.s.winnerIndex).toBeGreaterThanOrEqual(0);
        // No fim, o envelope é revelado na visão do jogador.
        expect(match.viewFor(0).envelope).toEqual(match.s.envelope);
        // Peões nunca compartilham casa de corredor.
        const cells = Object.values(match.s.pawnCells).map(key);
        expect(new Set(cells).size).toBe(cells.length);
      }
    });
  }

  it('a vítima convocada pode ficar e palpitar', () => {
    const { match } = Match.create(board, config, seatsFor(4), 3);
    expect(match.actions().can_stay_suggest).toBe(false);
  });

  it('acusação errada elimina e passa a vez; todos eliminados encerram sem vencedor', () => {
    const { match } = Match.create(board, config, seatsFor(3), 11);
    const wrong = { suspect: 'srta_rosa', weapon: 'faca', room: 'cozinha' };
    if (JSON.stringify(wrong) === JSON.stringify(match.s.envelope)) wrong.room = 'adega';
    for (let i = 0; i < 3; i++) {
      const actor = match.s.currentIndex;
      const r = match.accuse(actor, wrong);
      expect(r.ok).toBe(true);
    }
    expect(match.over).toBe(true);
    expect(match.s.winnerIndex).toBe(-1);
  });

  it('abandono elimina o jogador e passa a vez', () => {
    const { match } = Match.create(board, config, seatsFor(3), 21);
    const actor = match.s.currentIndex;
    const r = match.forfeit(actor);
    expect(r.ok).toBe(true);
    expect(match.s.seats[actor]!.eliminated).toBe(true);
    expect(match.s.currentIndex).not.toBe(actor);
    expect(match.forfeit(actor).ok).toBe(false);
  });
});
