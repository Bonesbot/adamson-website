-- Applied 2026-12-01 (Supabase migration "landings_history_and_boundary").
-- mls_history: manual MLS history exports, kept apart from raw_listings so area pages
-- (which read every raw_listings row for their detected_area) are unaffected.
-- First load 2026-12-01: Landings-MLS-History-Export-2026-12-01.csv (475 rows, 34231,
-- closings 2021-01 to 2026-11), loaded from BonesBot with ingest_mls.py's own parsers.
create table if not exists public.mls_history (like public.raw_listings including defaults);
alter table public.mls_history alter column import_batch_id drop not null;
alter table public.mls_history add constraint mls_history_pkey primary key (id);
alter table public.mls_history add constraint mls_history_listing_id_key unique (listing_id);
create trigger trg_mls_history_compute_enrichments before insert or update on public.mls_history
  for each row execute function fn_compute_enrichments();
alter table public.mls_history enable row level security;

-- custom_boundaries: deliberately NOT zone_polygons (zone_polygons drives detected_area for the site).
create table if not exists public.custom_boundaries (
  slug text primary key, name text not null, notes text,
  boundary geography(Polygon, 4326) not null, created_at timestamptz not null default now()
);
alter table public.custom_boundaries enable row level security;
insert into public.custom_boundaries (slug, name, notes, boundary) values (
  'the-landings', 'The Landings (Sarasota 34231)',
  'Same outline as adamsonfl.com/landings/ map. fn_in_landings adds a 10 m tolerance and drops neighbouring communities by subdivision name.',
  st_geogfromtext('SRID=4326;POLYGON((-82.532726 27.285337,-82.533369 27.28589,-82.534828 27.286024,-82.535022 27.28755,-82.536803 27.28755,-82.537618 27.282629,-82.541266 27.282401,-82.541223 27.274448,-82.538531 27.271257,-82.531407 27.27284,-82.53072 27.27366,-82.530913 27.280679,-82.530897 27.284218,-82.532726 27.285337))'))
on conflict (slug) do update set boundary = excluded.boundary, notes = excluded.notes;

create or replace function public.fn_in_landings(loc geography, sub text)
returns boolean language sql stable set search_path = public, extensions as $$
  select loc is not null
     and coalesce(st_dwithin((select boundary from public.custom_boundaries where slug = 'the-landings'), loc, 10), false)
     and coalesce(sub, '') !~* '(OYSTER BAY|PHILLIPPI|BAYWOOD|FLORENCE|WHIT ACRES|FIELD CLUB|KIMLIRA|HARBOR CLUB|NOT PART OF|NOT IN SUBDIVISION)'
$$;

-- Every Landings listing: daily feed first, history only where the daily feed lacks that listing.
create or replace view public.v_landings_listings with (security_invoker = true) as
  select 'daily'::text as src, r.* from public.raw_listings r
   where public.fn_in_landings(r.location, r.subdivision_name)
  union all
  select 'history'::text as src, h.* from public.mls_history h
   where public.fn_in_landings(h.location, h.subdivision_name)
     and not exists (select 1 from public.raw_listings r2 where r2.listing_id = h.listing_id);
