#!/usr/bin/env bash

set -euo pipefail
umask 077

cd "$(dirname "${BASH_SOURCE[0]}")"

CONTAINER="aiops-vault"
VAULT_IMAGE="hashicorp/vault:1.19.0"

vault_admin() {
    docker exec -i \
        -e VAULT_TOKEN="$(cat .vault-token)" \
        "$CONTAINER" vault "$@"
}

issue_token() {
    local temporary_token

    temporary_token="$(mktemp .jenkins-token.XXXXXX)"

    if vault_admin token create \
        -policy=aiops-jenkins \
        -no-default-policy \
        -ttl=24h \
        -field=token > "$temporary_token"; then

        mv "$temporary_token" .jenkins-vault-token
        chmod 600 .jenkins-vault-token
    else
        rm -f "$temporary_token"
        return 1
    fi

    echo "Restricted Jenkins token saved securely."
    echo "Update Jenkins credential: aiops-vault-token"
}

case "${1:-}" in

    init)
        if docker container inspect "$CONTAINER" >/dev/null 2>&1; then
            echo "Vault container already exists. No changes made."
            exit 1
        fi

        read -rp "Docker Hub username: " DOCKERHUB_USERNAME
        read -rsp "Docker Hub access token: " DOCKERHUB_TOKEN
        echo

        test -n "$DOCKERHUB_USERNAME"
        test -n "$DOCKERHUB_TOKEN"

        openssl rand -hex 32 > .vault-token

        docker run -d \
            --name "$CONTAINER" \
            --cap-add=IPC_LOCK \
            -p 127.0.0.1:8200:8200 \
            -e VAULT_DEV_ROOT_TOKEN_ID="$(cat .vault-token)" \
            -e VAULT_DEV_LISTEN_ADDRESS="0.0.0.0:8200" \
            -e VAULT_ADDR="http://127.0.0.1:8200" \
            --memory=256m \
            "$VAULT_IMAGE"

        for i in $(seq 1 30); do
            if vault_admin status >/dev/null 2>&1; then
                break
            fi
            sleep 1
        done

        vault_admin status >/dev/null

        printf '%s' "$DOCKERHUB_TOKEN" | \
            vault_admin kv put secret/aiops/dockerhub \
            username="$DOCKERHUB_USERNAME" token=-

        unset DOCKERHUB_TOKEN

        vault_admin policy write aiops-jenkins \
            - < jenkins-policy.hcl

        issue_token

        echo "Vault initialization completed."
        ;;

    renew)
        test -s .vault-token
        vault_admin status >/dev/null

        vault_admin policy write aiops-jenkins \
            - < jenkins-policy.hcl

        issue_token
        ;;

    status)
        vault_admin status

        vault_admin token capabilities \
            "$(cat .jenkins-vault-token)" \
            secret/data/aiops/dockerhub

        vault_admin token capabilities \
            "$(cat .jenkins-vault-token)" \
            secret/data/other-project
        ;;

    *)
        echo "Usage: $0 {init|renew|status}"
        exit 1
        ;;
esac
