# Entrada da função Python na Vercel. O vercel.json reescreve /api/* para cá;
# o FastAPI recebe o caminho original e roteia.
from radar.api.app import app  # noqa: F401
