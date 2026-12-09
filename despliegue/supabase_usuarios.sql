-- =====================================================================================================================
-- Ingreso por usuario y reglas de acceso (RLS) en Supabase · 09/12/2026
-- Se corre a mano en Supabase → SQL Editor, POR PARTES y en orden. Ninguna parte muestra datos de pacientes.
--   Parte 0: diagnóstico (solo lee la estructura). Pasar el resultado antes de seguir.
--   Parte 1: preparación. Agrega el dueño de cada paciente y la tabla del registro. No cambia lo que ve la app.
--   Parte 2: reglas de acceso. Se corre DESPUÉS de publicar la app con INGRESO_USUARIOS=1 y de que Cristina haya
--            entrado con su usuario (el código del celular se exige solo a quien lo tenga activado). Desde ahí, cada profesional ve solo sus pacientes y la
--            clave de la app sola ya no lee nada.
--   Parte 3: vuelta atrás de emergencia (apaga las reglas).
-- =====================================================================================================================


-- ===================================== PARTE 0 · Diagnóstico (solo lee la estructura) ===============================
select c.relname as tabla, c.relrowsecurity as rls_prendido,
       (select count(*) from pg_policies p where p.schemaname = 'public' and p.tablename = c.relname) as reglas
from pg_class c
where c.relnamespace = 'public'::regnamespace
  and c.relname in ('pacientes', 'evaluaciones', 'seguimiento_peso', 'medicacion_evolucion', 'inbody_registros');

select tablename, policyname, roles, cmd from pg_policies where schemaname = 'public' order by tablename;

select table_name, column_name, data_type from information_schema.columns
where table_schema = 'public' and column_name in ('id', 'paciente_id', 'profesional_id')
  and table_name in ('pacientes', 'evaluaciones', 'seguimiento_peso', 'medicacion_evolucion', 'inbody_registros')
order by table_name, column_name;


-- ===================================== PARTE 1 · Preparación (no cambia lo que ve la app) ===========================
-- Antes: crear el usuario de Cristina en Authentication → Users → Add user → Create new user (correo y contraseña,
-- «Auto Confirm User» tildado). Reemplazar CORREO_DE_CRISTINA por ese correo (solo acá, no se guarda en el repo).

alter table public.pacientes
  add column if not exists profesional_id uuid references auth.users (id) default auth.uid();
create index if not exists pacientes_profesional on public.pacientes (profesional_id);

-- Los pacientes que ya están pasan a ser de Cristina
update public.pacientes
set profesional_id = (select id from auth.users where lower(email) = lower('CORREO_DE_CRISTINA'))
where profesional_id is null;

-- Control: tiene que dar sin_duenio = 0
select count(*) filter (where profesional_id is null) as sin_duenio, count(*) as total from public.pacientes;

-- Registro de accesos: quién entró, abrió una ficha, guardó o borró (sin datos clínicos)
create table if not exists public.registro_accesos (
  id          bigint generated always as identity primary key,
  momento     timestamptz not null default now(),
  usuario_id  uuid not null default auth.uid() references auth.users (id),
  paciente_id bigint,
  accion      text not null,
  detalle     text
);
create index if not exists registro_accesos_usuario on public.registro_accesos (usuario_id, momento desc);
alter table public.registro_accesos enable row level security;
drop policy if exists "registro propio: agregar" on public.registro_accesos;
create policy "registro propio: agregar" on public.registro_accesos for insert to authenticated
  with check (usuario_id = (select auth.uid()));
drop policy if exists "registro propio: ver" on public.registro_accesos;
create policy "registro propio: ver" on public.registro_accesos for select to authenticated
  using (usuario_id = (select auth.uid()));


-- ===================================== PARTE 2 · Reglas de acceso (RLS) ==============================================
-- Recién cuando la app con ingreso por usuario está publicada y Cristina entró bien con su correo y su código.
-- Si la Parte 0 mostró reglas viejas (por ejemplo «permitir todo»), borrarlas antes con
--   drop policy "<nombre>" on public.<tabla>;
-- porque una regla vieja que deja ver todo anula estas.

-- Reglas viejas que dejaban leer y escribir a cualquiera con la clave pública (encontradas en la Parte 0, 09/12/2026)
drop policy if exists "delete_evaluaciones" on public.evaluaciones;
drop policy if exists "insert_evaluaciones" on public.evaluaciones;
drop policy if exists "select_evaluaciones" on public.evaluaciones;
drop policy if exists "Enable read access for all users" on public.seguimiento_peso;
drop policy if exists "delete_seguimiento_peso_public" on public.seguimiento_peso;
drop policy if exists "insert_seguimiento_peso_public" on public.seguimiento_peso;
drop policy if exists "update_seguimiento_peso_public" on public.seguimiento_peso;

alter table public.pacientes enable row level security;
drop policy if exists "pacientes del profesional" on public.pacientes;
create policy "pacientes del profesional" on public.pacientes for all to authenticated
  using (profesional_id = (select auth.uid()))
  with check (profesional_id = (select auth.uid()));

-- Quien activó el código del celular tiene que haber entrado con el código (regla de Supabase para MFA, «restrictiva»:
-- se suma a las demás). A quien no lo activó no se le pide.
-- El usuario de la app no puede leer auth.mfa_factors (permission denied, 09/12/2026): se consulta con una función
-- «security definer» que solo dice si quien entró tiene el código activado.
create or replace function public.tiene_codigo_celular() returns boolean
  language sql stable security definer set search_path = ''
  as $f$ select exists (select 1 from auth.mfa_factors where user_id = auth.uid() and status = 'verified') $f$;
revoke execute on function public.tiene_codigo_celular() from public, anon;
grant execute on function public.tiene_codigo_celular() to authenticated;

drop policy if exists "codigo del celular si lo activo" on public.pacientes;
create policy "codigo del celular si lo activo" on public.pacientes as restrictive for all to authenticated
  using ((select auth.jwt() ->> 'aal') = 'aal2' or not (select public.tiene_codigo_celular()));

do $$
declare t text;
begin
  foreach t in array array['evaluaciones', 'seguimiento_peso', 'medicacion_evolucion', 'inbody_registros'] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('drop policy if exists "datos de pacientes propios" on public.%I', t);
    execute format($f$
      create policy "datos de pacientes propios" on public.%I for all to authenticated
        using (exists (
               select 1 from public.pacientes p where p.id = paciente_id and p.profesional_id = (select auth.uid())))
        with check (exists (
               select 1 from public.pacientes p where p.id = paciente_id and p.profesional_id = (select auth.uid())))
    $f$, t);
  end loop;
end $$;

-- Control: con las reglas prendidas, cada tabla tiene que mostrar rls_prendido = true (volver a correr la Parte 0)


-- ===================================== PARTE 3 · Vuelta atrás de emergencia =========================================
-- Solo si después de la Parte 2 Cristina no ve sus pacientes y hay que destrabar ya (deja la base como antes):
-- alter table public.pacientes disable row level security;
-- alter table public.evaluaciones disable row level security;
-- alter table public.seguimiento_peso disable row level security;
-- alter table public.medicacion_evolucion disable row level security;
-- alter table public.inbody_registros disable row level security;
