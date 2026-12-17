# FastAPI + PostgreSQL API with Kubernetes Health Checks

A small containerized FastAPI service backed by PostgreSQL, designed to demonstrate the difference between **liveness** and **readiness** probes in Kubernetes.

## Features

- `GET /health` — process/liveness check; does not depend on PostgreSQL.
- `GET /ready` — readiness check; executes a lightweight database query.
- `GET /items` — returns inventory items from PostgreSQL.
- `POST /items` — creates an inventory item.
- Docker Compose for local development.
- Kubernetes Deployment and Service manifests with HTTP probes.

## Architecture

```text
Client
  |
  v
Kubernetes Service
  |
  v
FastAPI Pod --------> PostgreSQL
  |                      |
  +-- /health            +-- items table
  +-- /ready
  +-- /items
```

## Run locally with Docker Compose

Requirements: Docker Engine and the Docker Compose plugin.

```bash
docker compose up --build -d
docker compose ps
```

The database is initialized with sample records on the first start of its data volume.

Try the endpoints:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/ready
curl http://localhost:8000/items
```

Create an item:

```bash
curl -X POST http://localhost:8000/items \
  -H "Content-Type: application/json" \
  -d '{"name":"Monitor","description":"27-inch display","price":249.99,"quantity":5}'
```

Interactive API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

Stop the stack:

```bash
docker compose down
```

To also delete the PostgreSQL volume and its data (destructive):

```bash
docker compose down -v
```

## Kubernetes

The manifests are in `k8s/`.

1. Build and publish the image to a registry your cluster can access.
2. Update the image in `k8s/deployment.yaml`.
3. Create a Secret containing the database connection string:

```bash
kubectl create namespace ecommerce
kubectl -n ecommerce create secret generic api-secrets \
  --from-literal=database-url='postgresql://app:CHANGE_ME@postgres-host:5432/appdb'
```

4. Apply the manifests:

```bash
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl -n ecommerce get pods
kubectl -n ecommerce describe deployment fastapi-api
```

The example expects PostgreSQL to be reachable at the host you place in the Secret. It intentionally does not deploy a database into Kubernetes; use a managed PostgreSQL service or deploy one separately for a lab.

### Why two probes?

| Endpoint | Checks | When it fails |
|---|---|---|
| `/health` (liveness) | FastAPI process responds | Kubelet restarts the container after the configured failure threshold |
| `/ready` (readiness) | PostgreSQL accepts a simple query | Pod is removed from Service endpoints until it becomes ready |

If PostgreSQL becomes unavailable, `/health` can still return HTTP 200 while `/ready` returns HTTP 503. A readiness failure alone does **not** restart the container.

## Configuration

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `PORT` | HTTP listen port (default: `8000`) |

Example connection string:

```text
postgresql://app:app_password@db:5432/appdb
```

## Project layout

```text
.
├── app/
│   └── main.py
├── k8s/
│   ├── deployment.yaml
│   └── service.yaml
├── .dockerignore
├── Dockerfile
├── docker-compose.yml
├── init.sql
└── requirements.txt
```

## Important notes

- `init.sql` is run by the official PostgreSQL image only when the data directory is first initialized. Existing volumes are not reinitialized.
- Change the sample credentials before using this outside a local lab.
- For production, add connection pooling, schema migrations, structured logging, resource requests/limits, and a managed secret workflow.
