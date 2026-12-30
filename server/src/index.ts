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
