# TaskFlow Cloud — Final AWS Cloud Deployment Project

A polished task management application for **Codomax Digital Internship — Module 07**. It includes a working local demo and an AWS deployment configuration using Amazon Cognito, API Gateway, Lambda (Python), DynamoDB, S3, CloudFront, IAM and CloudWatch.

> **Deployment honesty:** The repository is AWS-ready. It is not an AWS deployment until the SAM stack is deployed into your own AWS account and the CloudFormation stack and live HTTPS URL are verified. Local mode uses browser `localStorage`, not DynamoDB.

## Features
- Create, read, update and delete tasks.
- Priority, status, due date, search, filters and statistics.
- Responsive professional dashboard.
- Local demo mode requiring no AWS account.
- AWS mode with Cognito sign-up, email verification and sign-in.
- API Gateway HTTP API with JWT authorizer.
- Python Lambda backend and DynamoDB persistence.
- Private S3 origin + CloudFront Origin Access Control.
- IAM-scoped DynamoDB permissions and CloudWatch logs.
- AWS SAM infrastructure as code.
- Automated tests and GitHub Actions CI.

## Architecture
```mermaid
flowchart TD
 U[Browser] --> CF[CloudFront HTTPS]
 CF --> S3[Private S3 bucket]
 U --> COG[Cognito sign-in]
 COG -->|ID token| U
 U -->|Bearer JWT| API[API Gateway HTTP API]
 API --> L[Python Lambda]
 L --> D[(DynamoDB)]
 L --> CW[CloudWatch Logs]
 IAM[IAM least privilege] -.-> L
```
See `docs/architecture.svg` for the visual diagram.

## Project structure
```text
taskflow-cloud-module07/
├── backend/app.py
├── backend/requirements.txt
├── frontend/
├── events/
├── tests/
├── docs/
├── scripts/deploy.ps1
├── .github/workflows/
├── template.yaml
├── package.json
└── README.md
```

## Run locally (Windows)
Requirements: Python 3.12+ and Node.js 20+.
```powershell
npm test
python -m pip install -r backend/requirements.txt
python -m unittest discover -s tests -p "test_*.py" -v
npm run serve
```
Open `http://localhost:8000`. `frontend/config.js` defaults to `mode: "local"`. All CRUD operations use browser localStorage. This is a local demonstration, not AWS.

## Deploy to AWS (optional; may incur charges)
Requirements: AWS account, AWS CLI v2, AWS SAM CLI, Python 3.12+, Node.js 20+ and a deployment identity with the required permissions.

1. Review current AWS pricing and your account's Free Tier/Free Plan eligibility. This project is not guaranteed to be free. Set a billing budget/alert first; an alert is not a spending cap.
2. Configure AWS credentials and verify:
   ```powershell
   aws sts get-caller-identity
   ```
3. From repository root:
   ```powershell
   sam validate --template-file template.yaml --lint
   .\scripts\deploy.ps1
   ```
4. Wait for CloudFront deployment. Open the Website URL printed by the script.
5. Register with a real email, confirm Cognito verification code and test task CRUD.
6. Verify CloudFormation stack, API requests, DynamoDB records and CloudWatch logs.

The deployment script writes real stack outputs into `frontend/config.js`, uploads the frontend to private S3 and invalidates CloudFront. Never store AWS secret access keys in frontend code or GitHub.

### Delete AWS resources after your demonstration
Save evidence first. Empty the frontend S3 bucket using the actual `SiteBucketName` output, then delete the stack:
```powershell
aws s3 rm s3://YOUR_REAL_BUCKET_NAME --recursive
aws cloudformation delete-stack --stack-name taskflow-cloud-module07
aws cloudformation wait stack-delete-complete --stack-name taskflow-cloud-module07
```
Check the AWS console for remaining resources and charges.

## API
All AWS API requests require `Authorization: Bearer <Cognito ID token>`.

| Method | Route | Description |
|---|---|---|
| GET | `/tasks` | List signed-in user's tasks |
| POST | `/tasks` | Create a task |
| GET | `/tasks/{id}` | Get one task |
| PUT | `/tasks/{id}` | Update a task |
| DELETE | `/tasks/{id}` | Delete a task |

See `docs/API.md`.

## Security
- Cognito issues user identity tokens.
- API Gateway validates JWT issuer and audience.
- Lambda scopes DynamoDB operations to authenticated Cognito `sub`.
- IAM grants table-scoped CRUD access to Lambda.
- S3 blocks public access; CloudFront OAC reads the origin.
- S3 server-side encryption is enabled.
- CORS is narrowed to the CloudFront site after deployment.
- CloudWatch log retention is 14 days.
- No AWS secret keys in frontend code.

## GitHub Actions
- `ci.yml` runs Python tests, Node tests and SAM template validation on pushes and pull requests.
- `deploy.yml` is an optional OIDC deployment workflow. Configure `AWS_ROLE_ARN` as a GitHub Actions secret and `AWS_REGION` plus `AWS_DEPLOY_ENABLED=true` as repository variables after creating a narrowly scoped GitHub OIDC IAM role. Deployment is disabled unless explicitly enabled.

## Learning notes and evidence
- `docs/LEARNING_NOTES.md` — covers all eight internship objectives.
- `docs/architecture.svg` — architecture visual.
- `docs/VIDEO_SCRIPT.md` — 2–3 minute demonstration guide.
- `docs/API.md` — API reference.
- `LINKEDIN_POST.md` — professional post draft.

Capture real evidence: local tests, GitHub repository, successful CI, SAM validation, CloudFormation stack, Cognito, API Gateway, Lambda, DynamoDB, IAM, S3/CloudFront and CloudWatch. Do not label local tests as proof of cloud deployment.

## Internship deliverables
1. GitHub repository: publish this project.
2. Live website: use CloudFront HTTPS output after AWS deployment. GitHub Pages can host a local-demo-only frontend, but that does not prove the AWS backend deployment objective.
3. LinkedIn post: publish after replacing placeholders and verifying repository and website URLs.

## License
MIT. See `LICENSE`.
