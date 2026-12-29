/*
 * check-connections.mjs: are Instagram and YouTube still connected?
 * Read-only. Publishes nothing, changes nothing, never prints a token or id.
 *   node factory/check-connections.mjs [--audience]
 */
const { IG_ACCESS_TOKEN, YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN } = process.env;
let bad = 0;
const ok = (m) => console.log(`ok    ${m}`);
const no = (m) => { bad++; console.log(`FAIL  ${m}`); };
const json = async (url, init) => (await fetch(url, { ...init, signal: AbortSignal.timeout(20000) })).json();
const why = (j) => JSON.stringify(j.error?.message || j.error_description || j.error || 'unknown').slice(0, 160);

const G = 'https://graph.instagram.com/v21.0';
const ig = (p, q = {}) => json(`${G}/${p}?${new URLSearchParams({ ...q, access_token: IG_ACCESS_TOKEN })}`);
if (!IG_ACCESS_TOKEN) no('instagram: no token');
else {
  const me = await ig('me', { fields: 'username,followers_count,media_count' });
  if (me.error) no(`instagram sign-in: ${why(me)}`);
  else ok(`instagram sign-in: @${me.username}, ${me.followers_count} followers, ${me.media_count} posts`);
  // needs the publish permission, so a good answer means posting is still allowed
  const lim = await ig('me/content_publishing_limit', { fields: 'quota_usage,config' });
  if (lim.error) no(`instagram publish permission: ${why(lim)}`);
  else ok(`instagram publish permission: ${lim.data?.[0]?.quota_usage ?? 0} of ${lim.data?.[0]?.config?.quota_total ?? '?'} used today`);
  if (process.argv.includes('--audience')) {
    for (const metric of ['follower_demographics', 'engaged_audience_demographics']) {
      const a = await ig('me/insights', { metric, period: 'lifetime', timeframe: 'last_90_days', metric_type: 'total_value', breakdown: 'country' });
      const rows = a.data?.[0]?.total_value?.breakdowns?.[0]?.results || [];
      const total = rows.reduce((s, r) => s + r.value, 0);
      console.log(`      ${metric}: ${a.error ? why(a) : rows.sort((x, y) => y.value - x.value).slice(0, 8).map((r) => `${r.dimension_values[0]} ${Math.round((100 * r.value) / total)}%`).join(', ') || 'no data'}`);
    }
  }
}

if (!YT_REFRESH_TOKEN) no('youtube: no token');
else {
  const tok = await json('https://oauth2.googleapis.com/token', {
    method: 'POST', headers: { 'content-type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({ client_id: YT_CLIENT_ID, client_secret: YT_CLIENT_SECRET, refresh_token: YT_REFRESH_TOKEN, grant_type: 'refresh_token' }),
  });
  if (!tok.access_token) no(`youtube sign-in: ${why(tok)}`);
  else {
    const scopes = String(tok.scope || '').split(' ').map((s) => s.split('/').pop());
    ok(`youtube sign-in: scopes ${scopes.join(', ')}`);
    if (scopes.some((s) => ['youtube.upload', 'youtube'].includes(s))) ok('youtube upload permission');
    else no('youtube upload permission is missing');
    const ch = await json('https://www.googleapis.com/youtube/v3/channels?part=statistics,status&mine=true', { headers: { authorization: `Bearer ${tok.access_token}` } });
    if (ch.error) console.log(`note  youtube channel read: ${why(ch)}`);
    else { const s = ch.items?.[0]?.statistics || {}; ok(`youtube channel: ${s.subscriberCount} subscribers, ${s.videoCount} videos, ${s.viewCount} views`); }
  }
}
process.exit(bad ? 1 : 0);
