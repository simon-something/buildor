import io
import json
import zipfile
from pathlib import Path


class ProjectStore:
    """Persist and retrieve project build results on the filesystem."""

    def __init__(self, base_path: str = "data/projects"):
        self.base_path = Path(base_path)

    async def save_project(self, project_id: str, results: dict) -> None:
        """Save all stage results for a project.

        Args:
            project_id: UUID for the project
            results: dict with keys for each stage's output data
        """
        project_dir = self.base_path / project_id
        project_dir.mkdir(parents=True, exist_ok=True)

        # Save the full results as a single JSON manifest
        manifest = {}
        for stage, data in results.items():
            if data is None:
                continue
            manifest[stage] = data

        (project_dir / "manifest.json").write_text(
            json.dumps(manifest, indent=2, default=str)
        )

        # Save individual artifact files for download
        self._save_bom(project_dir, results.get("parts_selector"))
        self._save_wiring(project_dir, results.get("wiring_generator"))
        self._save_firmware(project_dir, results.get("firmware_generator"))
        self._save_enclosure(project_dir, results.get("cad_generator"))
        self._save_assembly(project_dir, results.get("assembly_generator"))

    async def get_project(self, project_id: str) -> dict:
        """Load saved project data."""
        manifest_path = self.base_path / project_id / "manifest.json"
        if not manifest_path.exists():
            raise FileNotFoundError(f"Project {project_id} not found")
        return json.loads(manifest_path.read_text())

    async def create_zip(self, project_id: str) -> bytes:
        """Create a ZIP archive of all project files."""
        project_dir = self.base_path / project_id
        if not project_dir.exists():
            raise FileNotFoundError(f"Project {project_id} not found")

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for file_path in sorted(project_dir.rglob("*")):
                if file_path.is_file():
                    arcname = file_path.relative_to(project_dir)
                    zf.write(file_path, arcname)
        return buf.getvalue()

    # -- private helpers for saving individual artifacts --

    def _save_bom(self, project_dir: Path, data: dict | None) -> None:
        if not data:
            return
        (project_dir / "bom.json").write_text(json.dumps(data, indent=2))

    def _save_wiring(self, project_dir: Path, data: dict | None) -> None:
        if not data:
            return
        svg = data.get("svg_content", "")
        if svg:
            (project_dir / "wiring.svg").write_text(svg)
        # Also keep the full wiring data
        (project_dir / "wiring.json").write_text(json.dumps(data, indent=2))

    def _save_firmware(self, project_dir: Path, data: dict | None) -> None:
        if not data:
            return
        firmware_dir = project_dir / "firmware"
        firmware_dir.mkdir(exist_ok=True)
        for f in data.get("files", []):
            fp = firmware_dir / f["path"]
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(f["content"])
        # Save metadata
        (project_dir / "firmware.json").write_text(json.dumps(data, indent=2))

    def _save_enclosure(self, project_dir: Path, data: dict | None) -> None:
        if not data:
            return
        (project_dir / "enclosure.json").write_text(json.dumps(data, indent=2))

    def _save_assembly(self, project_dir: Path, data: dict | None) -> None:
        if not data:
            return
        (project_dir / "assembly.json").write_text(json.dumps(data, indent=2))
