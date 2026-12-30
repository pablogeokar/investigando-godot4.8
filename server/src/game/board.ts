import { readFileSync } from 'node:fs';

export type Cell = [number, number];

export interface Door {
  cell: Cell;
  outside: Cell;
}

export interface Room {
  id: string;
  x0: number;
  z0: number;
  x1: number;
  z1: number;
  doors: Door[];
  secretTarget: string;
}

export interface Reachable {
  /** Chave "x,z" -> caminho (sem a origem). */
  corridorPaths: Map<string, Cell[]>;
  /** Sala -> caminho até a soleira interna. */
  roomEntries: Map<string, Cell[]>;
}

export const GRID_SIZE = 28;
const DIRECTIONS: readonly Cell[] = [
  [-1, 0],
  [1, 0],
  [0, -1],
  [0, 1],
];

export const key = (c: Cell): string => `${c[0]},${c[1]}`;
const eq = (a: Cell, b: Cell): boolean => a[0] === b[0] && a[1] === b[1];

interface RawLayout {
  grid_width: number;
  grid_height: number;
  rooms: {
    id: string;
    bounds: { x0: number; z0: number; x1: number; z1: number };
    doors: { cell: Cell; outside: Cell }[];
    secret_passage: { target_room: string } | null;
  }[];
  spawns: { suspect_id: string; cell: Cell }[];
}

/** Porte fiel de `board_graph.gd`: mesma busca em largura e mesma ordem de vizinhos. */
export class Board {
  readonly rooms = new Map<string, Room>();
  readonly spawns = new Map<string, Cell>();
  private readonly roomCells = new Map<string, string>();
  private readonly entrances = new Map<string, string>();

  constructor(raw: RawLayout) {
    if (raw.grid_width !== GRID_SIZE || raw.grid_height !== GRID_SIZE) {
      throw new Error('A grade do tabuleiro deve medir 28 x 28.');
    }
    for (const r of raw.rooms) {
      const room: Room = {
        id: r.id,
        x0: r.bounds.x0,
        z0: r.bounds.z0,
        x1: r.bounds.x1,
        z1: r.bounds.z1,
        doors: r.doors.map((d) => ({ cell: d.cell, outside: d.outside })),
        secretTarget: r.secret_passage?.target_room ?? '',
      };
      this.rooms.set(room.id, room);
      for (let x = room.x0; x <= room.x1; x++) {
        for (let z = room.z0; z <= room.z1; z++) this.roomCells.set(`${x},${z}`, room.id);
      }
      for (const door of room.doors) this.entrances.set(key(door.outside), room.id);
    }
    for (const s of raw.spawns) this.spawns.set(s.suspect_id, s.cell);
  }

  static load(path: string): Board {
    return new Board(JSON.parse(readFileSync(path, 'utf8')) as RawLayout);
  }

  private inGrid(c: Cell): boolean {
    return c[0] >= 0 && c[1] >= 0 && c[0] < GRID_SIZE && c[1] < GRID_SIZE;
  }

  isWalkableCorridor(c: Cell): boolean {
    return this.inGrid(c) && !this.roomCells.has(key(c));
  }

  secretTarget(roomId: string): string {
    return this.rooms.get(roomId)?.secretTarget ?? '';
  }

  doorsBlocked(roomId: string, occupied: Set<string>): boolean {
    const room = this.rooms.get(roomId);
    if (!room) return false;
    return room.doors.every((d) => occupied.has(key(d.outside)));
  }

  /** A origem não custa passo. O caminho de entrada termina na soleira interna. */
  reachable(
    startRoom: string,
    startCell: Cell,
    steps: number,
    occupied: Set<string>,
    forbiddenReenter = '',
  ): Reachable {
    const paths = new Map<string, Cell[]>();
    const entries = new Map<string, Cell[]>();
    const result: Reachable = { corridorPaths: paths, roomEntries: entries };
    if (steps <= 0) return result;
    const queue: Cell[] = [];
    if (startRoom === '') {
      if (!this.isWalkableCorridor(startCell)) return result;
      queue.push(startCell);
      paths.set(key(startCell), []);
    } else {
      const room = this.rooms.get(startRoom);
      if (room) {
        for (const door of room.doors) {
          if (!occupied.has(key(door.outside))) {
            queue.push(door.outside);
            paths.set(key(door.outside), [door.outside]);
          }
        }
      }
    }
    let head = 0;
    while (head < queue.length) {
      const cell = queue[head++]!;
      const path = paths.get(key(cell))!;
      if (path.length >= steps) continue;
      const roomId = this.entrances.get(key(cell)) ?? '';
      if (roomId !== '' && roomId !== startRoom && roomId !== forbiddenReenter && !entries.has(roomId)) {
        const door = this.rooms.get(roomId)!.doors.find((d) => eq(d.outside, cell));
        if (door) entries.set(roomId, [...path, door.cell]);
      }
      for (const [dx, dz] of DIRECTIONS) {
        const next: Cell = [cell[0] + dx, cell[1] + dz];
        const k = key(next);
        if (paths.has(k) || occupied.has(k) || !this.isWalkableCorridor(next)) continue;
        paths.set(k, [...path, next]);
        queue.push(next);
      }
    }
    if (startRoom === '') paths.delete(key(startCell));
    return result;
  }
}
