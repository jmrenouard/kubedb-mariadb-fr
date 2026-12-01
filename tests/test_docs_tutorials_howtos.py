#!/usr/bin/env python3
"""Automated verification tests for French-only KubeDB Operator (MySQL & MariaDB) v2026.11.15 docs."""

from __future__ import annotations

import pathlib
import re
import shutil
import subprocess
import sys
import textwrap
from typing import Any

import pytest
import yaml

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCS_DIR = REPO_ROOT / "docs"
MKDOCS_CONFIG = REPO_ROOT / "mkdocs.yml"
README_PATH = REPO_ROOT / "README.md"

FR_SECTIONS = (
    "01-tutoriels",
    "02-guides-pratiques",
    "03-reference",
    "04-explications",
)

EXPECTED_DOC_COUNT = 76
EXPECTED_MERMAID_COUNT = 22
EXPECTED_STATIC_ASSET_COUNT = 41
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

FORBIDDEN_LEGACY_PATHS = (
    REPO_ROOT / "docs" / "en",
    REPO_ROOT / "docs" / "fr",
    REPO_ROOT / "en",
    REPO_ROOT / "fr",
    REPO_ROOT / "images",
    REPO_ROOT / "en_combined.md",
    REPO_ROOT / "fr_combined.md",
)

VALID_MERMAID_HEADERS = re.compile(
    r"^\s*(?:flowchart(?:-elk)?|graph\s+(?:TD|TB|LR|RL|BT)|sequenceDiagram|"
    r"stateDiagram(?:-v2)?|classDiagram|erDiagram|gantt|pie|gitGraph|"
    r"mindmap|timeline|xychart-beta)\b"
)

ALLOWED_K8S_KINDS = {
    "MariaDB",
    "MariaDBVersion",
    "MariaDBOpsRequest",
    "MariaDBAutoscaler",
    "MariaDBMigration",
    "MariaDBArchiver",
    "MySQL",
    "MySQLVersion",
    "MySQLOpsRequest",
    "MySQLAutoscaler",
    "MySQLDatabase",
    "MySQLMigration",
    "Kubedb",
    "Branch",
    "BranchWork",
    "AppBinding",
    "BackupStorage",
    "RetentionPolicy",
    "BackupConfiguration",
    "BackupBlueprint",
    "BackupSession",
    "RestoreSession",
    "Repository",
    "Recommendation",
    "MaintenanceWindow",
    "ClusterMaintenanceWindow",
    "ApprovalPolicy",
    "Secret",
    "ConfigMap",
    "Service",
    "ServiceAccount",
    "Role",
    "RoleBinding",
    "ClusterRole",
    "ClusterRoleBinding",
    "Issuer",
    "ClusterIssuer",
    "PlacementPolicy",
    "Project",
    "Cluster",
    "ManagedClusterAddOn",
    "ClusterManagementAddOn",
    "AddOnTemplate",
    "SliceConfig",
    "StorageClass",
    "VolumeSnapshotClass",
    "Namespace",
    "Job",
    "ServiceMonitor",
    "Prometheus",
    "GrafanaDashboard",
    "Deployment",
    "StatefulSet",
    "Pod",
    "Ingress",
    "NetworkPolicy",
    "CiliumNetworkPolicy",
    "PersistentVolumeClaim",
    "PersistentVolume",
    "Application",
    "GitRepository",
    "HelmRepository",
    "Kustomization",
    "HelmRelease",
}

FORBIDDEN_TERMS_RE = re.compile(
    r"\b(?:di[aá]taxis|asd[-\s]?st[ef]100|st[ef][-\s]?100|"
    r"simplified\s+technical\s+english|fran[cç]ais\s+technique\s+simplifi[eé]|"
    r"quadrants?|ACTION_LOGBOOK(?:\.md)?|RCA_REGISTER(?:\.md)?|"
    r"ACT-\d+|RCA-\d+|IMP-\d+|APP-\d+|IDEA-\d+)\b",
    re.IGNORECASE,
)

FR_TRANSLATION_DEFECT_RE = re.compile(
    r"(MariaDBOpsDemande|SauvegardeStockage|SauvegardeConfiguration|"
    r"pirater KubeDB|stanadlone|"
    r"spécification\.(?:configuration|stockage|version|secret|source|cible)|"
    r"statut\.(?:phase|observedGeneration|conditions)|"
    r"\bBefore You Begin\b|\bNext Steps\b|Maintenant, attends)",
    re.IGNORECASE,
)

LOCAL_DOCS_CHECK_FR = (
    pathlib.Path.home()
    / ".gemini"
    / "config"
    / "skills"
    / "diataxis-docs"
    / "scripts"
    / "diataxis_check_fr.py"
)
LOCAL_RENDER_MERMAID = (
    pathlib.Path.home()
    / ".gemini"
    / "config"
    / "skills"
    / "diataxis-docs"
    / "scripts"
    / "render_mermaid_png.py"
)


class _MkDocsSafeLoader(yaml.SafeLoader):
    """Safe YAML loader supporting MkDocs !!python/name: tags."""


def _construct_python_name(
    loader: yaml.SafeLoader, tag_suffix: str, node: yaml.Node
) -> str:
    """Return tag suffix string for MkDocs python/name tags."""
    return tag_suffix


_MkDocsSafeLoader.add_multi_constructor(
    "tag:yaml.org,2002:python/name:", _construct_python_name
)


def _load_mkdocs_config() -> dict[str, Any]:
    """Load mkdocs.yml safely with support for !!python/name: tags."""
    raw = MKDOCS_CONFIG.read_text(encoding="utf-8")
    data = yaml.load(raw, Loader=_MkDocsSafeLoader)
    assert isinstance(data, dict), "mkdocs.yml must parse to a YAML mapping"
    return data


def _collect_nav_paths(node: Any) -> list[str]:
    """Recursively extract all Markdown file paths declared in mkdocs.yml nav."""
    paths: list[str] = []
    if isinstance(node, str) and node.endswith(".md"):
        paths.append(node)
    elif isinstance(node, list):
        for item in node:
            paths.extend(_collect_nav_paths(item))
    elif isinstance(node, dict):
        for value in node.values():
            paths.extend(_collect_nav_paths(value))
    return paths


def _iter_docs_markdown() -> list[pathlib.Path]:
    """Return sorted Markdown files inside docs/."""
    return sorted(DOCS_DIR.rglob("*.md"))


def _parse_fenced_blocks(text: str) -> list[dict[str, Any]]:
    """Parse CommonMark fenced code blocks and assert every fence closes cleanly."""
    blocks: list[dict[str, Any]] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    open_line = 0
    indent = ""
    lang = ""
    buf: list[str] = []

    for idx, line in enumerate(text.splitlines(), start=1):
        if not in_fence:
            match = re.match(r"^([ ]*)(`{3,}|~{3,})(.*)$", line)
            if not match:
                continue
            ind, marker, info = match.groups()
            if marker[0] == "`" and "`" in info:
                continue
            in_fence = True
            fence_char = marker[0]
            fence_len = len(marker)
            open_line = idx
            indent = ind
            lang_tok = info.strip().split()[0].lower() if info.strip() else ""
            lang = lang_tok.lstrip(".")
            buf = []
        else:
            if re.match(
                rf"^[ \t]*{re.escape(fence_char)}{{{fence_len},}}[ \t]*$", line
            ):
                blocks.append(
                    {
                        "open_line": open_line,
                        "close_line": idx,
                        "indent": indent,
                        "lang": lang,
                        "body": "\n".join(buf),
                    }
                )
                in_fence = False
            else:
                buf.append(line)

    assert not in_fence, f"Unclosed Markdown code fence starting at line {open_line}"
    return blocks


def test_zero_english_or_legacy_doc_paths_exist() -> None:
    """Confirm no English or legacy v2026.7.10 documentation paths remain."""
    existing = [
        p.relative_to(REPO_ROOT).as_posix()
        for p in FORBIDDEN_LEGACY_PATHS
        if p.exists()
    ]
    assert existing == [], f"Unexpected English or legacy paths found: {existing}"


def test_canonical_french_structure_and_mkdocs_nav_parity() -> None:
    """Verify all 76 canonical French pages exist and align 1:1 with mkdocs.yml nav."""
    assert (DOCS_DIR / "index.md").is_file(), "Missing docs/index.md"
    for section in FR_SECTIONS:
        section_dir = DOCS_DIR / section
        assert section_dir.is_dir(), f"Missing docs/{section}/"
        assert (section_dir / "index.md").is_file(), f"Missing docs/{section}/index.md"

    disk_files = {p.relative_to(DOCS_DIR).as_posix() for p in _iter_docs_markdown()}
    assert len(disk_files) == EXPECTED_DOC_COUNT, (
        f"Expected {EXPECTED_DOC_COUNT} French docs, found {len(disk_files)}"
    )

    cfg = _load_mkdocs_config()
    assert cfg.get("theme", {}).get("language") == "fr"
    plugins = cfg.get("plugins", [])
    assert not any(
        isinstance(plugin, dict) and "i18n" in plugin for plugin in plugins
    ), "Mono-lingual French mkdocs.yml must not enable i18n"

    nav_files = _collect_nav_paths(cfg.get("nav"))
    assert len(nav_files) == len(set(nav_files)), "Duplicate entries in mkdocs.yml nav"
    assert set(nav_files) == disk_files, (
        f"mkdocs.yml nav mismatch: missing={sorted(disk_files - set(nav_files))}, "
        f"extra={sorted(set(nav_files) - disk_files)}"
    )


def test_relative_links_and_all_static_assets_referenced() -> None:
    """Verify all relative links resolve and all 41 static assets are referenced."""
    arch_assets = sorted((DOCS_DIR / "assets" / "architecture").glob("*"))
    shot_assets = sorted((DOCS_DIR / "assets" / "screenshots").glob("*"))
    static_assets = {p.resolve() for p in [*arch_assets, *shot_assets] if p.is_file()}
    assert len(static_assets) == EXPECTED_STATIC_ASSET_COUNT, (
        f"Expected {EXPECTED_STATIC_ASSET_COUNT} static assets, found {len(static_assets)}"
    )

    link_re = re.compile(r"!?\[[^\]]*\]\(([^)\n]+)\)")
    broken: list[str] = []
    referenced_assets: set[pathlib.Path] = set()

    for md in [*_iter_docs_markdown(), README_PATH]:
        text = md.read_text(encoding="utf-8")
        blocks = _parse_fenced_blocks(text)
        fenced_lines = {
            ln
            for blk in blocks
            for ln in range(int(blk["open_line"]), int(blk["close_line"]) + 1)
        }
        for lineno, line in enumerate(text.splitlines(), start=1):
            if lineno in fenced_lines:
                continue
            cleaned = re.sub(r"`[^`]*`", " ", line)
            for match in link_re.finditer(cleaned):
                target = (
                    match.group(1).strip().split()[0].split("#")[0].split("?")[0]
                )
                if not target or re.match(r"^(?:https?|mailto|ftp):", target, re.I):
                    continue
                resolved = (md.parent / target).resolve()
                if not resolved.exists():
                    broken.append(f"{md.relative_to(REPO_ROOT)}:{lineno} -> {target}")
                elif resolved in static_assets:
                    referenced_assets.add(resolved)

    assert broken == [], f"Broken relative links found: {broken}"
    unreferenced = sorted(
        p.relative_to(REPO_ROOT).as_posix() for p in static_assets - referenced_assets
    )
    assert unreferenced == [], f"Unreferenced static assets found: {unreferenced}"


def test_mermaid_blocks_and_offline_pngs_valid() -> None:
    """Verify all 22 column-0 Mermaid blocks have valid embedded offline PNG files."""
    image_re = re.compile(r"^\s*!\[[^\]]*\]\(([^)\n]+)\)\s*$")
    mermaid_count = 0

    for md in _iter_docs_markdown():
        text = md.read_text(encoding="utf-8")
        lines = text.splitlines()
        rel = md.relative_to(REPO_ROOT).as_posix()

        for blk in _parse_fenced_blocks(text):
            if blk["lang"] != "mermaid":
                continue
            mermaid_count += 1
            assert blk["indent"] == "", f"Indented Mermaid block at {rel}:{blk['open_line']}"
            first_line = next(
                (
                    ln
                    for ln in str(blk["body"]).splitlines()
                    if ln.strip() and not ln.strip().startswith("%%")
                ),
                "",
            )
            assert VALID_MERMAID_HEADERS.match(first_line), (
                f"Invalid Mermaid header at {rel}:{blk['open_line']}: {first_line}"
            )

            probe = int(blk["close_line"])
            while probe < len(lines) and not lines[probe].strip():
                probe += 1
            assert probe < len(lines), f"Missing embedded PNG after {rel}:{blk['close_line']}"
            img_match = image_re.match(lines[probe])
            assert img_match, f"Expected PNG embed after {rel}:{blk['close_line']}"
            png_target = img_match.group(1).strip()
            assert png_target.endswith(".png"), f"Expected .png target in {rel}:{probe + 1}"
            png_path = (md.parent / png_target).resolve()
            assert png_path.is_file(), f"Missing PNG file {png_path} referenced in {rel}"
            with png_path.open("rb") as handle:
                assert handle.read(len(PNG_MAGIC)) == PNG_MAGIC, (
                    f"Invalid PNG magic header in {png_path}"
                )

    assert mermaid_count == EXPECTED_MERMAID_COUNT, (
        f"Expected {EXPECTED_MERMAID_COUNT} Mermaid diagrams, found {mermaid_count}"
    )

    diagram_pngs = sorted((DOCS_DIR / "assets" / "diagrams").glob("*.png"))
    assert len(diagram_pngs) == EXPECTED_MERMAID_COUNT, (
        f"Expected {EXPECTED_MERMAID_COUNT} PNG files in docs/assets/diagrams/, "
        f"found {len(diagram_pngs)}"
    )

    if LOCAL_RENDER_MERMAID.is_file():
        proc = subprocess.run(
            [
                sys.executable,
                str(LOCAL_RENDER_MERMAID),
                str(DOCS_DIR),
                "--output-dir",
                str(DOCS_DIR / "assets" / "diagrams"),
                "--check",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        assert proc.returncode == 0, f"render_mermaid_png --check failed:\n{proc.stdout}\n{proc.stderr}"


def test_yaml_manifests_and_k8s_crd_schemas() -> None:
    """Verify every YAML block parses cleanly and core KubeDB CRD schemas stay valid."""
    yaml_count = 0
    for md in _iter_docs_markdown():
        text = md.read_text(encoding="utf-8")
        rel = md.relative_to(REPO_ROOT).as_posix()
        for blk in _parse_fenced_blocks(text):
            if blk["lang"] not in ("yaml", "yml"):
                continue
            yaml_count += 1
            dedented = textwrap.dedent(str(blk["body"]))
            docs = [doc for doc in yaml.safe_load_all(dedented) if doc is not None]
            assert docs, f"Empty YAML block at {rel}:{blk['open_line']}"
            for doc in docs:
                assert isinstance(doc, (dict, list)), (
                    f"Non-object YAML block at {rel}:{blk['open_line']}"
                )
                if not isinstance(doc, dict) or "kind" not in doc:
                    continue
                kind = doc["kind"]
                assert kind in ALLOWED_K8S_KINDS, (
                    f"Unexpected Kubernetes kind '{kind}' at {rel}:{blk['open_line']}"
                )
                spec = doc.get("spec")
                if not isinstance(spec, dict):
                    continue
                if kind == "RetentionPolicy":
                    for field in ("successfulSnapshots", "failedSnapshots"):
                        val = spec.get(field)
                        if val is not None:
                            assert isinstance(val, dict), (
                                f"{rel}:{blk['open_line']} {field} must be a mapping"
                            )
                elif kind == "MariaDBArchiver":
                    assert "databaseRef" not in spec, (
                        f"{rel}:{blk['open_line']} MariaDBArchiver must not use databaseRef"
                    )
                elif kind == "MariaDBOpsRequest" and spec.get("type") == "VerticalScaling":
                    mdb_vs = (spec.get("verticalScaling") or {}).get("mariadb")
                    if isinstance(mdb_vs, dict):
                        assert "requests" not in mdb_vs and "limits" not in mdb_vs, (
                            f"{rel}:{blk['open_line']} verticalScaling.mariadb must nest resources"
                        )
                elif kind == "Branch":
                    assert doc.get("apiVersion") == "courier.kubedb.com/v1alpha1"
                    assert isinstance(spec.get("source"), dict)
                    assert isinstance(spec.get("target"), dict)

    assert yaml_count >= 170, (
        f"Expected at least 170 YAML blocks parsed across docs/, got {yaml_count}"
    )


def test_v2026_11_15_technical_invariants() -> None:
    """Verify key KubeDB v2026.11.15 Operator, MySQL, and MariaDB invariants are documented."""
    all_text = "\n".join(p.read_text(encoding="utf-8") for p in _iter_docs_markdown())

    required_tokens = (
        # MariaDB v2026.11.15 invariants
        "12.3.2",
        "11.8.5",
        "distributed: true",
        "courier.kubedb.com/v1alpha1",
        "storage-metrics-server",
        "restart: auto",
        "kube-prometheus-stack",
        "grafana-operator",
        "panopticon",
        # Operator (MySQL & MariaDB) v2026.11.15 invariants
        "oci://ghcr.io/appscode-charts/kubedb",
        "global.featureGates.MySQL",
        "global.featureGates.MariaDB",
        "license-proxyserver",
        "global.registryFQDN",
        "global.networkPolicy",
        "kubectl dba",
        "MySQLDatabase",
        "supervisor.enabled",
        "kubedb-courier.enabled",
    )
    missing = [token for token in required_tokens if token not in all_text]
    assert missing == [], f"Missing v2026.11.15 technical markers: {missing}"

    # Verify MaxScale / MariaDBReplication guides pin 11.8.5 LTS
    maxscale_deploy = (
        DOCS_DIR / "02-guides-pratiques" / "deploiement" / "deployer-replication-avec-maxscale.md"
    ).read_text(encoding="utf-8")
    assert "11.8.5" in maxscale_deploy

    # Verify distributed deployment documents spec.distributed: true
    distributed_deploy = (
        DOCS_DIR / "02-guides-pratiques" / "deploiement" / "deployer-cluster-galera-distribue.md"
    ).read_text(encoding="utf-8")
    assert "spec.distributed: true" in distributed_deploy
    assert "distributed: true" in distributed_deploy

    # Verify Reconfigure guide documents spec.configuration.restart: auto
    reconfigure_doc = (
        DOCS_DIR / "02-guides-pratiques" / "exploitation" / "reconfigurer-parametres-mariadb.md"
    ).read_text(encoding="utf-8")
    assert "spec.configuration.restart" in reconfigure_doc
    assert "restart: auto" in reconfigure_doc

    # Verify Operator Helm guide documents unified chart and MySQL/MariaDB feature gates
    operator_helm = (
        DOCS_DIR / "02-guides-pratiques" / "deploiement" / "installer-operateur-kubedb-helm.md"
    ).read_text(encoding="utf-8")
    assert "oci://ghcr.io/appscode-charts/kubedb" in operator_helm
    assert "v2026.11.15" in operator_helm
    assert "global.featureGates.MySQL=true" in operator_helm
    assert "global.featureGates.MariaDB=true" in operator_helm

    # Verify Operator air-gapped guide documents registry mirroring and MaxScale proxy
    operator_airgap = (
        DOCS_DIR / "02-guides-pratiques" / "deploiement" / "installer-operateur-kubedb-air-gapped.md"
    ).read_text(encoding="utf-8")
    assert "global.registryFQDN" in operator_airgap
    assert "proxies.dockerHub" in operator_airgap

    # Verify MySQL quickstart tutorial pins MySQL 9.7.1
    mysql_tut = (
        DOCS_DIR / "01-tutoriels" / "06-demarrage-rapide-mysql-autonome.md"
    ).read_text(encoding="utf-8")
    assert "9.7.1" in mysql_tut


def test_french_purity_and_zero_forbidden_references() -> None:
    """Verify zero banned methodology/register terms and zero translation defects."""
    for path in [*_iter_docs_markdown(), README_PATH]:
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(REPO_ROOT).as_posix()
        term_match = FORBIDDEN_TERMS_RE.search(text)
        assert term_match is None, (
            f"Forbidden term '{term_match.group(0)}' found in {rel}"
        )
        defect_match = FR_TRANSLATION_DEFECT_RE.search(text)
        assert defect_match is None, (
            f"Translation defect '{defect_match.group(0)}' found in {rel}"
        )


def test_local_french_structure_and_procedural_validator() -> None:
    """Run strict French documentation validator when installed in the local environment."""
    if not LOCAL_DOCS_CHECK_FR.is_file():
        pytest.skip("Local French documentation checker script not present in this environment")

    proc = subprocess.run(
        [
            sys.executable,
            str(LOCAL_DOCS_CHECK_FR),
            str(DOCS_DIR),
            "--strict",
            "--check-clarity",
            "--check-mermaid-png",
            "--check-stf",
            "--mkdocs-config",
            str(MKDOCS_CONFIG),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    assert proc.returncode == 0, (
        f"French documentation validator failed (rc={proc.returncode}):\n{proc.stdout}\n{proc.stderr}"
    )


def test_mkdocs_strict_build(tmp_path: pathlib.Path) -> None:
    """Verify mkdocs build --strict succeeds cleanly into an isolated temporary directory."""
    mkdocs_bin = shutil.which("mkdocs")
    assert mkdocs_bin is not None, "mkdocs CLI is required for strict build verification"

    site_dir = tmp_path / "site"
    proc = subprocess.run(
        [mkdocs_bin, "build", "--strict", "-d", str(site_dir)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    assert proc.returncode == 0, (
        f"mkdocs build --strict failed (rc={proc.returncode}):\n{proc.stdout}\n{proc.stderr}"
    )
    assert (site_dir / "index.html").is_file(), "Expected built site/index.html"
