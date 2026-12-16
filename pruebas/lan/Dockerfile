FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app
RUN apt-get update && apt-get install -y --no-install-recommends \
    xvfb xauth fonts-dejavu-core libx11-6 libtk8.6 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt pillow \
    && xvfb-run -a python -c "import tkinter, customtkinter, cryptography; tkinter.Tk().destroy()"
WORKDIR /tmp
ENTRYPOINT ["xvfb-run", "-a", "-s", "-screen 0 1440x900x24 -nolisten tcp"]
