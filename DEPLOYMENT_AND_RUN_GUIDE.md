# Deployment and Run Guide

## Local API

Create a virtual environment and install `requirements.txt`, then run:

`python -m uvicorn waterjustice.api:app --host 127.0.0.1 --port 8000`

Open `http://127.0.0.1:8000/health`.

## Dashboard

`python -m streamlit run app/dashboard.py --server.address=127.0.0.1 --server.port=8501`

## Docker

`docker compose up --build`

Docker runtime verification is currently blocked in this environment because the Docker Desktop Linux engine/pipe is unavailable. Compose configuration was not claimed as a successful deployment.

## Configuration

Copy `.env.example` to `.env` for local configuration. Never commit real credentials. IMD and OGD integrations remain blocked until legitimate access is configured.
