# CODOMAX DIGITAL — MODULE 07 LEARNING NOTES
## Final AWS Cloud Deployment Project
**Project:** TaskFlow Cloud — Cloud-powered Task Management Platform  
**Scheduled dates:** 18/01/2027 – 20/01/2027  
**Student:** [Your Name] · **GitHub:** [Repository URL] · **Live website:** [Verified HTTPS URL]

> **Evidence integrity:** These notes explain the implementation and deployment procedure. A local run or passing automated test is not proof of AWS deployment. Complete cloud evidence sections only after deploying into an AWS account you control.

---

## Objective 1 — Build a real-world cloud-based application

TaskFlow Cloud is a responsive task management application. Users can register and sign in, create tasks, list their own tasks, retrieve one task, update task details and completion status, and delete tasks.

It has two clearly separated modes:
- **Local demo:** browser `localStorage`; no AWS resources or network backend required.
- **AWS cloud:** Amazon Cognito authentication, JWT-protected API Gateway, Python Lambda and DynamoDB persistence.

The frontend never claims local browser storage is DynamoDB. AWS mode is enabled only when the deployment script writes real CloudFormation outputs into `frontend/config.js`.

### Features
- Create, read, update and delete tasks.
- Priority, due date, completion status and description.
- Search, filters, sorting and task statistics.
- Email registration, verification and sign-in in AWS mode.
- Responsive desktop/mobile interface.
- Per-user data isolation using Cognito subject (`sub`) as the DynamoDB partition key.

### Run locally on Windows
Install Python 3.12+ and Node.js 20+. Open the repository root in VS Code:
```powershell
npm test
python -m pip install -r backend/requirements.txt
python -m unittest discover -s tests -p "test_*.py" -v
npm run serve
```
Open `http://localhost:8000`. Keep `frontend/config.js` at `mode: "local"`.

---

## Objective 2 — Use at least 3 AWS services

The architecture uses eight AWS services:

| Service | Responsibility |
|---|---|
| Amazon S3 | Private static asset origin |
| Amazon CloudFront | HTTPS content delivery |
| Amazon Cognito | User registration and identity tokens |
| Amazon API Gateway | HTTPS API entry and JWT authorization |
| AWS Lambda | Python serverless business logic |
| Amazon DynamoDB | NoSQL task database |
| AWS IAM | Least-privilege permissions |
| Amazon CloudWatch Logs | Lambda execution logs |

### How they communicate
1. The browser loads the static site through CloudFront.
2. The user signs up or signs in with Cognito.
3. Cognito returns an ID token to the browser.
4. The browser sends the token in `Authorization: Bearer`.
5. API Gateway validates token issuer and audience.
6. API Gateway invokes Lambda after successful authorization.
7. Lambda uses its execution role to access DynamoDB.
8. Lambda execution logs are delivered to CloudWatch Logs.

---

## Objective 3 — Deploy the application using AWS

### Prerequisites
- AWS account with billing access and permissions for the services in `template.yaml`.
- AWS CLI v2 configured with a deployment identity.
- AWS SAM CLI.
- Python 3.12+, Node.js 20+ and Docker (Docker is useful for local SAM invocation).

**Cost warning:** AWS usage is not guaranteed to be free. CloudFront, API Gateway, Cognito, DynamoDB, Lambda, S3 requests/storage, data transfer and CloudWatch logs can incur charges depending on region, account eligibility, usage and current pricing. Check the current AWS pricing pages and account Free Tier/Free Plan terms before deploying. Set a billing budget/alert first; an alert is not a hard spending cap.

### Validate and build
```powershell
sam validate --template-file template.yaml --lint
sam build --template-file template.yaml
```

### Deploy from Windows
After configuring AWS CLI and reviewing potential charges:
```powershell
aws sts get-caller-identity
.\scripts\deploy.ps1
```
The script deploys the SAM stack, reads actual CloudFormation outputs, restricts API CORS to the CloudFront website, writes real Cognito/API settings to `frontend/config.js`, uploads the frontend to a private S3 bucket and invalidates CloudFront.

Wait for CloudFront deployment to finish. Open the Website URL printed by the script. Register with a real email, confirm the Cognito verification code and test task CRUD.

### Verify deployment
```powershell
aws cloudformation describe-stacks --stack-name taskflow-cloud-module07 --query "Stacks[0].StackStatus" --output text
aws cloudformation describe-stack-events --stack-name taskflow-cloud-module07
aws logs tail "/aws/lambda/taskflow-cloud-module07-TaskApi" --since 15m
```
A successful stack status should be `CREATE_COMPLETE` or `UPDATE_COMPLETE`. Save actual outputs and screenshots.

### Clean up after evidence is saved
The S3 bucket contains uploaded website files. Empty it using the actual `SiteBucketName` output, then delete the stack:
```powershell
aws s3 rm s3://YOUR_REAL_BUCKET_NAME --recursive
aws cloudformation delete-stack --stack-name taskflow-cloud-module07
aws cloudformation wait stack-delete-complete --stack-name taskflow-cloud-module07
```
Do not clean up until you have saved evidence and no longer need the cloud environment. Check the billing console for any remaining resources.

---

## Objective 4 — Configure basic security and permissions

Security controls in the infrastructure:
- Cognito email-based sign-up and verification.
- API Gateway JWT authorizer checks issuer and audience.
- Lambda refuses requests without an authenticated Cognito `sub`.
- DynamoDB partition key is the Cognito subject, scoping every query to the signed-in user.
- Lambda IAM role receives table-scoped DynamoDB CRUD permissions, not administrator access.
- S3 blocks public ACLs and public bucket policies.
- CloudFront Origin Access Control is the intended read path to the S3 origin.
- S3 server-side encryption is enabled.
- API CORS is restricted to the CloudFront origin after deployment.
- CloudWatch log retention is 14 days.
- No AWS secret access keys are stored in frontend JavaScript or the repository.

Further production hardening: MFA, WAF, custom domain/TLS, alarms, backup/restore testing, security review and secrets rotation for future integrations.

### Security checks
- Confirm all four S3 Block Public Access settings are enabled.
- Verify Lambda's DynamoDB policy references only the TaskFlow table.
- Call an API route without a token and confirm it is rejected.
- Sign in as two users and verify they cannot see each other's tasks.
- Search the repository for accidental AWS access keys before pushing.

---

## Objective 5 — Create an AWS architecture diagram

See `architecture.mmd` and `architecture.svg`.

```mermaid
flowchart TD
  U[User Browser] --> CF[Amazon CloudFront HTTPS]
  CF --> S3[Private Amazon S3 bucket]
  U --> COG[Amazon Cognito]
  COG -->|ID token / JWT| API[Amazon API Gateway HTTP API]
  U -->|Bearer token + JSON| API
  API -->|JWT authorizer| L[AWS Lambda Python]
  L -->|User-scoped CRUD| D[(Amazon DynamoDB)]
  L --> CW[Amazon CloudWatch Logs]
  IAM[AWS IAM execution role] -. least privilege .-> L
```

---

## Objective 6 — Document the complete implementation

Repository map:
- `frontend/` — responsive web app and local/cloud configuration.
- `backend/app.py` — Lambda CRUD handler and validation.
- `template.yaml` — AWS SAM infrastructure as code.
- `events/` — sample API Gateway v2 Lambda events.
- `tests/` — backend and frontend automated tests.
- `scripts/deploy.ps1` — repeatable Windows deployment helper.
- `.github/workflows/` — CI checks and optional OIDC-based AWS deployment.
- `docs/` — architecture, notes, API and video instructions.

### API documentation

All AWS API routes require a valid Cognito ID token in `Authorization: Bearer <ID_TOKEN>`.

| Method | Route | Purpose | Success |
|---|---|---|---|
| GET | `/tasks` | List signed-in user's tasks | 200 |
| POST | `/tasks` | Create task | 201 |
| GET | `/tasks/{id}` | Retrieve one task | 200 |
| PUT | `/tasks/{id}` | Update allowed task fields | 200 |
| DELETE | `/tasks/{id}` | Delete task | 200 |

Allowed fields: `title` (required on create, max 120 characters), `description` (max 1000), `priority` (`low`, `medium`, `high`), `status` (`active`, `completed`), and `dueDate` (string). Invalid JSON, unsupported fields and invalid values return JSON 400. Missing records return 404. API Gateway handles missing/invalid JWT authorization before invoking Lambda.

### Automated tests
```powershell
npm test
python -m unittest discover -s tests -p "test_*.py" -v
```
The Python tests use a fake in-memory table for handler logic; they do not prove AWS deployment. GitHub Actions runs tests and SAM template validation.

---

## Objective 7 — Record a short project demonstration video

Suggested 2–3 minute plan:
1. **0:00–0:20** — Introduce yourself, Codomax Module 07 and TaskFlow Cloud.
2. **0:20–0:55** — Show dashboard, statistics, search, priority and due date.
3. **0:55–1:25** — Create, edit, complete and delete a task.
4. **1:25–1:55** — Explain S3/CloudFront, Cognito, API Gateway, Lambda, DynamoDB, IAM and CloudWatch.
5. **1:55–2:25** — Show actual AWS stack, API, Lambda, DynamoDB, Cognito, logs and live HTTPS URL.
6. **2:25–2:45** — Show GitHub repository, CI run and summarize learning.

Use the actual deployed website and AWS console for a cloud demonstration. If recording before AWS deployment, label it a local demonstration; do not describe it as an AWS deployment.

---

## Objective 8 — Final approval and certificate process

This objective depends on Codomax Digital review and approval; code cannot complete it automatically.

After submitting the GitHub repository, verified live website and LinkedIn post:
1. Submit deliverables through the internship dashboard.
2. Wait for the organization to review and approve the final task.
3. Only after approval, open the Certificate tab and follow dashboard instructions.
4. Review the ₹100 processing requirement shown by the organization before paying.
5. Download the certificate, then check the Letter of Recommendation section.

No approval, certificate or LOR is claimed before the organization issues it.

---

## Evidence checklist

| Evidence | Status |
|---|---|
| Local responsive application and CRUD | Capture after local test |
| Python backend automated tests | Capture actual terminal output |
| GitHub repository with source/docs | Capture after push |
| GitHub Actions CI success | Capture actual workflow run |
| SAM template validation | Capture actual command output |
| CloudFormation stack success | Pending real AWS deployment |
| Cognito sign-up/sign-in | Pending real AWS deployment |
| API Gateway authenticated CRUD | Pending real AWS deployment |
| DynamoDB user-scoped records | Pending real AWS deployment |
| S3 private bucket + CloudFront HTTPS | Pending real AWS deployment |
| IAM least-privilege role | Pending real AWS deployment |
| CloudWatch Lambda logs | Pending real AWS deployment |
| Architecture diagram | Included in repository |
| Demonstration video | Record after deployment |
| LinkedIn post | Publish after verifying links |

## Reflection

This project demonstrates how a browser application connects to managed cloud services, how authentication and authorization protect API routes, how Lambda runs business logic, how DynamoDB stores user-scoped records, how IAM limits permissions, and how CloudFront securely serves static assets from a private S3 origin. It also distinguishes local simulation from cloud deployment and uses automated checks and infrastructure as code for repeatable delivery.

**Student completion statement:** Replace this with your own reflection after personally running the tests, reviewing the implementation and completing the cloud deployment steps.
