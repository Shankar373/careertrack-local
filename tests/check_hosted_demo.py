"""Run on an isolated temporary PostgreSQL database with DEMO_LOCAL_TEST=true."""
from fastapi.testclient import TestClient
from main import app

a,b=TestClient(app),TestClient(app)
assert a.get('/api/health').status_code==200
assert a.get('/api/applications').status_code==401
assert a.post('/api/demo/start').status_code==201
assert b.post('/api/demo/start').status_code==201
assert a.get('/api/demo/session').json()=={'active':True}
assert len(a.get('/api/applications').json())==1
entry={"company":"Sample Studio","role":"QA Trainee","status":"Applied","notes":"Prepare interview","applied_on":None}
r=a.post('/api/applications',json=entry)
assert r.status_code==201,r.text
id=r.json()['id']
assert a.post('/api/applications',json=entry).status_code==409
assert a.post('/api/applications',json={**entry,'company':'Not a fictional option'}).status_code==400
assert a.post('/api/applications',json={**entry,'notes':'Not an approved option'}).status_code==400
assert b.put(f'/api/applications/{id}',json=entry).status_code==404
assert b.delete(f'/api/applications/{id}').status_code==404
assert a.put(f'/api/applications/{id}',json={**entry,'status':'Interview'}).status_code==200
assert a.get('/api/applications?status=Interview&q=sample').json()[0]['id']==id
assert a.get('/api/applications?q=%25').json()==[]
assert a.get('/api/summary').json()['Interview']==1
assert b.get('/api/summary').json()['Interview']==0
# New client using the same opaque cookie verifies real DB persistence.
c=TestClient(app)
c.cookies.update(a.cookies)
assert c.get('/api/applications?status=Interview').json()[0]['id']==id
assert a.delete(f'/api/applications/{id}').status_code==204
assert a.post('/api/demo/end').status_code==204
assert c.get('/api/applications').status_code==401
print('PASS actual PostgreSQL demo: real persistence, scoped CRUD, synthetic allowlist, literal filters, summaries, duplicates and session cleanup.')
