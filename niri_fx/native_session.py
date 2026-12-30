"""Immutable local desktop bundles and reviewed next-login selection.

Preparing a bundle does not select or run it. Selection transactions change only
one small pointer; retained binaries and configuration remain available even
when selecting a different version while a desktop session is still running.
"""

import json
import os
import re
import stat
from itertools import chain
from pathlib import Path

from . import native_build
from .setup import change
from .storage import digest

SCHEMA = 1
_ID = re.compile(r"[0-9a-f]{64}")
MAX_CONFIG_BYTES = 4 * 1024 * 1024
MAX_BINARY_BYTES = 512 * 1024 * 1024
MAX_METADATA_BYTES = 1024 * 1024


def default_root():
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "niri-fx/native"


def _path(value):
    path = Path(value).expanduser().absolute()
    for component in (path, *path.parents):
        if component.is_symlink():
            raise ValueError(f"Native session paths must not be symlinks: {component}")
    return path


def _read(path, limit, *, mode=None):
    path = _path(path)
    with native_build._regular_file(path) as stream:
        before = os.fstat(stream.fileno())
        data = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
    if len(data) > limit:
        raise ValueError(f"Native session input exceeds its size limit: {path}")
    current = path.stat()

    def identity(info):
        return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)

    if identity(before) != identity(after) or identity(after) != identity(current):
        raise ValueError(f"Native session input changed while reading: {path}")
    if mode is not None and stat.S_IMODE(current.st_mode) != mode:
        raise ValueError(f"Unexpected native session file permissions: {path}")
    return data


def _json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def _object(data, label):
    try:
        value = json.loads(data)
    except (ValueError, UnicodeError) as error:
        raise ValueError(f"Invalid {label}") from error
    if not isinstance(value, dict):
        raise ValueError(f"Invalid {label}")
    return value


def _self_contained(data):
    from .native_config import require_self_contained

    require_self_contained(data)


def _bundle_path(root, bundle_id):
    if not isinstance(bundle_id, str) or not _ID.fullmatch(bundle_id):
        raise ValueError("Invalid native session bundle ID")
    return _path(_path(root) / "bundles" / bundle_id)


def _bundle_id(
    binary_sha256, config_sha256, metadata, config_files=None, customization=None, *, shared=None
):
    identity = {
        "binary_sha256": binary_sha256,
        "config_sha256": config_sha256,
        "native_build": metadata,
    }
    if config_files is not None:
        identity["config_files"] = config_files
    if customization is not None:
        identity["customization"] = customization
    if shared is not None:
        identity["shared"] = shared
    return native_build.fingerprint(identity)


def _observed(path, data, mode):
    item = change(path, data, expected_before=data)
    if item["mode"] != mode:
        raise ValueError(f"Unexpected native session file permissions: {path}")
    item["expected_mode"] = mode
    item["regular_only"] = True
    return item


def _bundle_inventory(folder):
    """Read names and types without following links or opening special files."""
    folder = _path(folder)
    if not folder.exists():
        return _json_bytes([])
    if not folder.is_dir():
        raise ValueError("Native bundle storage must be a directory")
    entries = []
    for path in chain((folder,), folder.rglob("*")):
        _path(path)
        info = path.lstat()
        if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
            raise ValueError("Native bundle inventory contains a non-regular file")
        entries.append(
            {
                "path": path.relative_to(folder).as_posix(),
                "directory": stat.S_ISDIR(info.st_mode),
                "mode": stat.S_IMODE(info.st_mode),
            }
        )
        if len(entries) > 512:
            raise ValueError("Native bundle inventory exceeds its size limit")
    return _json_bytes(sorted(entries, key=lambda item: item["path"]))


def _bundle_outputs(folder, outputs):
    """Resume only exact generated files; bind absent files and the whole tree."""
    folder = _path(folder)
    inventory = _bundle_inventory(folder)
    directories = {"."} | {parent.as_posix() for name in outputs for parent in Path(name).parents}
    for entry in json.loads(inventory):
        allowed = directories if entry["directory"] else outputs
        if entry["path"] not in allowed:
            raise ValueError("Incomplete native bundle contains unexpected paths; preserving it")
    changes, observed = [], []
    # The receipt is the completion marker; missing files always precede it.
    for name in [name for name in outputs if name != "bundle.json"] + ["bundle.json"]:
        data = outputs[name]
        path = _path(folder / name)
        mode = 0o755 if name == "bin/niri" else 0o600
        try:
            before = _read(path, len(data), mode=mode) if path.exists() else None
        except ValueError as error:
            raise ValueError(f"Incomplete native bundle cannot be resumed: {error}") from error
        if before is not None and before != data:
            raise ValueError("Incomplete native bundle file differs; preserving it")
        item = change(path, data, expected_before=before)
        item.update(
            mode=mode, regular_only=True, expected_mode=mode if before is not None else None
        )
        observed.append(item)
        if before is None:
            item["retained"] = True
            changes.append(item)
    if _bundle_inventory(folder) != inventory:
        raise ValueError("Native bundle inventory changed during review")
    observed.append(
        {
            "kind": "native-bundle-inventory",
            "logical": str(folder),
            "target": str(folder),
            "before": inventory,
            "after": inventory,
            "mode": None,
        }
    )
    return changes, observed


def inspect_bundle(root, bundle_id):
    """Check owned bytes and frozen desktop build evidence without execution."""
    folder = _bundle_path(root, bundle_id)
    receipt_data = _read(folder / "bundle.json", MAX_METADATA_BYTES, mode=0o600)
    receipt = _object(receipt_data, "native session bundle")
    fields = {
        "schema",
        "bundle_id",
        "binary",
        "config",
        "binary_sha256",
        "config_sha256",
        "native_build",
        "source_manifest_sha256",
    }
    config_files = receipt.get("config_files")
    customization = receipt.get("customization")
    shared = receipt.get("shared")
    if receipt.get("schema") == 4:
        fields.add("shared")
    if receipt.get("schema") == 3:
        fields.add("customization")
    if receipt.get("schema") in (2, 3, 4):
        fields.add("config_files")
        if (
            not isinstance(config_files, dict)
            or not 1 <= len(config_files) <= 128
            or config_files.get("config.kdl") != receipt.get("config_sha256")
            or any(
                not re.fullmatch(r"config\.kdl|config/[0-9]{4}\.kdl", name)
                or not isinstance(value, str)
                or not _ID.fullmatch(value)
                for name, value in config_files.items()
            )
        ):
            raise ValueError("Invalid native session configuration file map")
    if (
        set(receipt) != fields
        or type(receipt["schema"]) is not int
        or receipt["schema"] not in (1, 2, 3, 4)
        or receipt["bundle_id"] != bundle_id
        or receipt["binary"] != "bin/niri"
        or receipt["config"] != "config.kdl"
        or any(
            not isinstance(receipt[key], str) or not _ID.fullmatch(receipt[key])
            for key in ("binary_sha256", "config_sha256", "source_manifest_sha256")
        )
        or _bundle_id(
            receipt["binary_sha256"],
            receipt["config_sha256"],
            receipt["native_build"],
            config_files,
            customization,
            shared=shared,
        )
        != bundle_id
    ):
        raise ValueError("Native session bundle identity is invalid")
    binary, config = folder / "bin/niri", folder / "config.kdl"
    binary_data = _read(binary, MAX_BINARY_BYTES, mode=0o755)
    config_data = _read(config, MAX_CONFIG_BYTES, mode=0o600)
    if (
        digest(binary_data) != receipt["binary_sha256"]
        or digest(config_data) != receipt["config_sha256"]
    ):
        raise ValueError("Native session bundle contents changed")
    config_evidence = [(config, config_data)]
    if config_files is None:
        _self_contained(config_data)
    else:
        from .native_config import inspect_snapshot

        files = {"config.kdl": config_data}
        remaining = 16 * 1024 * 1024 - len(config_data)
        for name, expected in config_files.items():
            if name == "config.kdl":
                continue
            data = _read(folder / name, min(MAX_CONFIG_BYTES, remaining), mode=0o600)
            if digest(data) != expected:
                raise ValueError("Native session included configuration changed")
            files[name] = data
            remaining -= len(data)
            config_evidence.append((folder / name, data))
        inspect_snapshot("config.kdl", files)
    provenance = folder / "provenance"
    manifest_data = _read(provenance / "manifest.json", MAX_METADATA_BYTES, mode=0o600)
    manifest = _object(manifest_data, "frozen native build manifest")
    if (
        manifest.get("binary") != "../bin/niri"
        or manifest.get("source") != "."
        or manifest.get("binary_sha256") != receipt["binary_sha256"]
        or manifest.get("native_build") != receipt["native_build"]
    ):
        raise ValueError("Native session build evidence changed")
    metadata = receipt["native_build"]
    if not isinstance(metadata, dict) or not isinstance(metadata.get("inputs"), dict):
        raise ValueError("Invalid native session build metadata")
    variant = metadata["inputs"].get("variant")
    if not isinstance(variant, str) or variant not in native_build.STACKS:
        raise ValueError("Invalid native session build variant")
    public_recipe = None
    if receipt["schema"] == 3:
        from .native_customization import validate_customization

        baseline = folder / "customization/base-config.kdl"
        baseline_data = _read(baseline, MAX_CONFIG_BYTES, mode=0o600)
        public_recipe = validate_customization(customization, files, baseline_data, variant=variant)
        config_evidence.append((baseline, baseline_data))
    if receipt["schema"] == 4:
        from .native_shared import FILES, validate_shared

        assets = {}
        for key, name in FILES.items():
            path = folder / name
            assets[key] = _read(path, MAX_CONFIG_BYTES, mode=0o600)
            config_evidence.append((path, assets[key]))
        public_recipe = validate_shared(
            root, shared, receipt["binary_sha256"], assets, variant=variant
        )
    evidence = [(provenance / "manifest.json", manifest_data)]
    evidence.append(
        (
            provenance / "Cargo.lock",
            _read(provenance / "Cargo.lock", MAX_METADATA_BYTES, mode=0o600),
        )
    )
    for name in native_build.patch_sequence(metadata["inputs"]):
        path = provenance / "experimental" / name
        evidence.append((path, _read(path, MAX_CONFIG_BYTES, mode=0o600)))
    report = native_build.inspect(
        provenance / "manifest.json",
        source=provenance,
        repository=provenance,
        desktop=True,
        pinned_revision=False,
    )
    if report["status"] != "metadata-match":
        raise ValueError("Native session bundle failed inspection: " + "; ".join(report["reasons"]))
    # Bind the second reader used by the shared inspector to the same evidence.
    observed = [_observed(binary, binary_data, 0o755)]
    observed.extend(_observed(path, data, 0o600) for path, data in config_evidence)
    observed.extend(_observed(path, data, 0o600) for path, data in evidence)
    observed.append(_observed(folder / "bundle.json", receipt_data, 0o600))
    result = {
        "bundle_id": bundle_id,
        "binary": str(binary),
        "config": str(config),
        "binary_sha256": receipt["binary_sha256"],
        "config_sha256": receipt["config_sha256"],
        "config_file_count": len(config_files) if config_files is not None else 1,
        "build_id": report["build_id"],
        "variant": report["variant"],
        "swap_supported": "niri-swap.patch" in native_build.patch_sequence(metadata["inputs"]),
        "desktop_prerequisites": report["desktop_prerequisites"],
        "runtime_acceptance": "not_assessed",
        "physical_desktop_acceptance": "not_assessed",
        "observed": observed,
    }
    if public_recipe is not None:
        result["customization"] = public_recipe
    if shared is not None:
        result.update(
            shared=shared,
            recovery_config=str(config),
            recovery_config_sha256=receipt["config_sha256"],
            config=shared["runtime_config"],
            config_sha256=shared["runtime_sha256"],
        )
    return result


def _plan(target, selection, changes, observed, *, config=None, binary=None, notes=()):
    for item in [*changes, *observed]:
        item["regular_only"] = True
    return {
        "target": target,
        "selection": selection,
        "notes": list(notes),
        "changes": changes,
        "observed": observed,
        "validation_config": config,
        "validation_binary": binary,
    }


def stage_plan(
    manifest, source, repository, config, root, *, snapshot_includes=False, patch_directory=None
):
    """Review a desktop build and copy a closed configuration on Apply."""
    manifest, source, repository, config, root = map(
        _path, (manifest, source, repository, config, root)
    )
    raw_manifest = _read(manifest, MAX_METADATA_BYTES)
    record = _object(raw_manifest, "native build manifest")
    binary_value = record.get("binary")
    if not isinstance(binary_value, str) or not binary_value:
        raise ValueError("Native build manifest has no binary path")
    binary = _path(manifest.parent / binary_value)
    binary_data = _read(binary, MAX_BINARY_BYTES)
    if not binary.stat().st_mode & 0o111:
        raise ValueError("Native candidate binary is not executable")
    config_snapshot = None
    if snapshot_includes:
        from .native_config import snapshot

        config_snapshot = snapshot(config)
        config_outputs = config_snapshot["files"]
        config_data = config_outputs["config.kdl"]
    else:
        config_data = _read(config, MAX_CONFIG_BYTES)
        _self_contained(config_data)
        config_outputs = {"config.kdl": config_data}
    provenance = [
        (source / "Cargo.lock", _read(source / "Cargo.lock", MAX_METADATA_BYTES), "Cargo.lock")
    ]
    inputs = (
        record.get("native_build", {}).get("inputs", {})
        if isinstance(record.get("native_build"), dict)
        else {}
    )
    variant = inputs.get("variant") if isinstance(inputs, dict) else None
    if not isinstance(variant, str) or variant not in native_build.STACKS:
        raise ValueError("Native candidate has no supported versioned build metadata")
    patch_root = (
        _path(patch_directory) if patch_directory is not None else repository / "experimental"
    )
    for name in native_build.patch_sequence(inputs):
        path = patch_root / name
        provenance.append((path, _read(path, MAX_CONFIG_BYTES), "experimental/" + name))
    report = native_build.inspect(
        manifest, source=source, repository=repository, desktop=True, patch_directory=patch_root
    )
    if report["status"] != "metadata-match":
        raise ValueError("Candidate cannot be staged: " + "; ".join(report["reasons"]))
    if digest(binary_data) != record["binary_sha256"]:
        raise ValueError("Candidate binary changed during review")
    config_sha = digest(config_data)
    config_files = (
        {name: digest(data) for name, data in config_outputs.items()} if config_snapshot else None
    )
    bundle_id = _bundle_id(
        record["binary_sha256"], config_sha, record["native_build"], config_files
    )
    folder = _bundle_path(root, bundle_id)
    source_observed = [
        _observed(path, data, stat.S_IMODE(path.stat().st_mode))
        for path, data in [(manifest, raw_manifest), (binary, binary_data)]
        + ([] if config_snapshot else [(config, config_data)])
        + [(path, data) for path, data, _ in provenance]
    ]
    if config_snapshot:
        source_observed.extend(config_snapshot["observed"])
    selection = {"bundle_id": bundle_id, "build_id": report["build_id"], "variant": variant}
    if config_snapshot:
        selection["configuration"] = {
            "file_count": len(config_outputs),
            "fingerprint": config_snapshot["fingerprint"],
            "sources": [
                {"path": item["logical"], "sha256": digest(item["before"])}
                for item in config_snapshot["observed"]
            ],
            "missing_optional": config_snapshot["missing_optional"],
        }
    notes = [
        "Stages a separate desktop bundle; does not change the next-login selection.",
        "Apply validates the copied config with this trusted candidate executable.",
    ]
    if (folder / "bundle.json").exists():
        try:
            existing = inspect_bundle(root, bundle_id)
        except (OSError, ValueError) as error:
            raise ValueError(
                f"A damaged copy of this session already exists at {folder}: {error}. "
                "Move that folder aside, then review again"
            ) from error
        return _plan(
            "native-session-stage",
            selection,
            [],
            source_observed + existing["observed"],
            notes=notes,
        )
    receipt = {
        "schema": 2 if config_snapshot else SCHEMA,
        "bundle_id": bundle_id,
        "binary": "bin/niri",
        "config": "config.kdl",
        "binary_sha256": record["binary_sha256"],
        "config_sha256": config_sha,
        "native_build": record["native_build"],
        "source_manifest_sha256": digest(raw_manifest),
    }
    if config_files is not None:
        receipt["config_files"] = config_files
    outputs = [(folder / "bin/niri", binary_data, 0o755)]
    outputs.extend((folder / name, data, 0o600) for name, data in config_outputs.items())
    outputs.extend(
        (folder / "provenance" / relative, data, 0o600) for _, data, relative in provenance
    )
    outputs.append(
        (
            folder / "provenance/manifest.json",
            _json_bytes(record | {"binary": "../bin/niri", "source": "."}),
            0o600,
        )
    )
    # The completion marker is written last; only complete bundles can be selected.
    outputs.append((folder / "bundle.json", _json_bytes(receipt), 0o600))
    changes, destination_observed = _bundle_outputs(
        folder, {path.relative_to(folder).as_posix(): data for path, data, _ in outputs}
    )
    return _plan(
        "native-session-stage",
        selection,
        changes,
        source_observed + destination_observed,
        config=str(folder / "config.kdl"),
        binary=str(folder / "bin/niri"),
        notes=notes,
    )


def _parse_selection(raw):
    if raw is None:
        return {"schema": SCHEMA, "selected": None}
    value = _object(raw, "native session selection")
    if (
        set(value) not in ({"schema", "selected"}, {"schema", "selected", "previous"})
        or type(value["schema"]) is not int
        or value["schema"] != SCHEMA
        or any(
            item is not None and (not isinstance(item, str) or not _ID.fullmatch(item))
            for key, item in value.items()
            if key != "schema"
        )
    ):
        raise ValueError("Invalid native session selection")
    return value


def load_selection(root):
    """Missing history differs from a recorded previous no-selection state."""
    path = _path(_path(root) / "selection.json")
    raw = _read(path, MAX_METADATA_BYTES, mode=0o600) if path.exists() else None
    return _parse_selection(raw)


def _selection_plan(root, bundle_id, *, rollback=False):
    root = _path(root)
    path = _path(root / "selection.json")
    raw_before = _read(path, MAX_METADATA_BYTES, mode=0o600) if path.exists() else None
    before = _parse_selection(raw_before)
    if rollback:
        if "previous" not in before:
            raise ValueError("No previous native session selection is available")
        bundle_id = before["previous"]
    selected = inspect_bundle(root, bundle_id) if bundle_id is not None else None
    if selected is not None and selected.get("shared") is not None:
        from .native_shared import selection_plan

        return selection_plan(root, bundle_id)
    after = (
        before
        if before["selected"] == bundle_id
        else {"schema": SCHEMA, "selected": bundle_id, "previous": before["selected"]}
    )
    item = change(path, _json_bytes(after), expected_before=raw_before)
    item["mode"] = 0o600
    if raw_before is not None:
        item["expected_mode"] = 0o600
    observed = ([*selected["observed"]] if selected else []) + [item]
    changes = [item] if before != after else []
    return _plan(
        "native-session-selection",
        after,
        changes,
        observed,
        config=selected["config"] if selected else None,
        binary=selected["binary"] if selected else None,
        notes=[
            "Updates the retained next-login selection.",
            "Previously staged bundles remain available for rollback.",
        ],
    )


def select_plan(root, bundle_id):
    return _selection_plan(root, bundle_id)


def rollback_plan(root):
    return _selection_plan(root, None, rollback=True)


def _condition(root, bundle_id):
    """Name why a bundle that failed inspection cannot be used."""
    try:
        return "damaged" if _bundle_path(root, bundle_id).exists() else "missing"
    except (OSError, ValueError):
        return "damaged"


def selection_problem(root):
    """Describe an unusable next-login selection; None also covers no selection."""
    try:
        selected = load_selection(root)["selected"]
    except (OSError, ValueError) as error:
        return {"condition": "unreadable", "bundle_id": None, "reason": str(error)}
    if selected is None:
        return None
    try:
        inspect_bundle(root, selected)
    except (OSError, ValueError) as error:
        return {
            "condition": _condition(root, selected),
            "bundle_id": selected,
            "reason": str(error),
        }
    return None


def _settings_mode(root, bundle_id):
    """Read a broken bundle's settings owner for display only; None is unknown."""
    try:
        path = _bundle_path(root, bundle_id) / "bundle.json"
        receipt = _object(_read(path, MAX_METADATA_BYTES), "native session bundle")
    except (OSError, ValueError):
        return None
    return "shared" if receipt.get("shared") else "saved"


def repair_plan(root):
    """Leave an unusable selection for the verified previous bundle, or for none.

    Unlike rollback, the unusable bundle does not become the new rollback entry:
    adoption and tool updates inspect both entries and would refuse it. Its files
    are never changed. Nothing here chooses a bundle the user had not selected.
    """
    root = _path(root)
    problem = selection_problem(root)
    if problem is None:
        raise ValueError("The next-login selection does not need recovery")
    if problem["condition"] == "unreadable":
        raise ValueError(f"The next-login selection cannot be read: {problem['reason']}")
    path = _path(root / "selection.json")
    raw = _read(path, MAX_METADATA_BYTES, mode=0o600)
    selection = _parse_selection(raw)
    if selection["selected"] != problem["bundle_id"]:
        raise ValueError("The next-login selection changed during recovery review")
    target = selection.get("previous")
    try:
        previous = inspect_bundle(root, target) if target else None
    except (OSError, ValueError):
        previous = None
    before = _settings_mode(root, problem["bundle_id"])
    after = None if previous is None else "shared" if previous.get("shared") else "saved"
    if previous is None:
        plan = _plan("native-session-repair", {}, [], [])
        identifier = None
    elif after == "shared":
        from .native_shared import recovery_plan, selection_plan

        # Shared files record the bundle that last wrote them. When that is the
        # unusable build, their ownership cannot be proven: leave them alone and
        # select the previous version's closed copy instead of overwriting them.
        try:
            plan = selection_plan(root, target)
        except (OSError, ValueError):
            plan = recovery_plan(root, target)
            after = "saved"
        identifier = plan["selection"]["bundle_id"]
    else:
        plan = _plan(
            "native-session-repair",
            {},
            [],
            [*previous["observed"]],
            config=previous["config"],
            binary=previous["binary"],
        )
        identifier = target
    repaired = {"schema": SCHEMA, "selected": identifier}
    item = change(path, _json_bytes(repaired), expected_before=raw)
    item.update(mode=0o600, expected_mode=0o600, regular_only=True)
    for key in ("changes", "observed"):
        plan[key] = [entry for entry in plan[key] if entry["logical"] != str(path)] + [item]
    notes = [
        f"The selected build is {problem['condition']}. Its remaining files are not changed.",
        "Selects your previous NiriFX version for the next login."
        if previous
        else "No earlier version can be used. Clears the selection; choose stock Niri at the next "
        "login, or set up the installed package again after reopening Studio.",
        "Removes the unusable build from rollback history so later updates are not blocked.",
    ]
    if after == "saved" and before != "saved":
        notes.append(
            "Settings change: the previous version uses its own saved copy of your Niri settings. "
            "Later edits to your normal Niri settings will not reach it. NiriFX's shared effect "
            "files stay unchanged, and sharing again can be refused while they belong to the "
            "unusable build."
        )
    elif after == "shared" and before != "shared":
        notes.append(
            "Settings change: the previous version follows your normal Niri settings and updates "
            "NiriFX's generated effect files."
        )
    elif previous is None:
        notes.append("Saved profiles stay available. Your normal Niri settings are not changed.")
    plan["target"] = "native-session-repair"
    plan["selection"] = plan["selection"] | repaired
    plan["selection"].pop("previous", None)
    plan["selection"]["recovery"] = {
        "condition": problem["condition"],
        "from": problem["bundle_id"],
        "settings_before": before,
        "settings_after": after,
    }
    plan["notes"] = notes + plan["notes"]
    plan["activation"] = "next-login"
    return plan


def status(root, *, socket_path=None):
    """Inspect retained files and the explicitly advertised session without activation."""
    from .native_runtime import inspect_running
    from .native_storage import inspect_storage

    root = _path(root)
    selection = load_selection(root)
    bundles = []
    parent = _path(root / "bundles")
    identifiers = {value for key, value in selection.items() if key != "schema" and value}
    if parent.exists():
        identifiers.update(folder.name for folder in parent.iterdir() if _ID.fullmatch(folder.name))
    for bundle_id in sorted(identifiers):
        try:
            report = inspect_bundle(root, bundle_id)
            report.pop("observed")
            report["status"] = "metadata-match"
        except (OSError, ValueError, UnicodeError) as error:
            report = {
                "bundle_id": bundle_id,
                "status": "unavailable",
                "condition": _condition(root, bundle_id),
                "reason": str(error),
            }
        report["storage"] = inspect_storage(parent / bundle_id)
        bundles.append(report)
    running = inspect_running(
        [report for report in bundles if report["status"] == "metadata-match"],
        socket_path=socket_path,
    )
    # A damaged retained bundle cannot establish a running match, but it should
    # not make its live process look like an unrelated external installation.
    if running["status"] == "external" and running.get("binary"):
        binary = Path(running["binary"])
        if any(
            report["status"] == "unavailable"
            and binary.is_relative_to(Path(os.path.abspath(parent / report["bundle_id"])))
            for report in bundles
        ):
            running = running | {
                "status": "unknown",
                "bundle_id": None,
                "detail": "The advertised executable belongs to a retained bundle that could "
                "not be verified. Its running bundle identity remains unknown.",
            }
    for report in bundles:
        bundle_id = report["bundle_id"]
        report["roles"] = [
            name
            for name, matches in (
                ("next-login", selection["selected"] == bundle_id),
                ("rollback", selection.get("previous") == bundle_id),
                ("running", running["status"] == "matched" and running["bundle_id"] == bundle_id),
            )
            if matches
        ]
    return {
        "schema": SCHEMA,
        "root": str(root),
        "selection": selection,
        "bundles": bundles,
        "running": running,
        "note": (
            "Selection applies at the next NiriFX login. Running identity covers only the "
            "advertised IPC session; an empty role list does not establish that a bundle "
            "is unused. No files or desktop settings are changed."
        ),
    }
