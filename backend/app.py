"""TaskFlow Cloud API — authenticated API Gateway HTTP API v2 Lambda handler."""
import json
import os
import uuid
from datetime import datetime, timezone

import boto3
from boto3.dynamodb.conditions import Key

table = boto3.resource(
    "dynamodb",
    region_name=os.environ.get(
        "AWS_REGION",
        os.environ.get("AWS_DEFAULT_REGION", "ap-south-1")
    )
).Table(
    os.environ.get("TABLE_NAME", "TaskFlowTasks")
)
FIELDS = {"title", "description", "priority", "status", "dueDate"}


def response(status, data):
    return {"statusCode": status, "headers": {"content-type": "application/json; charset=utf-8"}, "body": json.dumps(data, default=str)}


def parse_body(event):
    try:
        raw = event.get("body")
        return raw if isinstance(raw, dict) else json.loads(raw or "{}")
    except (TypeError, json.JSONDecodeError):
        raise ValueError("Request body must be valid JSON.")


def validate(data, partial=False):
    if not isinstance(data, dict):
        raise ValueError("Request body must be a JSON object.")
    unknown = set(data) - FIELDS
    if unknown:
        raise ValueError("Unsupported field(s): " + ", ".join(sorted(unknown)))
    if not partial or "title" in data:
        if not isinstance(data.get("title"), str) or not data["title"].strip():
            raise ValueError("Title is required.")
        if len(data["title"].strip()) > 120:
            raise ValueError("Title must be 120 characters or fewer.")
    if "description" in data and (not isinstance(data["description"], str) or len(data["description"]) > 1000):
        raise ValueError("Description must be a string of 1000 characters or fewer.")
    if "priority" in data and data["priority"] not in {"low", "medium", "high"}:
        raise ValueError("Priority must be low, medium, or high.")
    if "status" in data and data["status"] not in {"active", "completed"}:
        raise ValueError("Status must be active or completed.")
    if "dueDate" in data and not isinstance(data["dueDate"], str):
        raise ValueError("dueDate must be a string.")
    return data


def lambda_handler(event, context):
    claims = event.get("requestContext", {}).get("authorizer", {}).get("jwt", {}).get("claims", {})
    user_id = claims.get("sub")
    if not user_id:
        return response(401, {"message": "Authentication required."})
    http = event.get("requestContext", {}).get("http", {})
    method = http.get("method", event.get("httpMethod", "GET")).upper()
    path = event.get("rawPath", event.get("path", "/tasks")).rstrip("/") or "/"
    task_id = event.get("pathParameters", {}).get("id")
    try:
        if method == "GET" and path == "/tasks":
            result = table.query(KeyConditionExpression=Key("userId").eq(user_id))
            items = result.get("Items", [])
            while result.get("LastEvaluatedKey"):
                result = table.query(KeyConditionExpression=Key("userId").eq(user_id), ExclusiveStartKey=result["LastEvaluatedKey"])
                items.extend(result.get("Items", []))
            items.sort(key=lambda x: x.get("createdAt", ""), reverse=True)
            return response(200, {"tasks": items})
        if method == "POST" and path == "/tasks":
            data = validate(parse_body(event)); now = datetime.now(timezone.utc).isoformat()
            item = {"userId": user_id, "taskId": str(uuid.uuid4()), "title": data["title"].strip(),
                    "description": data.get("description", ""), "priority": data.get("priority", "medium"),
                    "status": data.get("status", "active"), "dueDate": data.get("dueDate", ""),
                    "createdAt": now, "updatedAt": now}
            table.put_item(Item=item)
            return response(201, {"task": item})
        if task_id and method == "GET":
            item = table.get_item(Key={"userId": user_id, "taskId": task_id}).get("Item")
            return response(200, {"task": item}) if item else response(404, {"message": "Task not found."})
        if task_id and method == "PUT":
            data = validate(parse_body(event), partial=True)
            if not data:
                return response(400, {"message": "Provide at least one field to update."})
            item = table.get_item(Key={"userId": user_id, "taskId": task_id}).get("Item")
            if not item:
                return response(404, {"message": "Task not found."})
            item.update(data); item["updatedAt"] = datetime.now(timezone.utc).isoformat()
            if "title" in data: item["title"] = data["title"].strip()
            table.put_item(Item=item)
            return response(200, {"task": item})
        if task_id and method == "DELETE":
            item = table.get_item(Key={"userId": user_id, "taskId": task_id}).get("Item")
            if not item:
                return response(404, {"message": "Task not found."})
            table.delete_item(Key={"userId": user_id, "taskId": task_id})
            return response(200, {"message": "Task deleted."})
        return response(404, {"message": "Route not found."})
    except ValueError as exc:
        return response(400, {"message": str(exc)})
