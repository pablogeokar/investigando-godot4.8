import type { WebSocket } from 'ws';

export interface Connection {
  socket: WebSocket;
  playerId: string | null;
  name: string;
  alive: boolean;
  tokens: number;
  lastRefill: number;
}

export type Outgoing = Record<string, unknown> & { type: string };

/** Registro de conexões. Cada jogador tem no máximo uma conexão ativa. */
export class Hub {
  private byPlayer = new Map<string, Connection>();

  attach(conn: Connection, playerId: string): Connection | undefined {
    const previous = this.byPlayer.get(playerId);
    this.byPlayer.set(playerId, conn);
    conn.playerId = playerId;
    return previous && previous !== conn ? previous : undefined;
  }

  detach(conn: Connection): boolean {
    if (conn.playerId && this.byPlayer.get(conn.playerId) === conn) {
      this.byPlayer.delete(conn.playerId);
      return true;
    }
    return false;
  }

  get(playerId: string): Connection | undefined {
    return this.byPlayer.get(playerId);
  }

  isOnline(playerId: string): boolean {
    return this.byPlayer.has(playerId);
  }

  send(playerId: string, message: Outgoing): void {
    const conn = this.byPlayer.get(playerId);
    if (conn) this.sendTo(conn, message);
  }

  sendTo(conn: Connection, message: Outgoing): void {
    if (conn.socket.readyState === 1) conn.socket.send(JSON.stringify(message));
  }

  all(): Connection[] {
    return [...this.byPlayer.values()];
  }
}
