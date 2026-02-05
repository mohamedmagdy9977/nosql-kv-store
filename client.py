import requests
import random
import time

class KVClient:
    def __init__(self, nodes):
        """nodes: list of base urls e.g. ['http://127.0.0.1:5000']
        The client will try nodes in order and prefer the current_primary if set.
        """
        self.nodes = list(nodes)
        self.primary = None

    def _choose_node(self):
        if self.primary:
            return self.primary
        return random.choice(self.nodes)

    def _request(self, method, path, json=None, retries=3):
        # try primary first then others
        node_list = [self.primary] + [n for n in self.nodes if n!=self.primary] if self.primary else list(self.nodes)
        last_exc = None
        for node in node_list:
            try:
                url = node.rstrip('/') + path
                r = requests.request(method, url, json=json, timeout=3)
                if r.status_code in (200,201,204):
                    return r
                # 404 for get is acceptable
                if r.status_code==404:
                    return r
            except Exception as e:
                last_exc = e
                continue
        raise last_exc or Exception('request failed')

    def get(self, key):
        r = self._request('GET', f'/get/{key}')
        if r.status_code==404:
            return None
        return r.json().get('value')

    def set(self, key, value):
        r = self._request('POST', '/set', json={'key':key,'value':value})
        return r.json()

    def delete(self, key):
        r = self._request('POST', f'/delete/{key}')
        return r.json()

    def bulk_set(self, items):
        r = self._request('POST', '/bulk_set', json={'items': items})
        return r.json()
