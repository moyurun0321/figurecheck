create table if not exists public.figurecheck_projects (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  name text not null check (char_length(name) between 1 and 120),
  project_data jsonb not null check (jsonb_typeof(project_data) = 'object'),
  created_at timestamptz not null default timezone('utc', now()),
  updated_at timestamptz not null default timezone('utc', now())
);

create index if not exists figurecheck_projects_user_updated_idx
  on public.figurecheck_projects (user_id, updated_at desc);

alter table public.figurecheck_projects enable row level security;
revoke all on table public.figurecheck_projects from anon;
grant select, insert, update, delete on table public.figurecheck_projects to authenticated;

drop policy if exists "Users can read their FigureCheck saves" on public.figurecheck_projects;
create policy "Users can read their FigureCheck saves"
  on public.figurecheck_projects for select to authenticated
  using ((select auth.uid()) = user_id);

drop policy if exists "Users can create their FigureCheck saves" on public.figurecheck_projects;
create policy "Users can create their FigureCheck saves"
  on public.figurecheck_projects for insert to authenticated
  with check ((select auth.uid()) = user_id);

drop policy if exists "Users can update their FigureCheck saves" on public.figurecheck_projects;
create policy "Users can update their FigureCheck saves"
  on public.figurecheck_projects for update to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

drop policy if exists "Users can delete their FigureCheck saves" on public.figurecheck_projects;
create policy "Users can delete their FigureCheck saves"
  on public.figurecheck_projects for delete to authenticated
  using ((select auth.uid()) = user_id);

create or replace function public.set_figurecheck_project_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at = timezone('utc', now());
  return new;
end;
$$;

drop trigger if exists set_figurecheck_project_updated_at on public.figurecheck_projects;
create trigger set_figurecheck_project_updated_at
before update on public.figurecheck_projects
for each row execute function public.set_figurecheck_project_updated_at();
