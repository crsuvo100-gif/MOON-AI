# MOON-AI Docker — auto-generated for [python]
#
# Two stages. PyAudio is a C extension published only as an sdist, so it needs
# PortAudio headers and a C compiler — neither exists in python:3.11-slim, and
# the runtime stage should not carry a compiler. It is compiled in the builder
# stage and installed into the runtime as a wheel.

# --- stage 1: build PyAudio ------------------------------------------------
FROM python:3.11-slim AS pyaudio-builder

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential portaudio19-dev \
    && rm -rf /var/lib/apt/lists/*

RUN pip wheel --no-cache-dir --no-deps pyaudio==0.2.14 -w /wheels

# --- stage 2: runtime ------------------------------------------------------
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
        curl git libportaudio2 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements-optional.txt requirements-optional.lock pyproject.toml ./

# Core deps are mandatory. Optional extras are best-effort: MOON degrades
# gracefully when voice/vision/cloud extras are unavailable. Installed from
# requirements-optional.lock (py3.11 / linux-x86_64 wheel pins) — not the
# loose requirements-optional.txt, whose unconstrained ranges made pip
# backtrack for hours enumerating metadata for every candidate version of
# accelerate/textual/huggingface_hub/gradio and got killed by the 4h job
# timeout. With pins the install is a plain wheel download (~90s).
#
# PyAudio is deliberately not in the lock: it is built from source in the
# pyaudio-builder stage and installed from that wheel below, so the runtime
# image stays compiler-free and the lock stays wheel-only.
RUN pip install --no-cache-dir -r requirements-optional.lock

COPY --from=pyaudio-builder /wheels/ /wheels/
RUN pip install --no-cache-dir /wheels/pyaudio-0.2.14-*.whl \
    && python -c "import pyaudio; assert pyaudio.get_sample_size(pyaudio.paInt16) == 2"

COPY . .
RUN pip install --no-cache-dir -e .

ENV MOON_PORT=8777
ENV PYTHONUNBUFFERED=1

EXPOSE 8777

# `pip install -e .` installs into the system interpreter (no .venv in image).
# The interactive REPL has no listening socket; serve the FastAPI app instead
# so the published port and the container healthcheck actually work.
CMD ["python", "-m", "uvicorn", "app.terminal_interface:app", "--host", "0.0.0.0", "--port", "8777"]