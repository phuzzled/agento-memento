# VPS Deployment (Ubuntu/Linux)

## 1) System packages

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git
```

## 2) Install Agento Memento

```bash
git clone <YOUR_REPO_URL> /opt/agento-memento
cd /opt/agento-memento
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e '.[api,openai]'
```

## 3) Run directly

```bash
agento-memento serve --host 0.0.0.0 --port 8080 --db /opt/agento-memento/agento_memento.sqlite3 --provider heuristic
```

## 4) Register as systemd service

```bash
sudo mkdir -p /var/lib/agento-memento
sudo cp deploy/systemd/agento-memento.service /etc/systemd/system/agento-memento.service
sudo systemctl daemon-reload
sudo systemctl enable --now agento-memento
sudo systemctl status agento-memento
```

## 5) Optional OpenAI provider

Add your key to the service environment:

```bash
sudo systemctl edit agento-memento
```

Then insert:

```ini
[Service]
Environment=OPENAI_API_KEY=<YOUR_KEY>
Environment=AGENTO_MEMENTO_PROVIDER=openai
```

Apply changes:

```bash
sudo systemctl daemon-reload
sudo systemctl restart agento-memento
```

## 6) Health check

```bash
curl http://127.0.0.1:8080/health
```
