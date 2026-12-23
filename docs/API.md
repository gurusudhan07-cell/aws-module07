# TaskFlow Cloud API

Base URL: `ApiUrl` CloudFormation output. All routes require a Cognito ID token in `Authorization: Bearer <token>`.

| Method | Route | Purpose |
|---|---|---|
| GET | `/tasks` | List signed-in user's tasks |
| POST | `/tasks` | Create task |
| GET | `/tasks/{id}` | Retrieve one task |
| PUT | `/tasks/{id}` | Partially update task |
| DELETE | `/tasks/{id}` | Delete task |

Create body example:
```json
{"title":"Prepare deployment demo","description":"Record walkthrough","priority":"high","status":"active","dueDate":"2027-01-20"}
```
Allowed priorities: `low`, `medium`, `high`. Allowed statuses: `active`, `completed`. Title length 1–120; description maximum 1000 characters. Each DynamoDB item uses `userId` (Cognito `sub`) and `taskId` as its composite primary key. Clients cannot select another user's partition.
