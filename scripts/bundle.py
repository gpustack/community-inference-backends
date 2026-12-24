import os
import base64
import shutil
import yaml

DIST_DIR = "dist"
OUTPUT_FILE = os.path.join(DIST_DIR, "community-inference-backends.yaml")

# MySQL and OceanBase store the full data URI in inference_backends.icon (TEXT).
MAX_ICON_BYTES = 65_535

def remove_empty_values(data):
    if isinstance(data, dict):
        return {
            k: remove_empty_values(v)
            for k, v in data.items()
            if v is not None and v != "" and v != [] and v != {}
        }
    elif isinstance(data, list):
        return [
            remove_empty_values(item)
            for item in data
            if item is not None and item != "" and item != [] and item != {}
        ]
    else:
        return data

def get_logo_base64(path):
    """Embed the required logo using the catalog's PNG data URI format."""
    with open(path, "rb") as image_file:
        content = image_file.read()
    if not content:
        raise ValueError(f"empty {path}")
    icon = b"data:image/png;base64," + base64.b64encode(content)
    size = len(icon)
    if size > MAX_ICON_BYTES:
        raise ValueError(
            f"{path}: encoded icon is {size} bytes, exceeds the {MAX_ICON_BYTES}-byte "
            "TEXT limit. Compress the logo before submitting."
        )
    return icon.decode("ascii")


def validate_spec(spec, names):
    name = spec.get("backend_name") if isinstance(spec, dict) else None
    if not isinstance(name, str) or not name.strip() or name in names:
        raise ValueError(f"missing or duplicate backend_name: {name}")
    versions = spec.get("version_configs")
    if not isinstance(versions, dict) or not versions:
        raise ValueError("missing version_configs")
    for version, config in versions.items():
        image = config.get("image_name") if isinstance(config, dict) else None
        if not isinstance(image, str) or not image.strip():
            raise ValueError(f"missing image_name for {version}")
    default = spec.get("default_version")
    if default not in (None, "") and default not in versions:
        raise ValueError(f"unknown default_version: {default}")
    names.add(name)


def main():
    # Clean up dist dir
    if os.path.exists(DIST_DIR):
        shutil.rmtree(DIST_DIR)
    os.makedirs(DIST_DIR)

    backends = []
    names = set()
    
    root_dir = "."
    items = sorted(os.listdir(root_dir))
    
    for item in items:
        item_path = os.path.join(root_dir, item)
        
        if not os.path.isdir(item_path) or item.startswith(".") or item in ["dist", "scripts", "__pycache__"]:
            continue
            
        spec_path = os.path.join(item_path, "spec.yaml")
        if not os.path.isfile(spec_path):
            raise SystemExit(f"Missing {spec_path}")
            
        print(f"Processing {item}...")
        
        try:
            with open(spec_path, 'r', encoding='utf-8') as f:
                spec = yaml.safe_load(f)
                
            validate_spec(spec, names)
            spec = remove_empty_values(spec)
            spec["icon"] = get_logo_base64(os.path.join(item_path, "logo.png"))
            backends.append(spec)
        except Exception as e:
            raise SystemExit(f"Error processing {item}: {e}") from e

    if not backends:
        raise SystemExit("No backends found")

    # Output YAML
    try:
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            yaml.dump(backends, f, sort_keys=False, allow_unicode=True)
        print(f"\nSuccessfully bundled {len(backends)} backends to {OUTPUT_FILE}")
    except Exception as e:
        raise SystemExit(f"Error writing YAML output: {e}") from e


if __name__ == "__main__":
    main()
