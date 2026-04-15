import os
import random
from typing import Optional, List

class ProxyRotator:
    def __init__(self, proxies: Optional[List[str]] = None):
        if proxies is None:
            proxies_env = os.getenv("PROXIES", "")
            if proxies_env:
                self.proxies = [p.strip() for p in proxies_env.split(",") if p.strip()]
            else:
                self.proxies = []
        else:
            self.proxies = proxies

    def get_proxy(self) -> Optional[str]:
        if not self.proxies:
            return None
        return random.choice(self.proxies)

proxy_rotator = ProxyRotator()
