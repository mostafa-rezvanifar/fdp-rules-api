# Install, run and use - from zero to finished

This guide gets the FDP Metadata Rules API and Checker running on **any computer** (Windows, macOS or Linux) with Docker. You do not need to install Python.

When it runs you can

- open the checker web page at <http://localhost:8000/app>,
- read the interactive API documentation at <http://localhost:8000/docs>,
- call the API from your own application at `http://localhost:8000/api/v1/...`.

## 1. Install the tools

You need two things: **Docker** and **Git** (or you can download the project as a ZIP instead of using Git).

**Windows**
1. Install Docker Desktop: <https://docs.docker.com/get-started/get-docker/>. Keep "Use WSL 2" ticked during setup and restart the computer if asked.
2. Start Docker Desktop and wait until it says it is running.
3. Install Git: <https://git-scm.com/downloads> (or use the ZIP download, step 2 below).
4. Open PowerShell for the next steps.

**macOS**
1. Install Docker Desktop: <https://docs.docker.com/get-started/get-docker/> (works on Intel and Apple Silicon).
2. Start Docker Desktop and wait until it is running.
3. Git is included with Xcode command line tools: run `git --version` in Terminal and accept the install prompt if it appears.

**Linux**
1. Install Docker Engine and the Compose plugin: <https://docs.docker.com/engine/install/> (pick your distribution).
2. Optional: let your user run Docker without `sudo`: `sudo usermod -aG docker $USER`, then log out and in again.
3. Install Git with your package manager, for example `sudo apt install git`.

Check that everything works (the numbers will differ):

```
docker --version
docker compose version
git --version
```

## 2. Get the project

```
git clone https://github.com/mostafa-rezvanifar/fdp-rules-api.git
cd fdp-rules-api
```

No Git? Open <https://github.com/mostafa-rezvanifar/fdp-rules-api>, press the green **Code** button, choose **Download ZIP**, unpack it and open a terminal inside the unpacked folder.

## 3. Start it

```
docker compose up --build -d
```

The first start downloads Python and the libraries and can take a few minutes. Later starts take seconds. Check that it is healthy:

```
docker compose ps
```

The status should say `running` and, after about 15 seconds, `healthy`. Then test:

```
curl http://localhost:8000/api/v1/health
```

The answer is `{"status":"ok"}`. (Windows PowerShell: use `curl.exe` instead of `curl`.)

## 4. Use it

### With the web page

1. Open <http://localhost:8000/app>.
2. Choose the layer: FDP, Catalog, Dataset or Distribution.
3. Fill in the fields, or press **Load an example with errors** to see how a result looks.
4. Press **Check my metadata**. Every field is marked OK, Wrong (with the reason, the rule and a correct example), Missing or Not checked. Fix the wrong fields and check again.

### From your own application

Fetch the rules of a layer:

```
curl http://localhost:8000/api/v1/rules/catalog
```

Check a record. Save this as `payload.json`:

```json
{"layer": "fdp", "metadata": {"contact_point": "HDS@eepa.be", "license": "https://opensource.org/license/MIT"}}
```

then send it (Windows PowerShell: `curl.exe`):

```
curl -X POST http://localhost:8000/api/v1/validate -H "Content-Type: application/json" -d @payload.json
```

The answer says `valid`, counts the results and lists every field with its status. All endpoints are described in [README.md](../README.md) and, interactively, at <http://localhost:8000/docs>.

## 5. Everyday commands

| Task | Command |
|---|---|
| See the log | `docker compose logs -f` |
| Stop | `docker compose down` |
| Start again | `docker compose up -d` |
| Run the automated tests | `docker compose run --rm fdp-rules-api python -m pytest -q` |
| Update to a newer version | `git pull` and then `docker compose up --build -d` |
| Use another port (here 8080) | change `"8000:8000"` to `"8080:8000"` in `docker-compose.yml`, then `docker compose up -d` |
| Change the request limit | change `RATE_LIMIT_PER_MINUTE` in `docker-compose.yml`, then `docker compose up -d` |

### Changing a rule

The rules are in `data/rules.json`; the folder is shared with the container, so you do not need to rebuild. Edit the file, raise `version`, then restart:

```
docker compose restart
```

Open <http://localhost:8000/api/v1/version>: it shows the new version and the new hash.

## 6. Without Docker (Python only)

You need Python 3.12 or newer.

```
python3 -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
python -m pytest -q                # optional: run the tests
```

The service is then at <http://127.0.0.1:8000/app>.

## 7. Put it online

The public instance runs on Render: <https://fdp-rules-api.onrender.com>. It is deployed from this repository on every push to `main` (settings: see the README). Any host that runs Docker can run the same image: build with `docker build -t fdp-rules-api .` and start it with `docker run -p 8000:8000 fdp-rules-api`. Behind a reverse proxy, set the environment variable `FORWARDED_ALLOW_IPS` to the address of that proxy so the request limit sees each visitor's real address.

## 8. Troubleshooting

| Problem | What to do |
|---|---|
| `Cannot connect to the Docker daemon` | Docker is not running. Start Docker Desktop (Windows/macOS) or `sudo systemctl start docker` (Linux). |
| `permission denied` on Linux | Use `sudo docker ...`, or add your user to the `docker` group (step 1). |
| `port is already allocated` | Another program uses port 8000. Choose another port (table above). |
| Windows: Docker asks for WSL 2 | Install or update WSL 2 (`wsl --install` in an administrator PowerShell), restart, and start Docker Desktop again. |
| The page does not open | Run `docker compose ps` and `docker compose logs`. Wait until the status is `healthy`. |
| `429` answers | More than 60 requests per minute from one address. Wait a minute or raise `RATE_LIMIT_PER_MINUTE`. |
| First build is slow | Normal: the Python image and libraries are downloaded once. |

## 9. Remove everything

```
docker compose down --rmi local
```

This stops the service and removes the image. Delete the project folder to remove the code.
