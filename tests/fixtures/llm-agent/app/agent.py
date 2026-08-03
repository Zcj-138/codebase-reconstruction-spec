import os
SYSTEM_PROMPT = 'Answer with cited internal knowledge.'
class SearchTool:
    name = 'search_knowledge'
    def invoke(self, query: str):
        return {'chunks': ['verified fixture chunk']}
class VectorRetriever:
    def retrieve(self, query: str):
        return ['verified fixture chunk']
class LongTermMemory:
    def save_summary(self, session_id: str, summary: str):
        return None
class SupportAgent:
    def __init__(self):
        self.model = os.getenv('LLM_MODEL', 'gpt-test')
        self.api_key = os.getenv('OPENAI_API_KEY')
        self.tool = SearchTool()
        self.retriever = VectorRetriever()
        self.memory = LongTermMemory()
    def stream(self, user_input: str):
        context = self.retriever.retrieve(user_input)
        tool_result = self.tool.invoke(user_input)
        self.memory.save_summary('session-test', 'summary')
        return {'event': 'token', 'data': context[0], 'tool': tool_result}
