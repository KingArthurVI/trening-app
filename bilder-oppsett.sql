-- Fremgangsbilder: privat lagring, hver bruker ser bare sine egne bilder.
-- Kan kjøres flere ganger uten feil.
insert into storage.buckets (id, name, public)
values ('bilder', 'bilder', false)
on conflict (id) do nothing;

drop policy if exists "bilder: se egne" on storage.objects;
drop policy if exists "bilder: last opp egne" on storage.objects;
drop policy if exists "bilder: slett egne" on storage.objects;

create policy "bilder: se egne" on storage.objects
  for select to authenticated
  using (bucket_id = 'bilder' and (storage.foldername(name))[1] = auth.uid()::text);

create policy "bilder: last opp egne" on storage.objects
  for insert to authenticated
  with check (bucket_id = 'bilder' and (storage.foldername(name))[1] = auth.uid()::text);

create policy "bilder: slett egne" on storage.objects
  for delete to authenticated
  using (bucket_id = 'bilder' and (storage.foldername(name))[1] = auth.uid()::text);
