// verify.js
//
// Minimal webhook receiver for subprocessor.org, Node 18+, no dependencies.
//
// What the docs specify (https://subprocessor.org/docs#webhooks):
//   header  X-Subprocessor-Signature: t=<unix seconds>,v1=<hex>
//   signed  t + "." + raw request body
//   hmac    SHA-256 with your webhook secret
//   reject  anything older than five minutes
//   retries five, with exponential backoff; events replayable for 30 days
//
// The payload's field names are not published on the docs page, so this
// receiver does not route on them. It verifies the signature, then appends
// the verified raw body with a receive timestamp to events.jsonl, and answers
// 200 quickly so the sender does not retry. Process the file afterwards.
//
// Run:
//   SUBPROCESSOR_SECRET=whsec_... PORT=8787 node verify.js

'use strict';

const http = require('node:http');
const crypto = require('node:crypto');
const fs = require('node:fs');

const SECRET = process.env.SUBPROCESSOR_SECRET || '';
const PORT = Number(process.env.PORT || 8787);
const LOG_FILE = process.env.EVENTS_FILE || 'events.jsonl';
const TOLERANCE_SECONDS = 5 * 60;

if (!SECRET) {
  console.error('Set SUBPROCESSOR_SECRET to your webhook signing secret.');
  process.exit(1);
}

function stamp() {
  return new Date().toISOString().slice(11, 19);
}

function parseSignature(header) {
  const out = {};
  for (const part of String(header || '').split(',')) {
    const i = part.indexOf('=');
    if (i > 0) out[part.slice(0, i).trim()] = part.slice(i + 1).trim();
  }
  return out;
}

function verify(header, rawBody) {
  const { t, v1 } = parseSignature(header);
  if (!t || !v1) return { ok: false, why: 'missing t or v1' };

  const age = Math.abs(Math.floor(Date.now() / 1000) - Number(t));
  if (!Number.isFinite(age) || age > TOLERANCE_SECONDS) {
    return { ok: false, why: `timestamp outside ${TOLERANCE_SECONDS}s tolerance` };
  }

  const expected = crypto
    .createHmac('sha256', SECRET)
    .update(t + '.' + rawBody)
    .digest('hex');

  const a = Buffer.from(v1, 'utf8');
  const b = Buffer.from(expected, 'utf8');
  // timingSafeEqual throws on unequal lengths, so check first.
  if (a.length !== b.length || !crypto.timingSafeEqual(a, b)) {
    return { ok: false, why: 'signature mismatch' };
  }
  return { ok: true };
}

const server = http.createServer((req, res) => {
  if (req.method !== 'POST') {
    res.writeHead(405).end();
    return;
  }
  const chunks = [];
  req.on('data', (c) => chunks.push(c));
  req.on('end', () => {
    // Verify against the exact bytes received, before any JSON parsing.
    const rawBody = Buffer.concat(chunks).toString('utf8');
    const result = verify(req.headers['x-subprocessor-signature'], rawBody);
    if (!result.ok) {
      console.log(`[${stamp()}] rejected: ${result.why}`);
      res.writeHead(400).end();
      return;
    }
    const line = JSON.stringify({ received_at: new Date().toISOString(), body: rawBody });
    fs.appendFile(LOG_FILE, line + '\n', (err) => {
      if (err) {
        console.log(`[${stamp()}] could not store event: ${err.message}`);
        res.writeHead(500).end(); // let the sender retry
        return;
      }
      console.log(`[${stamp()}] verified event stored (${rawBody.length} bytes)`);
      res.writeHead(200, { 'Content-Type': 'text/plain' }).end('ok');
    });
  });
});

server.listen(PORT, () => console.log(`[${stamp()}] listening on :${PORT}`));

module.exports = { verify, parseSignature };
