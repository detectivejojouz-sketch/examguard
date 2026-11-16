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
      map.set(String(item[uniqueField]).toLowerCase(), item);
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

      // Merge collections so concurrent devices never lose newly created users, exams, questions, or submissions
      const mergedUsers = mergeById(existing.users || [], incoming.users || [], "username");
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
