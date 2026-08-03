from fastapi import FastAPI
from .models import Item
app = FastAPI()
@app.get('/items/{item_id}')
def get_item(item_id: int):
    return {'id': item_id, 'name': 'sample'}
def main():
    return app
