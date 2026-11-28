/* Site signup: the one pipe from every form and tool gate into GoHighLevel.

   POST JSON { email, tags, source, website }
     email    the reader's address
     tags     array, each must be on the allow-list below
     source   page slug (letters, digits, dashes); also added as a tag
     website  honeypot. Real readers never fill it.

   Replies { ok: true } or { ok: false, error }. Never GHL's raw response.

   Env (Vercel, never in the repo): GHL_API_KEY (Private Integration token,
   contacts read and write), GHL_LOCATION_ID. Optional GHL_API_VERSION.

   GHL's upsert overwrites a contact's tags, so tags are never sent on the
   upsert. The contact is upserted first, then tags are added with the Add
   Tags call, which leaves the tags it already has in place. */

const GHL = 'https://services.leadconnectorhq.com';
const ALLOWED_TAGS = new Set(['tool-user', 'calc-user', 'lane-lessons', 'lane-exchange', 'lane-march']);
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const SOURCE_RE = /^[a-z0-9][a-z0-9-]{0,39}$/;

// Same origin only: the live domain and this project's Vercel preview hosts.
const ORIGINS = [
  /^https:\/\/(www\.)?profitpathsports\.com$/,
  /^https:\/\/profit-path-sports\.vercel\.app$/,
  /^https:\/\/profit-path-sports-[a-z0-9-]+-rsnbets-1097s-projects\.vercel\.app$/
];
function originOK(origin) {
  if (!origin) return false;
  if (process.env.VERCEL_ENV === 'development' && /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(origin)) return true;
  return ORIGINS.some(function (re) { return re.test(origin); });
}

// Best-effort rate limit: 5 a minute per IP, per warm instance.
const HITS = new Map();
function limited(ip) {
  const now = Date.now();
  const recent = (HITS.get(ip) || []).filter(function (t) { return now - t < 60000; });
  recent.push(now);
  HITS.set(ip, recent);
  if (HITS.size > 5000) HITS.clear();
  return recent.length > 5;
}

function done(res, status, body, note) {
  console.log('signup ' + status + ' ' + note);
  return res.status(status).json(body);
}

async function ghl(path, key, version, payload) {
  const r = await fetch(GHL + path, {
    method: 'POST',
    headers: {
      Authorization: 'Bearer ' + key,
      Version: version,
      'Content-Type': 'application/json',
      Accept: 'application/json'
    },
    body: JSON.stringify(payload)
  });
  let data = null;
  try { data = await r.json(); } catch (e) { /* no body */ }
  return { ok: r.ok, status: r.status, data: data };
}

module.exports = async function handler(req, res) {
  if (req.method !== 'POST') return done(res, 405, { ok: false, error: 'method' }, 'method');
  if (!originOK(req.headers.origin)) return done(res, 403, { ok: false, error: 'origin' }, 'origin');

  const key = process.env.GHL_API_KEY;
  const locationId = process.env.GHL_LOCATION_ID;
  const version = process.env.GHL_API_VERSION || '2021-07-28';
  if (!key || !locationId) return done(res, 503, { ok: false, error: 'not_configured' }, 'not_configured');

  let body = req.body;
  if (typeof body === 'string') { try { body = JSON.parse(body); } catch (e) { body = null; } }
  if (!body || typeof body !== 'object') return done(res, 400, { ok: false, error: 'body' }, 'body');

  // Honeypot: say yes, do nothing.
  if (body.website) return done(res, 200, { ok: true }, 'honeypot');

  const ip = String(req.headers['x-forwarded-for'] || '').split(',')[0].trim() || 'unknown';
  if (limited(ip)) return done(res, 429, { ok: false, error: 'slow_down' }, 'rate');

  const email = String(body.email || '').trim().toLowerCase();
  if (email.length > 254 || !EMAIL_RE.test(email)) return done(res, 400, { ok: false, error: 'email' }, 'email');

  const source = String(body.source || '').trim().toLowerCase();
  if (!SOURCE_RE.test(source)) return done(res, 400, { ok: false, error: 'source' }, 'source');

  const asked = Array.isArray(body.tags) ? body.tags.map(String) : [];
  if (!asked.length || asked.some(function (t) { return !ALLOWED_TAGS.has(t); })) {
    return done(res, 400, { ok: false, error: 'tags' }, 'tags');
  }
  const tags = Array.from(new Set(asked.concat([source])));

  try {
    const up = await ghl('/contacts/upsert', key, version, { locationId: locationId, email: email, source: source });
    const id = up.ok && up.data && up.data.contact && up.data.contact.id;
    if (!id) return done(res, 502, { ok: false, error: 'upstream' }, 'upsert ' + up.status);

    const tg = await ghl('/contacts/' + encodeURIComponent(id) + '/tags', key, version, { tags: tags });
    if (!tg.ok) return done(res, 502, { ok: false, error: 'upstream' }, 'tags ' + tg.status);

    return done(res, 200, { ok: true }, 'ok ' + source);
  } catch (e) {
    return done(res, 502, { ok: false, error: 'upstream' }, 'throw');
  }
};

// Exposed for tests only.
module.exports._originOK = originOK;
