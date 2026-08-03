from fastapi import FastAPI
from .agent import SupportAgent
app = FastAPI()
agent = SupportAgent()
@app.post('/chat')
async def chat(body: dict):
    return agent.stream(body['message'])
