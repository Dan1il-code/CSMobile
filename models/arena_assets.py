"""Original procedural 3D assets for the CSMobile training arena.

All meshes are assembled from Panda3D's built-in primitives. Textures are
explicitly disabled so the debug texture bundled with some sample models can
never leak into the final scene.
"""
from __future__ import annotations


def _finish(node, color):
    """Apply a stable, untextured material to a primitive."""
    node.setTextureOff(1)
    node.setColor(*color)
    node.setTwoSided(True)
    return node


def _box(loader, parent, name, pos, scale, color, hpr=(0, 0, 0)):
    node = loader.loadModel("models/box")
    node.setName(name)
    node.reparentTo(parent)
    node.setPos(*pos)
    node.setScale(*scale)
    node.setHpr(*hpr)
    return _finish(node, color)


def _sphere(loader, parent, name, pos, scale, color):
    node = loader.loadModel("models/misc/sphere")
    node.setName(name)
    node.reparentTo(parent)
    node.setPos(*pos)
    node.setScale(*scale)
    return _finish(node, color)


def build_player_model(loader, parent):
    """Build the original, unarmed CSMobile player character."""
    root = parent.attachNewNode("player-model")

    cloth = (0.18, 0.29, 0.30, 1)
    cloth_light = (0.28, 0.40, 0.40, 1)
    armor = (0.075, 0.12, 0.15, 1)
    armor_light = (0.15, 0.23, 0.26, 1)
    accent = (0.95, 0.62, 0.23, 1)
    skin = (0.62, 0.47, 0.35, 1)
    boot = (0.075, 0.09, 0.10, 1)

    # Body and protective vest.
    _box(loader, root, "body", (0, 0, 1.10), (0.40, 0.29, 0.55), cloth)
    _box(loader, root, "vest", (0, -0.29, 1.18), (0.34, 0.055, 0.40), armor)
    _box(loader, root, "vest-panel", (0, -0.35, 1.24), (0.18, 0.025, 0.22), armor_light)
    _box(loader, root, "belt", (0, 0, 0.69), (0.40, 0.31, 0.085), armor_light)
    _box(loader, root, "belt-buckle", (0, -0.32, 0.69), (0.075, 0.025, 0.065), accent)

    # Head, helmet and face details.
    _sphere(loader, root, "neck", (0, 0, 1.70), (0.14, 0.14, 0.13), skin)
    _sphere(loader, root, "head", (0, -0.015, 1.91), (0.24, 0.23, 0.29), skin)
    _sphere(loader, root, "helmet", (0, 0.015, 2.10), (0.29, 0.28, 0.17), armor)
    _box(loader, root, "helmet-rim", (0, -0.23, 2.04), (0.25, 0.035, 0.035), accent)
    _box(loader, root, "visor", (0, -0.225, 1.96), (0.18, 0.025, 0.055), armor_light)

    # Shoulder pads, arms and gloves.
    for side in (-1, 1):
        _sphere(loader, root, "shoulder-pad", (side * 0.46, 0, 1.48),
                (0.20, 0.23, 0.20), armor)
        _box(loader, root, "upper-arm", (side * 0.51, 0, 1.17),
             (0.15, 0.18, 0.34), cloth_light)
        _box(loader, root, "forearm", (side * 0.53, -0.015, 0.88),
             (0.14, 0.16, 0.22), armor_light)
        _sphere(loader, root, "glove", (side * 0.53, -0.02, 0.70),
                (0.13, 0.14, 0.12), boot)

    # Legs, knee pads and boots.
    for side in (-1, 1):
        x = side * 0.20
        _box(loader, root, "thigh", (x, 0.015, 0.43),
             (0.17, 0.20, 0.34), cloth)
        _box(loader, root, "knee-pad", (x, -0.19, 0.31),
             (0.12, 0.035, 0.12), armor_light)
        _box(loader, root, "shin", (x, 0.015, 0.16),
             (0.15, 0.18, 0.20), armor)
        _box(loader, root, "boot", (x, -0.075, 0.055),
             (0.18, 0.29, 0.08), boot)

    # Small readable accent panels on the back of the vest.
    _box(loader, root, "backpack", (0, 0.30, 1.19),
         (0.27, 0.17, 0.34), armor)
    _box(loader, root, "backpack-strip", (0, 0.48, 1.20),
         (0.16, 0.025, 0.035), accent)

    root.setScale(1.0)
    return root


def build_drone_model(loader, parent, index=0, assets=None):
    """Load a Blender-authored drone when installed; otherwise build a fallback."""
    variants = ("scout", "striker", "sentinel")
    variant_name = variants[index % len(variants)]
    if assets is not None:
        relative_path = "models/drones/csmobile_drone_%s.bam" % variant_name
        try:
            if assets.exists(relative_path):
                model = loader.loadModel(assets.panda_path(relative_path))
                if model is not None and not model.isEmpty():
                    root = parent.attachNewNode("training-drone-%d-blender" % index)
                    model.reparentTo(root)
                    # Blender asset geometry is authored around Z=1.3 m.
                    model.setZ(-1.30)
                    model.setScale(0.90)
                    return root
        except Exception as exc:
            print("CSMobile Blender drone unavailable; using procedural fallback:", exc)

    """Build one of three readable, friendly training-drone silhouettes."""
    root = parent.attachNewNode("training-drone-%d" % index)
    palettes = (
        ((0.10, 0.30, 0.34, 1), (0.19, 0.49, 0.50, 1), (0.28, 0.91, 0.88, 1), (0.98, 0.68, 0.28, 1)),
        ((0.16, 0.22, 0.36, 1), (0.28, 0.39, 0.58, 1), (0.36, 0.72, 1.0, 1), (0.98, 0.52, 0.30, 1)),
        ((0.22, 0.25, 0.20, 1), (0.39, 0.47, 0.30, 1), (0.68, 0.91, 0.43, 1), (0.98, 0.76, 0.32, 1)),
    )
    shell, shell_light, glow, warm = palettes[index % len(palettes)]
    dark = (0.035, 0.08, 0.10, 1)
    variant = index % 3
    if variant == 0:
        _sphere(loader, root, "drone-shell", (0, 0, 0), (0.34, 0.34, 0.34), shell)
        wing_span = 0.43
    elif variant == 1:
        _sphere(loader, root, "drone-shell", (0, 0, 0), (0.29, 0.29, 0.29), shell)
        wing_span = 0.34
    else:
        _box(loader, root, "drone-core-body", (0, 0, 0), (0.58, 0.43, 0.25), shell)
        _sphere(loader, root, "drone-shell", (0, 0, 0.05), (0.28, 0.28, 0.28), shell)
        wing_span = 0.52
    _sphere(loader, root, "drone-core", (0, -0.285, 0.02), (0.18, 0.075, 0.18), glow)
    _sphere(loader, root, "drone-sensor", (0, -0.355, 0.02), (0.075, 0.035, 0.075), warm)
    for side in (-1, 1):
        _box(loader, root, "drone-fin", (side * wing_span, 0, 0),
             (0.19, 0.10, 0.055), shell_light, hpr=(0, 0, side * 10))
        _sphere(loader, root, "drone-side-light", (side * (wing_span + 0.10), -0.04, 0),
                (0.07, 0.07, 0.07), glow)
        _box(loader, root, "drone-guard", (side * 0.18, 0.20, 0.02),
             (0.045, 0.10, 0.045), dark)
    _box(loader, root, "drone-top-panel", (0, 0, 0.32), (0.16, 0.13, 0.045), shell_light)
    _sphere(loader, root, "drone-top-light", (0, 0, 0.39), (0.07, 0.07, 0.035), warm)
    _sphere(loader, root, "drone-scan-ring", (0, 0, -0.22), (0.43, 0.43, 0.035), glow)
    return root
