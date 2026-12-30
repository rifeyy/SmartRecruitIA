begin;
create table public.sr_demo_offers (
 id smallint primary key, title text not null,
 place text not null, detail text not null,
 published boolean not null default false);
alter table public.sr_demo_offers enable row level security;
revoke all on public.sr_demo_offers from public, anon, authenticated;
grant select on public.sr_demo_offers to anon, authenticated;
create policy published_only on public.sr_demo_offers for select to anon, authenticated using (published);
insert into public.sr_demo_offers values
(1,'Ingénieur DevOps','Casablanca','Automatiser les déploiements Kubernetes avec Helm et GitHub Actions.',true),
(2,'Développeur Java','Rabat','Concevoir des API Spring Boot et écrire des tests avec JUnit.',true),
(3,'Data analyst','Tanger','Analyser les indicateurs de recrutement avec SQL et Python.',true),
(4,'Développeur React','Casablanca','Créer des interfaces accessibles avec React et TypeScript.',true),
(99,'Brouillon','Test','Test RLS',false);
commit;
select count(*),has_table_privilege('anon','public.sr_demo_offers','INSERT') as can_write from public.sr_demo_offers;
