/** Catálogo das 27 cartas. Deve espelhar `data/cards/*.tres` (verificado em test/catalog.test.ts). */
export type Category = 'suspect' | 'weapon' | 'room';

export interface Card {
  id: string;
  category: Category;
  classicSix: boolean;
}

const suspects = [
  'srta_rosa',
  'coronel_brandao',
  'dona_branca',
  'sr_marinho',
  'professor_lima',
  'dra_verde',
];
const eightOnly = ['madame_violeta', 'delegado_moura'];
const weapons = [
  'castical',
  'cachimbo',
  'chave_inglesa',
  'corda',
  'faca',
  'punhal',
  'revolver',
  'veneno',
];
const rooms = [
  'adega',
  'area_da_piscina',
  'biblioteca',
  'cozinha',
  'escritorio',
  'hall_central',
  'jardim_de_inverno',
  'quarto_principal',
  'sala_de_jantar',
  'sala_de_musica',
  'salao_de_festas',
];

export const CARDS: readonly Card[] = [
  ...suspects.map((id): Card => ({ id, category: 'suspect', classicSix: true })),
  ...eightOnly.map((id): Card => ({ id, category: 'suspect', classicSix: false })),
  ...weapons.map((id): Card => ({ id, category: 'weapon', classicSix: true })),
  ...rooms.map((id): Card => ({ id, category: 'room', classicSix: true })),
];

export const CARD_BY_ID: ReadonlyMap<string, Card> = new Map(CARDS.map((c) => [c.id, c]));

/** Ordem usada ao atribuir suspeitos automaticamente nas salas. */
export const SUSPECT_ORDER: readonly string[] = [...suspects, ...eightOnly];

export const MAX_PLAYERS_FULL = 8;
export const MAX_PLAYERS_CLASSIC = 6;
export const MIN_PLAYERS = 3;

export function maxPlayers(useEightSuspects: boolean): number {
  return useEightSuspects ? MAX_PLAYERS_FULL : MAX_PLAYERS_CLASSIC;
}

export function allowedSuspects(useEightSuspects: boolean): string[] {
  return SUSPECT_ORDER.filter((id) => useEightSuspects || CARD_BY_ID.get(id)?.classicSix);
}

export function deck(useEightSuspects: boolean): Card[] {
  return CARDS.filter((c) => useEightSuspects || c.classicSix);
}
