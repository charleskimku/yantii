-- Jalankan SQL ini di Supabase Dashboard -> SQL Editor

create table if not exists public.universes (
  id text primary key,
  title text not null check (char_length(title) <= 60),
  messages jsonb not null default '[]'::jsonb,
  photo_urls jsonb not null default '[]'::jsonb,
  theme_index integer not null default 0,
  pulse_intensity double precision not null default 1.0,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- Jika tabel sudah terlanjur dibuat sebelumnya, jalankan juga baris ini:
alter table public.universes
  add column if not exists photo_urls jsonb not null default '[]'::jsonb;

-- Aktifkan Row Level Security (RLS) agar aman saat diakses dari frontend
alter table public.universes enable row level security;

-- Izinkan siapa saja membaca universe (untuk link share ?id=...)
drop policy if exists "Public read universes" on public.universes;
create policy "Public read universes"
  on public.universes
  for select
  to anon, authenticated
  using (true);

-- Izinkan siapa saja menyimpan universe baru (link unik baru)
drop policy if exists "Public insert universes" on public.universes;
create policy "Public insert universes"
  on public.universes
  for insert
  to anon, authenticated
  with check (char_length(title) <= 60);

-- Hapus policy delete publik agar orang lain tidak bisa menghapus universe Anda
drop policy if exists "Public delete universes" on public.universes;
