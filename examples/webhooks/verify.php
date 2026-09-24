<?php
/**
 * verify.php
 *
 * Minimal webhook receiver for subprocessor.org, PHP 8.1+, no dependencies.
 *
 * What the docs specify (https://subprocessor.org/docs#webhooks):
 *   header  X-Subprocessor-Signature: t=<unix seconds>,v1=<hex>
 *   signed  t . "." . raw request body
 *   hmac    SHA-256 with your webhook secret
 *   reject  anything older than five minutes
 *
 * The payload's field names are not published on the docs page, so this
 * receiver does not route on them. It verifies the signature, appends the
 * verified raw body with a receive timestamp to a JSON-lines file, and
 * answers 200 so the sender does not retry.
 *
 * Configure with environment variables:
 *   SUBPROCESSOR_SECRET   your webhook signing secret (required)
 *   EVENTS_FILE           where to append events; keep it outside the web root
 *
 * The URL you register must be reachable without a login: if the site sits
 * behind basic auth, exempt this one path.
 */

declare(strict_types=1);

const TOLERANCE_SECONDS = 300;

function parse_signature(string $header): array
{
    $out = [];
    foreach (explode(',', $header) as $part) {
        $pos = strpos($part, '=');
        if ($pos !== false && $pos > 0) {
            $out[trim(substr($part, 0, $pos))] = trim(substr($part, $pos + 1));
        }
    }
    return $out;
}

function verify_signature(string $header, string $rawBody, string $secret, ?int $now = null): array
{
    $sig = parse_signature($header);
    $t = $sig['t'] ?? '';
    $v1 = $sig['v1'] ?? '';
    if ($t === '' || $v1 === '' || !ctype_digit($t)) {
        return [false, 'missing t or v1'];
    }
    $now ??= time();
    if (abs($now - (int) $t) > TOLERANCE_SECONDS) {
        return [false, 'timestamp outside tolerance'];
    }
    $expected = hash_hmac('sha256', $t . '.' . $rawBody, $secret);
    if (!hash_equals($expected, $v1)) {
        return [false, 'signature mismatch'];
    }
    return [true, 'ok'];
}

// Run as a request handler only when served, so the functions can be tested.
if (PHP_SAPI !== 'cli') {
    $secret = (string) getenv('SUBPROCESSOR_SECRET');
    $file = (string) (getenv('EVENTS_FILE') ?: sys_get_temp_dir() . '/subprocessor-events.jsonl');

    if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
        http_response_code(405);
        exit;
    }
    if ($secret === '') {
        error_log('subprocessor webhook: SUBPROCESSOR_SECRET is not set');
        http_response_code(500);
        exit;
    }

    // Verify against the exact bytes received, before any JSON parsing.
    $raw = (string) file_get_contents('php://input');
    $header = (string) ($_SERVER['HTTP_X_SUBPROCESSOR_SIGNATURE'] ?? '');

    [$ok, $why] = verify_signature($header, $raw, $secret);
    if (!$ok) {
        error_log('subprocessor webhook rejected: ' . $why);
        http_response_code(400);
        exit;
    }

    $line = json_encode(['received_at' => gmdate('Y-m-d\TH:i:s\Z'), 'body' => $raw], JSON_UNESCAPED_SLASHES);
    if (file_put_contents($file, $line . "\n", FILE_APPEND | LOCK_EX) === false) {
        http_response_code(500); // let the sender retry
        exit;
    }

    http_response_code(200);
    header('Content-Type: text/plain');
    echo 'ok';
}
