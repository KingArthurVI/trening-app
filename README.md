# Trening og kosthold

Fullskjerm-app (PWA) for styrketrening (økt A/B/C), protein, kreatin og vekt.
Dataene ligger i Supabase, tabellen `docs`, én rad per dokument og per bruker. Row level security sørger for at hver bruker bare ser sine egne rader.

- `index.html` er bygget av `build.py` fra Claude-versjonen av appen. Ikke rediger den for hånd.
- `config.js` inneholder Supabase-URL og den offentlige anon-nøkkelen.
- `sw.js` gjør at appen åpner uten nett.
- `supabase.js` er @supabase/supabase-js 2.119.2 (UMD).

## Oppdatere appen
Endringer gjøres i `src/artifact.html` (samme side som Claude-versjonen). Kjør så `python3 build.py`, som skriver `index.html`.
