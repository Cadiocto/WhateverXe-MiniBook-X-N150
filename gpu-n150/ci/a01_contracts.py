#!/usr/bin/env python3
"""Pure constants and validation helpers shared by RUN012 A0/A1 preparation/tests."""

import re

REQUEST_PATH = "gpu-n150/ci/requests/run012-a01-retry-13.json"
REQUEST_ID = "RUN012-A01-OWNER-GO-RETRY-13"
REQUEST_ATTEMPT = 14
EXPECTED = {
    "drm": "f65a9df3079f57a8479cd1d966bcd400e5def710",
    "gate": "c893fd03ad8b8be59f62b9f3a1573835ff5b1b67",
    "gate_tree": "9d4100ed5e07833d4ccabb21341749c11dbfb6ee",
    "linux": "8d3ae59288f1e7d58d76558a6ee96d533bc5019f",
    "ddi": "e82e75d406275cb4a0bf5c23e294d87c37a9a96c",
    "ddi_map_sha256": "3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b",
    "drm_tree": "5b76c9ffaa7515e765dc6e778c56b5c35d144f21",
    "headers": "d109414c4f014aa86b6b6c5d15f5d53aa24c3edb",
}
STAGE_PAIR_SHA256 = "d22b6957abe572307aedd0be63c862b6b555c37946b3f2a10eb6ce9294d506e2"
STAGE_PAIR_A0_TREE = "0cefb013b91cc703946deb72f2cb728a4b12ad0d"
OWNER_AUTHORIZATION = "GO-A0-A1-CI-ONE-SHOT"
PRIVATE_GATE_PROTO_AUTHORIZATION = "GO-PRIVATE-GATE-UTS-PROTO-INSTALL"
ARTIFACT_ACCESS_AUTHORIZATION = "GO-PUBLIC-ACTIONS-ARTIFACTS"
GUEST_ONBLD_FMRI_PREFIX = "developer/build/onbld@0.5.11-2026.0.0.23356:"
STAGE_PAIR_TREES = [
    "5b76c9ffaa7515e765dc6e778c56b5c35d144f21",
    "0a64577e4177858d390e2d61b11ef7bd40f58322",
    "465eb316a8847892cc1f0c3ce44438408d2b0600",
    "c3b4fe26e2ce95b94808282b280cd7cc0891171e",
    "4d7297a233e6c37b858c21b43e6f19cc5ca35bd4",
    "bb240cae31e91f04d8466b520394fd85aa716b9b",
    "05de4d77dd428793c7afe9a1b7f758fd90e852db",
    "616990e90b3dba97f582dc8a593c1400e183b276",
    "ee8cd81a8dc79747a0c4893eb556ff1a697ce125",
    "49b829033e45d0e4f57ee7e46ce5496e286ada82",
]
STAGE_PAIR_MANIFESTS = {
    "A0": (1579, "6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b"),
    "A1": (1594, "1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c"),
}


def regular_request_blob(tree_entry: str) -> bool:
    """Accept only the exact path as a regular, non-executable Git blob."""
    try:
        metadata, path = tree_entry.split("\t", 1)
        mode, kind, oid = metadata.split()
    except ValueError:
        return False
    return (mode == "100644" and kind == "blob" and path == REQUEST_PATH
            and re.fullmatch(r"[0-9a-f]{40}", oid) is not None)


def is_full_commit_sha(value: object) -> bool:
    """Accept only a lowercase, full 40-hex Git commit identifier."""
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value) is not None


def stage_pair_manifests_match(observed: object) -> bool:
    """Compare JSON list pairs with pinned tuple pairs without relaxing any value."""
    if not isinstance(observed, dict) or set(observed) != set(STAGE_PAIR_MANIFESTS):
        return False
    normalized = {}
    for name, pair in observed.items():
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            return False
        count, digest = pair
        if type(count) is not int or count < 0:
            return False
        if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
            return False
        normalized[name] = (count, digest)
    return normalized == STAGE_PAIR_MANIFESTS
