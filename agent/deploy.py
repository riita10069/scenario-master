"""Idempotent deployment of the Scenario Factory agent layer (OpenAI Agents API).

  python agent/deploy.py apply  [--dry-run] [--gh-variables]   # vault + credentials, saved agents, automations
  python agent/deploy.py rotate [--dry-run]                    # replace the rotating credential secrets

Everything is matched by name (vault, credentials, automations) or by metadata.role (agents) and updated
in place, so re-running converges. Config: agent/agents.yaml + agent/tools.json + instruction files.
`apply` prints the resulting IDs as NAME=value lines; with --gh-variables it also stores them as GitHub repo
variables (`gh variable set`), which agent/launch.py reads in Actions.

Rotation (Day-0 facts): static_bearer (GitHub MCP) updates reach running sessions; environment_variable
updates (GITHUB_TOKEN) reach only sandboxes created afterwards — publish exits 5 and the runner publishes.

Env: OPENAI_API_KEY (or ~/.config/openai/key locally); credential values from the env vars named by
`secret_env` in agents.yaml (GITHUB_TOKEN = GitHub App installation token, SF_OPENAI_KEY).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "agent" / "agents.yaml"
TOOLS = ROOT / "agent" / "tools.json"
SECRET_FIELD = {"static_bearer": "token", "environment_variable": "secret_value"}
VARIABLE = {"vault:steward": "SF_VAULT_ID", "vault:regwatch": "SF_REGWATCH_VAULT_ID",
            "steward": "SF_STEWARD_AGENT_ID", "regwatch": "SF_REGWATCH_AGENT_ID"}


def load_config() -> dict:
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))


def openai_client() -> Any:
    from openai import OpenAI

    key = os.environ.get("OPENAI_API_KEY") or Path("~/.config/openai/key").expanduser().read_text().strip()
    return OpenAI(api_key=key)


def agent_payload(cfg: dict, key: str) -> dict:
    spec = cfg["agents"][key]
    tools = json.loads(TOOLS.read_text(encoding="utf-8"))[spec["tools"]]
    instructions = (ROOT / spec["instructions_file"]).read_text(encoding="utf-8")
    return {"model": cfg["model"], **spec["agent"], "instructions": instructions, "tools": tools}


def credential_auth(cred: dict, dry_run: bool, rotate_only: bool) -> dict:
    """The auth object for create (full) or update (type + secret only). Secrets are redacted in dry runs."""
    auth = dict(cred["auth"])
    if rotate_only:
        auth = {"type": auth["type"]}
    value = os.environ.get(cred["secret_env"], "")
    if not dry_run and not value:
        raise SystemExit(f"env {cred['secret_env']} is required for credential {cred['name']}")
    auth[SECRET_FIELD[auth["type"]]] = f"<redacted: ${cred['secret_env']}>" if dry_run else value
    return auth


def show(action: str, payload: Any) -> None:
    print(f"== {action}")
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))


def summarise_instructions(payload: dict) -> dict:
    return {**payload, "instructions": f"<{len(payload['instructions'])} chars>"}


class Deployer:
    def __init__(self, cfg: dict, dry_run: bool):
        self.cfg, self.dry_run = cfg, dry_run
        self.client = None if dry_run else openai_client()

    def vault(self, key: str) -> str:
        spec = self.cfg["vaults"][key]
        payload = {"name": spec["name"], "metadata": spec["metadata"]}
        if self.dry_run:
            show(f"vault {key} create-or-update", payload)
            return f"<{key}_vault_id>"
        api = self.client.beta.agents.vaults
        found = [v for v in api.list(metadata=spec["metadata"]) if v.name == spec["name"]]
        vault = api.update(found[0].id, **payload) if found else api.create(**payload)
        return vault.id

    def credentials(self, key: str, vault_id: str, rotate_only: bool) -> None:
        specs = [c for c in self.cfg["vaults"][key]["credentials"] if c["rotate"] or not rotate_only]
        existing = {} if self.dry_run else {
            c.name: c.id for c in self.client.beta.agents.vaults.credentials.list(vault_id)}
        for cred in specs:
            cred_id = existing.get(cred["name"])
            if self.dry_run:
                show(f"credential {key}/{cred['name']} {'update' if rotate_only else 'create-or-update'}",
                     {"vault_id": vault_id, "name": cred["name"], "auth": credential_auth(cred, True, rotate_only)})
                continue
            api = self.client.beta.agents.vaults.credentials
            if cred_id:
                api.update(cred_id, vault_id=vault_id, auth=credential_auth(cred, False, rotate_only=True))
            elif rotate_only:
                raise SystemExit(f"credential {key}/{cred['name']} missing; run `deploy.py apply` first")
            else:
                api.create(vault_id, name=cred["name"], auth=credential_auth(cred, False, rotate_only=False))
            print(f"credential {key}/{cred['name']}: {'updated' if cred_id else 'created'}", file=sys.stderr)

    def agent(self, key: str) -> str:
        payload = agent_payload(self.cfg, key)
        if self.dry_run:
            show(f"agent {key} create-or-update", summarise_instructions(payload))
            return f"<{key}_agent_id>"
        api = self.client.beta.agents
        role = payload["metadata"]["role"]
        found = [a for a in api.list() if (a.metadata or {}).get("role") == role
                 and (a.metadata or {}).get("app") == payload["metadata"]["app"]]
        agent = api.update(found[0].id, **payload) if found else api.create(**payload)
        return agent.id

    def automations(self, agent_ids: dict[str, str], vault_ids: dict[str, str]) -> None:
        existing = {} if self.dry_run else {a.name: a.id for a in self.client.beta.agents.automations.list()}
        for spec in self.cfg["automations"]:
            auto = spec["automation"]
            target = {**auto["target"], "agent_id": agent_ids[spec["agent"]]}
            if spec.get("vault"):
                target["vault_ids"] = [vault_ids[spec["vault"]]]
            payload = {**auto, "name": spec["name"], "target": target}
            if self.dry_run:
                show(f"automation {spec['name']} create-or-update", payload)
                continue
            api = self.client.beta.agents.automations
            if spec["name"] in existing:
                update = {k: v for k, v in payload.items() if k != "type"}
                api.update(existing[spec["name"]], **update)
            else:
                api.create(**payload)


def set_variables(ids: dict[str, str], repo: str, use_gh: bool) -> None:
    for name, value in sorted(ids.items()):
        print(f"{name}={value}")
        if use_gh:
            subprocess.run(["gh", "variable", "set", name, "--repo", repo, "--body", value], check=True)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("apply")
    a.add_argument("--dry-run", action="store_true")
    a.add_argument("--gh-variables", action="store_true", help="store IDs as GitHub repo variables via gh")
    r = sub.add_parser("rotate")
    r.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    cfg = load_config()
    d = Deployer(cfg, args.dry_run)
    vault_ids = {key: d.vault(key) for key in sorted(cfg["vaults"])}
    for key, vault_id in vault_ids.items():
        d.credentials(key, vault_id, rotate_only=args.cmd == "rotate")
    if args.cmd == "rotate":
        return 0
    agent_ids = {key: d.agent(key) for key in sorted(cfg["agents"])}
    d.automations(agent_ids, vault_ids)
    ids = {**{VARIABLE[f"vault:{k}"]: v for k, v in vault_ids.items()}, **{VARIABLE[k]: v for k, v in agent_ids.items()}}
    set_variables(ids, os.environ.get("GITHUB_REPOSITORY", cfg["repo"]), args.gh_variables and not args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
