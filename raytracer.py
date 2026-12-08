#!/usr/bin/env python3
"""
Zero-dependency 3D Raytracer in pure Python.
Рендерит сцену с зеркальными сферами, тенями и шахматным полом в PNG.
"""

import math
import struct
import zlib
from dataclasses import dataclass


@dataclass(frozen=True)
class Vec3:
    x: float
    y: float
    z: float

    def __add__(self, o: "Vec3") -> "Vec3":
        return Vec3(self.x + o.x, self.y + o.y, self.z + o.z)

    def __sub__(self, o: "Vec3") -> "Vec3":
        return Vec3(self.x - o.x, self.y - o.y, self.z - o.z)

    def __mul__(self, t: float) -> "Vec3":
        return Vec3(self.x * t, self.y * t, self.z * t)

    def dot(self, o: "Vec3") -> float:
        return self.x * o.x + self.y * o.y + self.z * o.z

    def norm(self) -> "Vec3":
        length = math.sqrt(self.dot(self))
        return self * (1.0 / length) if length > 0 else Vec3(0, 0, 0)

    def reflect(self, n: "Vec3") -> "Vec3":
        return self - n * (2.0 * self.dot(n))


@dataclass
class Sphere:
    center: Vec3
    radius: float
    color: Vec3
    reflectivity: float = 0.5
    specular: float = 50.0

    def intersect(self, orig: Vec3, dir_: Vec3) -> float | None:
        oc = orig - self.center
        b = oc.dot(dir_)
        c = oc.dot(oc) - self.radius * self.radius
        disc = b * b - c
        if disc < 0:
            return None
        t = -b - math.sqrt(disc)
        return t if t > 1e-4 else None


SCENE = [
    Sphere(Vec3(0.0, 0.0, -4.5), 1.0, Vec3(0.95, 0.25, 0.25), reflectivity=0.65),
    Sphere(Vec3(-1.8, -0.3, -4.0), 0.7, Vec3(0.25, 0.85, 0.45), reflectivity=0.45),
    Sphere(Vec3(1.8, -0.2, -3.8), 0.8, Vec3(0.25, 0.55, 0.95), reflectivity=0.75),
]
LIGHT_POS = Vec3(4.0, 6.0, -1.0)
FLOOR_Y = -1.0


def trace(orig: Vec3, dir_: Vec3, depth: int = 0) -> Vec3:
    closest_t = float("inf")
    hit_sphere: Sphere | None = None

    for sphere in SCENE:
        t = sphere.intersect(orig, dir_)
        if t is not None and t < closest_t:
            closest_t = t
            hit_sphere = sphere

    # Проверка пересечения с бесконечным шахматным полом (y = FLOOR_Y)
    floor_t = None
    if dir_.y < -1e-6:
        t = (FLOOR_Y - orig.y) / dir_.y
        if 1e-4 < t < closest_t:
            closest_t = t
            floor_t = t
            hit_sphere = None

    # Если луч улетел в небо — возвращаем градиент
    if hit_sphere is None and floor_t is None:
        t_sky = 0.5 * (dir_.y + 1.0)
        return Vec3(1.0, 1.0, 1.0) * (1.0 - t_sky) + Vec3(0.45, 0.65, 1.0) * t_sky

    hit_point = orig + dir_ * closest_t

    if hit_sphere is not None:
        normal = (hit_point - hit_sphere.center).norm()
        base_color = hit_sphere.color
        refl = hit_sphere.reflectivity
        spec_pow = hit_sphere.specular
    else:
        normal = Vec3(0.0, 1.0, 0.0)
        tile = (math.floor(hit_point.x) + math.floor(hit_point.z)) % 2
        base_color = Vec3(0.9, 0.9, 0.9) if tile == 0 else Vec3(0.15, 0.15, 0.18)
        refl = 0.25
        spec_pow = 20.0

    # Проверка тени (пускаем луч к источнику света)
    to_light = LIGHT_POS - hit_point
    light_dist = math.sqrt(to_light.dot(to_light))
    light_dir = to_light.norm()

    in_shadow = False
    for s in SCENE:
        st = s.intersect(hit_point + normal * 1e-3, light_dir)
        if st is not None and st < light_dist:
            in_shadow = True
            break

    # Модель освещения Фонга (Ambient + Diffuse + Specular)
    ambient = 0.15
    diffuse = 0.0 if in_shadow else max(0.0, normal.dot(light_dir))
    specular = 0.0
    if not in_shadow:
        half_vec = (light_dir - dir_).norm()
        specular = max(0.0, normal.dot(half_vec)) ** spec_pow

    local_color = base_color * (ambient + 0.85 * diffuse) + Vec3(1.0, 1.0, 1.0) * (0.5 * specular)

    # Рекурсивное зеркальное отражение
    if depth < 3 and refl > 0:
        refl_dir = dir_.reflect(normal).norm()
        refl_color = trace(hit_point + normal * 1e-3, refl_dir, depth + 1)
        return local_color * (1.0 - refl) + refl_color * refl

    return local_color


def save_png(filename: str, width: int, height: int, rgb_bytes: bytearray) -> None:
    """Упаковка сырых RGB-байтов в валидный PNG без сторонних библиотек."""
    raw_rows = bytearray()
    stride = width * 3
    for y in range(height):
        raw_rows.append(0)  # байт фильтра PNG (None)
        raw_rows.extend(rgb_bytes[y * stride : (y + 1) * stride])

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png_data = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw_rows), level=6))
        + chunk(b"IEND", b"")
    )
    with open(filename, "wb") as f:
        f.write(png_data)


def render(width: int = 800, height: int = 450, out_file: str = "render.png") -> None:
    aspect = width / height
    fov = math.tan(math.radians(35))
    cam_origin = Vec3(0.0, 0.3, 1.0)
    pixels = bytearray()

    for y in range(height):
        if y % 50 == 0:
            print(f"Рендеринг: {int(y / height * 100)}%", end="\r")
        py = (1.0 - 2.0 * (y + 0.5) / height) * fov
        for x in range(width):
            px = (2.0 * (x + 0.5) / width - 1.0) * aspect * fov
            ray_dir = Vec3(px, py, -1.0).norm()
            col = trace(cam_origin, ray_dir)
            # Гамма-коррекция и перевод в 0..255
            r = int(min(1.0, max(0.0, col.x)) ** (1 / 2.2) * 255)
            g = int(min(1.0, max(0.0, col.y)) ** (1 / 2.2) * 255)
            b = int(min(1.0, max(0.0, col.z)) ** (1 / 2.2) * 255)
            pixels.extend((r, g, b))

    save_png(out_file, width, height, pixels)
    print(f"Готово! Сохранено в {out_file} ({width}x{height})")


if __name__ == "__main__":
    render()
