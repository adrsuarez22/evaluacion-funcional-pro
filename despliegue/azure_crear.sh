#!/usr/bin/env bash
# Crea en Azure (suscripción «Velkis», región UE) todo lo que la app necesita para no dormirse, con Azure Container Apps
# (09/12/2026: la suscripción nueva tiene cupo 0 de App Service B1 y soporte cerró el pedido sin aprobarlo; Container Apps no
# usa ese cupo):
#   1. grupo de recursos, entorno de Container Apps y registro de imágenes (ACR Basic)
#   2. la app con 1 réplica siempre prendida (0,5 vCPU, 1 GB) y las claves como secretos (se escriben acá, no se muestran
#      ni quedan en el repo). Arranca con una imagen de ejemplo de Microsoft: la de la app la publica GitHub.
#   3. una cuenta de almacenamiento con el contenedor «respaldos» (se borran solos a los 120 días) y su enlace de escritura
#   4. la identidad para que GitHub publique sin claves guardadas (federada: solo la rama main de este repo, solo este grupo)
# La base sigue en Supabase (Irlanda). Se corre una vez, en Azure Cloud Shell (Bash); si algo falla se puede volver a correr
# (lo que ya existe se reusa):
#   bash despliegue/azure_crear.sh [nombre_app] [region] [suscripcion] [repo]
# Por defecto: evaluacion-funcional-velkis, northeurope (Irlanda, al lado de la base), Velkis, adrsuarez22/evaluacion-funcional-pro.
set -euo pipefail
APP="${1:-evaluacion-funcional-velkis}"
REGION="${2:-northeurope}"
SUSCRIPCION="${3:-Velkis}"
REPO="${4:-adrsuarez22/evaluacion-funcional-pro}"
GRUPO="rg-evaluacion-funcional"
ENTORNO="cae-evaluacion-funcional"
H="$(echo "$APP" | md5sum | cut -c1-8)"   # sufijo único y fijo para esta app
ST="stevalfunc$H"                          # almacenamiento (minúsculas y números)
ACR="acrevalfunc$H"                        # registro de imágenes

az account set --subscription "$SUSCRIPCION" || { echo "No existe la suscripción «$SUSCRIPCION»."; exit 1; }
SUB_ID="$(az account show --query id -o tsv)"; TENANT_ID="$(az account show --query tenantId -o tsv)"
echo "== Suscripción: $(az account show --query name -o tsv) · región $REGION · app $APP"
read -rp "¿Crear todo en la suscripción «$(az account show --query name -o tsv)»? (s/n) " OK; [ "$OK" = "s" ] || { echo "No se creó nada."; exit 1; }

echo "== 0. Preparar la suscripción (la primera vez tarda unos minutos)"
az extension add --name containerapp --upgrade -y --only-show-errors
for P in Microsoft.App Microsoft.OperationalInsights Microsoft.ContainerRegistry Microsoft.Storage; do
  az provider register -n "$P" --wait -o none
done

echo "== 1. Grupo, entorno y registro de imágenes"
az group show -n "$GRUPO" -o none 2>/dev/null || az group create -n "$GRUPO" -l "$REGION" -o none
az containerapp env show -g "$GRUPO" -n "$ENTORNO" -o none 2>/dev/null || \
  az containerapp env create -g "$GRUPO" -n "$ENTORNO" -l "$REGION" -o none
az acr show -g "$GRUPO" -n "$ACR" -o none 2>/dev/null || \
  az acr create -g "$GRUPO" -n "$ACR" -l "$REGION" --sku Basic --admin-enabled false -o none

echo "== 2. La app"
if az containerapp show -g "$GRUPO" -n "$APP" -o none 2>/dev/null; then
  echo "La app ya existe: no se tocan sus claves (para cambiarlas: Container App → Secretos)."
else
  echo "Claves de la app: las mismas que hoy están en Streamlit → Manage app → Settings → Secrets (no se muestran)"
  read -rp  "SUPABASE_URL: " SUPA_URL
  read -rsp "SUPABASE_KEY: " SUPA_KEY; echo
  read -rsp "APP_PASSWORD: " CLAVE_APP; echo
  read -rsp "DEMO_PASSWORD (Enter si no hay): " CLAVE_DEMO; echo
  SECRETOS=("supabase-url=$SUPA_URL" "supabase-key=$SUPA_KEY" "app-password=$CLAVE_APP")
  VARIABLES=(SUPABASE_URL=secretref:supabase-url SUPABASE_KEY=secretref:supabase-key APP_PASSWORD=secretref:app-password)
  if [ -n "$CLAVE_DEMO" ]; then SECRETOS+=("demo-password=$CLAVE_DEMO"); VARIABLES+=(DEMO_PASSWORD=secretref:demo-password); fi
  # Puerto 80: el de la imagen de ejemplo y el de la app (Dockerfile). WebSockets andan solos en Container Apps.
  az containerapp create -g "$GRUPO" -n "$APP" --environment "$ENTORNO" \
    --image mcr.microsoft.com/k8se/quickstart:latest --target-port 80 --ingress external \
    --min-replicas 1 --max-replicas 1 --cpu 0.5 --memory 1.0Gi --system-assigned \
    --secrets "${SECRETOS[@]}" --env-vars "${VARIABLES[@]}" -o none
  unset SUPA_KEY CLAVE_APP CLAVE_DEMO SECRETOS
fi
# La app baja su imagen del registro con su propia identidad (sin usuario ni clave).
ACR_ID="$(az acr show -g "$GRUPO" -n "$ACR" --query id -o tsv)"
PRINCIPAL="$(az containerapp show -g "$GRUPO" -n "$APP" --query identity.principalId -o tsv)"
az role assignment create --assignee-object-id "$PRINCIPAL" --assignee-principal-type ServicePrincipal \
  --role AcrPull --scope "$ACR_ID" -o none 2>/dev/null || echo "(AcrPull ya estaba)"
az containerapp registry set -g "$GRUPO" -n "$APP" --server "$ACR.azurecr.io" --identity system -o none
URL="https://$(az containerapp show -g "$GRUPO" -n "$APP" --query properties.configuration.ingress.fqdn -o tsv)"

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
unset CLAVE_ST SAS

echo "== 4. Identidad de GitHub (sin claves: Azure confía en GitHub solo para la rama main de $REPO)"
NOMBRE_ID="github-$APP"
CLIENT_ID="$(az ad app list --display-name "$NOMBRE_ID" --query '[0].appId' -o tsv)"
[ -n "$CLIENT_ID" ] || CLIENT_ID="$(az ad app create --display-name "$NOMBRE_ID" --query appId -o tsv)"
az ad sp show --id "$CLIENT_ID" -o none 2>/dev/null || az ad sp create --id "$CLIENT_ID" -o none
SP_ID="$(az ad sp show --id "$CLIENT_ID" --query id -o tsv)"
az role assignment create --assignee-object-id "$SP_ID" --assignee-principal-type ServicePrincipal --role Contributor \
  --scope "$(az group show -n "$GRUPO" --query id -o tsv)" -o none 2>/dev/null || echo "(el permiso sobre el grupo ya estaba)"
az ad app federated-credential create --id "$CLIENT_ID" --parameters "{\"name\":\"github-main\",\"issuer\":\"https://token.actions.githubusercontent.com\",\"subject\":\"repo:$REPO:ref:refs/heads/main\",\"audiences\":[\"api://AzureADTokenExchange\"]}" \
  -o none 2>/dev/null || echo "(la confianza con GitHub ya estaba)"

cat <<FIN

Listo. La app queda en $URL (hasta la primera publicación muestra la página de ejemplo de Azure).
En GitHub → $REPO → Settings → Secrets and variables → Actions:
  - Variables → New repository variable (no son secretos):
      AZURE_CONTAINERAPP_NAME = $APP
      AZURE_GRUPO             = $GRUPO
      AZURE_ACR               = $ACR
      AZURE_CLIENT_ID         = $CLIENT_ID
      AZURE_TENANT_ID         = $TENANT_ID
      AZURE_SUBSCRIPTION_ID   = $SUB_ID
  - Secrets → New repository secret:
      RESPALDO_SAS_URL             = la línea de:             cat ~/respaldo_sas_url.txt
      SUPABASE_URL y SUPABASE_KEY  = las mismas de arriba (para el aviso semanal que evita la pausa)
      SUPABASE_DB_URL              = Supabase → Connect → Session pooler (URI, con la clave de la base)
      RESPALDO_CLAVE               = una frase larga que guardes aparte: sin ella el respaldo no se puede abrir
Después borrá el archivo:  rm ~/respaldo_sas_url.txt
Y en GitHub → Actions → «Publicar en Azure» → Run workflow (la primera publicación tarda unos 5 minutos).
FIN
