# Running photo restoration locally with Docker

```
docker compose up --build
```

Runs all 8 deployables plus Postgres (stands in for RDS) and LocalStack (stands
in for S3/DynamoDB/SNS/SQS/SES). No AWS account needed. First build takes a
few minutes; `docker/localstack-init.sh` auto-provisions buckets/tables/topics
and the SNS→HTTP webhook subscriptions once LocalStack is healthy.

## Services

| Service | URL |
|---|---|
| Web page | http://localhost:8001/app |
| Restoration API | http://localhost:8001 |
| Identity API | http://localhost:8002 |
| Identity webhook | http://localhost:8003 |
| Billing API | http://localhost:8004 |
| Archive webhook | http://localhost:8005 |
| Thaw webhook | http://localhost:8006 |
| Notification webhook | http://localhost:8007 |
| Postgres | localhost:5432 (`photo_admin` / `devpassword`, db `photo_accounts`) |
| LocalStack | http://localhost:4566 |

Restoration worker has no HTTP surface — it polls the job-requests queue. It runs
`docker/restorer/restore.py` on each photo.

## Known limitations

- **Glacier / EventBridge Scheduler** — LocalStack Pro-only; archive/thaw/restore calls fail at runtime.
- **Globus login / Stripe checkout** — real third-party services, no local emulator; calls fail against the placeholder credentials.
- **Emails** — sent only to users with an Identity profile, which needs Globus login, so the demo user gets none.

## Try it

Open http://localhost:8001/app, choose a photo and wait a few seconds. Follow
the job through the system with:

```
docker compose logs -f restoration-api restoration-worker notification-webhook
```

## Tear down

```
docker compose down -v
```

`-v` also drops the Postgres volume and LocalStack's state.
