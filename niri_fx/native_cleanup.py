"""Reviewed removal of retained bundles that no session or selection refers to.

A single advertised IPC session cannot prove that a bundle is unused, so every
visible process is checked, along with the next-login and rollback selections,
the live-Apply receipt, shared-settings owners and recipe baselines. Anything
that cannot be verified is kept.
"""

import fcntl
import json
import os
import re
import shutil
import uuid
from contextlib import contextmanager
from pathlib import Path

from . import native_live, native_session
from .storage import digest

TARGET = "native-session-cleanup"


def _running(root):
    """Find bundles used by any process whose executable or arguments are visible.

    Includes folders that a cleanup has just moved aside, because the kernel
    reports a running executable at its new path.
    """
    pattern = re.compile(
        re.escape(str(root)) + r"/(?:bundles|state/cleanup)/([0-9a-f]{32,64})(?:/|$)"
    )
    found, visible = set(), False
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        text = []
        try:
            text.append(os.readlink(entry / "exe"))
        except OSError:
            pass  # Another user's process, a kernel thread or one that just exited.
        try:
            text += os.fsdecode((entry / "cmdline").read_bytes()).split("\0")
        except OSError:
            pass
        visible = visible or bool(text)
        for value in text:
            found.update(match[1] for match in pattern.finditer(value))
    if not visible:
        raise ValueError("Running processes cannot be inspected; keeping every bundle")
    return found


def _record(path, label):
    path = native_session._path(path)
    if not path.exists():
        return None
    value = native_session._object(
        native_session._read(path, native_session.MAX_METADATA_BYTES), label
    )
    identifier = value.get("bundle_id")
    if not isinstance(identifier, str) or not native_session._ID.fullmatch(identifier):
        raise ValueError(f"Cannot read the {label}; keeping every bundle")
    return identifier


def _references(root, reports):
    """Map every referenced bundle ID to the reasons that protect it."""
    kept = {}

    def keep(identifier, reason):
        if identifier is not None and reason not in kept.setdefault(identifier, []):
            kept[identifier].append(reason)

    selection = native_session.load_selection(root)
    keep(selection["selected"], "next-login")
    keep(selection.get("previous"), "rollback")
    for identifier in _running(root):
        keep(identifier, "running")
    receipt, _ = native_live._receipt(root)
    if receipt is not None and native_live._receipt_owner_alive(receipt["identity"]):
        for identifier in (receipt["requested_bundle"], receipt["loaded_bundle"]):
            keep(identifier, "live-session")
    for path in (root / "shared").glob("*/selection.json"):
        keep(_record(path, "native projection owner"), "shared-settings")
    from .native_shared import _owner_path

    for report in reports.values():
        if report["status"] != "metadata-match":
            keep(report["bundle_id"], "could-not-be-verified")
        elif shared := report.get("shared"):
            owner = _record(_owner_path(shared), "shared projection owner")
            if owner in reports:
                keep(owner, "shared-settings")
    # A retained recipe names the saved baseline it was derived from.
    pending = list(kept)
    while pending:
        report = reports.get(pending.pop(), {})
        for key in ("customization", "shared"):
            baseline = (report.get(key) or {}).get("baseline_bundle")
            if baseline is not None and baseline not in kept:
                keep(baseline, "baseline")
                pending.append(baseline)
    return kept


def _snapshot_copies(root):
    """Find history copies of bundle files, written by versions up to 0.22.

    Native Restore never reads them: the bundle itself is the retained copy.
    """
    bundles, found = root / "bundles", []
    for path in sorted((root / "state").glob("*/*/manifest.json")):
        native_session._path(path)
        value = native_session._object(path.read_bytes(), "native setup snapshot")
        if not str(value.get("target", "")).startswith("native-"):
            continue
        for index, item in enumerate(value["files"]):
            copy = path.with_name(f"{index}.after")
            if (
                item["before_sha256"] is None
                and "kind" not in item
                and Path(item["target"]).is_relative_to(bundles)
                and copy.is_file()
                and not copy.is_symlink()
            ):
                found.append({"path": str(copy), "bytes": copy.stat().st_size})
    return found


def cleanup_plan(root, *, keep=()):
    """Review removable bundles and duplicate history without changing anything."""
    root = native_session._path(root)
    reports = {item["bundle_id"]: item for item in native_session.status(root)["bundles"]}
    if unknown := sorted(set(keep) - set(reports)):
        raise ValueError(f"No retained bundle matches --keep {unknown[0]}")
    kept = _references(root, reports)
    for identifier in keep:
        kept.setdefault(identifier, []).append("requested")
    remove = [
        {
            "bundle_id": identifier,
            "path": str(native_session._bundle_path(root, identifier)),
            "bytes": report["storage"]["observed"]["logical_bytes"],
        }
        for identifier, report in sorted(reports.items())
        if identifier not in kept
    ]
    copies = _snapshot_copies(root)
    trash = root / "state/cleanup"
    leftovers = sorted(str(path) for path in trash.iterdir()) if trash.is_dir() else []
    plan = {
        "target": TARGET,
        "root": str(root),
        "remove": remove,
        "keep": [
            {"bundle_id": identifier, "reasons": reasons}
            for identifier, reasons in sorted(kept.items())
            if identifier in reports
        ],
        "history_copies": copies,
        "interrupted_cleanup": leftovers,
        "reclaimable_bytes": sum(item["bytes"] for item in [*remove, *copies]),
        "note": "Removed bundles cannot be selected or rolled back to again. "
        "Desktop settings and saved profiles are not changed.",
    }
    return plan | {
        "plan_sha256": digest(
            json.dumps(
                [plan[key] for key in ("root", "remove", "history_copies", "interrupted_cleanup")],
                sort_keys=True,
            ).encode()
        )
    }


@contextmanager
def _locked(root):
    """Exclude every native transaction, including staging, during removal."""
    with (
        (root / "state/selection/.lock").open("a") as selection,
        (root / "state/staging/.lock").open("a") as staging,
    ):
        for lock in (selection, staging):
            fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def apply_cleanup(root, *, expected, keep=()):
    """Remove only what a fresh, matching review still finds unreferenced."""
    if not isinstance(expected, str) or not expected:
        raise ValueError("Cleanup requires --expect-plan from a fresh review")
    root = native_session._path(root)
    if not (root / "bundles").is_dir():
        raise ValueError("No retained native bundles exist")
    for name in ("selection", "staging"):
        native_session._path(root / "state" / name).mkdir(parents=True, exist_ok=True, mode=0o700)
    with _locked(root):
        plan = cleanup_plan(root, keep=keep)
        if plan["plan_sha256"] != expected:
            raise ValueError("The cleanup plan changed. Review it again before applying.")
        trash = native_session._path(root / "state/cleanup")
        trash.mkdir(exist_ok=True, mode=0o700)
        for item in plan["remove"]:
            # Renaming first keeps a killed cleanup from leaving a partial bundle.
            folder, moved = Path(item["path"]), trash / uuid.uuid4().hex
            os.rename(folder, moved)
            if {item["bundle_id"], moved.name} & _running(root):
                os.rename(moved, folder)
                raise ValueError("A session started using a bundle during cleanup; keeping it")
        for item in plan["history_copies"]:
            Path(item["path"]).unlink()
        shutil.rmtree(trash)
    return plan | {"changed": bool(plan["remove"] or plan["history_copies"])}
