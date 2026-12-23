# Photo Restoration

Upload a faded, scratched photo and get a cleaner one back in seconds.

**Live site: https://restore.tmalikov.com**

![The same photo before and after](docs/before-after.jpg)

## What is here

- **The website** (`web/`): Next.js on Vercel, with one Python function that repairs the photo using OpenCV. Photos are never stored.
- **The full system** (`services/`): the same restorer as a complete service designed for AWS, with accounts, a job queue, emails, archiving and Premium. It runs locally in Docker and has not been deployed to AWS.

The restorer fixes light scratches, dust, grain and faded colour. It does not rebuild missing faces or large tears.

## How the full system works

![Architecture](docs/architecture/diagram.svg)

1. The user signs in and uploads a photo straight to S3.
2. The job waits in a queue until a worker is free.
3. The worker repairs the photo and saves it.
4. The user gets an email with a link.
5. Free users' photos later move to cold storage, and come back after an upgrade.

| Service | What it does |
|---|---|
| `restoration` | uploads, jobs and the worker |
| `identity` | sign-in and user roles |
| `billing` | Premium subscriptions with Stripe |
| `notification` | emails |
| `data_lifecycle` | archiving and bringing photos back |

The reasons behind the design are in [docs/architecture](docs/architecture/README.md).

## Run it

The full system, with no AWS account needed:

```
docker compose up --build
```

Then open http://localhost:8001/app. More in [docker/README.md](docker/README.md).

The website:

```
cd web
npm install
pip install -r requirements.txt
python api/restore.py      # the restorer
npm run dev                # in a second terminal, then open http://localhost:3000
```

The tests:

```
pip install -e ".[dev,restorer]"
pytest
```

## Built with

Python, FastAPI, OpenCV, Next.js, Docker, Terraform, Postgres, and for AWS: S3, SQS, SNS, DynamoDB, RDS, ECS Fargate, Lambda, EventBridge and SES. The Terraform files are in [infra](infra/README.md).

Example photo: [Jack Whinery and his family](https://www.loc.gov/item/2017877757/), Library of Congress, with damage added for the demo.
