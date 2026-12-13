# MOON-AI Docker — auto-generated for [python]
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl git && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements-optional.txt requirements-optional.lock pyproject.toml ./
# Core deps are mandatory. Optional extras are best-effort: MOON degrades
# gracefully when voice/vision/cloud extras are unavailable. Installed from
# requirements-optional.lock (py3.11 / linux-x86_64 wheel pins) — not the
# loose requirements-optional.txt, whose unconstrained ranges made pip
# backtrack for hours enumerating metadata for every candidate version of
# accelerate/textual/huggingface_hub/gradio and got killed by the 4h job
# timeout. With pins the install is a plain wheel download.
# PyAudio is deliberately absent: it needs PortAudio headers and a compiler,
# neither of which exists in python:3.11-slim, so it never installed here.
RUN pip install --no-cache-dir -r requirements-optional.lock

COPY . .
RUN pip install --no-cache-dir -e .

ENV MOON_PORT=8777
ENV PYTHONUNBUFFERED=1

EXPOSE 8777

# `pip install -e .` installs into the system interpreter (no .venv in image).
# The interactive REPL has no listening socket; serve the FastAPI app instead
# so the published port and the container healthcheck actually work.
CMD ["python", "-m", "uvicorn", "app.terminal_interface:app", "--host", "0.0.0.0", "--port", "8777"]
