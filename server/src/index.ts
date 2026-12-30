import { networkInterfaces } from 'node:os';
import { loadConfig } from './config.js';
import { createDb } from './db/client.js';
import { runMigrations } from './db/migrate.js';
import { buildApp } from './app.js';

const config = loadConfig();
const { db, pool } = createDb(config.DATABASE_URL);

if (config.AUTO_MIGRATE) await runMigrations(db);

const { app, matches } = await buildApp(config, db);
const restored = await matches.restoreAll();
if (restored > 0) app.log.info({ restored }, 'partidas em andamento restauradas');
matches.startTicker();

const shutdown = async (signal: string): Promise<void> => {
  app.log.info({ signal }, 'encerrando');
  await app.close();
  await pool.end();
  process.exit(0);
};
process.on('SIGINT', () => void shutdown('SIGINT'));
process.on('SIGTERM', () => void shutdown('SIGTERM'));

await app.listen({ port: config.PORT, host: config.HOST });
printAddresses(config.HOST, config.PORT);

/** Mostra os endereços que outras máquinas da rede podem usar no jogo. */
function printAddresses(host: string, port: number): void {
  const local = [`ws://localhost:${port}/ws`];
  const lan: string[] = [];
  const other: string[] = [];
  if (host === '0.0.0.0' || host === '::') {
    for (const [name, entries] of Object.entries(networkInterfaces())) {
      for (const entry of entries ?? []) {
        if (entry.family !== 'IPv4' || entry.internal) continue;
        const url = `ws://${entry.address}:${port}/ws   (${name})`;
        (isPrivate(entry.address) ? lan : other).push(url);
      }
    }
  } else {
    local[0] = `ws://${host}:${port}/ws`;
  }
  const lines = [
    '',
    'Servidor do Investigando pronto. Endereços para usar no jogo (Multiplayer):',
    `  Nesta máquina:   ${local[0]}`,
    ...lan.map((url) => `  Rede local:      ${url}`),
    ...other.map((url) => `  Outra interface: ${url}`),
    ...(host !== '0.0.0.0' && host !== '::' ? ['  Para aceitar outras máquinas, use HOST=0.0.0.0 no .env.'] : []),
    '',
  ];
  console.log(lines.join('\n'));
}

function isPrivate(ip: string): boolean {
  const [a = 0, b = 0] = ip.split('.').map(Number);
  return a === 10 || (a === 172 && b >= 16 && b <= 31) || (a === 192 && b === 168);
}
