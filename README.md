# BMW Alloy Car Wheel — 3D CAD Design & Studio Visualization

> **19 × 10J Five-Spoke Split Concave Alloy Wheel** modeled in **SOLIDWORKS** (`PROJECT 2 (BMW WHEEL).SLDPRT`) by **Horens Katlariwala**, exported to neutral **STEP / STL** formats, and rendered with physically-based metallic shaders (`VTK 9.6 PBR`).

---

## 360° Studio Turntable

![BMW Alloy Wheel 360 Turntable](images/05_turntable_360.gif)

---

## Studio PBR Renders

![BMW Alloy Wheel Studio Hero Render](images/01_studio_hero_render.png)

![BMW Alloy Wheel Rear Barrel & Hub](images/02_studio_rear_barrel_angle.png)

---

## Multi-View CAD & Technical Blueprint

![Multi-View CAD Visualization](images/03_multi_view_showcase.png)

![Technical Blueprint & Dimensions](images/04_engineering_blueprint_dims.png)

---

## Verified CAD Geometry & Mass Properties

Extracted directly from the native SolidWorks part (`BMW_Alloy_Wheel.SLDPRT`):

| Parameter | Value |
| :--- | :--- |
| **Wheel Style** | 5-Spoke Split Concave Alloy Rim |
| **Outer Diameter** | `480.60 mm` (`19.0 in` nominal) |
| **Rim Width (Barrel)** | `252.50 mm` (`~10J`) |
| **Overall Axial Depth (incl. spoke dish)** | `300.22 mm` |
| **Inner Barrel Diameter** | `420.87 mm` |
| **Bolt Pattern (PCD)** | `5-Lug · PCD 140.00 mm · Ø12.00 mm` |
| **Stepped Center Bore** | `Ø64.24 / Ø72.50 / Ø80.50 mm` |
| **Solid Volume** | `5,920.86 cm³` (`0.005921 m³`) |
| **Total Surface Area** | `1.2454 m²` |
| **Estimated Mass (Al 6061-T6 @ 2.70 g/cm³)** | `15.99 kg` (`35.25 lb`) |
| **Tessellated Mesh Resolution** | `97,322` triangles (`48,651` vertices) |

---

## Repository Contents

```text
bmw-alloy-wheel-design/
├── README.md
├── render_wheel_visuals.py                # VTK PBR studio, blueprint & 360° GIF renderer
├── cad/
│   ├── BMW_Alloy_Wheel.SLDPRT             # Native SOLIDWORKS part file
│   ├── BMW_Alloy_Wheel.step               # ISO 10303-21 STEP B-Rep CAD export
│   └── BMW_Alloy_Wheel.STL                # High-resolution triangulated mesh
└── images/
    ├── 01_studio_hero_render.png          # 2400×1500 dark studio PBR 3/4 hero render
    ├── 02_studio_rear_barrel_angle.png    # 2000×1350 inner barrel & hub pocket render
    ├── 03_multi_view_showcase.png         # 2400×1400 4-view orthographic + isometric sheet
    ├── 04_engineering_blueprint_dims.png  # 2400×1400 annotated technical blueprint
    └── 05_turntable_360.gif               # 360° rotating showcase GIF
```

## Reproducing the Visualizations

```bash
pip install vtk numpy pillow matplotlib
python render_wheel_visuals.py
```
