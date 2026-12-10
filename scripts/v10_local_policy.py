"""Restrictive V10 checks for local Python entrypoints; no external execution or sandbox.

Legacy calls without an explicit V10 contract retain their existing gates.
The host remains responsible for authenticating consent and authorized paths.
"""
import json
import os
import stat
from pathlib import Path

AXES = {
    "read_authorized_local", "write_local", "search_public", "read_public",
    "download", "upload", "run", "install", "sync", "spend", "publish",
    "delete", "overwrite", "copy_external", "execute_external", "send",
}


def _reject_unc_or_nul(value):
    s = str(value)
    if not s.strip() or "\x00" in s or s.startswith("\\\\") or s.startswith("//"):
        raise ValueError("UNC, network share, or malformed path forbidden")
    return s


def _is_reparse_point(path: Path) -> bool:
    try:
        info = path.lstat()
    except OSError:
        return False
    if stat.S_ISLNK(info.st_mode):
        return True
    if bool(getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)):
        return True
    if hasattr(path, "is_junction"):
        try:
            if path.is_junction():
                return True
        except OSError:
            pass
    return False


def _same_path_literal(a: Path, b: Path) -> bool:
    return os.path.normcase(str(a)) == os.path.normcase(str(b))


def _expand_windows_short_path(path: Path) -> Path:
    """Expand Windows 8.3 short aliases (e.g. RUNNER~1) without resolving symlinks or junctions."""
    if os.name != "nt":
        return path
    try:
        import ctypes
        raw = str(path)
        size = ctypes.windll.kernel32.GetLongPathNameW(raw, None, 0)
        if size <= 0:
            return path
        buf = ctypes.create_unicode_buffer(size)
        if ctypes.windll.kernel32.GetLongPathNameW(raw, buf, size) > 0:
            return Path(buf.value)
    except Exception:
        pass
    return path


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
    _reject_unc_or_nul(target)
    paths = contract.get("output_paths_v10")
    if not _string_list(paths) or not paths:
        raise ValueError("V10 explicit output directory required")
    raw = Path(target)
    if _is_reparse_point(raw) or any(_is_reparse_point(p) for p in raw.parents):
        raise ValueError("Symlink or junction output path forbidden")
    resolved_target = raw.resolve(strict=False)
    for p in paths:
        _reject_unc_or_nul(p)
    if not any(_same_path_literal(Path(p).resolve(strict=False), resolved_target) for p in paths):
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
    """Exact path only, private existing parent, no Git tree or symlink/junction component.

    A preflight restriction, not a race-free OS sandbox. The trusted host must
    provide private filesystem permissions and authenticate the contract.
    """
    if not opted_in(contract) or action not in ("read", "write"):
        raise ValueError("Explicit V10 file policy required")
    _reject_unc_or_nul(target)
    require_local_actions(contract, (action,))
    paths = contract.get("input_paths" if action == "read" else "output_paths_v10")
    if not _string_list(paths) or not paths:
        raise ValueError("Explicit V10 file paths required")
    raw = Path(target)
    if not raw.is_absolute() or ".." in raw.parts:
        raise ValueError("Absolute non-traversing private file path required")
    if _is_reparse_point(raw) or any(_is_reparse_point(p) for p in raw.parents):
        raise ValueError("Symlink or junction path forbidden")
    parent = raw.parent.resolve(strict=True)
    if not _same_path_literal(parent, _expand_windows_short_path(raw.parent)):
        raise ValueError("Symlink or junction path forbidden")
    if any((p / ".git").exists() or (p / ".git").is_symlink() for p in (parent, *parent.parents)):
        raise ValueError("Research memory must be outside Git")
    raw_long = _expand_windows_short_path(raw.parent) / raw.name
    if not any(
        (not str(p).startswith("\\\\") and not str(p).startswith("//"))
        and Path(p).is_absolute()
        and (
            _same_path_literal(Path(p), raw)
            or _same_path_literal(_expand_windows_short_path(Path(p).parent) / Path(p).name, raw_long)
        )
        for p in paths
    ):
        raise ValueError("V10 file outside task contract")
    if action == "read" and not raw.is_file():
        raise ValueError("Authorized snapshot not found")
    if action == "write" and raw.exists():
        raise ValueError("Existing snapshot cannot be overwritten")
    return raw


def require_v10_cli_contract(contract_or_path, *, actions, read_paths=(), write_paths=()):
    """Opt-in V10 gate for direct Python document/folder CLIs; legacy calls unchanged unless SIRAG_STRICT_V10=1."""
    if contract_or_path is None:
        if os.environ.get("SIRAG_STRICT_V10", "").strip() == "1":
            raise ValueError("SIRAG_STRICT_V10=1 requires an explicit V10 task contract")
        return None
    if isinstance(contract_or_path, (str, Path)):
        _reject_unc_or_nul(contract_or_path)
        cp = Path(contract_or_path)
        if _is_reparse_point(cp) or any(_is_reparse_point(p) for p in cp.parents):
            raise ValueError("Symlink or junction contract path forbidden")
        contract = json.loads(cp.resolve(strict=True).read_text(encoding="utf-8"))
    else:
        contract = contract_or_path
    if not opted_in(contract):
        raise ValueError("Explicit V10 contract required when --v10-contract is supplied")
    require_local_actions(contract, tuple(actions))
    for rp in read_paths:
        if rp is None or str(rp) == "-":
            continue
        _reject_unc_or_nul(rp)
        raw = Path(rp)
        if _is_reparse_point(raw) or any(_is_reparse_point(p) for p in raw.parents):
            raise ValueError("Symlink or junction input path forbidden")
        allowed_in = contract.get("input_paths")
        if not _string_list(allowed_in) or not allowed_in:
            raise ValueError("V10 explicit input_paths required")
        resolved = raw.resolve(strict=True)
        if not any(
            not str(p).startswith("\\\\") and not str(p).startswith("//")
            and _same_path_literal(Path(p).resolve(strict=False), resolved)
            for p in allowed_in
        ):
            raise ValueError("V10 input path outside task contract")
    for wp in write_paths:
        if wp is None:
            continue
        _reject_unc_or_nul(wp)
        raw = Path(wp)
        if _is_reparse_point(raw) or any(_is_reparse_point(p) for p in raw.parents):
            raise ValueError("Symlink or junction output path forbidden")
        allowed_out = contract.get("output_paths_v10")
        if not _string_list(allowed_out) or not allowed_out:
            raise ValueError("V10 explicit output_paths_v10 required")
        resolved = raw.resolve(strict=False)
        if not any(
            not str(p).startswith("\\\\") and not str(p).startswith("//")
            and _same_path_literal(Path(p).resolve(strict=False), resolved)
            for p in allowed_out
        ):
            raise ValueError("V10 output path outside task contract")
        if resolved.exists():
            raise ValueError("V10 output path already exists; overwrite forbidden")
    return contract
