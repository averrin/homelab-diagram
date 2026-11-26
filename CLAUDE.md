# Homelab diagram

Edit `inventory.yaml` for verified changes to the infrastructure. Use the Coolify inventory to confirm resource names and the homelab notes for relationships outside Coolify. The coordinates in `build.py` represent logical links.

Keep exact addresses in the ignored `inventory.local.yaml` file. After updating the public diagram, regenerate the SVG with `uv run build.py --svg-only` and copy `out/homelab.svg` to `docs/homelab.svg` for the README. Check the public SVG visually and verify it contains only the intended public information.
