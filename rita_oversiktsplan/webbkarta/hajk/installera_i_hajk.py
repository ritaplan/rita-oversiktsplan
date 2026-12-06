"""Lägger in planens karta och lager i Hajk (Node-backend): kartan och lagret ur Hajk-paketet från Rita Översiktsplan.

    python installera_i_hajk.py --app-data <Hajks App_Data>

Skriptet ligger i paketets mapp ``hajk/``, bredvid ``lager.json`` (planens WMS-lager, och bakgrundskartan om den är
en WMS) och ``<karta>.json`` (kartan). Lagren läggs in i Hajks ``layers.json`` (ett lager med samma id byts ut) och
kartan kopieras till App_Data. Det kan köras om. Hajk läser filerna när kartan öppnas; ingen omstart behövs.

Ren Python (3.9 eller senare), inget annat behövs."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAYER = "lager.json"


def install(app_data: Path, folder: Path = HERE) -> tuple[str, str]:
    """Lägger in lagren och kartan i ``app_data``. Returnerar kartans namn och lagrens id (planens lager först)."""
    layers_file = app_data / "layers.json"
    if not layers_file.is_file():
        raise FileNotFoundError(f"{layers_file} finns inte: --app-data ska vara Hajks App_Data")
    stored = json.loads((folder / LAYER).read_text(encoding="utf-8"))
    layers = stored if isinstance(stored, list) else [stored]  # ett lager, eller planens lager och bakgrunden
    maps = [path for path in folder.glob("*.json") if path.name != LAYER]
    if len(maps) != 1:
        raise ValueError(f"Hittar inte kartan i {folder} (en .json-fil bredvid {LAYER})")
    ids = {layer["id"] for layer in layers}
    store = json.loads(layers_file.read_text(encoding="utf-8"))
    store["wmslayers"] = [l for l in store.get("wmslayers", []) if l.get("id") not in ids] + layers
    layers_file.write_text(json.dumps(store, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.copyfile(maps[0], app_data / maps[0].name)
    return maps[0].stem, ", ".join(layer["id"] for layer in layers)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--app-data", type=Path, required=True, help="Hajks App_Data (där layers.json ligger)")
    args = parser.parse_args(argv)
    try:
        name, layer = install(args.app_data)
    except (OSError, ValueError) as exc:
        print(f"Fel: {exc}", file=sys.stderr)
        return 1
    print(f"Kartan {name} och lagren {layer} ligger i {args.app_data}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
