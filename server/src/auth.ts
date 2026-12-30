import { createHash, randomBytes } from 'node:crypto';
import { eq } from 'drizzle-orm';
import type { Db } from './db/client.js';
import { players } from './db/schema.js';

export const hashToken = (token: string): string => createHash('sha256').update(token).digest('hex');

export interface Identity {
  id: string;
  name: string;
  /** Presente apenas quando uma conta nova foi criada. */
  token?: string;
}

/** Identifica um convidado por token. Sem token válido, cria uma conta nova. */
export async function authenticate(db: Db, token: string | undefined, name: string): Promise<Identity> {
  if (token) {
    const [row] = await db.select().from(players).where(eq(players.tokenHash, hashToken(token)));
    if (row) {
      await db.update(players).set({ name, lastSeenAt: new Date() }).where(eq(players.id, row.id));
      return { id: row.id, name };
    }
  }
  const fresh = randomBytes(32).toString('base64url');
  const [created] = await db
    .insert(players)
    .values({ name, tokenHash: hashToken(fresh) })
    .returning({ id: players.id });
  return { id: created!.id, name, token: fresh };
}
