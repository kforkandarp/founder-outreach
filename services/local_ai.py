"""Local Ollama HTTP client. No external endpoints or API keys."""
import os
from pathlib import Path
from urllib.parse import urlsplit
import requests
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv(Path(__file__).resolve().parents[1] / '.env')

class AIUnavailable(RuntimeError):
    pass


def model_name():
    return os.getenv('OLLAMA_MODEL') or 'qwen2.5:3b-instruct'


def embed_name():
    return os.getenv('OLLAMA_EMBED_MODEL') or 'nomic-embed-text'


def post(path, payload, timeout=180):
    base = os.getenv('OLLAMA_URL', 'http://localhost:11434').rstrip('/')
    u = urlsplit(base)
    if u.scheme != 'http' or u.hostname not in {'localhost', '127.0.0.1', '::1'} or u.username or u.password or u.path or u.query or u.fragment:
        raise AIUnavailable('Only a local Ollama HTTP endpoint is supported.')
    try:
        with requests.Session() as session:
            session.trust_env = False
            r = session.post(base + path, json=payload, timeout=(5, timeout), allow_redirects=False)
            if r.status_code != 200:
                raise AIUnavailable(f'Ollama returned HTTP {r.status_code}. Check that the model is installed.')
            return r.json()
    except (requests.RequestException, ValueError) as e:
        raise AIUnavailable('Local Ollama unavailable or timed out. Check the service and model downloads.') from e


def generate_json(prompt: str, schema: type[BaseModel], system: str, max_tokens=1800):
    try:
        result = post('/api/generate', {'model': model_name(), 'prompt': prompt, 'system': system,
                      'format': schema.model_json_schema(), 'stream': False,
                      'options': {'temperature': 0, 'num_ctx': 8192, 'num_predict': max_tokens},
                      'keep_alive': '2m'})
        return schema.model_validate_json(result['response'])
    except (KeyError, ValueError, TypeError) as e:
        raise AIUnavailable('Local model did not return valid structured output.') from e


def embed(texts: list[str]):
    if not texts:
        return []
    result = post('/api/embed', {'model': embed_name(), 'input': texts, 'truncate': False,
                                'keep_alive': '2m'})
    vectors = result.get('embeddings')
    if not isinstance(vectors, list) or len(vectors) != len(texts):
        raise AIUnavailable('Unexpected embedding response.')
    return vectors
