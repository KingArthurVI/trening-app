#!/usr/bin/env python3
"""Build the standalone PWA (index.html) from the Claude artifact's page.

The artifact page (src/artifact.html) stays the single source for the app itself.
This script swaps its Claude storage for Supabase, adds sign-in, install metadata,
an import box and service-worker registration.
"""
import pathlib, re

SRC = pathlib.Path(__file__).resolve().parent / "src" / "artifact.html"
OUT = pathlib.Path(__file__).resolve().parent / "index.html"
s = SRC.read_text()

def rep(a, b):
    global s
    assert s.count(a) == 1, a[:80]
    s = s.replace(a, b)

# --- head: install metadata ---
rep('<meta name="viewport" content="width=device-width, initial-scale=1">',
    '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">')
rep('<title>Trening og kosthold</title>', '''<title>Trening og kosthold</title>
<link rel="manifest" href="manifest.webmanifest">
<meta name="theme-color" content="#111317">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Trening">
<link rel="icon" type="image/png" sizes="192x192" href="icon-192.png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">''')
s = re.sub(r'<meta name="claude:search"[^>]*>\n', '', s)

# safe areas: notch at top, home bar at bottom
rep('.view[hidden]{display:none}', '.view[hidden]{display:none}\n.view{padding-top:env(safe-area-inset-top,0px)}')

# --- data section: import + sign out ---
rep('<!--PWA-DATA-->', '<button class="vbtn ghost" id="impBtn">Importer</button><button class="vbtn ghost" id="outBtn">Logg ut</button>')
rep('Kopier alle dataene dine, for eksempel for å flytte dem til fullskjerm-appen.',
    'Kopier alle dataene som backup, eller importer dataene fra Claude-appen. Du er logget inn som <b id="whoEmail"></b>.')
rep('<textarea id="expBox" hidden readonly aria-label="Dataene dine som tekst"></textarea>',
    '''<textarea id="expBox" hidden readonly aria-label="Dataene dine som tekst"></textarea>
    <div id="impWrap" hidden><textarea id="impBox" placeholder="Lim inn dataene fra «Kopier alle data» i Claude-appen" aria-label="Data som skal importeres"></textarea>
    <div class="drow" style="margin-top:8px"><button class="vbtn" id="impGo">Importer nå</button><label class="vbtn ghost" style="display:inline-flex;align-items:center;cursor:pointer">Velg fil<input type="file" id="impFile" accept=".json,.txt,application/json,text/plain" hidden></label><span class="imp" id="impMsg"></span></div></div>''')
rep('Lim dem inn under «Importer» i fullskjerm-appen.', 'Lagre dem et trygt sted som backup.')

# --- sign-in screen ---
rep('<nav class="nav" aria-label="Faner">', '''<div class="login" id="login" hidden>
<style>
.login{position:fixed;inset:0;z-index:20;background:radial-gradient(120% 80% at 100% 0%,#2a2f3a 0%,#111317 65%);color:#f4f4f2;display:grid;place-items:center;padding:24px;padding-top:calc(24px + env(safe-area-inset-top,0px))}
.login[hidden]{display:none}
.lg{width:100%;max-width:380px}
.lg svg{width:84px;height:84px;transform:rotate(-90deg)}
.lg h1{font-size:40px;line-height:1.02;margin:12px 0 4px}
.lg p{color:#c9ccd3;margin:0 0 18px}
.lg label{display:block;font-size:14px;color:#c9ccd3;margin:10px 0 4px}
.lg input{width:100%;height:50px;border-radius:12px;border:1px solid #3a3f4a;background:#1b1e24;color:#fff;padding:0 14px;font-size:16px}
.lg .row{display:flex;gap:8px;margin-top:16px}
.lg button{flex:1;height:52px;border-radius:14px;border:0;font:700 20px "Barlow Condensed",sans-serif}
.lg .pri{background:#e5482f;color:#fff}
.lg .sec{background:transparent;color:#fff;border:1px solid #3a3f4a}
.lg .err{min-height:22px;color:#ffb4a6;font-size:14px;margin-top:10px}
</style>
<form class="lg" id="lgForm">
  <svg viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="60" r="52" fill="none" stroke="#d9302a" stroke-width="12" stroke-linecap="round" stroke-dasharray="326.7" stroke-dashoffset="70"/><circle cx="60" cy="60" r="38" fill="none" stroke="#e5482f" stroke-width="12" stroke-linecap="round" stroke-dasharray="238.8" stroke-dashoffset="90"/><circle cx="60" cy="60" r="24" fill="none" stroke="#ffc23d" stroke-width="12" stroke-linecap="round" stroke-dasharray="150.8" stroke-dashoffset="20"/></svg>
  <h1>Trening og kosthold</h1>
  <p>Logg inn for å hente treningen, proteinet og vekta di på alle enheter.</p>
  <label for="lgMail">E-post</label><input id="lgMail" type="email" autocomplete="email" required>
  <label for="lgPw">Passord</label><input id="lgPw" type="password" autocomplete="current-password" minlength="6" required>
  <div class="row"><button class="pri" id="lgIn">Logg inn</button><button type="button" class="sec" id="lgUp">Lag bruker</button></div>
  <div class="err" id="lgErr" role="alert"></div>
</form>
</div>
<nav class="nav" aria-label="Faner">''')

# --- storage: Supabase instead of window.claude ---
start = s.index('(async()=>{\n  let db=null,user=null;')
end = s.index('})();', start) + len('})();')
s = s[:start] + r'''// Supabase adapter with the same shape the app used for Claude's db:
// col.doc(id).set(data) / .delete() and col.onSnapshot(cb, err) delivering {docs:[{id, data()}]}.
function sbCollection(sb,uid){
  return {
    doc:id=>({
      set:async data=>{const {error}=await sb.from("docs").upsert({user_id:uid,id,data,updated_at:new Date().toISOString()});if(error)throw error},
      delete:async()=>{const {error}=await sb.from("docs").delete().eq("user_id",uid).eq("id",id);if(error)throw error}
    }),
    onSnapshot(cb,onErr){
      let t=0;
      const load=async()=>{
        const rows=[];
        for(let from=0;;from+=1000){
          const {data,error}=await sb.from("docs").select("id,data").eq("user_id",uid).order("id").range(from,from+999);
          if(error)throw error;rows.push(...data);if(data.length<1000)break;
        }
        try{localStorage.setItem("tk.cache",JSON.stringify(rows))}catch(e){}
        cb({docs:rows.map(r=>({id:r.id,data:()=>r.data}))});
      };
      load().catch(e=>{
        // offline: show the last copy this phone saw
        let rows=null;try{rows=JSON.parse(localStorage.getItem("tk.cache"))}catch(x){}
        if(rows){cb({docs:rows.map(r=>({id:r.id,data:()=>r.data}))});document.getElementById("status").textContent="Uten nett: viser siste lagrede kopi. Nye føringer lagres når nettet er tilbake."}
        else onErr&&onErr(e);
      });
      sb.channel("docs-"+uid).on("postgres_changes",{event:"*",schema:"public",table:"docs",filter:"user_id=eq."+uid},()=>{clearTimeout(t);t=setTimeout(()=>load().catch(()=>{}),400)}).subscribe();
      addEventListener("online",()=>load().catch(()=>{}));
    }
  };
}
(async()=>{
  const C=window.TK_CONFIG||{};
  const $=id=>document.getElementById(id);
  if(!window.supabase||!C.url||!C.key){$("login").hidden=false;$("lgErr").textContent="Appen mangler oppsett for databasen.";return}
  const sb=window.supabase.createClient(C.url,C.key,{auth:{persistSession:true,autoRefreshToken:true}});
  HUB.sb=sb;
  const start=session=>{
    if(HUB.started)return;HUB.started=true;$("login").hidden=true;
    const uid=session.user.id;$("whoEmail").textContent=session.user.email||"";HUB.uid=uid;setTimeout(()=>(HUB.userFns||[]).forEach(f=>{try{f()}catch(e){console.error(e)}}),0);
    HUB.col=sbCollection(sb,uid);HUB.mode="db";let first=true;
    const slow=setTimeout(()=>{if(first){HUB.onSlow&&HUB.onSlow()}},10000);
    const fb=setTimeout(()=>{if(first)for(const f of HUB.subs.slice(1))try{f(null,true)}catch(e){}},10000);
    HUB.col.onSnapshot(snap=>{
      const docs=snap.docs.map(d=>({...d.data(),id:d.id}));
      const isFirst=first;first=false;clearTimeout(slow);clearTimeout(fb);
      HUB.emit(docs,isFirst);
    },err=>{clearTimeout(slow);HUB.onErr&&HUB.onErr();if(first){first=false;for(const f of HUB.subs.slice(1))try{f(null,true)}catch(e){}}});
  };
  const {data:{session}}=await sb.auth.getSession();
  if(session)start(session);else $("login").hidden=false;
  sb.auth.onAuthStateChange((ev,ses)=>{if(ses&&ev==="SIGNED_IN")start(ses);if(ev==="SIGNED_OUT")location.reload()});
  const msg=e=>{const m=String(e&&e.message||e);return /Invalid login/i.test(m)?"Feil e-post eller passord.":/already registered/i.test(m)?"Det finnes allerede en bruker med denne e-posten. Trykk «Logg inn».":/Password/i.test(m)?"Passordet må ha minst 6 tegn.":/fetch|network/i.test(m)?"Får ikke kontakt. Sjekk nettet.":m};
  $("lgForm").addEventListener("submit",async e=>{e.preventDefault();$("lgErr").textContent="Logger inn …";
    const {error}=await sb.auth.signInWithPassword({email:$("lgMail").value.trim(),password:$("lgPw").value});
    $("lgErr").textContent=error?msg(error):""});
  $("lgUp").addEventListener("click",async()=>{if(!$("lgForm").reportValidity())return;$("lgErr").textContent="Lager bruker …";
    const {data,error}=await sb.auth.signUp({email:$("lgMail").value.trim(),password:$("lgPw").value});
    $("lgErr").textContent=error?msg(error):data.session?"":"Sjekk e-posten din for å bekrefte brukeren, og logg så inn."});
  $("outBtn").addEventListener("click",()=>sb.auth.signOut());
  $("impFile").addEventListener("change",async e=>{const f=e.target.files[0];e.target.value="";if(!f)return;$("impBox").value=await f.text();$("impGo").click()});
  $("impBtn").addEventListener("click",()=>{$("impWrap").hidden=!$("impWrap").hidden;if(!$("impWrap").hidden)$("impBox").focus()});
  $("impGo").addEventListener("click",async()=>{
    let j;try{j=JSON.parse($("impBox").value)}catch(e){$("impMsg").textContent="Teksten er ikke gyldige data. Kopier på nytt fra Claude-appen.";return}
    const docs=(j&&Array.isArray(j.docs)?j.docs:[]).filter(d=>d&&typeof d.id==="string"&&/^(w\d+|d-\d{4}-\d{2}-\d{2}|v-\d{4}-\d{2}-\d{2}|settings|vimport|kreatin|vmaal|program|foods)$/.test(d.id)&&d.data&&typeof d.data==="object");
    if(!docs.length){$("impMsg").textContent="Fant ingen data i teksten.";return}
    const {data:{session:s2}}=await sb.auth.getSession();if(!s2){$("impMsg").textContent="Du er ikke logget inn.";return}
    $("impMsg").textContent=`Importerer ${docs.length} dokumenter …`;
    const rows=docs.map(d=>({user_id:s2.user.id,id:d.id,data:d.data,updated_at:new Date().toISOString()}));
    for(let i=0;i<rows.length;i+=200){const {error}=await sb.from("docs").upsert(rows.slice(i,i+200));if(error){$("impMsg").textContent="Import feilet: "+error.message;return}}
    $("impMsg").textContent=`Ferdig! ${docs.length} dokumenter importert. Laster appen på nytt …`;setTimeout(()=>location.reload(),1200);
  });
})();
if("serviceWorker" in navigator)addEventListener("load",()=>navigator.serviceWorker.register("sw.js").catch(()=>{}));''' + s[end:]

# config + library before the first app script
rep('<script>\n// Shared storage hub', '<script src="config.js"></script>\n<script src="supabase.js"></script>\n<script>\n// Shared storage hub')

OUT.write_text(s)
print("wrote", OUT, len(s))
