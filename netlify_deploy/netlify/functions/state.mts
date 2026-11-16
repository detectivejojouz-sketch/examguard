import { getStore } from "@netlify/blobs";
import type { Context } from "@netlify/functions";

const STORE_NAME = "examguard-shared-state";
const STATE_KEY = "production-db-v3";

function mergeById(existingArr: any[] = [], incomingArr: any[] = [], uniqueField = "id") {
  const map = new Map<any, any>();
  for (const item of existingArr) {
    if (item && item[uniqueField] !== undefined) {
      map.set(String(item[uniqueField]).toLowerCase(), item);
    }
  }
  for (const item of incomingArr) {
    if (item && item[uniqueField] !== undefined) {
      const key = String(item[uniqueField]).toLowerCase();
      const prev = map.get(key);
      if (!prev || (item.updated_at_ms || 0) >= (prev.updated_at_ms || 0)) {
        map.set(key, item);
      }
    }
  }
  return Array.from(map.values());
}

function mergeUsers(existingUsers: any[] = [], incomingUsers: any[] = [], deletedIds: number[] = []) {
  const deletedSet = new Set((deletedIds || []).map((x) => Number(x)));
  const map = new Map<string, any>();

  for (const u of existingUsers) {
    if (!u || u.id === undefined) continue;
    if (u.role !== "admin" && deletedSet.has(Number(u.id))) continue;
    map.set(String(u.id), u);
  }

  for (const u of incomingUsers) {
    if (!u || u.id === undefined) continue;
    if (u.role !== "admin" && deletedSet.has(Number(u.id))) continue;
    const key = String(u.id);
    const prev = map.get(key);
    if (!prev || (u.updated_at_ms || 0) >= (prev.updated_at_ms || 0)) {
      map.set(key, u);
    }
  }

  return Array.from(map.values());
}

export default async (req: Request, _context: Context) => {
  const headers = {
    "content-type": "application/json; charset=utf-8",
    "cache-control": "no-store, no-cache, must-revalidate"
  };

  try {
    const store = getStore({ name: STORE_NAME, consistency: "strong" });

    if (req.method === "GET") {
      const current = await store.get(STATE_KEY, { type: "json", consistency: "strong" });
      return new Response(JSON.stringify({ ok: true, db: current || null }), {
        status: 200,
        headers
      });
    }

    if (req.method === "POST") {
      const body = await req.json();
      const incoming = body && body.db ? body.db : body;
      if (!incoming || !Array.isArray(incoming.users)) {
        return new Response(JSON.stringify({ ok: false, error: "Invalid payload" }), {
          status: 400,
          headers
        });
      }

      const existing: any = (await store.get(STATE_KEY, { type: "json", consistency: "strong" })) || {};

      const mergedDeletedUserIds = Array.from(
        new Set([
          ...(Array.isArray(existing.deleted_user_ids) ? existing.deleted_user_ids : []),
          ...(Array.isArray(incoming.deleted_user_ids) ? incoming.deleted_user_ids : [])
        ].map((id: any) => Number(id)).filter((id: number) => !isNaN(id)))
      );

      // Merge collections so concurrent devices never lose newly created/edited users, exams, questions, or submissions
      const mergedUsers = mergeUsers(existing.users || [], incoming.users || [], mergedDeletedUserIds);
      // Re-normalize sequential or unique IDs while preserving existing IDs
      const mergedExams = mergeById(existing.exams || [], incoming.exams || [], "id");
      const mergedQuestions = mergeById(existing.questions || [], incoming.questions || [], "id");
      const mergedStudentExams = mergeById(existing.student_exams || [], incoming.student_exams || [], "id");
      const mergedCheatingLogs = mergeById(existing.cheating_logs || [], incoming.cheating_logs || [], "id");
      const mergedAuditLogs = mergeById(existing.audit_logs || [], incoming.audit_logs || [], "id");
      const mergedSettings = mergeById(existing.settings || [], incoming.settings || [], "key");

      const finalDb = {
        settings: mergedSettings,
        users: mergedUsers,
        deleted_user_ids: mergedDeletedUserIds,
        exams: mergedExams,
        questions: mergedQuestions,
        student_exams: mergedStudentExams,
        cheating_logs: mergedCheatingLogs,
        audit_logs: mergedAuditLogs,
        updated_at: new Date().toISOString()
      };

      await store.setJSON(STATE_KEY, finalDb);
      return new Response(JSON.stringify({ ok: true, db: finalDb }), {
        status: 200,
        headers
      });
    }

    return new Response(JSON.stringify({ ok: false, error: "Method not allowed" }), {
      status: 405,
      headers
    });
  } catch (err: any) {
    return new Response(
      JSON.stringify({ ok: false, error: err && err.message ? err.message : "Server error" }),
      { status: 500, headers }
    );
  }
};
