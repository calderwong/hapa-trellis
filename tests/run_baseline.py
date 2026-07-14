from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from hapa_trellis_node.config import load_settings
from hapa_trellis_node.executor import TrellisExecutor
from hapa_trellis_node.models import CommandEnvelope, GeneratePayload
from hapa_trellis_node.persistence import TrellisStore
from hapa_trellis_node.router import TrellisRouter


def _png(path: Path) -> None:
    path.write_bytes(b"\x89PNG\r\n\x1a\n")


def test_payload_validation() -> None:
    payload = GeneratePayload(image_path="/tmp/input.png", output_format="glb", pipeline_type="512", texture_size=1024)
    assert payload.output_format == "glb"


def test_command_envelope() -> None:
    envelope = CommandEnvelope(kind="generate.3d_asset", actor="test", payload={"image_path": "/tmp/input.png"})
    data = envelope.model_dump()
    assert data["api_version"] == "v1"
    assert data["kind"] == "generate.3d_asset"
    assert data["mode"] == "forge"


def test_router_executor_stub_lifecycle() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        image = root / "input.png"
        _png(image)
        os.environ["HAPA_TRELLIS_ROOT"] = str(root)
        os.environ["HAPA_TRELLIS_DATA_DIR"] = str(root / "data")
        os.environ["HAPA_TRELLIS_ARTIFACT_ROOT"] = str(root / "artifacts")
        os.environ["HAPA_TRELLIS_ENGINE"] = "stub"
        settings = load_settings()
        store = TrellisStore(settings.db_path)
        router = TrellisRouter(settings, store)
        command = CommandEnvelope(
            kind="generate.3d_asset",
            actor="test",
            payload={
                "image_path": str(image),
                "output_format": "glb",
                "quality": "standard",
                "pipeline_type": "512",
                "texture_size": 1024,
                "mint_card": True,
            },
            provenance={"surface": "test"},
        )
        response = router.dispatch(command)
        assert response["ok"] is True
        task = store.claim_next_task()
        assert task is not None
        final = TrellisExecutor(settings, store).execute(task)
        assert final.status == "succeeded", final.error
        assert final.result is not None
        asset = store.get_asset(final.result["asset_id"])
        assert Path(asset.path).exists()
        assert asset.sha256
        card_path = Path(final.result["card_path"])
        assert card_path.exists()
        card = json.loads(card_path.read_text(encoding="utf-8"))
        assert card["hapa"]["node"] == ".hapaTrellis"
        assert card["asset"]["sha256"] == asset.sha256
        store.close()


def main() -> None:
    tests = [test_payload_validation, test_command_envelope, test_router_executor_stub_lifecycle]
    for test in tests:
        test()
        print(f"PASS {test.__name__}")


if __name__ == "__main__":
    main()
