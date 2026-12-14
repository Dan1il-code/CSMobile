"""Original procedural 3D models used by the CSMobile arena."""
from __future__ import annotations


def _box(loader, parent, name, pos, scale, color):
    node = loader.loadModel("models/box")
    node.setName(name)
    node.reparentTo(parent)
    node.setPos(*pos)
    node.setScale(*scale)
    node.setColor(*color)
    return node


def _sphere(loader, parent, name, pos, scale, color):
    node = loader.loadModel("models/misc/sphere")
    node.setName(name)
    node.reparentTo(parent)
    node.setPos(*pos)
    node.setScale(*scale)
    node.setColor(*color)
    return node


def build_player_model(loader, parent):
    """Build the original stylized, unarmed player character."""
    root = parent.attachNewNode("player-model")
    _box(loader, root, "body", (0, 0, 1.0), (0.42, 0.32, 0.58), (0.20, 0.29, 0.27, 1))
    _sphere(loader, root, "head", (0, 0, 1.78), (0.28, 0.27, 0.31), (0.66, 0.52, 0.39, 1))
    _sphere(loader, root, "helmet", (0, 0.02, 2.0), (0.32, 0.30, 0.16), (0.08, 0.12, 0.12, 1))
    for side in (-1, 1):
        _box(loader, root, "leg", (side * 0.20, 0, 0.36), (0.17, 0.20, 0.38), (0.10, 0.14, 0.14, 1))
    return root


def build_drone_model(loader, parent, index=0):
    """Build a floating, non-hostile training target."""
    root = parent.attachNewNode("training-drone-%d" % index)
    _sphere(loader, root, "drone-core", (0, 0, 0), (0.42, 0.42, 0.42), (0.18, 0.82, 0.78, 1))
    _sphere(loader, root, "drone-eye", (0, -0.35, 0.05), (0.14, 0.08, 0.14), (0.95, 0.72, 0.30, 1))
    _box(loader, root, "drone-wing-left", (-0.55, 0, 0), (0.22, 0.12, 0.07), (0.30, 0.43, 0.44, 1))
    _box(loader, root, "drone-wing-right", (0.55, 0, 0), (0.22, 0.12, 0.07), (0.30, 0.43, 0.44, 1))
    return root
