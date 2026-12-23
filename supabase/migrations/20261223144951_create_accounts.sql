-- Sign-in. Passwords, recovery codes and session tokens are stored only as hashes. Like jyotish.people, these tables
-- are outside Supabase's web API, with row security on and no policies.
-- jyotish.people.owner holds the account id. It has no foreign key because a home computer uses the owner "local".
create table jyotish.accounts (
  id text primary key,
  username text not null unique, -- always lower case
  password_hash text not null,
  recovery_hash text not null,
  created_at text not null
);
alter table jyotish.accounts enable row level security;

create table jyotish.sessions (
  token_hash text primary key,
  account_id text not null references jyotish.accounts (id) on delete cascade,
  expires_at text not null
);
create index sessions_account on jyotish.sessions (account_id);
alter table jyotish.sessions enable row level security;
