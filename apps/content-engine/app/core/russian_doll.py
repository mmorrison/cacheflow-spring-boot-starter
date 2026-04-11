"""
Russian Doll caching implementation for Python Content Engine.
Provides dependency tracking and fragment composition.
"""

import logging
import re
import json
from typing import Dict, Set, List, Optional, Any, Callable
import redis.asyncio as redis

logger = logging.getLogger(__name__)

class CacheDependencyTracker:
    """
    Tracks dependencies between cache keys using Redis sets.
    """
    def __init__(self, redis_client: redis.Redis, key_prefix: str = "rd-cache:"):
        self.redis_client = redis_client
        self.key_prefix = key_prefix

    def _get_deps_key(self, cache_key: str) -> str:
        return f"{self.key_prefix}deps:{cache_key}"

    def _get_rev_deps_key(self, dependency_key: str) -> str:
        return f"{self.key_prefix}rev-deps:{dependency_key}"

    async def track_dependency(self, cache_key: str, dependency_key: str):
        """
        Record that cache_key depends on dependency_key.
        """
        if cache_key == dependency_key:
            return
            
        try:
            # cache_key -> [dependency_key1, dependency_key2, ...]
            await self.redis_client.sadd(self._get_deps_key(cache_key), dependency_key)
            # dependency_key -> [cache_key1, cache_key2, ...]
            await self.redis_client.sadd(self._get_rev_deps_key(dependency_key), cache_key)
        except Exception as e:
            logger.error(f"Error tracking dependency in Redis: {e}")

    async def get_dependencies(self, cache_key: str) -> Set[str]:
        """
        Get all keys that cache_key depends on.
        """
        try:
            members = await self.redis_client.smembers(self._get_deps_key(cache_key))
            return {m.decode() if isinstance(m, bytes) else m for m in members}
        except Exception as e:
            logger.error(f"Error getting dependencies from Redis: {e}")
            return set()

    async def get_dependent_caches(self, dependency_key: str) -> Set[str]:
        """
        Get all cache keys that depend on dependency_key.
        """
        try:
            members = await self.redis_client.smembers(self._get_rev_deps_key(dependency_key))
            return {m.decode() if isinstance(m, bytes) else m for m in members}
        except Exception as e:
            logger.error(f"Error getting dependent caches from Redis: {e}")
            return set()

    async def clear_dependencies(self, cache_key: str):
        """
        Remove all dependency records for a cache_key.
        """
        try:
            deps_key = self._get_deps_key(cache_key)
            dependencies = await self.get_dependencies(cache_key)
            
            if dependencies:
                # Remove this cache_key from all its dependencies' reverse index
                for dep_key in dependencies:
                    await self.redis_client.srem(self._get_rev_deps_key(dep_key), cache_key)
                
                # Delete the dependencies list for this cache_key
                await self.redis_client.delete(deps_key)
        except Exception as e:
            logger.error(f"Error clearing dependencies in Redis: {e}")


class FragmentComposer:
    """
    Handles fragment composition logic using template placeholders.
    """
    def __init__(self):
        self.placeholder_pattern = re.compile(r"\{\{([^}]+)\}\}")

    def compose(self, template: str, fragments: Dict[str, str]) -> str:
        """
        Composes multiple fragments into a single result using a template.
        """
        result = template
        for placeholder, fragment in fragments.items():
            pattern = re.compile(re.escape(f"{{{{{placeholder}}}}}"))
            result = pattern.sub(fragment, result)
        return result

    def extract_placeholders(self, template: str) -> Set[str]:
        """
        Extracts all placeholders from a template.
        """
        return set(self.placeholder_pattern.findall(template))

    async def compose_by_keys(
        self, 
        template: str, 
        key_retriever: Callable[[str], Any]
    ) -> str:
        """
        Extracts placeholders from template and retrieves them using the retriever.
        """
        placeholders = self.extract_placeholders(template)
        fragments = {}
        
        for placeholder in placeholders:
            content = await key_retriever(placeholder)
            if content is not None:
                if not isinstance(content, str):
                    content = json.dumps(content)
                fragments[placeholder] = content
                
        return self.compose(template, fragments)
