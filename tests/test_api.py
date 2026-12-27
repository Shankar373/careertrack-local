from datetime import date, timedelta
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from app import create_app

class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.path = str(Path(self.temp.name)/'test.sqlite')
        self.client = TestClient(create_app(self.path))
        self.sample = {'company':'Example Labs','role':'Junior Developer','status':'Saved'}
    def tearDown(self):
        self.client.close()
        self.temp.cleanup()
    def create(self):
        response = self.client.post('/api/applications', json=self.sample)
        self.assertEqual(response.status_code, 201)
        return response.json()
    def test_crud_and_summary(self):
        item = self.create()
        self.assertEqual(self.client.get('/api/summary').json()['Saved'],1)
        updated = {**self.sample,'status':'Interview'}
        self.assertEqual(self.client.put(f"/api/applications/{item['id']}",json=updated).json()['status'],'Interview')
        self.assertEqual(self.client.get('/api/applications?status=Interview').json()[0]['id'],item['id'])
        self.assertEqual(self.client.delete(f"/api/applications/{item['id']}").status_code,204)
        self.assertEqual(self.client.get('/api/applications').json(),[])
    def test_duplicate_case_insensitive(self):
        self.create()
        self.assertEqual(self.client.post('/api/applications',json={**self.sample,'company':' example labs '}).status_code,409)
    def test_validation(self):
        for payload in ({**self.sample,'company':'   '},{**self.sample,'status':'Unknown'},{**self.sample,'applied_on':(date.today()+timedelta(days=1)).isoformat()}):
            self.assertEqual(self.client.post('/api/applications',json=payload).status_code,422)
    def test_literal_filter(self):
        item=self.create()
        self.assertEqual(self.client.get('/api/applications?q=example').json()[0]['id'],item['id'])
        self.assertEqual(self.client.get('/api/applications',params={'q':"' OR 1=1 --"}).json(),[])
    def test_id_not_found(self):
        self.assertEqual(self.client.put('/api/applications/999',json=self.sample).status_code,404)
        self.assertEqual(self.client.delete('/api/applications/999').status_code,404)
    def test_update_conflict(self):
        a=self.create()
        b=self.client.post('/api/applications',json={**self.sample,'role':'QA'}).json()
        self.assertEqual(self.client.put(f"/api/applications/{b['id']}",json=self.sample).status_code,409)
        self.assertEqual(len(self.client.get('/api/applications').json()),2)
    def test_persistence(self):
        self.create()
        with TestClient(create_app(self.path)) as reopened:
            self.assertEqual(len(reopened.get('/api/applications').json()),1)
    def test_health(self):
        self.assertEqual(self.client.get('/api/health').json(),{'status':'ok'})

if __name__=='__main__': unittest.main()
