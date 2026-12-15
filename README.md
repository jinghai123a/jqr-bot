# jqr-bot

55M dual-brain automation bot daemon (`LISTENER` + `CLICKER` dual-device architecture, edge brain + Android executors, and local Desktop WebSocket mode).

## Architecture Overview

- **Dual-Brain Runtime (`bot_55chat_daemon.py`, `bot_dual_supervisor.py`)**:
  - **LISTENER (`bot-4`)**: Fast-path group message reading, user command handling, and text replies.
  - **CLICKER (`bot-3`)**: Isolated UI image sending (`board_capture.py` / `w49_render`), settlement image bundle dispatch, and group recovery.
- **Edge & Timing Plane (`edge_brain/`, `w49_core/`, `w49_render/`, `edge_android/`)**:
  - FastAPI edge coordinator (`edge_brain`), JWT service auth (`EDGE_BRAIN_JWT_SECRET`), 28.run round timing (`w49_core/timing.py`), and settlement chart/image rendering (`w49_render/png_bundle.py`).
- **Operations & Tunnel Tooling (`bot_ops/`, `bot_tunnel/`, `bot_probe/`, `bot_backend/`, `scripts/`)**:
  - Isolated ADB server management, VMOS OpenAPI tunnel refresh, SRE self-heal, daily memory/storage cleanup (`bot_ops/daily_memory_cycle.py`), and desktop WebSocket testing stack (`protocol/55ws-client/`).

## Directory Layout

| Path | Purpose |
| :--- | :--- |
| `bot_55chat_daemon.py` | Main daemon process (listener / clicker / hybrid) |
| `bot_dual_supervisor.py` | Dual-process supervisor (`spawn` workers + lock isolation) |
| `bot_backend/`, `bot_probe/` | Backend API client, bill logging, and HTTP event probe |
| `bot_ops/`, `bot_tunnel/` | Ops checks, JWT helpers, SSH/ADB tunnel lifecycle, memory burn/cycle |
| `edge_brain/`, `edge_android/` | Edge FastAPI brain service and Android helper configs/scripts |
| `w49_core/`, `w49_render/` | Round timing calculations and PNG settlement board rendering |
| `protocol/55ws-client/` | Local Desktop WebSocket client and watcher scripts |
| `config/` | Example configs (`.example`) and `55m-knowledge/` specs |
| `scripts/` | Deployment, tunnel heal, local VM, and maintenance scripts |
| `docs/` | Operational and protocol documentation |
| `tests/` | Unit test suite (`unittest`) |

## Quick Start & Configuration

1. Install Python dependencies (Python 3.12 recommended):

   ```bash
   pip install -r requirements-edge.txt
   ```

   For full VPS/ADB/vision tooling, see `requirements-lab.txt`.

2. Create local gitignored configs from templates under `config/`:
   - `config/bot-start.env.example` -> `config/bot-start.env`
   - `config/vps-ssh.env.example` -> `config/vps-ssh.env`
   - `config/vmos-api.env.example` -> `config/vmos-api.env`
   - `config/tunnel-left.env.example` -> `config/tunnel-left.env`
   - `config/tunnel-right.env.example` -> `config/tunnel-right.env`
   - `config/vmos-console-snapshot.example.json` -> `config/vmos-console-snapshot.json`
   - `config/local-vm.env.example` -> `config/local-vm.env`

3. Configure runtime credentials via environment variables (never commit real `.env` files, API keys, or SSH passwords):
   - `EDGE_BRAIN_JWT_SECRET` (required for edge JWT auth)
   - `VPS_HOST`, `VPS_USER`, `VPS_PASSWORD` (for remote deployment scripts)
   - `VMOS_ACCESS_KEY`, `VMOS_SECRET_KEY`, `LEFT_SSH_PASS`, `RIGHT_SSH_PASS`

## Running Tests & Validation

```bash
python -m unittest discover -s tests -p "test_*.py" -v
python scripts/edge_knowledge_validate.py
```

## Documentation

- [docs/用户使用.md](docs/%E7%94%A8%E6%88%B7%E4%BD%BF%E7%94%A8.md) — Primary functional & timing specification
- [docs/本地桌面测试.md](docs/%E6%9C%AC%E5%9C%B0%E6%A1%8C%E9%9D%A2%E6%B5%8B%E8%AF%95.md) — Local desktop WebSocket testing guide
- [config/55m-knowledge/INDEX.md](config/55m-knowledge/INDEX.md) — Knowledge base & protocol index

## Security Notice

All live `.env` and snapshot files are listed in `.gitignore`. Keep real secrets out of version control and use environment variables when running deployment scripts.
