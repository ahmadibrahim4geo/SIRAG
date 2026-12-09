"""Restrictive V10 checks for local Python entrypoints; no external execution or sandbox.

Legacy calls without an explicit V10 contract retain their existing gates.
The host remains responsible for authenticating consent and authorized paths.
"""
import json
from pathlib import Path

AXES = {
    "read_authorized_local", "write_local", "search_public", "read_public",
    "download", "upload", "run", "install", "sync", "spend", "publish",
    "delete", "overwrite", "copy_external", "execute_external", "send",
}


def opted_in(contract):
    return isinstance(contract, dict) and ("scope_v10" in contract or "permissions_v10" in contract)


def _string_list(value):
    return isinstance(value, list) and all(isinstance(x, str) and x.strip() for x in value) and len(set(value)) == len(value)


def require_local_actions(contract, actions):
    if not opted_in(contract):
        return
    allowed, forbidden = contract.get("allowed_actions"), contract.get("forbidden_actions")
    approvals = contract.get("action_approvals", [])
    if not all(_string_list(x) for x in (allowed, forbidden, approvals)):
        raise ValueError("Malformed V10 permission collections")
    if "scope_v10" in contract:
        scope = contract["scope_v10"]
        policy = json.loads((Path(__file__).resolve().parents[1] / "core/scope-contracts/policy-v10.json").read_text(encoding="utf-8"))
        if not isinstance(scope, dict) or set(scope) != set(policy["axes"]) or any(scope[k] not in v for k, v in policy["axes"].items()):
            raise ValueError("Invalid V10 scope")
        if scope["scope"] == "SCOPE-L0" and scope["depth"] != "structural":
            raise ValueError("Invalid L0 depth")
        if scope["scope"] == "SCOPE-L1" and scope["depth"] not in ("structural", "evidence_local"):
            raise ValueError("Invalid L1 depth")
        if (scope["scope"] == "SCOPE-L0" or scope["operation"] == "ADVISE_ONLY") and any(a != "read" for a in actions):
            raise ValueError("V10 local execution forbidden by scope")
    if "permissions_v10" in contract:
        p = contract["permissions_v10"]
        if not isinstance(p, dict) or any(k not in AXES or type(v) is not bool for k, v in p.items()):
            raise ValueError("Invalid V10 permission axes")
    else:
        p = None
    for action in actions:
        axis = {"read": "read_authorized_local", "write": "write_local", "run": "run"}.get(action)
        if not axis or action not in allowed or action in forbidden or (action != "read" and action not in approvals) or (p is not None and p.get(axis) is not True):
            raise ValueError("V10 local operation forbidden: " + action)


def require_output_directory(contract, target):
    if not opted_in(contract):
        return
    paths = contract.get("output_paths_v10")
    if not _string_list(paths) or not paths:
        raise ValueError("V10 explicit output directory required")
    target = Path(target).resolve(strict=False)
    if not any(Path(p).resolve(strict=False) == target for p in paths):
        raise ValueError("V10 output outside task contract")


def bridge_contracts(args):
    spec = args.get("spec") or {}
    if not isinstance(spec, dict):
        spec = {}
    def get_contract(value):
        return value.get("contract") if isinstance(value, dict) else None
    candidates = [args.get("contract"), spec.get("contract"), get_contract(spec.get("options")), get_contract(args.get("session_state")), get_contract(spec.get("session_state"))]
    return [c for c in candidates if opted_in(c)]


def require_translation_memory(contract, args):
    require_local_actions(contract, ("read", "run"))
    project = contract.get("project_id_v10")
    if not isinstance(project, str) or not project.strip() or args.get("project_id") != project or contract.get("translation_memory_consent_v10") is not True:
        raise ValueError("V10 translation memory requires explicit project identity and consent")
    if args.get("allow_cross_project", False) is not False:
        raise ValueError("V10 cross-project memory forbidden")
    units = args.get("units", [])
    if not isinstance(units, list) or any(not isinstance(u, dict) or u.get("project_id") != project for u in units):
        raise ValueError("V10 foreign project unit forbidden")
    action = args.get("sub_action", "lookup")
    if action not in ("lookup", "export_tmx", "export_csv"):
        raise ValueError("Unknown translation memory operation")
    if action in ("export_tmx", "export_csv") and contract.get("translation_memory_export_v10") is not True:
        raise ValueError("V10 translation memory export forbidden")


def require_private_file(contract, target, action):
    """Exact path only, private existing parent, no Git tree or symlink component.

    A preflight restriction, not a race-free OS sandbox. The trusted host must
    provide private filesystem permissions and authenticate the contract.
    """
    if not opted_in(contract) or action not in ("read", "write"):
        raise ValueError("Explicit V10 file policy required")
    require_local_actions(contract, (action,))
    paths = contract.get("input_paths" if action == "read" else "output_paths_v10")
    if not _string_list(paths) or not paths:
        raise ValueError("Explicit V10 file paths required")
    raw = Path(target)
    if not raw.is_absolute() or ".." in raw.parts:
        raise ValueError("Absolute non-traversing private file path required")
    parent = raw.parent.resolve(strict=True)
    if parent != raw.parent or raw.is_symlink() or any(p.is_symlink() for p in raw.parents):
        raise ValueError("Symlink path forbidden")
    if any((p / ".git").exists() or (p / ".git").is_symlink() for p in (parent,*parent.parents)):
        raise ValueError("Research memory must be outside Git")
    if not any(Path(p).is_absolute() and Path(p) == raw for p in paths):
        raise ValueError("V10 file outside task contract")
    if action == "read" and not raw.is_file():
        raise ValueError("Authorized snapshot not found")
    if action == "write" and raw.exists():
        raise ValueError("Existing snapshot cannot be overwritten")
    return raw
