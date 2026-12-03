// Usage: SESA_PASSWORD=<data key> node pm-encrypt.mjs pm.json  -> writes pm.enc.json (same scheme as data.enc.json)
// Owned by the Property Manager task. Never commit pm.json.
import { readFileSync, writeFileSync } from 'node:fs';
import { randomBytes, pbkdf2Sync, createCipheriv } from 'node:crypto';
const pw = process.env.SESA_PASSWORD;
if (!pw) { console.error('Set SESA_PASSWORD'); process.exit(1); }
const data = JSON.parse(readFileSync(process.argv[2] || 'pm.json', 'utf8'));
if (!data.updated_at || !data.props) { console.error('Need updated_at and props'); process.exit(1); }
const iter = 250000, salt = randomBytes(16), iv = randomBytes(12);
const key = pbkdf2Sync(pw, salt, iter, 32, 'sha256');
const c = createCipheriv('aes-256-gcm', key, iv);
const ct = Buffer.concat([c.update(JSON.stringify(data), 'utf8'), c.final(), c.getAuthTag()]);
writeFileSync('pm.enc.json', JSON.stringify({ v: 1, iter, salt: salt.toString('base64'), iv: iv.toString('base64'), ct: ct.toString('base64') }));
console.log('Wrote pm.enc.json for ' + data.updated_at);
