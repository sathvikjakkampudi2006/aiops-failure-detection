import json
import os
import subprocess
import urllib.request

vault_addr = os.environ.get(
    "VAULT_ADDR",
    "http://127.0.0.1:8200"
)

vault_token = os.environ["VAULT_TOKEN"]

request = urllib.request.Request(
    f"{vault_addr}/v1/secret/data/aiops/dockerhub",
    headers={"X-Vault-Token": vault_token}
)

with urllib.request.urlopen(request, timeout=10) as response:
    secret = json.load(response)["data"]["data"]

username = secret["username"]
token = secret["token"]

if not username or not token:
    raise RuntimeError("Docker Hub credentials are empty")

print("Docker Hub credentials retrieved from Vault successfully")

subprocess.run(
    [
        "docker",
        "login",
        "--username",
        username,
        "--password-stdin"
    ],
    input=token,
    text=True,
    check=True
)

print("Docker Hub authentication successful")
