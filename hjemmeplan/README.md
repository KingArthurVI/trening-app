# Hjemmeplan

Delt planlegger for husholdningen: middagsplan for måneden, handlelister (uke og måned), budsjett og husarbeid.
Ligger på `/hjemmeplan/` og bruker samme Supabase-prosjekt og `config.js`/`supabase.js` som treningsappen.

- Data ligger i tabellen `hp_docs`, én rad per dokument per husholdning. `hp_members` kobler brukere til en husholdning, og row level security gjør at bare medlemmene ser dataene.
- Den første som logger inn lager en husholdning og får en kode. Den andre lager bruker og skriver inn koden.
- Endringer sendes i sanntid til den andres telefon (Supabase Realtime).
- `index.html` bygges av `build.py` fra `src/artifact.html` (Claude-versjonen). Ikke rediger den for hånd.
