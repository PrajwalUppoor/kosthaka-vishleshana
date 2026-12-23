-- People saved in the app. Birth details are personal data, so this is not the "public" schema: Supabase's web API
-- does not serve this one. Row security with no policies also shuts out every role except the owner, which the app uses.
create schema if not exists jyotish;

create table if not exists jyotish.people (
  id text primary key,
  owner text not null,
  name text not null,
  gender text not null,
  birth_local text not null, -- ISO local time at the birth place, no offset
  place text not null,
  lat double precision not null,
  lon double precision not null,
  timezone text not null,
  tz_offset double precision not null,
  notes text not null,
  created_at text not null,
  updated_at text not null
);
create index if not exists people_owner on jyotish.people (owner, name);
alter table jyotish.people enable row level security;

-- An early version of the app made these tables itself and counted versions here. Supabase keeps that history now.
drop table if exists jyotish.version;
