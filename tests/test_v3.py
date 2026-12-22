import pytest
from fastapi.testclient import TestClient
from server.app import app
from server.engine import cases
from server.v3 import engine, routes
client=TestClient(app)
TOKEN='x'*40
URL='/api/v3/investigations/SOC-1001/analyze'
HEAD={'Authorization':'Bearer '+TOKEN}
@pytest.fixture(autouse=True)
def setup(monkeypatch):
    monkeypatch.setenv('EVIDENCEGRAPH_API_TOKEN',TOKEN)
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    routes._calls.clear()

def sample():
    return {'findings':[{'claim':'Sign-in observed','kind':'observation','source_event_ids':['E1']}],'investigation_steps':['Verify sign-in'],'recommended_action':'investigate'}

def test_auth():
    assert client.post(URL).status_code==401

def test_disabled(monkeypatch):
    monkeypatch.delenv('EVIDENCEGRAPH_API_TOKEN')
    assert client.post(URL,headers=HEAD).status_code==503

def test_fallback_all_cases():
    for cid in cases():
        r=client.post(URL.replace('SOC-1001',cid),headers=HEAD)
        assert r.status_code==200, r.text
        assert r.json()['mode']=='fallback' and r.json()['requires_human_approval']
        assert not r.json()['factual_claims_verified']

def test_mock_live(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY','fake')
    monkeypatch.setattr(engine,'provider',lambda case:sample())
    assert client.post(URL,headers=HEAD).json()['mode']=='llm'

@pytest.mark.parametrize('change',[{'source_event_ids':['FAKE']},{'source_event_ids':[]},{'source_event_ids':['E1','E1']},{'claim':''},{'kind':'confirmed'}])
def test_invalid_claim(change):
    d=sample();d['findings'][0].update(change)
    with pytest.raises(ValueError):engine.validate(d,cases()['SOC-1001'])

def test_invalid_action():
    d=sample();d['recommended_action']='close'
    with pytest.raises(ValueError):engine.validate(d,cases()['SOC-1001'])

def test_provider_failure(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY','fake')
    def fail(case):raise TimeoutError('secret')
    monkeypatch.setattr(engine,'provider',fail)
    r=client.post(URL,headers=HEAD)
    assert r.json()['mode']=='fallback' and 'secret' not in r.text

def test_rate_limit():
    for _ in range(10):assert client.post(URL,headers=HEAD).status_code==200
    assert client.post(URL,headers=HEAD).status_code==429

def test_legacy_blocked():
    assert client.post('/api/ai-analysis',json={'case_id':'SOC-1001'}).status_code==403

def test_unknown():
    assert client.post(URL.replace('1001','9999'),headers=HEAD).status_code==404
