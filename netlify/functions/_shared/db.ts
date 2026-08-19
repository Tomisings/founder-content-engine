import { Pool, neonConfig } from "@neondatabase/serverless";
import ws from "ws";

neonConfig.webSocketConstructor = ws;

declare const Netlify: { env: { get(name: string): string | undefined } } | undefined;

export type Row = Record<string, any>;
export interface Db {
  query<T extends Row = Row>(sql: string, params?: readonly unknown[]): Promise<{ rows: T[]; rowCount: number | null }>;
}

export function env(name: string): string | undefined {
  if (typeof Netlify !== "undefined") return Netlify?.env.get(name);
  return process.env[name];
}

export async function withDb<T>(work: (db: Db) => Promise<T>): Promise<T> {
  const connectionString = env("DATABASE_URL");
  if (!connectionString) throw new Error("DATABASE_URL is not configured");
  const pool = new Pool({ connectionString, max: 1 });
  const client = await pool.connect();
  try {
    return await work(client as unknown as Db);
  } finally {
    client.release();
    await pool.end();
  }
}

export async function withTransaction<T>(work: (db: Db) => Promise<T>): Promise<T> {
  return withDb(async (db) => {
    await db.query("BEGIN");
    try {
      const result = await work(db);
      await db.query("COMMIT");
      return result;
    } catch (error) {
      await db.query("ROLLBACK");
      throw error;
    }
  });
}
