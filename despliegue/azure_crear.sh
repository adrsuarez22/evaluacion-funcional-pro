#!/usr/bin/env bash
# Crea en Azure (cuenta de Velkis, región UE) todo lo que la app necesita para no dormirse:
#   1. grupo de recursos, plan de App Service B1 Linux y la app web (Python 3.12, siempre prendida, WebSockets, solo HTTPS)
#   2. los ajustes de la app con las claves (se escriben acá, no se muestran ni quedan en el repo)
#   3. una cuenta de almacenamiento con el contenedor «respaldos» (se borran solos a los 120 días) y su enlace de escritura
#   4. el perfil de publicación para que GitHub publique solo en cada push
# La base sigue en Supabase (Irlanda). Se corre una vez, en Azure Cloud Shell (Bash). La idea era la suscripción «Velkis», pero
# una suscripción nueva arranca con cupo 0 de B1 (08/12/2026): por ahora va en «Azure subscription 1», en su propio grupo y en la
# UE, aparte de la plataforma (que está en Brazil South). Se muda al grupo de Velkis cuando haya cupo o sociedad:
#   bash despliegue/azure_crear.sh [nombre_app] [region] [suscripcion]
# Por defecto: nombre_app evaluacion-funcional-velkis, región spaincentral (Madrid). Si la región no tiene cupo para B1
# («No available instances»), usar northeurope (Irlanda, al lado de la base de Supabase) o westeurope.
set -euo pipefail
APP="${1:-evaluacion-funcional-velkis}"
REGION="${2:-spaincentral}"
SUSCRIPCION="${3:-Velkis}"
GRUPO="rg-evaluacion-funcional"
PLAN="plan-evaluacion-funcional"
ST="stevalfunc$(echo "$APP" | md5sum | cut -c1-8)"   # nombre único y fijo para esta app (minúsculas y números)

az account set --subscription "$SUSCRIPCION" || { echo "No existe la suscripción «$SUSCRIPCION»: creala en el portal (Suscripciones → Agregar)."; exit 1; }
echo "== Suscripción: $(az account show --query name -o tsv) · región $REGION · app $APP"
read -rp "¿Crear todo en la suscripción «$(az account show --query name -o tsv)»? (s/n) " OK; [ "$OK" = "s" ] || { echo "No se creó nada."; exit 1; }

echo "== 1. Grupo, plan B1 y app"
# El grupo puede existir de un intento anterior en otra región: se reusa (la región del grupo no limita la de los recursos).
az group show -n "$GRUPO" -o none 2>/dev/null || az group create -n "$GRUPO" -l "$REGION" -o none
az appservice plan create -g "$GRUPO" -n "$PLAN" -l "$REGION" --is-linux --sku B1 -o none
az webapp create -g "$GRUPO" -p "$PLAN" -n "$APP" --runtime "PYTHON:3.12" -o none
az webapp config set -g "$GRUPO" -n "$APP" --always-on true --web-sockets-enabled true --ftps-state Disabled \
  --http20-enabled true --min-tls-version 1.2 \
  --startup-file "python -m streamlit run app.py --server.port 8000 --server.address 0.0.0.0 --server.headless true --browser.gatherUsageStats false --client.toolbarMode minimal" -o none
az webapp update -g "$GRUPO" -n "$APP" --https-only true -o none
# La publicación desde GitHub usa el perfil de publicación (usuario y clave del sitio de implementación).
az resource update -g "$GRUPO" --namespace Microsoft.Web --resource-type basicPublishingCredentialsPolicies \
  --parent "sites/$APP" -n scm --set properties.allow=true -o none

echo "== 2. Claves de la app: las mismas que hoy están en Streamlit → Manage app → Settings → Secrets (las claves no se muestran)"
read -rp  "SUPABASE_URL: " SUPA_URL
read -rsp "SUPABASE_KEY: " SUPA_KEY; echo
read -rsp "APP_PASSWORD: " CLAVE_APP; echo
read -rsp "DEMO_PASSWORD (Enter si no hay): " CLAVE_DEMO; echo
AJUSTES=(SCM_DO_BUILD_DURING_DEPLOYMENT=true "SUPABASE_URL=$SUPA_URL" "SUPABASE_KEY=$SUPA_KEY" "APP_PASSWORD=$CLAVE_APP")
[ -n "$CLAVE_DEMO" ] && AJUSTES+=("DEMO_PASSWORD=$CLAVE_DEMO")
az webapp config appsettings set -g "$GRUPO" -n "$APP" --settings "${AJUSTES[@]}" -o none

echo "== 3. Almacenamiento de respaldos"
az storage account create -g "$GRUPO" -n "$ST" -l "$REGION" --sku Standard_LRS --kind StorageV2 \
  --min-tls-version TLS1_2 --allow-blob-public-access false -o none
CLAVE_ST="$(az storage account keys list -g "$GRUPO" -n "$ST" --query '[0].value' -o tsv)"
az storage container create --account-name "$ST" --account-key "$CLAVE_ST" -n respaldos -o none
cat > /tmp/ciclo_respaldos.json <<'JSON'
{"rules":[{"enabled":true,"name":"borrar-a-los-120-dias","type":"Lifecycle","definition":{"actions":{"baseBlob":{"delete":{"daysAfterModificationGreaterThan":120}}},"filters":{"blobTypes":["blockBlob"],"prefixMatch":["respaldos/"]}}}]}
JSON
az storage account management-policy create -g "$GRUPO" --account-name "$ST" --policy @/tmp/ciclo_respaldos.json -o none
rm -f /tmp/ciclo_respaldos.json
VENCE="$(date -u -d '+2 years' +%Y-%m-%dT%H:%MZ)"
SAS="$(az storage container generate-sas --account-name "$ST" --account-key "$CLAVE_ST" -n respaldos \
       --permissions cw --expiry "$VENCE" --https-only -o tsv)"
echo "https://$ST.blob.core.windows.net/respaldos?$SAS" > "$HOME/respaldo_sas_url.txt"
chmod 600 "$HOME/respaldo_sas_url.txt"

echo "== 4. Perfil de publicación para GitHub"
az webapp deployment list-publishing-profiles -g "$GRUPO" -n "$APP" --xml > "$HOME/perfil_publicacion.xml"
chmod 600 "$HOME/perfil_publicacion.xml"

cat <<FIN

Listo. La app queda en https://$APP.azurewebsites.net (hasta la primera publicación muestra la página de Azure).
En GitHub → evaluacion-funcional-pro → Settings → Secrets and variables → Actions:
  - Variables → New repository variable: AZURE_WEBAPP_NAME = $APP
  - Secrets → New repository secret:
      AZURE_WEBAPP_PUBLISH_PROFILE = todo el contenido de:   cat ~/perfil_publicacion.xml
      RESPALDO_SAS_URL             = la línea de:             cat ~/respaldo_sas_url.txt
      SUPABASE_URL y SUPABASE_KEY  = las mismas de arriba (para el aviso semanal que evita la pausa)
      SUPABASE_DB_URL              = Supabase → Connect → Session pooler (URI, con la clave de la base)
      RESPALDO_CLAVE               = una frase larga que guardes aparte: sin ella el respaldo no se puede abrir
Después borrá los dos archivos:  rm ~/perfil_publicacion.xml ~/respaldo_sas_url.txt
FIN
