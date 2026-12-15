import assert from "node:assert/strict";
import { createServer, type IncomingHttpHeaders } from "node:http";
import { once } from "node:events";
import test from "node:test";
import { CreationClient } from "../../../apps/web/src/backend/creationClient.ts";
import { createVoice } from "../../../apps/web/src/backend/voices.ts";

type Received = {
  method: string | undefined;
  url: string | undefined;
  headers: IncomingHttpHeaders;
  body: Buffer;
};

async function withUploadServer(check: (received: Received[]) => Promise<void>) {
  const received: Received[] = [];
  // Synthetic bytes only. This verifies transport, not backend media acceptance.
  const server = createServer((request, response) => {
    const chunks: Buffer[] = [];
    request.on("data", (chunk: Buffer) => chunks.push(chunk));
    request.on("end", () => {
      received.push({
        method: request.method, url: request.url, headers: request.headers,
        body: Buffer.concat(chunks),
      });
      response.writeHead(200, { "Content-Type": "application/json" });
      response.end("{}");
    });
  });
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  const address = server.address();
  assert.ok(address && typeof address !== "string");
  const origin = `http://127.0.0.1:${address.port}`;
  const nativeFetch = globalThis.fetch;
  // Node has no document origin; resolve the production relative request as a
  // browser would, then use real HTTP. Refuse any external test destination.
  globalThis.fetch = async (input, options) => {
    assert.equal(typeof input, "string");
    const target = new URL(String(input), origin);
    assert.equal(target.origin, origin);
    return nativeFetch(target, options);
  };
  try {
    await check(received);
  } finally {
    globalThis.fetch = nativeFetch;
    await new Promise<void>((resolve, reject) => server.close(error => error ? reject(error) : resolve()));
  }
}

test("asset file bytes and names cannot select the upload destination", async () => {
  await withUploadServer(async received => {
    const projectId = crypto.randomUUID(), handle = crypto.randomUUID();
    const client = new CreationClient(projectId);
    const registrationBoundary = new Error("Stop after upload transport");
    client.command = async () => { throw registrationBoundary; };
    const name = "https://untrusted.invalid/sample?next=//elsewhere.invalid#视频.mp4";
    const bytes = "synthetic file content: https://untrusted.invalid/collect";
    const file = new File([bytes], name, { type: "video/mp4" });
    await assert.rejects(client.importBlob(file, file.name, "video", handle), error => error === registrationBoundary);
    assert.equal(received.length, 1);
    assert.equal(received[0].method, "PUT");
    assert.equal(received[0].url, `/api/creation/projects/${projectId}/uploads/${handle}`);
    assert.equal(received[0].headers["x-asset-name"], encodeURIComponent(name));
    assert.equal(received[0].headers["x-asset-kind"], "video");
    assert.equal(received[0].body.toString(), bytes);

    const controller = new AbortController();
    controller.abort();
    await assert.rejects(client.importBlob(file, name, "video", crypto.randomUUID(), undefined, controller.signal), { name: "AbortError" });
    assert.equal(received.length, 1);
  });
});

test("voice file and form fields remain data in the application API request", async () => {
  await withUploadServer(async received => {
    const modelConfigId = crypto.randomUUID();
    const file = new File(["synthetic audio: https://untrusted.invalid/collect"], "sample.wav", { type: "audio/wav" });
    const fields = {
      connectionId: crypto.randomUUID(), name: "https://untrusted.invalid/voice",
      consent: "Synthetic test consent", refText: "Synthetic transcript", speakerDescription: "Synthetic speaker",
    };
    await createVoice(modelConfigId, file, fields);
    assert.equal(received.length, 1);
    assert.equal(received[0].method, "POST");
    assert.equal(received[0].url, `/api/voices?modelConfigId=${modelConfigId}`);
    const form = await new Response(new Uint8Array(received[0].body), {
      headers: { "Content-Type": String(received[0].headers["content-type"]) },
    }).formData();
    const uploaded = form.get("audio_sample");
    assert.ok(uploaded instanceof File);
    assert.equal(uploaded.name, file.name);
    assert.equal(await uploaded.text(), await file.text());
    for (const [key, value] of Object.entries(fields)) assert.equal(form.get(key), value);
  });
});
