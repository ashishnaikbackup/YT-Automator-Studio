import os
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class Settings:
    root: Path
    workspace: Path
    exports: Path
    pixabay_key: str|None
    max_asset_mb: int
    @classmethod
    def from_env(cls):
        root=Path(__file__).resolve().parents[1]
        workspace=Path(os.getenv('STUDIO_WORK_DIR',root/'workspace')).resolve()
        exports=Path(os.getenv('STUDIO_EXPORT_DIR',root/'exports')).resolve()
        workspace.mkdir(parents=True,exist_ok=True); exports.mkdir(parents=True,exist_ok=True)
        return cls(root,workspace,exports,os.getenv('PIXABAY_API_KEY') or None,int(os.getenv('MAX_ASSET_MB','300')))
