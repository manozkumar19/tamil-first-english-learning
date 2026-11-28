"""Component manifest verification and ₹0 license/endpoint policy enforcement."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

REQUIRED_COMPONENT_CATEGORIES = {
    "runtime",
    "curriculum_pack",
    "vocabulary_pack",
    "avatar",
    "font",
    "stt_engine",
    "stt_model",
    "tts_engine",
    "voice_pack",
    "llm_engine",
    "llm_model",
}

DISALLOWED_LICENSE_MARKERS = (
    "paid",
    "commercial-only",
    "subscription",
    "api key required",
    "billing required",
)


@dataclass(slots=True)
class ManifestCheckResult:
    passed: bool
    component_count: int
    free_service_count: int
    errors: list[str]
    warnings: list[str]


def load_manifest(manifest_path: Path) -> dict:
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def get_allowed_download_hosts(manifest: dict) -> set[str]:
    hosts: set[str] = set()
    for svc in manifest.get("free_cloud_services", []):
        for host in svc.get("allowed_hosts", []):
            hosts.add(host.lower())
    return hosts


def verify_manifest_integrity(manifest_path: Path) -> ManifestCheckResult:
    errors: list[str] = []
    warnings: list[str] = []
    if not manifest_path.exists():
        return ManifestCheckResult(False, 0, 0, [f"Missing manifest: {manifest_path}"], [])

    manifest = load_manifest(manifest_path)
    policy = manifest.get("zero_fee_policy", {})
    if policy.get("mandatory_cost_inr") != 0:
        errors.append("zero_fee_policy.mandatory_cost_inr must be 0.")
    for flag in ("allows_paid_apis", "allows_cloud_api_keys", "allows_trials_or_billing"):
        if policy.get(flag) is not False:
            errors.append(f"zero_fee_policy.{flag} must be false.")

    components = manifest.get("components", [])
    seen_categories: set[str] = set()
    seen_ids: set[str] = set()
    allowed_hosts = get_allowed_download_hosts(manifest)

    for comp in components:
        cid = comp.get("id", "")
        if not cid or cid in seen_ids:
            errors.append(f"Invalid or duplicate component id: {cid!r}")
        seen_ids.add(cid)
        cat = comp.get("category", "")
        seen_categories.add(cat)
        for req_field in ("name", "version", "source", "license", "attribution", "obtain_method"):
            if not str(comp.get(req_field, "")).strip():
                errors.append(f"Component {cid} missing required field '{req_field}'.")
        if comp.get("requires_credentials") is not False:
            errors.append(f"Component {cid} must have requires_credentials=false.")
        lic_lower = str(comp.get("license", "")).lower()
        for bad in DISALLOWED_LICENSE_MARKERS:
            if bad in lic_lower:
                errors.append(f"Component {cid} has disallowed license marker '{bad}'.")
        src = str(comp.get("source", ""))
        if src.startswith("http://"):
            errors.append(f"Component {cid} uses insecure HTTP instead of HTTPS: {src}")
        elif src.startswith("https://"):
            host = (urlparse(src).hostname or "").lower()
            if host and allowed_hosts and host not in allowed_hosts and host not in {"pypi.org", "kaikki.org"}:
                warnings.append(f"Component {cid} host '{host}' not in free_cloud_services.allowed_hosts")

    missing_cats = REQUIRED_COMPONENT_CATEGORIES - seen_categories
    if missing_cats:
        errors.append(f"Missing component categories: {sorted(missing_cats)}")

    free_services = manifest.get("free_cloud_services", [])
    if not free_services:
        errors.append("free_cloud_services cannot be empty.")
    for svc in free_services:
        if svc.get("requires_api_key") is not False:
            errors.append(f"Free service {svc.get('id')} must have requires_api_key=false.")
        for field in ("official_terms_url", "pricing_source_url", "verified_date", "offline_alternative"):
            if not str(svc.get(field, "")).strip():
                errors.append(f"Free service {svc.get('id')} missing '{field}'.")

    return ManifestCheckResult(
        passed=len(errors) == 0,
        component_count=len(components),
        free_service_count=len(free_services),
        errors=errors,
        warnings=warnings,
    )
