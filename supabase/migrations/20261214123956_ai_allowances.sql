-- Private rate accounting. Grant the non-login role only to a separate,
-- server-only login. This role cannot read projects or access auth.users.
do $$
begin
  if not exists (select 1 from pg_catalog.pg_roles where rolname = 'figurecheck_limiter') then
    create role figurecheck_limiter nologin noinherit;
  end if;
end;
$$;
create table if not exists figurecheck_private.ai_attempts (
  bucket text not null check (bucket ~ '^[0-9a-f]{64}$'),
  charged_at double precision not null
);
alter table figurecheck_private.ai_attempts enable row level security;
revoke all on figurecheck_private.ai_attempts from public, anon, authenticated;
grant usage on schema figurecheck_private to figurecheck_limiter;
grant select, insert, delete on figurecheck_private.ai_attempts to figurecheck_limiter;
create index if not exists ai_attempts_bucket on figurecheck_private.ai_attempts (bucket, charged_at);
create index if not exists ai_attempts_expiry on figurecheck_private.ai_attempts (charged_at);
create policy "Limiter reads rolling usage" on figurecheck_private.ai_attempts
  for select to figurecheck_limiter using (true);
create policy "Limiter records usage" on figurecheck_private.ai_attempts
  for insert to figurecheck_limiter with check (true);
create policy "Limiter can only prune expired usage" on figurecheck_private.ai_attempts
  for delete to figurecheck_limiter using (charged_at <= extract(epoch from statement_timestamp()) - 86400);

-- All windows and inserts run in one transaction on the database clock.
create or replace function figurecheck_private.claim_ai_allowance(
  buckets text[], per_minute integer[], per_day integer[]
)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
declare
  moment double precision;
  recent bigint;
  daily bigint;
begin
  if cardinality(buckets) not between 1 and 4
     or cardinality(buckets) is distinct from cardinality(per_minute)
     or cardinality(buckets) is distinct from cardinality(per_day)
     or pg_catalog.current_setting('transaction_isolation') <> 'read committed' then
    return false;
  end if;
  perform pg_catalog.pg_advisory_xact_lock(81913, 231);
  moment := extract(epoch from clock_timestamp());
  delete from figurecheck_private.ai_attempts where charged_at <= moment - 86400;
  for i in 1..cardinality(buckets) loop
    select count(*), count(*) filter (where charged_at > moment - 60)
      into daily, recent from figurecheck_private.ai_attempts
      where bucket = buckets[i] and charged_at > moment - 86400;
    if daily >= per_day[i] or recent >= per_minute[i] then
      return false;
    end if;
  end loop;
  insert into figurecheck_private.ai_attempts (bucket, charged_at)
    select unnest(buckets), moment;
  return true;
end;
$$;
revoke all on function figurecheck_private.claim_ai_allowance(text[],integer[],integer[])
  from public, anon, authenticated;
grant execute on function figurecheck_private.claim_ai_allowance(text[],integer[],integer[])
  to figurecheck_limiter;

-- The deployment login is provisioned separately in the host dashboard.
do $$
begin
  if exists(select 1 from pg_catalog.pg_roles where rolname='figurecheck_usage') then
    grant figurecheck_limiter to figurecheck_usage;
    if pg_catalog.has_table_privilege('figurecheck_usage','public.figurecheck_projects','SELECT,INSERT,UPDATE,DELETE')
       or pg_catalog.has_table_privilege('figurecheck_usage','auth.users','SELECT,INSERT,UPDATE,DELETE')
       or not pg_catalog.has_table_privilege('figurecheck_usage','figurecheck_private.ai_attempts','INSERT')
       or pg_catalog.has_table_privilege('authenticated','figurecheck_private.ai_attempts','SELECT,INSERT,UPDATE,DELETE')
       or pg_catalog.has_table_privilege('anon','figurecheck_private.ai_attempts','SELECT,INSERT,UPDATE,DELETE') then
      raise exception 'Unexpected usage database role grants.';
    end if;
  end if;
end;
$$;
