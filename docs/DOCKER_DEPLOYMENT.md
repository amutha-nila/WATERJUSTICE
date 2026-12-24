# Docker deployment

Build and start:

```bash
docker compose up --build -d
docker compose ps
docker compose logs -f
```

Stop:

```bash
docker compose down
```

Services: API on `8000`, dashboard on `8501`. Data downloads are intentionally not baked into the image.
