// Pro Podium Events & Hospitality: static site server backed by the project's bucket.
// Runs as the Railway function "propodium-web". This file is a copy for the record:
// the code that runs lives in Railway (update it there, then keep this copy in step).
// Public site: www.propodiumevents.com (indexable). propodiumevents.com redirects to www.
// Any other host (the Railway test link) stays noindex.
// Dec 2026: clean URLs. /about.html -> 301 /about, /index.html -> 301 /, trailing slash -> 301 without it.
import { S3Client } from "bun";
import { unzipSync } from "fflate@0.8";

const s3 = new S3Client({
  endpoint: Bun.env.S3_ENDPOINT,
  bucket: Bun.env.S3_BUCKET,
  region: Bun.env.S3_REGION || "auto",
  accessKeyId: Bun.env.S3_KEY,
  secretAccessKey: Bun.env.S3_SECRET,
  virtualHostedStyle: (Bun.env.S3_VHOST ?? "true") === "true",
});

const PUBLIC_HOST = "www.propodiumevents.com";
const APEX_HOST = "propodiumevents.com";

const TYPES: Record<string, string> = {
  html: "text/html; charset=utf-8",
  css: "text/css; charset=utf-8",
  js: "text/javascript; charset=utf-8",
  svg: "image/svg+xml",
  png: "image/png",
  webp: "image/webp",
  jpg: "image/jpeg",
  txt: "text/plain; charset=utf-8",
  xml: "application/xml",
  webmanifest: "application/manifest+json",
};
const ext = (p: string) => (p.includes(".") ? p.split(".").pop() || "" : "");
const typeOf = (p: string) => TYPES[ext(p)] || "application/octet-stream";
const html = (s: string, status = 200) =>
  new Response(s, { status, headers: { "content-type": "text/html; charset=utf-8", "x-robots-tag": "noindex" } });
const esc = (s: string) => s.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c] as string);

const FORM = `<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Upload site</title><body style="font-family:system-ui;padding:24px">
<h1>Upload site ZIP</h1>
<form method="post" enctype="multipart/form-data">
<input type="file" name="zip" accept=".zip"> <button type="submit">Upload</button>
</form></body>`;

// The bucket rate-limits bursts of writes: pace them and retry with backoff.
async function writeWithRetry(key: string, data: Uint8Array) {
  for (let attempt = 0; ; attempt++) {
    try {
      await s3.write(key, data, { type: typeOf(key) });
      await Bun.sleep(150);
      return;
    } catch (e) {
      if (attempt >= 6 || !/rate|SlowDown|503|429/i.test(String(e))) throw e;
      await Bun.sleep(1000 * 2 ** attempt);
    }
  }
}

async function admin(req: Request, url: URL): Promise<Response> {
  const token = Bun.env.UPLOAD_TOKEN;
  if (!token || url.searchParams.get("token") !== token) return new Response("Forbidden", { status: 403 });
  if (req.method === "GET") {
    const info = [
      "endpoint=" + (Bun.env.S3_ENDPOINT || "missing"),
      "bucket=" + (Bun.env.S3_BUCKET || "missing"),
      "region=" + (Bun.env.S3_REGION || "missing"),
      "keylen=" + (Bun.env.S3_KEY || "").length,
      "secretlen=" + (Bun.env.S3_SECRET || "").length,
    ].join(", ");
    let probe = "";
    if (url.searchParams.get("probe") === "1") {
      try {
        await s3.write("__probe.txt", "ok", { type: "text/plain" });
        probe = "probe write ok";
      } catch (e) {
        probe = "probe write failed: " + String(e);
      }
    }
    return html(FORM + "<p style='color:#666'>" + esc(info) + "</p><p>" + esc(probe) + "</p>");
  }
  if (req.method !== "POST") return new Response("Method not allowed", { status: 405 });
  const form = await req.formData();
  const f = form.get("zip");
  if (!f || typeof f === "string") return html("<p>No file received.</p>", 400);
  const files = unzipSync(new Uint8Array(await (f as Blob).arrayBuffer()));
  // Images and assets first, pages last, so a page never points at a file not yet uploaded.
  const entries = Object.entries(files).sort(([a], [b]) => Number(a.endsWith(".html")) - Number(b.endsWith(".html")));
  const written: string[] = [];
  for (const [name, data] of entries) {
    const key = name.replace(/^\.?\/+/, "");
    if (!key || key.endsWith("/") || key.includes("..") || !TYPES[ext(key)]) continue;
    await writeWithRetry(key, data);
    written.push(key + " (" + data.length + ")");
  }
  return html("<h1>Uploaded " + written.length + " files</h1><ul><li>" + written.join("</li><li>") + "</li></ul>");
}

Bun.serve({
  port: Number(Bun.env.PORT ?? 3000),
  maxRequestBodySize: 20 * 1024 * 1024,
  async fetch(req) {
    const url = new URL(req.url);
    const host = (req.headers.get("x-forwarded-host") || req.headers.get("host") || url.hostname).split(":")[0].toLowerCase();
    const path = decodeURIComponent(url.pathname);
    const isPublic = host === PUBLIC_HOST;
    try {
      if (host === APEX_HOST) {
        return new Response(null, { status: 301, headers: { location: "https://" + PUBLIC_HOST + url.pathname + url.search } });
      }
      if (path.includes("..")) return new Response("Bad request", { status: 400 });
      if (path === "/__admin") {
        if (isPublic) return new Response("Not found", { status: 404, headers: { "content-type": "text/plain" } });
        return await admin(req, url);
      }

      if (req.method !== "GET" && req.method !== "HEAD") return new Response("Method not allowed", { status: 405 });
      if (path === "/robots.txt") {
        const body = isPublic
          ? "User-agent: *\nAllow: /\n\nSitemap: https://" + PUBLIC_HOST + "/sitemap.xml\n"
          : "User-agent: *\nDisallow: /\n";
        return new Response(body, { headers: { "content-type": "text/plain" } });
      }

      // Clean URLs: /about.html -> /about, /index.html -> /, /about/ -> /about (301, keeps the query).
      if (path.endsWith(".html")) {
        const clean = path === "/index.html" ? "/" : path.replace(/\/index\.html$/, "/").replace(/\.html$/, "");
        return new Response(null, { status: 301, headers: { location: clean + url.search, "cache-control": "public, max-age=3600" } });
      }
      if (path.length > 1 && path.endsWith("/")) {
        return new Response(null, { status: 301, headers: { location: path.replace(/\/+$/, "") + url.search, "cache-control": "public, max-age=3600" } });
      }

      const headers: Record<string, string> = { "cache-control": "public, max-age=120" };
      if (!isPublic) headers["x-robots-tag"] = "noindex, nofollow";

      let key = path.replace(/^\/+/, "");
      if (key === "" || key.endsWith("/")) key += "index.html";
      let file = s3.file(key);
      if (!(await file.exists()) && !key.includes(".")) {
        key = key + ".html";
        file = s3.file(key);
      }
      if (!(await file.exists())) return new Response("Not found", { status: 404, headers: { "content-type": "text/plain" } });
      const body = await file.arrayBuffer();
      return new Response(req.method === "HEAD" ? null : body, { headers: { ...headers, "content-type": typeOf(key) } });
    } catch (err) {
      console.error("request failed", path, err);
      if (path === "/__admin" && !isPublic) return html("<h1>Error</h1><pre>" + esc(String((err as Error)?.stack || err)) + "</pre>", 500);
      return new Response("Temporarily unavailable", { status: 503, headers: { "content-type": "text/plain" } });
    }
  },
});
