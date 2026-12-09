# 🔦 Raytracer

A lightweight, zero-dependency 3D raytracing engine written in pure Python and vanilla JavaScript. Renders reflective spheres, hard shadows, Phong shading, and an infinite checkered floor from scratch using pure vector math.

### **🌐 Live Demo: https://boolsec.github.io/Raytracer**

![Raytracer Render Preview](preview.png)

## ✨ Features

* **Zero Dependencies:** Uses only the Python standard library (`math`, `struct`, `zlib`) and native HTML5 Canvas.
* **Pure Math Pipeline:** Custom `Vec3` vector algebra, ray-sphere quadratic intersection, and recursive ray reflections.
* **Realistic Lighting:** Phong reflection model (ambient, diffuse, and specular highlights) with ray-traced shadows and gamma correction (`γ = 2.2`).
* **Custom PNG Encoder:** Packs raw RGB pixel buffers into valid `.png` files via `zlib` and `CRC32` without `Pillow` or external imaging libraries.
* **Interactive Web UI:** Real-time browser renderer with adaptive preview rendering, adjustable light coordinates, reflectivity, reflection bounce depth, FOV, and 4x SSAA anti-aliasing.

## 🚀 Usage (Python CLI)

Requires **Python 3.10+**.

```bash
# Run the renderer (outputs render.png)
python raytracer.py
```

## 🧠 How It Works

1. **Primary Rays:** Casts rays from the camera origin through each pixel on the virtual viewport.
2. **Intersection:** Solves analytical ray-sphere intersections and checks hits against the infinite checkered ground plane (`y = -1.0`).
3. **Shadow Rays:** Fires secondary rays from the hit point toward the light source to determine occlusion.
4. **Recursive Reflections:** Bounces reflected rays across surfaces up to the configured recursion depth to capture inter-object reflections.

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information.
