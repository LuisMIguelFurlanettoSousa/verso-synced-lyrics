# Gera a página estática.
FROM node:24-slim AS tela
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npm run build

# O yt-dlp precisa de um runtime de JavaScript para falar com o YouTube.
FROM denoland/deno:bin-2.9.8 AS deno

FROM python:3.12-slim
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY --from=deno /deno /usr/local/bin/deno

WORKDIR /app
COPY backend/requirements.txt backend/requirements-audio.txt ./
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.6.0 torchaudio==2.6.0 \
    && pip install --no-cache-dir -r requirements.txt -r requirements-audio.txt "yt-dlp[default]"

RUN useradd --uid 1000 --create-home verso \
    && mkdir -p /modelos /dados \
    && chown verso:verso /modelos /dados

USER verso
ENV HF_HOME=/modelos TORCH_HOME=/modelos/torch PATH=/home/verso/.local/bin:$PATH DISABLE_AUTOUPDATER=1
# Os modelos entram na imagem para a primeira música não esperar um download de 1 GB.
# Só este arquivo é copiado aqui: mudar o resto do código não baixa tudo de novo.
COPY backend/verso/__init__.py backend/verso/modelos.py ./verso/
RUN python -c "from verso.modelos import baixar; baixar()"
RUN curl -fsSL https://claude.ai/install.sh | bash -s 2.1.321

# O tradutor local vem depois do resto para não invalidar as camadas pesadas acima.
USER root
COPY backend/requirements-traducao.txt ./
RUN pip install --no-cache-dir -r requirements-traducao.txt
USER verso
COPY backend/verso/traducao_local.py ./verso/
RUN python -c "from verso.traducao_local import baixar; baixar()"

COPY backend/verso ./verso
COPY --from=tela /web/dist ./web
ENV VERSO_DADOS=/dados VERSO_WEB=/app/web VERSO_HOST=0.0.0.0 VERSO_PORTA=8000 HF_HUB_OFFLINE=1
EXPOSE 8000
CMD ["python", "-m", "verso"]
