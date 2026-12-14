-- Additive only. Do not rewrite or delete existing projects or recovery copies.
-- Supabase's default grants may include administrative actions not needed by the editor.
revoke truncate, trigger, references on table public.figurecheck_projects from authenticated;
create schema if not exists figurecheck_private;
revoke all on schema figurecheck_private from public, anon, authenticated;

-- SECURITY INVOKER: the trigger sees only the writer's rows under the existing
-- ownership policies. AFTER sees the actual INSERT/UPDATE, including upserts.
create or replace function figurecheck_private.check_project_budget()
returns trigger
language plpgsql
security invoker
set search_path = ''
as $$
declare
  project_bytes bigint := pg_catalog.octet_length(new.project_data::text);
  total_bytes bigint;
  project_count bigint;
begin
  if tg_op = 'UPDATE' then
    if new.user_id is distinct from old.user_id or new.id is distinct from old.id then
      raise exception 'Project identity and owner cannot change.' using errcode = '23514';
    end if;
    -- Grandfather old saves: reads, renaming, and shrinking remain possible.
    if project_bytes <= pg_catalog.octet_length(old.project_data::text) then
      return new;
    end if;
  end if;

  if project_bytes > 8388608 then
    raise exception 'Cloud projects are limited to 8 MiB each. Download a project file.' using errcode = '23514';
  end if;
  -- The query following the lock must take a fresh committed snapshot.
  if pg_catalog.current_setting('transaction_isolation') not in ('read committed','read uncommitted') then
    raise exception 'Use read committed for cloud saves.' using errcode = '25000';
  end if;
  perform pg_catalog.pg_advisory_xact_lock(81914, pg_catalog.hashtext(new.user_id::text));
  select count(*), coalesce(sum(pg_catalog.octet_length(p.project_data::text)),0)
    into project_count, total_bytes
    from public.figurecheck_projects as p where p.user_id = new.user_id;
  if tg_op = 'INSERT' and project_count > 200 then
    raise exception 'Cloud limit: 200 projects, including recovery copies. Keep a local backup.' using errcode = '23514';
  end if;
  if total_bytes > 104857600 then
    raise exception 'Cloud storage is full (100 MiB). Download a project file.' using errcode = '23514';
  end if;
  return new;
end;
$$;
revoke all on function figurecheck_private.check_project_budget() from public, anon, authenticated;

create or replace trigger figurecheck_enforce_project_budget
after insert or update on public.figurecheck_projects
for each row execute function figurecheck_private.check_project_budget();
