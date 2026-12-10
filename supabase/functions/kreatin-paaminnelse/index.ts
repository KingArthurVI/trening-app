// Kreatin-påminnelse: kjøres av pg_cron kl. 19 og 20 UTC, og sender bare når klokka er 21 i Oslo
// (det dekker både vintertid og sommertid). Varsler hver bruker som har slått på påminnelsen
// og ikke har krysset av kreatin i dag. Legg til ?test=1 for å sende til alle med en gang.
import webpush from "npm:web-push@3.6.7";
import { createClient } from "npm:@supabase/supabase-js@2";

// Nøklene ligger i tabellen public.app_secrets (RLS på, ingen tilgang for appen), og bare
// service-rollen her kan lese dem.
Deno.serve(async (req) => {
  const sb = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);
  const { data: sec } = await sb.from("app_secrets").select("name,value");
  const S = Object.fromEntries((sec ?? []).map((r) => [r.name, r.value]));
  if (!S.CRON_SECRET || req.headers.get("x-cron-secret") !== S.CRON_SECRET) {
    return new Response("Ikke tilgang", { status: 401 });
  }
  const test = new URL(req.url).searchParams.get("test") === "1";
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Europe/Oslo", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", hourCycle: "h23",
  }).formatToParts(new Date());
  const g = (t: string) => parts.find((p) => p.type === t)!.value;
  const hour = Number(g("hour"));
  const day = `${g("year")}-${g("month")}-${g("day")}`;
  if (hour !== 21 && !test) return Response.json({ skipped: true, osloHour: hour });

  webpush.setVapidDetails(
    "https://kingarthurvi.github.io/trening-app/",
    S.VAPID_PUBLIC_KEY,
    S.VAPID_PRIVATE_KEY,
  );

  const { data: subs, error } = await sb.from("docs").select("user_id,id,data").like("id", "push-%");
  if (error) return Response.json({ error: error.message }, { status: 500 });
  const users = [...new Set((subs ?? []).map((s) => s.user_id))];
  const { data: kr } = users.length
    ? await sb.from("docs").select("user_id,data").eq("id", "kreatin").in("user_id", users)
    : { data: [] };
  const taken = new Set((kr ?? []).filter((k) => k.data?.days?.[day]).map((k) => k.user_id));

  let sent = 0, removed = 0;
  for (const s of subs ?? []) {
    if (!test && taken.has(s.user_id)) continue;
    const sub = s.data?.sub;
    if (!sub?.endpoint) continue;
    try {
      await webpush.sendNotification(sub, JSON.stringify({
        title: "Kreatin",
        body: test ? "Testvarsel: påminnelsen virker." : "Du har ikke krysset av kreatin i dag. Ta 3–5 g før du legger deg.",
        url: "./#idag",
        tag: "kreatin",
      }), { TTL: 3 * 3600 });
      sent++;
    } catch (e) {
      const code = (e as { statusCode?: number }).statusCode;
      if (code === 404 || code === 410) { // abonnementet finnes ikke lenger
        await sb.from("docs").delete().eq("user_id", s.user_id).eq("id", s.id);
        removed++;
      }
    }
  }
  return Response.json({ day, sent, removed, test });
});
