// Sobe o servidor contra um banco de testes descartável. Usado por tests/run_multiplayer.sh.
import { resolve } from 'node:path';
import pg from 'pg';
import { buildApp } from '../src/app.js';
import { loadConfig } from '../src/config.js';
import { createDb } from '../src/db/client.js';
import { runMigrations } from '../src/db/migrate.js';

const admin = process.env.TEST_ADMIN_URL ?? 'postgres://postgres:postgres@localhost:5432/postgres';
const database = 'investigando_godot_test';
const client = new pg.Client({ connectionString: admin });
await client.connect();
await client.query(`DROP DATABASE IF EXISTS ${database} WITH (FORCE)`);
await client.query(`CREATE DATABASE ${database}`);
await client.end();

const config = {
  ...loadConfig({
    DATABASE_URL: admin.replace(/\/[^/]*$/, `/${database}`),
    LOG_LEVEL: 'warn',
    PORT: process.env.PORT ?? '3055',
    HOST: '127.0.0.1',
    DISCONNECT_GRACE_MS: '5000',
  } as NodeJS.ProcessEnv),
  BOARD_LAYOUT_PATH: resolve(import.meta.dirname, '../../data/board/board_layout.json'),
};
const { db } = createDb(config.DATABASE_URL);
await runMigrations(db);
const { app, matches } = await buildApp(config, db);
matches.startTicker(500);
await app.listen({ port: config.PORT, host: config.HOST });
console.log('READY');
