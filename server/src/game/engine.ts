import { Board, key, type Cell, type Reachable } from './board.js';
import { CARD_BY_ID, deck, MIN_PLAYERS, maxPlayers } from './catalog.js';
import { Rng } from './rng.js';
import type {
  Actions,
  Destination,
  GameEvent,
  Guess,
  MatchSnapshot,
  Phase,
  Result,
  RoomConfig,
  Seat,
  SuggestionRecord,
} from './types.js';

export interface SeatSetup {
  playerId: string;
  name: string;
  suspectId: string;
}

const ok = (events: GameEvent[]): Result => ({ ok: true, events });
const fail = (error: string): Result => ({ ok: false, error });

export function recordToWire(r: SuggestionRecord, includeShown: boolean): Record<string, unknown> {
  return {
    turn_number: r.turnNumber,
    suggester_index: r.suggesterIndex,
    suspect_id: r.suspectId,
    weapon_id: r.weaponId,
    room_id: r.roomId,
    refuter_index: r.refuterIndex,
    passed_player_indices: r.passedPlayerIndices,
    shown_card_id: includeShown ? r.shownCardId : '',
  };
}

const recordIds = (r: SuggestionRecord): string[] => [r.suspectId, r.weaponId, r.roomId];

/**
 * Motor de regras autoritativo. Porte de `game_controller.gd`, sem IA e sem rolagem física:
 * o servidor rola os dados. Cada ação devolve eventos; nenhum evento público vaza cartas privadas.
 */
export class Match {
  private rng: Rng;
  private targets: Reachable | null = null;

  private constructor(
    private readonly board: Board,
    public s: MatchSnapshot,
  ) {
    this.rng = new Rng(s.rngState);
    if (s.phase === 'SELECTING_MOVE') this.targets = this.routes(this.total(s.dice));
  }

  // ---------------------------------------------------------------- criação

  static validate(config: RoomConfig, seats: SeatSetup[]): string {
    const limit = maxPlayers(config.useEightSuspects);
    if (seats.length < MIN_PLAYERS || seats.length > limit) {
      return `A partida exige de ${MIN_PLAYERS} a ${limit} participantes.`;
    }
    const chosen = new Set<string>();
    for (const seat of seats) {
      const card = CARD_BY_ID.get(seat.suspectId);
      if (!card || card.category !== 'suspect') return `Suspeito inválido para ${seat.name}.`;
      if (!config.useEightSuspects && !card.classicSix) return `${seat.name} não participa do modo clássico.`;
      if (chosen.has(seat.suspectId)) return `Suspeito repetido: ${seat.suspectId}.`;
      chosen.add(seat.suspectId);
    }
    if (config.rosaStarts && !chosen.has('srta_rosa')) {
      return 'A ordem clássica exige que alguém jogue com a Srta. Rosa.';
    }
    return '';
  }

  static create(
    board: Board,
    config: RoomConfig,
    seatSetups: SeatSetup[],
    seed: number,
  ): { match: Match; events: GameEvent[] } {
    const error = Match.validate(config, seatSetups);
    if (error) throw new Error(error);
    const rng = new Rng(seed);
    const cards = deck(config.useEightSuspects);
    const groups: Record<'suspect' | 'weapon' | 'room', string[]> = { suspect: [], weapon: [], room: [] };
    const pawnCells: Record<string, Cell> = {};
    for (const card of cards) {
      groups[card.category].push(card.id);
      if (card.category === 'suspect') pawnCells[card.id] = board.spawns.get(card.id)!;
    }
    const remaining: string[] = [];
    const hidden: string[] = [];
    for (const group of [groups.suspect, groups.weapon, groups.room]) {
      const ids = [...group];
      rng.shuffle(ids);
      hidden.push(ids.pop()!);
      remaining.push(...ids);
    }
    const envelope: Guess = { suspect: hidden[0]!, weapon: hidden[1]!, room: hidden[2]! };
    rng.shuffle(remaining);
    const locations = [...groups.room];
    rng.shuffle(locations);
    const weapons: Record<string, string> = {};
    for (const id of groups.weapon) weapons[id] = locations.pop()!;

    const seats: Seat[] = seatSetups.map((setup, index) => ({
      index,
      playerId: setup.playerId,
      name: setup.name,
      suspectId: setup.suspectId,
      hand: [],
      eliminated: false,
      abandoned: false,
      wasSummonedToRoom: '',
      lastRoomLeftThisTurn: '',
      lastSuggestionKey: '',
    }));
    remaining.forEach((id, i) => seats[i % seats.length]!.hand.push(id));

    const snapshot: MatchSnapshot = {
      config,
      seats,
      envelope,
      pawnCells,
      pawnRooms: {},
      weapons,
      phase: 'SETUP',
      turnNumber: 0,
      currentIndex: 0,
      dice: [],
      history: [],
      pending: null,
      winnerIndex: -1,
      rngState: rng.state,
    };
    const match = new Match(board, snapshot);
    match.rng = rng;
    const events: GameEvent[] = [];
    match.determineOrder(events);
    match.beginTurn(events);
    return { match, events };
  }

  static restore(board: Board, snapshot: MatchSnapshot): Match {
    return new Match(board, structuredClone(snapshot));
  }

  snapshot(): MatchSnapshot {
    this.s.rngState = this.rng.state;
    return structuredClone(this.s);
  }

  // ---------------------------------------------------------------- consultas

  get phase(): Phase {
    return this.s.phase;
  }

  get over(): boolean {
    return this.s.phase === 'GAME_OVER';
  }

  active(): Seat {
    return this.s.seats[this.s.currentIndex]!;
  }

  private room(): string {
    return this.s.pawnRooms[this.active().suspectId] ?? '';
  }

  private cell(): Cell {
    return this.s.pawnCells[this.active().suspectId] ?? [-1, -1];
  }

  private occupied(): Set<string> {
    const cells = new Set<string>();
    for (const [id, cell] of Object.entries(this.s.pawnCells)) {
      if (id !== this.active().suspectId) cells.add(key(cell));
    }
    return cells;
  }

  private total(values: number[]): number {
    return values.reduce((a, b) => a + b, 0);
  }

  private routes(steps: number): Reachable {
    return this.board.reachable(this.room(), this.cell(), steps, this.occupied(), this.room());
  }

  private canAccuseHere(): boolean {
    return !this.s.config.requireHallForAccusation || this.room() === 'hall_central';
  }

  actions(): Actions {
    const start = this.s.phase === 'TURN_START';
    const room = this.room();
    const secret = this.board.secretTarget(room);
    const blocked = this.board.doorsBlocked(room, this.occupied());
    return {
      can_roll: start && !blocked,
      can_secret_passage: start && secret !== '',
      secret_target: secret,
      can_stay_suggest:
        start &&
        this.s.config.allowStayIfSummoned &&
        room !== '' &&
        this.active().wasSummonedToRoom === room,
      can_accuse: (start || this.s.phase === 'ACCUSATION_PHASE') && this.canAccuseHere(),
      doors_blocked: blocked,
    };
  }

  /** Quem deve agir agora (jogador da vez ou contestador). */
  pendingActor(): number {
    if (this.s.phase === 'GAME_OVER') return -1;
    if (this.s.phase === 'REFUTATION_WAITING' && this.s.pending && this.s.pending.refuterIndex >= 0) {
      return this.s.pending.refuterIndex;
    }
    return this.s.currentIndex;
  }

  matchingCards(index: number): string[] {
    const p = this.s.pending;
    if (!p || p.refuterIndex !== index) return [];
    return this.matches(this.s.seats[index]!.hand, recordIds(p));
  }

  private matches(hand: string[], guess: string[]): string[] {
    return guess.filter((id) => hand.includes(id));
  }

  // ---------------------------------------------------------------- fluxo

  private determineOrder(events: GameEvent[]): void {
    this.s.phase = 'ROLL_FOR_ORDER';
    let contenders: number[] = [];
    const rolls: Record<number, number[][]> = {};
    for (const seat of this.s.seats) {
      if (!this.s.config.rosaStarts || seat.suspectId === 'srta_rosa') contenders.push(seat.index);
    }
    while (contenders.length > 1) {
      let highest = 0;
      let leaders: number[] = [];
      for (const i of contenders) {
        const values = this.rollDice();
        (rolls[i] ??= []).push(values);
        const total = this.total(values);
        if (total > highest) {
          highest = total;
          leaders = [];
        }
        if (total === highest) leaders.push(i);
      }
      contenders = leaders;
    }
    this.s.currentIndex = contenders[0]!;
    const n = this.s.seats.length;
    const order = Array.from({ length: n }, (_, i) => (this.s.currentIndex + i) % n);
    events.push({ type: 'order_determined', data: { order, rolls } });
  }

  private rollDice(): number[] {
    return Array.from({ length: this.s.config.diceCount }, () => this.rng.int(1, 6));
  }

  private beginTurn(events: GameEvent[]): void {
    this.s.turnNumber += 1;
    this.s.dice = [];
    this.targets = null;
    this.s.phase = 'TURN_START';
    events.push({
      type: 'turn_started',
      data: { player_index: this.s.currentIndex, turn_number: this.s.turnNumber },
    });
    this.skipEliminatedActor(events);
  }

  /** Jogador eliminado pelo abandono não pode agir: passa a vez. */
  private skipEliminatedActor(events: GameEvent[]): void {
    if (this.active().eliminated && this.s.phase === 'TURN_START') this.advance(events);
  }

  private advance(events: GameEvent[]): void {
    this.s.phase = 'END_TURN';
    const current = this.active();
    current.wasSummonedToRoom = '';
    current.lastRoomLeftThisTurn = '';
    const n = this.s.seats.length;
    for (let offset = 1; offset <= n; offset++) {
      const i = (this.s.currentIndex + offset) % n;
      if (!this.s.seats[i]!.eliminated) {
        this.s.currentIndex = i;
        this.beginTurn(events);
        return;
      }
    }
    this.finish(-1, events);
  }

  private finish(winner: number, events: GameEvent[]): void {
    this.s.phase = 'GAME_OVER';
    this.s.winnerIndex = winner;
    events.push({
      type: 'game_over',
      data: {
        winner_index: winner,
        solution: { ...this.s.envelope },
        reason: winner < 0 ? 'O crime ficou sem solução.' : 'Acusação correta!',
      },
    });
  }

  private isActor(seat: number): boolean {
    return seat === this.s.currentIndex && !this.active().eliminated;
  }

  // ---------------------------------------------------------------- ações

  rollDiceAction(seat: number): Result {
    if (!this.isActor(seat)) return fail('Não é a sua vez.');
    if (this.s.phase !== 'TURN_START' || !this.actions().can_roll) return fail('Não é possível jogar os dados agora.');
    this.s.phase = 'ROLLING_DICE';
    const values = this.rollDice();
    this.s.dice = values;
    const total = this.total(values);
    this.targets = this.routes(total);
    const noMoves = this.targets.corridorPaths.size === 0 && this.targets.roomEntries.size === 0;
    this.s.phase = noMoves ? 'ACCUSATION_PHASE' : 'SELECTING_MOVE';
    return ok([
      { type: 'dice_rolled', data: { player_index: seat, values, total, no_moves: noMoves } },
    ]);
  }

  moveTo(seat: number, destination: Destination): Result {
    if (!this.isActor(seat)) return fail('Não é a sua vez.');
    if (this.s.phase !== 'SELECTING_MOVE' || !this.targets) return fail('Não há movimento a escolher.');
    const player = this.active();
    const origin = this.room();
    let path: Cell[];
    let entered = '';
    if ('cell' in destination) {
      const found = this.targets.corridorPaths.get(key(destination.cell));
      if (!found) return fail('Destino inalcançável.');
      path = found;
      delete this.s.pawnRooms[player.suspectId];
      this.s.pawnCells[player.suspectId] = destination.cell;
    } else {
      const found = this.targets.roomEntries.get(destination.room);
      if (!found) return fail('Destino inalcançável.');
      path = found;
      entered = destination.room;
      this.placeInRoom(player.suspectId, entered);
    }
    player.lastRoomLeftThisTurn = origin;
    this.targets = null;
    this.s.phase = entered === '' ? 'ACCUSATION_PHASE' : 'SUGGESTION_PHASE';
    return ok([
      {
        type: 'pawn_moved',
        data: { player_index: seat, suspect_id: player.suspectId, path, entered },
      },
    ]);
  }

  private placeInRoom(suspectId: string, room: string): void {
    delete this.s.pawnCells[suspectId];
    this.s.pawnRooms[suspectId] = room;
  }

  secretPassage(seat: number): Result {
    if (!this.isActor(seat)) return fail('Não é a sua vez.');
    if (this.s.phase !== 'TURN_START' || !this.actions().can_secret_passage) return fail('Sem passagem secreta aqui.');
    const origin = this.room();
    const target = this.board.secretTarget(origin);
    const player = this.active();
    player.lastRoomLeftThisTurn = origin;
    this.placeInRoom(player.suspectId, target);
    this.s.phase = 'SUGGESTION_PHASE';
    return ok([
      {
        type: 'secret_passage',
        data: { player_index: seat, suspect_id: player.suspectId, from: origin, to: target },
      },
    ]);
  }

  staySuggest(seat: number): Result {
    if (!this.isActor(seat)) return fail('Não é a sua vez.');
    if (this.s.phase !== 'TURN_START' || !this.actions().can_stay_suggest) return fail('Você não pode palpitar aqui.');
    this.s.phase = 'SUGGESTION_PHASE';
    return ok([{ type: 'phase_changed', data: { phase: this.s.phase } }]);
  }

  skipSuggestion(seat: number): Result {
    if (!this.isActor(seat)) return fail('Não é a sua vez.');
    if (this.s.phase !== 'SUGGESTION_PHASE') return fail('Não há palpite a pular.');
    this.s.phase = 'ACCUSATION_PHASE';
    return ok([{ type: 'phase_changed', data: { phase: this.s.phase } }]);
  }

  private validGuess(g: Guess): boolean {
    const wanted: [string, 'suspect' | 'weapon' | 'room'][] = [
      [g.suspect, 'suspect'],
      [g.weapon, 'weapon'],
      [g.room, 'room'],
    ];
    return wanted.every(([id, category]) => {
      const card = CARD_BY_ID.get(id);
      return !!card && card.category === category && (this.s.config.useEightSuspects || card.classicSix);
    });
  }

  suggest(seat: number, suspect: string, weapon: string): Result {
    if (!this.isActor(seat)) return fail('Não é a sua vez.');
    if (this.s.phase !== 'SUGGESTION_PHASE') return fail('Não é hora de palpitar.');
    const room = this.room();
    if (!this.validGuess({ suspect, weapon, room })) return fail('Palpite inválido.');
    const active = this.active();
    const guessKey = [suspect, weapon, room].join('|');
    if (this.s.config.preventRepeatSuggestion && active.lastSuggestionKey === guessKey) {
      return fail('Você não pode repetir o palpite anterior.');
    }
    active.lastSuggestionKey = guessKey;
    const record: SuggestionRecord = {
      turnNumber: this.s.turnNumber,
      suggesterIndex: this.s.currentIndex,
      suspectId: suspect,
      weaponId: weapon,
      roomId: room,
      refuterIndex: -1,
      passedPlayerIndices: [],
      shownCardId: '',
    };
    this.s.pending = record;
    this.s.phase = 'REFUTATION_WAITING';
    let summonedIndex = -1;
    if ((this.s.pawnRooms[suspect] ?? '') !== room) {
      this.placeInRoom(suspect, room);
      for (const player of this.s.seats) {
        if (player.suspectId === suspect && !player.eliminated && player !== active) {
          player.wasSummonedToRoom = room;
          summonedIndex = player.index;
        }
      }
    }
    this.s.weapons[weapon] = room;
    const events: GameEvent[] = [
      {
        type: 'suggestion',
        data: { record: recordToWire(record, false), summoned_index: summonedIndex },
      },
    ];
    const n = this.s.seats.length;
    for (let offset = 1; offset < n; offset++) {
      const i = (this.s.currentIndex + offset) % n;
      const player = this.s.seats[i]!;
      if (this.matches(player.hand, recordIds(record)).length > 0) {
        record.refuterIndex = i;
        events.push({
          type: 'refutation_requested',
          data: { refuter_index: i, suggester_index: this.s.currentIndex },
          private: { seats: [i], extra: { matching_cards: this.matchingCards(i) } },
        });
        return ok(events);
      }
      record.passedPlayerIndices.push(i);
      events.push({ type: 'refutation_step_passed', data: { player_index: i } });
    }
    this.completeRefutation('', events);
    return ok(events);
  }

  refute(seat: number, card: string): Result {
    if (this.s.phase !== 'REFUTATION_WAITING' || !this.s.pending) return fail('Não há contestação pendente.');
    if (!this.matchingCards(seat).includes(card)) return fail('Carta inválida para contestar.');
    const events: GameEvent[] = [];
    this.completeRefutation(card, events);
    return ok(events);
  }

  /** Contestação automática (jogador ausente): mostra a primeira carta compatível. */
  autoRefute(seat: number): Result {
    const card = this.matchingCards(seat)[0];
    return card ? this.refute(seat, card) : fail('Sem cartas para contestar.');
  }

  private completeRefutation(card: string, events: GameEvent[]): void {
    const record = this.s.pending!;
    record.shownCardId = card;
    this.s.history.push(record);
    this.s.pending = null;
    this.s.phase = 'ACCUSATION_PHASE';
    const involved = [record.suggesterIndex];
    if (record.refuterIndex >= 0) involved.push(record.refuterIndex);
    events.push({
      type: 'refutation_completed',
      data: { record: recordToWire(record, false) },
      private: { seats: involved, extra: { record: recordToWire(record, true) } },
    });
    // Um jogador abandonado não tem mais o que fazer neste turno.
    if (this.active().eliminated) this.advance(events);
  }

  accuse(seat: number, guess: Guess): Result {
    if (!this.isActor(seat)) return fail('Não é a sua vez.');
    if (!['TURN_START', 'ACCUSATION_PHASE'].includes(this.s.phase) || !this.actions().can_accuse) {
      return fail('Você não pode acusar agora.');
    }
    if (!this.validGuess(guess)) return fail('Acusação inválida.');
    const events: GameEvent[] = [];
    const e = this.s.envelope;
    if (guess.suspect === e.suspect && guess.weapon === e.weapon && guess.room === e.room) {
      this.finish(seat, events);
    } else {
      this.active().eliminated = true;
      this.s.phase = 'END_TURN';
      events.push({ type: 'player_eliminated', data: { player_index: seat, guess: { ...guess } } });
      this.advance(events);
    }
    return ok(events);
  }

  endTurn(seat: number): Result {
    if (!this.isActor(seat)) return fail('Não é a sua vez.');
    const blockedAtStart = this.s.phase === 'TURN_START' && this.actions().doors_blocked;
    if (this.s.phase !== 'ACCUSATION_PHASE' && !blockedAtStart) return fail('Você não pode encerrar o turno agora.');
    const events: GameEvent[] = [];
    this.advance(events);
    return ok(events);
  }

  /** Jogador abandonou a partida (desconexão prolongada ou saída voluntária). */
  forfeit(seat: number): Result {
    const player = this.s.seats[seat];
    if (!player || player.abandoned || this.over) return fail('Nada a fazer.');
    const wasEliminated = player.eliminated;
    player.eliminated = true;
    player.abandoned = true;
    const events: GameEvent[] = wasEliminated
      ? []
      : [{ type: 'player_eliminated', data: { player_index: seat, guess: {}, abandoned: true } }];
    if (wasEliminated) return ok(events);
    if (seat === this.s.currentIndex && this.s.phase !== 'REFUTATION_WAITING') {
      this.targets = null;
      this.advance(events);
    } else if (this.s.seats.every((p) => p.eliminated)) {
      this.finish(-1, events);
    }
    return ok(events);
  }

  // ---------------------------------------------------------------- visão por jogador

  /** Estado visto por um assento: sem envelope, sem mãos alheias e com registros redigidos. */
  viewFor(seat: number): Record<string, unknown> {
    const s = this.s;
    const redact = (r: SuggestionRecord): Record<string, unknown> =>
      recordToWire(r, r.suggesterIndex === seat || r.refuterIndex === seat);
    return {
      you: seat,
      phase: s.phase,
      turn_number: s.turnNumber,
      current_index: s.currentIndex,
      dice: s.dice,
      winner_index: s.winnerIndex,
      config: {
        dice_count: s.config.diceCount,
        use_eight_suspects: s.config.useEightSuspects,
        allow_stay_if_summoned: s.config.allowStayIfSummoned,
        require_hall_for_accusation: s.config.requireHallForAccusation,
        auto_mark_notepad: s.config.autoMarkNotepad,
        prevent_repeat_suggestion: s.config.preventRepeatSuggestion,
        rosa_starts: s.config.rosaStarts,
      },
      players: s.seats.map((p) => ({
        index: p.index,
        name: p.name,
        suspect_id: p.suspectId,
        eliminated: p.eliminated,
        was_summoned_to_room: p.wasSummonedToRoom,
        last_room_left_this_turn: p.lastRoomLeftThisTurn,
        hand_size: p.hand.length,
      })),
      hand: this.s.seats[seat]?.hand ?? [],
      last_suggestion_key: this.s.seats[seat]?.lastSuggestionKey ?? '',
      pawn_cells: s.pawnCells,
      pawn_rooms: s.pawnRooms,
      weapons: s.weapons,
      history: s.history.map(redact),
      pending: s.pending ? recordToWire(s.pending, false) : null,
      matching_cards: this.matchingCards(seat),
      envelope: s.phase === 'GAME_OVER' ? s.envelope : null,
    };
  }
}
