# App de evaluación funcional

App web (Streamlit + Supabase) para que un profesional evalúe la condición física de sus pacientes: caminata de 6
minutos, fuerza de prensión y levantarse de la silla con percentiles de estudios publicados (CSV de este repo), peso,
IMC, cintura y cadera, InBody, medicación, informes PDF y Excel, modo demo (`demo_data.py`). Versiones anteriores:
`calculadora-funcional` y `calculadora-cristina`. Se trabaja en castellano rioplatense.

**Mapa de todos los proyectos**: antes de trabajar, adjuntá `adrsuarez22/armd-plataforma` y leé `docs/proyectos.md` (plataforma, server, Wapp, Pagos, reclutamiento y Postulantes, contable, app de evaluación funcional, agente, sociedad y negocio: todos relacionados). Las sesiones no ven otras conversaciones: **sin que Adrián lo pida**, cada vez que se decide algo, se termina una tarea o queda algo pendiente, actualizá la ficha del proyecto en ese archivo en el mismo trabajo, y agregá ahí un proyecto o una conversación nueva.

## Cómo está armado el código (09/12/2026)
| Archivo | Qué tiene |
|---|---|
| `app.py` | Las pantallas (lo que se ve), ~1.600 líneas |
| `comun.py` | Configuración (`secreto`), cliente de Supabase de la vuelta (`usar_cliente` / `cliente()`), hora de quien usa la app, modo demo, usuario actual |
| `estilo.py` | CSS e ícono |
| `ingreso.py` | Ingreso (contraseña compartida o usuario de Supabase), bloqueo por intentos, inactividad, cambiar contraseña |
| `base_datos.py` | Lecturas (con caché por usuario) y escrituras en Supabase, demo, registro de accesos (`@auditado`) |
| `informes.py` | PDF del paciente, Excel general con hoja Resumen, informe integrado |
| `componentes.py` | Piezas de pantalla: `puede_guardar`, ✏️ corregir, 🗑 con confirmación, tarjetas |
| `calculos.py` / `validaciones.py` | Cálculos clínicos y controles al cargar (sin Streamlit) |
| `docs/mapa.html` | Mapa y documentación de la app (abrir en el navegador; copia del artifact https://claude.ai/artifact/K6QtcvTbpKoGQVT7YqPLoJ). Actualizarlo cuando cambie la arquitectura |
- **Regla**: el cliente de Supabase con el token de quien entró se toma con `cliente()` (va por hilo). Nunca una variable
  global en un módulo importado: los módulos se comparten entre todas las sesiones y mezclaría usuarios.

## Dónde corre (09/12/2026)
- **Hoy (09/12/2026)**: andando en Azure Container Apps (https://evaluacion-funcional-velkis.jollysmoke-a5779055.northeurope.azurecontainerapps.io)
  con la base de siempre en Supabase gratis (eu-west-1). Streamlit Community Cloud queda unos días de reserva y después se apaga.
- **Pase a Azure (etapa 1)**: **Azure Container Apps** en la suscripción **«Velkis»**, **North Europe** (Irlanda, al
  lado de la base), grupo `rg-evaluacion-funcional`. Primero era App Service B1, pero la suscripción nueva tiene cupo 0 de B1 y
  soporte cerró el pedido sin aprobarlo (08/12/2026); Container Apps no usa ese cupo. 1 réplica siempre prendida (0,5 vCPU,
  1 GB, no se pausa) + registro de imágenes ACR Basic: estimado USD 20 a 40 por mes. `Dockerfile` (puerto 80) +
  `despliegue/azure_crear.sh` lo crea desde Cloud Shell (entorno, ACR, app con las claves como secretos, almacenamiento de
  respaldos con borrado a los 120 días e identidad federada para GitHub, sin claves). `.github/workflows/publicar_azure.yml`
  arma y prueba la imagen en cada push a `main` y, si existen las variables `AZURE_CONTAINERAPP_NAME`, `AZURE_GRUPO`,
  `AZURE_ACR`, `AZURE_CLIENT_ID`, `AZURE_TENANT_ID` y `AZURE_SUBSCRIPTION_ID`, la sube y la publica y controla
  `/_stcore/health`. `.github/workflows/semanal.yml` (lunes): consulta a Supabase para que no se pause y respaldo `pg_dump` del
  esquema `public` cifrado con `RESPALDO_CLAVE` (gpg AES256) al contenedor `respaldos`.
- **Ícono del iPhone** (09/12/2026): Safari usa `apple-touch-icon`, que Streamlit no pone; `despliegue/icono_iphone.py` lo agrega al
  `index.html` de Streamlit al armar la imagen y el archivo sale de `static/` (`--server.enableStaticServing`). La publicación
  controla que esté. Quien ya lo agregó a la pantalla de inicio tiene que borrarlo y agregarlo de nuevo.
- **Android** (10/12/2026): sin manifiesto, Chrome abre el acceso directo con el título y la dirección arriba. `static/manifest.json`
  (display standalone, íconos de 192 y 512) lo enlaza el mismo `despliegue/icono_iphone.py`; Chrome ofrece «Instalar app» y abre
  a pantalla completa. Quien tenía el acceso directo viejo lo borra e instala de nuevo desde el menú ⋮ de Chrome.
- Las claves se leen con `secreto()` en `app.py`: variable de entorno (Azure) o `.streamlit/secrets.toml` (Streamlit Cloud).
- Etapas siguientes: ingreso por usuario, controles al cargar, corrección de datos, mejoras visuales (ver la ficha en
  `docs/proyectos.md` de `armd-plataforma`).

## Seguridad del ingreso (09/12/2026)
- Una contraseña compartida (`APP_PASSWORD`; `DEMO_PASSWORD` entra en modo demo, solo lectura), comparada con `hmac.compare_digest`.
- 5 equivocadas desde la misma conexión (IP de `X-Forwarded-For`) = 15 minutos bloqueado; el contador es del servidor
  (`st.cache_resource`), no de la pestaña. Alcanza porque corre una sola réplica.
- La sesión se cierra a los 30 minutos sin uso (`INACTIVIDAD_MIN`, variable de entorno solo para probar).
- **Ingreso por usuario (09/12/2026, se prende con `INGRESO_USUARIOS=1`)**: correo y contraseña de Supabase Auth; código del
  celular (TOTP, alta con QR) solo con `CODIGO_CELULAR=1` (apagado: Adrián, 09/12, «Cristina que no use autenticador»; la base
  igual se lo exige a quien lo tenga activado). La sesión (tokens) vive en `st.session_state["auth"]`; en cada vuelta se arma un
  cliente con ese token (`_sesion_del_usuario`, lo renueva si está por vencer) y la base aplica RLS: cada profesional ve solo sus
  pacientes (`pacientes.profesional_id`). La caché de lecturas lleva `usuario_id` para no mezclar usuarios.
  `registro_accesos` anota ingreso, salida, ficha abierta, cada guardar/borrar (`@auditado`), PDF y Excel. SQL en
  `despliegue/supabase_usuarios.sql` (partes 0 a 3; la 2 prende RLS recién con la app publicada y probada). La demo sigue con
  su contraseña. `SUPABASE_KEY` tiene que ser la clave pública (anon / publishable), no la secreta: con la secreta no hay RLS.
  Prueba: `python pruebas/prueba_ingreso.py` (Supabase simulado).
  **Andando desde el 09/12/2026** (Cristina dueña de los 39 pacientes). Lecciones: la clave anon se copia de «Legacy API
  keys» y se prueba antes de cargarla (`/auth/v1/settings` = 200); la regla del código del celular no puede leer
  `auth.mfa_factors` directo (permission denied): usa `public.tiene_codigo_celular()` (security definer); las lecturas con
  caché no guardan errores (`_leer`).
  **Cambiar contraseña** (menú «Más», 09/12/2026): pide la actual (verifica con un ingreso aparte; equivocada cuenta como
  intento), la nueva (mínimo 10) dos veces y usa `auth.update_user`; queda en el registro. Usuarios nuevos: Supabase →
  Authentication → Users → Add user → Create new user con «Auto Confirm User»; cada uno ve solo sus pacientes.

## Datos confiables (09/12/2026)
- `calculos.py`: cálculos clínicos sin Streamlit (tablas normativas de caminata, prensión y silla, percentiles, IMC, ICC, ICA,
  composición corporal, edad, también a una fecha dada). `validaciones.py`: controles al cargar; cada función devuelve
  (errores, avisos): los errores no guardan, los avisos (valor poco habitual, salto de más del 10 % del peso en un mes) piden
  tocar Guardar de nuevo sin cambiar nada (`puede_guardar` en `app.py`).
- Corregir: ✏️ en cada fila de peso, pruebas y composición corporal, y «Corregir o borrar un registro» debajo de la medicación;
  carga el registro en el formulario y Guardar lo reemplaza (`registro_id`; queda «Corrigió …» en el registro de accesos). Borrar
  pide confirmación (`boton_borrar`). Las evaluaciones tienen fecha (antes, siempre hoy) y usan la edad a esa fecha.
- «Hoy» es el de quien usa la app (`hoy_usuario()` / `ahora_usuario()`, zona horaria del navegador con `st.context.timezone`:
  Cristina atiende en España y en Argentina); fechas por defecto, tope de fecha, controles, PDF y Excel. Si el navegador no la
  manda, la del servidor: la imagen corre con hora argentina (`TZ` en el `Dockerfile`; antes, UTC).
- Pruebas (corren en cada publicación, antes de armar la imagen): `prueba_calculos.py` (793 controles: las tablas son iguales a
  los CSV de las fuentes), `prueba_validaciones.py`, `prueba_carga.py` (pantalla con Supabase simulado, PDF y Excel) y `prueba_ingreso.py` (19 controles);
  el Supabase simulado está en `pruebas/supabase_simulado.py`.

## Reglas
- Tiene datos reales de pacientes en Supabase: nunca subirlos al repo ni mostrarlos; los secretos van en
  `.streamlit/secrets.toml` (ignorado por git): nunca leer ni mostrar sus valores.
- Ampliaciones previstas: armado de dietas con lista del supermercado y plan de ejercicios según la capacidad funcional;
  la app propone y el profesional aprueba (ver regulación en la ficha del mapa).
- Pendiente: pasar este repo y los anteriores a privados (ver antes si Streamlit Community Cloud lo necesita público).
