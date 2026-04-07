# Nometria Python SDK

Deploy and manage apps from Python. Zero dependencies.

## Install

```bash
pip install nometria
```

## Quick Start

```python
from nometria import NometriaClient

client = NometriaClient("nometria_sk_...")

# List apps
apps = client.list_apps()

# Deploy (resync running app)
client.deploy(app_id="my-app")

# Check status
status = client.status(app_id="my-app")

# Roll back
client.rollback(deployment_id="dep_abc123", app_id="my-app")

# Environment variables
client.env_set("my-app", {"DATABASE_URL": "postgres://..."})
keys = client.env_list("my-app")

# Security scan
scan = client.scan(app_id="my-app")
print(f"Security: {scan['securityScore']}/100")
```

## Environment

Set `NOMETRIA_API_KEY` to skip passing the key:

```bash
export NOMETRIA_API_KEY=nometria_sk_...
```

## For AI Agents

Works with LangChain, CrewAI, AutoGen, and any Python-based agent framework:

```python
from nometria import NometriaClient

client = NometriaClient()  # reads from NOMETRIA_API_KEY env var
client.deploy("my-app")
```

## Docs

https://docs.nometria.com
