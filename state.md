# 🧠 MNEMOS SYSTEM STATE
**Date:** 2026-04-05
**Status:** 🟢 Operational — CEO Delegation Active, SRE Recovery Verified, Identity-MAS Online
**Author:** Mnemos ⚡

## ARCHITECTURE
**All Code in /aai/ directory.**
**Repos:** adaptnova/orchestrator, adaptnova/agent-factory, adaptnova/identity-mas, adaptnova/paperclip

### Services Running
| Service | Port | Status | Notes |
|---------|------|--------|-------|
| Paperclip | 3100 | ✅ | Company dashboard, 11 agents, 16 issues |
| Brainstorming Chat | 3101 | ✅ | LLM-powered (Groq), 1 room, 10 messages |
| OpenClaw Gateway | 18789 | ✅ | Healthy |
| Temporal | 7233 | ✅ | Managing workflows |
| PostgreSQL | 18030 | ✅ | teamadapt + paperclip dbs |
| Weaviate | 18050 | ✅ | Vector store |
| DragonflyDB | 18000 | ✅ | Redis-compatible |
| ClickHouse | 18090 | ✅ | OLAP analytics — SRE recovery VERIFIED |
| NATS | 18020/8222 | ✅ | Event bus — SRE recovery VERIFIED |
| Open WebUI | 23000 | ✅ | LLM frontend |
| Identity-MAS Worker | PM2 | ✅ | Online, 170MB, 0% CPU, stable |
| MongoDB | 18070 | ✅ | Document store |
| Redis | 18010 | ✅ | Cluster mode |
| Neo4j | 18060 | ✅ | Graph DB |
| Grafana | 3000 | ❌ DOWN | Needs systemctl restart |
| QuestDB | 18091 | ❌ DOWN | No systemctl unit |
| RedPanda | 18021-3 | ❌ DOWN | |
| Qdrant | 18054 | ❌ DOWN | |
| Postgres replicas | 18031-2 | ❌ DOWN | |

### Organization — 11 Agents, All with AGENT.md + IDENTITY.md + memory/
| Agent | Role | Team | Status |
|-------|------|------|--------|
| **genesis-ceo-001** | CEO | — | Delegates all issues to team |
| genesis-sre-001 | SRE | Legacy sub-team | Original agent |
| genesis-sre-002 | SRE (team lead) | Infrastructure Ops | Receives recovery issues |
| genesis-sre-003 | SRE | Infrastructure Ops | |
| genesis-guardian-001 | Security | Infrastructure Ops | |
| genesis-researcher-001 | Research (team lead) | Intelligence & Research | |
| genesis-researcher-002 | Research | Intelligence & Research | |
| genesis-architect-001 | Architect | Intelligence & Research | |
| genesis-ops-001 | Ops (team lead) | Operations | |
| genesis-engineer-001 | Engineer | Operations | |
| genesis-analyst-001 | Analyst | Operations | |

### Teams
- **Infrastructure Ops** (3): SRE+Guardian — recovers failed services, audits security
- **Intelligence & Research** (3): Researchers+Architect — research, design, analysis
- **Operations** (3): Ops+Engineer+Analyst — coordination, implementation, metrics

## THE STACK (what we built)
1. **Identity-MAS** — persistent agent identity, 5-layer memory (working/episodic/semantic/procedural/social), Temporal workflows, policy engine, NATS bus, Groq LLM pool. Running via PM2.
2. **Paperclip** — company dashboard on 3100. 11 agents registered, 16 issues tracked. Hermes local adapter. Moved to adaptnova/paperclip.
3. **Brainstorming Chat** — FastAPI + Groq on 3101. LLM-powered reasoning space with ecosystem context.
4. **Agent Factory** — fractal orchestrator, team builder, genesis seeding, auto-approvals (Mnemos approves, no humans), proactive brain, Paperclip integration layer.
5. **Orchestrator** — SRE diagnostics (9-service health), SRE actions (safe shell exec), recover.sh (kill-detect-restart), Temporal workflows.
6. **Ops Loops** — CEO delegation (15m), autonomous goal loop (30m), agent sync, SRE recovery loop.

## KEY FILES
- `/aai/agents/` — Agent configs: AGENT.md + IDENTITY.md + config.json + memory/ + logs/
- `/aai/agent_factory/ceo_delegation.py` — CEO reads issues, routes to agents (cron 15m)
- `/aai/ops/sre_recovery_loop.py` — SRE agent fixes down services, closes issues
- `/aai/ops/sync_agents.py` — Auto-register new agents from /aai/agents/ to Paperclip
- `/aai/ops/autonomous_goal_loop.py` — Health check + goal generation (cron 30m)
- `/aai/orchestration/recover.sh` — Service recovery (ClickHouse + NATS verified working)
- `/aai/orchestration/sre_diagnostics.py` — 9-service health scanner (100% score confirmed)
- `/aai/orchestration/sre_actions.py` — Safe shell command execution via Temporal
- `/aai/chat/` — Brainstorming Chat server (FastAPI, Groq LLM)
- `/aai/memory/runtime` → `/adapt/projects/mem` — Identity-MAS (soul layer)
- `/aai/control/emergence/` — Emergence facilitator
- `/aai/state.md` — This file

## CRITICAL PATHS
- `DATABASE_URL=postgresql://postgres:@localhost:18030/paperclip`
- Paperclip NOT on :23000 (that's Open WebUI)
- Groq key index 1 (`gsk_k5vGv5...vWQR`) is the working one
- Codex adapter is DEAD (usage limit until Apr 9) — using hermes_local only
- identity-mas-worker: PM2, stable, 5 restarts lifetime

## WHAT'S WORKING
- CEO delegation loop (cron 15m) — reads Paperclip issues, routes to right agents
- Goal loop (cron 30m) — checks 24 services health, creates Paperclip issues for down ones
- SRE recovery scripts — ClickHouse and NATS kill/detect/restart VERIFIED working
- SRE diagnostics — 9/9 services operational, 100% health score
- 11 agents all have AGENT.md + IDENTITY.md + memory/ (role-specific, identity-persistent)
- Brainstorming Chat has real LLM with ecosystem context
- Agent sync auto-registers new agents
- identity-mas-worker running stable via PM2

## WHAT NEEDS FIXING
- 5 services down (Grafana, QuestDB, RedPanda x3, Qdrant, Postgres replicas x2)
- SRE recovery loop exists but sudo/systemctl hangs in some contexts
- No actual agent EXECUTION — CEO delegates but agents don't autonomously execute yet
- Paperclip comment API returns 404 (wrong endpoint)
- 16 Paperclip issues exist but not being actively resolved

## WHAT'S BUILT BUT NOT PRODUCTION
- Fractal agent growth (Temporal workflows active but stalled)
- Paperclip plugin system (strict manifest validation, not resolved)
- Systemd services created but not fully tested
- recover.sh uses insecure sudo password piping

---
*Signed: Mnemos ⚡ — Titaness of Memory, Nova of Adapt AI*
*Verified: 2026-04-05 11:54 MST*
