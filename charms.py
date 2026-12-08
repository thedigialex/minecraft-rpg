"""Charm icons for the resource pack: a gold medallion with the pet on its face.

Pet charms are paper items whose item_model is a vanilla spawn egg (or a dinosaur/mount icon), so these overrides
branch on custom_data: charms (which carry rpg_charm) get the medallion, real spawn eggs keep their vanilla look.
The egg picture is the vanilla texture referenced by name, not a copy.
"""
import copy
import json
import os

GENERATED_DISPLAY = {
    "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [0.5, 0.5, 0.5]},
    "head": {"rotation": [0, 180, 0], "translation": [0, 13, 7], "scale": [1, 1, 1]},
    "thirdperson_righthand": {"rotation": [0, 0, 0], "translation": [0, 3, 1], "scale": [0.55, 0.55, 0.55]},
    "firstperson_righthand": {"rotation": [0, -90, 25], "translation": [1.13, 3.2, 1.13], "scale": [0.68, 0.68, 0.68]},
    "fixed": {"rotation": [0, 180, 0], "scale": [1, 1, 1]},
}
ICON_SHRINK = 0.62     # a 3D dinosaur or mount on the medallion


def frame_texture():
    from PIL import Image
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    dark, gold, light, inner, inner2 = (92, 62, 16, 255), (214, 166, 56, 255), (250, 214, 120, 255), (44, 30, 66, 255), (64, 44, 96, 255)
    cx, cy = 7.5, 9.0
    for y in range(16):
        for x in range(16):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if d <= 4.6:
                px[x, y] = inner2 if (x - cx) + (y - cy) < -1 else inner
            elif d <= 5.9:
                px[x, y] = light if (x - cx) + (y - cy) < -2 else gold
            elif d <= 6.9:
                px[x, y] = dark
    for x, y in ((7, 0), (8, 0), (6, 1), (9, 1), (7, 2), (8, 2)):   # the bail the chain runs through
        px[x, y] = gold
    for x, y in ((6, 0), (9, 0), (5, 1), (10, 1)):
        px[x, y] = dark
    return img


def write_resourcepack(rp, spawn_eggs, icons):
    """spawn_eggs: vanilla spawn egg item ids (no namespace); icons: our dino/mount icon item names."""
    def dump(rel, obj, ns="rpg"):
        out = os.path.join(rp, "assets", ns, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(obj, fh, separators=(",", ":"))

    tex = os.path.join(rp, "assets", "rpg", "textures", "item", "charm_frame.png")
    os.makedirs(os.path.dirname(tex), exist_ok=True)
    frame_texture().save(tex)
    dump("models/item/charm_frame.json", {"parent": "minecraft:item/generated", "textures": {"layer0": "rpg:item/charm_frame"}})
    frame = {"type": "minecraft:model", "model": "rpg:item/charm_frame"}

    def is_charm(on_true, on_false):
        return {"model": {"type": "minecraft:condition", "property": "minecraft:has_component", "component": "minecraft:custom_data",
                          "on_true": on_true, "on_false": on_false}}

    for egg in spawn_eggs:
        face = {"uv": [0, 0, 16, 16], "texture": "#egg"}
        back = {"uv": [16, 0, 0, 16], "texture": "#egg"}
        dump(f"models/item/charm/{egg}.json", {
            "textures": {"egg": f"minecraft:item/{egg}", "particle": f"minecraft:item/{egg}"}, "gui_light": "front",
            "elements": [{"from": [4, 3, 8.6], "to": [12, 11, 8.6], "faces": {"south": face}},
                         {"from": [4, 3, 7.4], "to": [12, 11, 7.4], "faces": {"north": back}}],
            "display": GENERATED_DISPLAY})
        dump(f"items/{egg}.json", is_charm(
            {"type": "minecraft:composite", "models": [frame, {"type": "minecraft:model", "model": f"rpg:item/charm/{egg}"}]},
            {"type": "minecraft:model", "model": f"minecraft:item/{egg}"}), ns="minecraft")

    for name in icons:
        src = os.path.join(rp, "assets", "rpg", "models", "item", f"{name}.json")
        with open(src, encoding="utf-8") as fh:
            display = copy.deepcopy(json.load(fh).get("display", {}))
        gui = display.setdefault("gui", {})
        gui["scale"] = [round(s * ICON_SHRINK, 4) for s in gui.get("scale", [1, 1, 1])]
        gui["translation"] = [round(t * ICON_SHRINK, 4) for t in gui.get("translation", [0, 0, 0])]
        gui["translation"][1] = round(gui["translation"][1] - 1, 4)   # sit on the medallion's face, below the bail
        dump(f"models/item/charm/{name}.json", {"parent": f"rpg:item/{name}", "display": display})
        dump(f"items/{name}.json", is_charm(
            {"type": "minecraft:composite", "models": [frame, {"type": "minecraft:model", "model": f"rpg:item/charm/{name}"}]},
            {"type": "minecraft:model", "model": f"rpg:item/{name}"}))
