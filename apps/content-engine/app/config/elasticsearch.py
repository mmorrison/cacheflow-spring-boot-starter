from elasticsearch import AsyncElasticsearch
from typing import Optional
import os

class ElasticsearchConfig:
    def __init__(self):
        self.host = os.getenv("ELASTICSEARCH_URL", "http://localhost:9200")
        self.client: Optional[AsyncElasticsearch] = None
    
    async def get_client(self) -> AsyncElasticsearch:
        if self.client is None:
            self.client = AsyncElasticsearch([self.host])
        return self.client
    
    async def close(self):
        if self.client:
            await self.client.close()
            self.client = None

elasticsearch_config = ElasticsearchConfig()
