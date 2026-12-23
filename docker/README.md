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
| Local sign-in page and helpers | http://localhost:8008 |
| Postgres | localhost:5432 (`photo_admin` / `devpassword`, db `photo_accounts`) |
| LocalStack | http://localhost:4566 |

Restoration worker has no HTTP surface — it polls the job-requests queue. It runs
`docker/restorer/restore.py` on each photo.

## Try it

1. Open http://localhost:8001/app and sign in. The local sign-in page accepts any name and email.
2. Choose a photo and compare the result.
3. After 3 minutes the result moves to cold storage. Start the stack with
   `ARCHIVE_DELAY_SECONDS=20` set to see it sooner.
4. Upgrade yourself to Premium and the photo comes back. There is no checkout page, so
   send the event Billing would send, with the ID that starts your upload's S3 key:

```
docker compose exec localstack awslocal s3 ls s3://photo-inputs --recursive
docker compose exec localstack awslocal sns publish --topic-arn arn:aws:sns:us-east-1:000000000000:photo-subscription-activated --message '{"user_id":"YOUR-ID"}'
```

Emails aren't delivered; read them at http://localhost:4566/_aws/ses.

## What's different from AWS

- `docker/local_cloud` stands in for the sign-in provider, fires due schedules and runs the restore Lambda's handler.
- LocalStack finishes Glacier retrievals at once. On AWS they take minutes to hours.
- SNS signature checks are off, because LocalStack doesn't have AWS's certificate.
- **Stripe** has no local stand-in, so `/billing/subscribe` fails with the placeholder key.

## Tear down

```
docker compose down -v
```

`-v` also drops the Postgres volume and LocalStack's state.
