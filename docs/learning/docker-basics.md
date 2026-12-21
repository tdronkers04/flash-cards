# Docker Basics

## What Docker is

Docker packages an app **plus everything it needs to run** (OS libraries, Python version, dependencies, config) into a single unit called an **image**. Running an image gives you a **container**: an isolated process that behaves the same on your laptop, in CI and on Railway.

It fixes the "works on my machine" problem. Instead of "install Python 3.13, then uv, then Postgres 17, then…", you say "run this image".

### Core vocabulary

| Term               | What it is                                                 | Analogy                    |
| ------------------ | ---------------------------------------------------------- | -------------------------- |
| **Dockerfile**     | Text recipe for building an image                          | Recipe                     |
| **Image**          | Built, read-only snapshot made from a Dockerfile           | Cake mould / class         |
| **Container**      | A running instance of an image                             | The cake / object instance |
| **Registry**       | Where images are stored and shared (Docker Hub, GHCR)      | npm / PyPI for images      |
| **Volume**         | Persistent storage that outlives a container               | External hard drive        |
| **Docker Compose** | YAML file that runs several containers together (API + DB) | Orchestra conductor        |

### Containers vs virtual machines

- A **VM** emulates a whole computer with its own kernel. It's heavy and boots in minutes.
- A **container** shares the host's Linux kernel and isolates only the process. It's light and starts in seconds.
- **macOS caveat:** containers need a _Linux_ kernel, so on a Mac Docker quietly runs one small Linux VM and puts all your containers inside it. That's why you install a desktop app instead of just a CLI.

### Layers and caching (the most important performance idea)

Each instruction in a Dockerfile creates a **layer**. Docker caches layers and rebuilds only from the first one that changed. So you order instructions **from least to most frequently changing**:

```dockerfile
FROM python:3.13-slim               # rarely changes
COPY pyproject.toml uv.lock ./      # changes when deps change
RUN uv sync --frozen                # cached unless the lockfile changed
COPY . .                            # changes on every code edit
```

If you put `COPY . .` before installing dependencies, every code change reinstalls all of them.

## Why this project needs it

- **Railway** can build and deploy from a Dockerfile, so the image you test locally is the one that ships.
- **Local Postgres** runs as a container: no Homebrew Postgres install, and it's easy to wipe and reset.
- **CI** can build the image and run tests inside it, the same environment as prod.

## Setup on your Mac

Your machine: **Intel (x86_64), macOS 26, Homebrew installed, no Docker yet.**

### Pick a runtime

| Option                                        | Pros                                    | Cons                                                           |
| --------------------------------------------- | --------------------------------------- | -------------------------------------------------------------- |
| **Docker Desktop** (recommended for learning) | Official, GUI, most tutorials assume it | Heavier on RAM; free only for personal use or small businesses |
| **OrbStack**                                  | Fast, light, drop-in replacement        | Paid for commercial use                                        |
| **Colima**                                    | Open source, CLI-only                   | More manual setup                                              |

All three give you the same `docker` CLI, so everything you learn carries over.

### Install Docker Desktop

```bash
brew install --cask docker-desktop   # older Homebrew versions: --cask docker
open -a Docker                       # first launch: accept the terms and grant permissions
```

Wait until the whale icon in the menu bar says Docker is running, then verify:

```bash
docker --version
docker compose version
docker run --rm hello-world          # pulls a tiny image, runs it, deletes the container
```

If `hello-world` prints "Hello from Docker!", you're set.

> Intel Macs: Docker has been shrinking Intel support. If the cask refuses to install, use OrbStack (`brew install --cask orbstack`) or Colima (`brew install colima docker docker-compose && colima start`).

### Recommended settings (Docker Desktop → Settings → Resources)

- Memory: 4 GB is plenty for FastAPI + Postgres.
- Turn on "Start Docker Desktop when you sign in" only if you use it every day, because it uses RAM even when idle.

## Everyday commands

```bash
docker build -t flashcards-api .         # build an image from ./Dockerfile
docker run -p 8000:8000 flashcards-api   # run it, map host port 8000 to container port 8000
docker ps                                # running containers
docker logs -f <container>               # follow the logs
docker exec -it <container> sh           # open a shell inside a running container
docker compose up -d                     # start everything in compose.yaml in the background
docker compose down                      # stop it all (add -v to also delete volumes, which wipes the DB)
docker system prune                      # reclaim disk from stopped containers and dangling images
```

## Key takeaways

1. **Image = blueprint, container = running instance.**
2. **Order your Dockerfile for the cache**: dependencies before source code.
3. **Containers are disposable.** Anything that should survive (DB data) goes in a **volume**.
4. **On a Mac, Docker runs a Linux VM**, which is why file-mounted code can feel slower than on Linux.
5. **`-p host:container`** port mapping is how your browser reaches the app inside the container.

## Mini-quiz

1. What's the difference between an image and a container?
2. Why does Docker on macOS need a VM, while Docker on Linux doesn't?
3. You change one line in `main.py` and `docker build` reinstalls every dependency. What's wrong with the Dockerfile?
4. You run `docker compose down -v` and your local flashcards disappear. Why?
5. Your container runs FastAPI on port 8000, but `localhost:8000` in your browser does nothing. What flag did you probably forget?

<details>
<summary>Answers</summary>

1. An image is the read-only, built snapshot. A container is a running (or stopped) instance of it. One image can back many containers.
2. Containers share the host's **Linux** kernel. macOS has no Linux kernel, so Docker runs a lightweight Linux VM to host them.
3. `COPY . .` (source code) comes before the dependency install step, so any code change invalidates the cached install layer. Copy the lockfile and install dependencies first, then copy the source.
4. `-v` deletes named volumes, which is where the Postgres data lived.
5. `-p 8000:8000` (or `ports:` in compose). Without it the port is only reachable inside Docker's network.

</details>
