DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
set -a
source .env
set +a

export TOKEN=$(curl -X POST "https://auth.opensky-network.org/auth/realms/opensky-network/protocol/openid-connect/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=client_credentials" \
  -d "client_id=$CLIENT_ID" \
  -d "client_secret=$CLIENT_SECRET" | jq -r .access_token)

if [ -z "$TOKEN" ] || [ "$TOKEN" = "null" ]; then
  exit 1
else

  sed -i '/^TOKEN=/d' .env
  echo "TOKEN=$TOKEN" >>.env
  exit 0
fi
