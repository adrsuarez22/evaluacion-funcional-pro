# App de evaluación funcional

App web (Streamlit + Supabase) para que un profesional evalúe la condición física de sus pacientes: caminata de 6
minutos, fuerza de prensión y levantarse de la silla con percentiles de estudios publicados (CSV de este repo), peso,
IMC, cintura y cadera, InBody, medicación, informes PDF y Excel, modo demo (`demo_data.py`). Versiones anteriores:
`calculadora-funcional` y `calculadora-cristina`. Se trabaja en castellano rioplatense.

**Mapa de todos los proyectos**: antes de trabajar, adjuntá `adrsuarez22/armd-plataforma` y leé `docs/proyectos.md` (plataforma, server, Wapp, Pagos, reclutamiento y Postulantes, contable, app de evaluación funcional, agente, sociedad y negocio: todos relacionados). Las sesiones no ven otras conversaciones: **sin que Adrián lo pida**, cada vez que se decide algo, se termina una tarea o queda algo pendiente, actualizá la ficha del proyecto en ese archivo en el mismo trabajo, y agregá ahí un proyecto o una conversación nueva.

## Dónde corre (08/12/2026)
- **Hoy**: Streamlit Community Cloud (se duerme sin uso) + Supabase gratis en eu-west-1 (se pausa a la semana sin uso).
- **Pase a Azure (etapa 1, en curso)**: App Service B1 Linux en **North Europe** (Irlanda, UE; Madrid sin lugar para B1), en
  **«Azure subscription 1»** (la de la plataforma, grupo propio `rg-evaluacion-funcional`): la suscripción «Velkis» nueva tiene
  cupo 0 de B1 y Adrián eligió no esperar a soporte (08/12/2026); se muda cuando haya cupo o sociedad. Factura ARMD por ahora,
  siempre prendida. `despliegue/azure_crear.sh` lo crea desde Cloud Shell (grupo `rg-evaluacion-funcional`, plan B1, app,
  ajustes con las claves, almacenamiento de respaldos con borrado a los 120 días). `.github/workflows/publicar_azure.yml`
  publica en cada push a `main` (solo si existen la variable `AZURE_WEBAPP_NAME` y el secreto `AZURE_WEBAPP_PUBLISH_PROFILE`)
  y controla `/_stcore/health`. `.github/workflows/semanal.yml` (lunes): consulta a Supabase para que no se pause y respaldo
  `pg_dump` del esquema `public` cifrado con `RESPALDO_CLAVE` (gpg AES256) al contenedor `respaldos`.
- Las claves se leen con `secreto()` en `app.py`: variable de entorno (Azure) o `.streamlit/secrets.toml` (Streamlit Cloud).
- Etapas siguientes: ingreso por usuario, controles al cargar, corrección de datos, mejoras visuales (ver la ficha en
  `docs/proyectos.md` de `armd-plataforma`).

## Reglas
- Tiene datos reales de pacientes en Supabase: nunca subirlos al repo ni mostrarlos; los secretos van en
  `.streamlit/secrets.toml` (ignorado por git): nunca leer ni mostrar sus valores.
- Ampliaciones previstas: armado de dietas con lista del supermercado y plan de ejercicios según la capacidad funcional;
  la app propone y el profesional aprueba (ver regulación en la ficha del mapa).
- Pendiente: pasar este repo y los anteriores a privados (ver antes si Streamlit Community Cloud lo necesita público).
