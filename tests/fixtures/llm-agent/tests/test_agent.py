from app.agent import SupportAgent
def test_stream_shape():
    assert SupportAgent().stream('hello')['event'] == 'token'
