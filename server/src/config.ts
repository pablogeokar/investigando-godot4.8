import 'dotenv/config';
import { z } from 'zod';
import { resolve } from 'node:path';

const schema = z.object({
  PORT: z.coerce.number().int().min(1).max(65535).default(3000),
  HOST: z.string().default('0.0.0.0'),
  DATABASE_URL: z
    .string()
    .default('postgres://postgres:postgres@localhost:5432/investigando-development'),
  BOARD_LAYOUT_PATH: z.string().default('../data/board/board_layout.json'),
  DISCONNECT_GRACE_MS: z.coerce.number().int().min(1000).default(90_000),
  AUTO_MIGRATE: z
    .enum(['true', 'false'])
    .default('true')
    .transform((v) => v === 'true'),
  LOG_LEVEL: z.string().default('info'),
});

export type Config = z.infer<typeof schema>;

export function loadConfig(env: NodeJS.ProcessEnv = process.env): Config {
  const parsed = schema.parse(env);
  return { ...parsed, BOARD_LAYOUT_PATH: resolve(parsed.BOARD_LAYOUT_PATH) };
}
