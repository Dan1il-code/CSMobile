"""First-person camera controller for desktop and mobile scenes."""
from __future__ import annotations

import math

from panda3d.core import Vec3


class FirstPersonCamera:
    """Owns eye position, yaw, pitch, movement and camera presentation."""

    def __init__(
        self,
        camera,
        start: tuple[float, float, float] = (0.0, -8.0, 1.68),
        move_speed: float = 5.0,
        min_pitch: float = -72.0,
        max_pitch: float = 72.0,
    ) -> None:
        self.camera = camera
        self.position = Vec3(*start)
        self.yaw = 0.0
        self.pitch = 0.0
        self.move_speed = float(move_speed)
        self.min_pitch = float(min_pitch)
        self.max_pitch = float(max_pitch)
        self.walk_time = 0.0
        self.is_moving = False
        self.camera.setPos(self.position)
        self.camera.setHpr(self.yaw, self.pitch, 0)

    def rotate(self, yaw_delta: float = 0.0, pitch_delta: float = 0.0) -> None:
        self.yaw = (self.yaw + float(yaw_delta)) % 360.0
        self.pitch = max(self.min_pitch, min(self.max_pitch, self.pitch + float(pitch_delta)))
        self.camera.setHpr(self.yaw, self.pitch, 0)

    def forward(self) -> Vec3:
        angle = math.radians(self.yaw)
        return Vec3(-math.sin(angle), math.cos(angle), 0)

    def right(self) -> Vec3:
        angle = math.radians(self.yaw)
        return Vec3(math.cos(angle), math.sin(angle), 0)

    def move(self, forward_axis: float, strafe_axis: float, delta_time: float, collision_test=None) -> None:
        forward_axis = max(-1.0, min(1.0, float(forward_axis)))
        strafe_axis = max(-1.0, min(1.0, float(strafe_axis)))
        magnitude = math.hypot(forward_axis, strafe_axis)
        if magnitude > 1.0:
            forward_axis /= magnitude
            strafe_axis /= magnitude

        distance = self.move_speed * max(0.0, float(delta_time))
        movement = self.forward() * (forward_axis * distance) + self.right() * (strafe_axis * distance)
        if movement.lengthSquared() <= 1e-10:
            self.is_moving = False
            return

        self.is_moving = True
        destination = Vec3(self.position + movement)
        if collision_test is None:
            self.position = destination
        else:
            x_candidate = Vec3(destination.x, self.position.y, self.position.z)
            y_candidate = Vec3(self.position.x, destination.y, self.position.z)
            if not collision_test(x_candidate):
                self.position.x = x_candidate.x
            if not collision_test(y_candidate):
                self.position.y = y_candidate.y

    def step_move(self, forward_amount: float, strafe_amount: float, collision_test=None) -> None:
        """Move a fixed distance for a tap-based mobile control."""
        movement = self.forward() * float(forward_amount) * 0.62 + self.right() * float(strafe_amount) * 0.62
        destination = Vec3(self.position + movement)
        x_candidate = Vec3(destination.x, self.position.y, self.position.z)
        y_candidate = Vec3(self.position.x, destination.y, self.position.z)
        if collision_test is None or not collision_test(x_candidate):
            self.position.x = x_candidate.x
        if collision_test is None or not collision_test(y_candidate):
            self.position.y = y_candidate.y

    def update_presentation(self, delta_time: float) -> None:
        delta = max(0.0, float(delta_time))
        if self.is_moving:
            self.walk_time += delta * 10.0
        target_bob = math.sin(self.walk_time) * 0.025 if self.is_moving else 0.0
        target_z = self.position.z + target_bob
        blend = 1.0 - math.exp(-12.0 * delta)
        current = self.camera.getZ()
        self.camera.setPos(self.position.x, self.position.y, current + (target_z - current) * blend)
        self.camera.setHpr(self.yaw, self.pitch, 0)
