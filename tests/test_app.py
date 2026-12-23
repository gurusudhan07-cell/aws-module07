import json, sys, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import app

class FakeTable:
    def __init__(self): self.items={}
    def query(self, **kwargs):
        return {"Items":[v.copy() for (u,_),v in self.items.items() if u=="user-1"]}
    def put_item(self, Item): self.items[(Item["userId"],Item["taskId"])]=Item.copy()
    def get_item(self, Key):
        item=self.items.get((Key["userId"],Key["taskId"]))
        return {"Item":item.copy()} if item else {}
    def delete_item(self, Key): self.items.pop((Key["userId"],Key["taskId"]),None)

def event(method,path,body=None,task_id=None,authenticated=True):
    ctx={"http":{"method":method,"path":path}}
    if authenticated: ctx["authorizer"]={"jwt":{"claims":{"sub":"user-1"}}}
    result={"requestContext":ctx,"rawPath":path,"pathParameters":{}}
    if task_id: result["pathParameters"]["id"]=task_id
    if body is not None: result["body"]=json.dumps(body)
    return result

class ApiTests(unittest.TestCase):
    def setUp(self): self.db=FakeTable();self.p=patch.object(app,"table",self.db);self.p.start()
    def tearDown(self): self.p.stop()
    def body(self,r): return json.loads(r["body"])
    def test_authentication_required(self):
        self.assertEqual(app.lambda_handler(event("GET","/tasks",authenticated=False),None)["statusCode"],401)
    def test_create_and_list(self):
        r=app.lambda_handler(event("POST","/tasks",{"title":"Build demo","priority":"high"}),None)
        self.assertEqual(r["statusCode"],201)
        task=self.body(r)["task"]
        listed=app.lambda_handler(event("GET","/tasks"),None)
        self.assertEqual(self.body(listed)["tasks"][0]["taskId"],task["taskId"])
    def test_get_one(self):
        self.db.put_item(Item={"userId":"user-1","taskId":"t1","title":"Read"})
        r=app.lambda_handler(event("GET","/tasks/t1",task_id="t1"),None)
        self.assertEqual(self.body(r)["task"]["title"],"Read")
    def test_update(self):
        self.db.put_item(Item={"userId":"user-1","taskId":"t1","title":"Draft","status":"active"})
        r=app.lambda_handler(event("PUT","/tasks/t1",{"status":"completed"},"t1"),None)
        self.assertEqual(self.body(r)["task"]["status"],"completed")
    def test_delete(self):
        self.db.put_item(Item={"userId":"user-1","taskId":"t1","title":"Delete"})
        r=app.lambda_handler(event("DELETE","/tasks/t1",task_id="t1"),None)
        self.assertEqual(r["statusCode"],200);self.assertEqual(len(self.db.items),0)
    def test_validation(self):
        a=app.lambda_handler(event("POST","/tasks",{"title":" "}),None)
        b=app.lambda_handler(event("POST","/tasks",{"title":"valid","isAdmin":True}),None)
        self.assertEqual(a["statusCode"],400);self.assertEqual(b["statusCode"],400)

if __name__=="__main__": unittest.main()
