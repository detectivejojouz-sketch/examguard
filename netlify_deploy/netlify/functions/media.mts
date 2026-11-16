import { getStore } from "@netlify/blobs";
import type { Context } from "@netlify/functions";

const STORE_NAME = "examguard-media";

export default async (req: Request, _context: Context) => {
  const url = new URL(req.url);
  const sessionId = (url.searchParams.get("sessionId") || "").trim();

  if (!sessionId || !/^[a-zA-Z0-9_-]+$/.test(sessionId)) {
    return Response.json({ ok: false, error: "Valid sessionId is required" }, { status: 400 });
  }

  const key = "rec_" + sessionId;
  const store = getStore({ name: STORE_NAME, consistency: "strong" });

  try {
    if (req.method === "POST") {
      const mediaType = (url.searchParams.get("mediaType") || "video").trim() === "audio" ? "audio" : "video";
      const mimeType = (url.searchParams.get("mimeType") || (mediaType === "audio" ? "audio/webm" : "video/webm")).trim();
      const buf = await req.arrayBuffer();

      if (!buf || buf.byteLength === 0) {
        return Response.json({ ok: false, error: "Empty recording payload" }, { status: 400 });
      }

      await store.set(key, buf, {
        metadata: {
          mediaType,
          mimeType,
          size: buf.byteLength,
          uploadedAt: new Date().toISOString()
        }
      });

      return Response.json({ ok: true, sessionId, size: buf.byteLength }, { status: 200 });
    }

    if (req.method === "GET") {
      const entry = await store.getWithMetadata(key, { type: "arrayBuffer", consistency: "strong" });
      if (entry === null || !entry.data) {
        return new Response("Recording not found", { status: 404 });
      }

      const mimeType = (entry.metadata && entry.metadata.mimeType)
        ? String(entry.metadata.mimeType)
        : "video/webm";

      return new Response(entry.data, {
        status: 200,
        headers: {
          "content-type": mimeType,
          "cache-control": "public, max-age=3600"
        }
      });
    }

    return Response.json({ ok: false, error: "Method not allowed" }, { status: 405 });
  } catch (err: any) {
    return Response.json(
      { ok: false, error: err && err.message ? err.message : "Media storage error" },
      { status: 500 }
    );
  }
};
