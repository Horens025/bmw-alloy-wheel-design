"""
Studio PBR & Technical CAD Visualization Suite for BMW Alloy Wheel (PROJECT 2)
------------------------------------------------------------------------------
Reads cad/BMW_Alloy_Wheel.STL (exported from SolidWorks 2026) and generates:
  1. images/01_studio_hero_render.png       (2400x1500 dark studio PBR 3/4 hero)
  2. images/02_studio_rear_barrel_angle.png (2000x1350 dark studio rear/barrel)
  3. images/03_multi_view_showcase.png      (2400x1400 4-view CAD presentation)
  4. images/04_engineering_blueprint_dims.png (2400x1400 blueprint + dimensions)
  5. images/05_turntable_360.gif            (800x500 360-deg studio turntable)
"""

from pathlib import Path
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from PIL import Image, ImageDraw, ImageFont
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent
STL_PATH = ROOT / "cad" / "BMW_Alloy_Wheel.STL"
IMG_DIR = ROOT / "images"
IMG_DIR.mkdir(parents=True, exist_ok=True)


def load_centered_wheel() -> tuple[vtk.vtkPolyData, vtk.vtkPolyData]:
    """Load STL, center at origin (0,0,0), orient spoke face toward +Z (front),
    barrel toward -Z, vertical up = +Y, right = +X.
    Original SolidWorks STL: X in [23.29..323.51] (spoke face at low X),
    Y in [0..482.6], Z in [0..482.6].
    """
    reader = vtk.vtkSTLReader()
    reader.SetFileName(str(STL_PATH))
    reader.Update()

    tf = vtk.vtkTransform()
    # 1. Center around (173.4, 241.3, 241.3) -> (0,0,0)
    # 2. Rotate -90 deg around Y so original -X (spoke face) maps to +Z (camera front)
    tf.PostMultiply()
    tf.Translate(-173.40, -241.30, -241.30)
    tf.RotateY(90.0)  # original -X -> +Z? Let's verify: RotateY(+90) sends (x,y,z)->(z,y,-x), so -X -> +Z!

    tf_filter = vtk.vtkTransformPolyDataFilter()
    tf_filter.SetInputConnection(reader.GetOutputPort())
    tf_filter.SetTransform(tf)
    tf_filter.Update()

    # Smooth normals with 32-deg feature edge splitting so flat machined faces stay razor-sharp
    normals = vtk.vtkPolyDataNormals()
    normals.SetInputConnection(tf_filter.GetOutputPort())
    normals.ComputePointNormalsOn()
    normals.ComputeCellNormalsOn()
    normals.SplittingOn()
    normals.SetFeatureAngle(32.0)
    normals.ConsistencyOn()
    normals.Update()

    # Extract crisp CAD crease edges (dihedral > 12 deg) for blueprint overlays
    feat = vtk.vtkFeatureEdges()
    feat.SetInputConnection(tf_filter.GetOutputPort())
    feat.BoundaryEdgesOff()
    feat.NonManifoldEdgesOff()
    feat.ManifoldEdgesOff()
    feat.FeatureEdgesOn()
    feat.SetFeatureAngle(12.0)
    feat.Update()

    return normals.GetOutput(), feat.GetOutput()


def vtk_render_to_pil(
    wheel_pd: vtk.vtkPolyData,
    edge_pd: vtk.vtkPolyData,
    width: int,
    height: int,
    cam_pos: tuple,
    cam_focal: tuple = (0.0, 0.0, 0.0),
    cam_up: tuple = (0.0, 1.0, 0.0),
    parallel_scale: float | None = None,
    bg_top: tuple = (0.07, 0.09, 0.13),
    bg_bot: tuple = (0.03, 0.04, 0.06),
    pbr_mode: bool = True,
    show_edges: bool = False,
    show_floor: bool = True,
    wheel_color: tuple = (0.78, 0.81, 0.86),
) -> Image.Image:
    ren = vtk.vtkRenderer()
    ren.GradientBackgroundOn()
    ren.SetBackground(*bg_bot)
    ren.SetBackground2(*bg_top)

    # Wheel Actor
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputData(wheel_pd)
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)

    prop = actor.GetProperty()
    prop.SetColor(*wheel_color)
    if pbr_mode:
        prop.SetInterpolationToPBR()
        prop.SetMetallic(0.90)
        prop.SetRoughness(0.24)
        prop.SetCoatStrength(0.35)
        prop.SetCoatRoughness(0.12)
    else:
        prop.SetInterpolationToPhong()
        prop.SetAmbient(0.25)
        prop.SetDiffuse(0.70)
        prop.SetSpecular(0.45)
        prop.SetSpecularPower(40)
    ren.AddActor(actor)

    if show_edges:
        emapper = vtk.vtkPolyDataMapper()
        emapper.SetInputData(edge_pd)
        emapper.ScalarVisibilityOff()
        eactor = vtk.vtkActor()
        eactor.SetMapper(emapper)
        eactor.GetProperty().SetColor(0.10, 0.13, 0.18)
        eactor.GetProperty().LightingOff()
        eactor.GetProperty().SetLineWidth(1.0)
        eactor.GetProperty().SetOpacity(0.50)
        ren.AddActor(eactor)

    if show_floor:
        # Subtle dark reflective studio pedestal disc under wheel (y = -241.5 mm)
        disc = vtk.vtkCylinderSource()
        disc.SetRadius(650.0)
        disc.SetHeight(2.0)
        disc.SetResolution(72)
        dmapper = vtk.vtkPolyDataMapper()
        dmapper.SetInputConnection(disc.GetOutputPort())
        dactor = vtk.vtkActor()
        dactor.SetMapper(dmapper)
        dactor.SetPosition(0.0, -242.5, 0.0)
        dprop = dactor.GetProperty()
        dprop.SetColor(0.06, 0.075, 0.10)
        dprop.SetInterpolationToPBR()
        dprop.SetMetallic(0.25)
        dprop.SetRoughness(0.32)
        ren.AddActor(dactor)

    # 3-Point Studio Lighting Rig
    ren.RemoveAllLights()
    key = vtk.vtkLight()
    key.SetLightTypeToSceneLight()
    key.SetPosition(650, 700, 850)
    key.SetFocalPoint(0, 0, 0)
    key.SetColor(1.0, 0.98, 0.95)
    key.SetIntensity(2.4)
    ren.AddLight(key)

    fill = vtk.vtkLight()
    fill.SetLightTypeToSceneLight()
    fill.SetPosition(-800, 350, 450)
    fill.SetFocalPoint(0, 0, 0)
    fill.SetColor(0.70, 0.84, 1.0)
    fill.SetIntensity(1.35)
    ren.AddLight(fill)

    rim = vtk.vtkLight()
    rim.SetLightTypeToSceneLight()
    rim.SetPosition(-200, 600, -850)
    rim.SetFocalPoint(0, 0, 0)
    rim.SetColor(0.55, 0.85, 1.0)
    rim.SetIntensity(1.9)
    ren.AddLight(rim)

    under = vtk.vtkLight()
    under.SetLightTypeToSceneLight()
    under.SetPosition(250, -350, 400)
    under.SetFocalPoint(0, 0, 0)
    under.SetColor(0.9, 0.92, 0.98)
    under.SetIntensity(0.7)
    ren.AddLight(under)

    cam = ren.GetActiveCamera()
    cam.SetPosition(*cam_pos)
    cam.SetFocalPoint(*cam_focal)
    cam.SetViewUp(*cam_up)
    if parallel_scale is not None:
        cam.ParallelProjectionOn()
        cam.SetParallelScale(parallel_scale)
    else:
        cam.SetViewAngle(30.0)
    ren.ResetCameraClippingRange()

    rw = vtk.vtkRenderWindow()
    rw.SetOffScreenRendering(1)
    rw.AddRenderer(ren)
    rw.SetSize(width, height)
    rw.SetMultiSamples(4)
    rw.Render()

    w2i = vtk.vtkWindowToImageFilter()
    w2i.SetInput(rw)
    w2i.SetInputBufferTypeToRGB()
    w2i.ReadFrontBufferOff()
    w2i.Update()

    img_vtk = w2i.GetOutput()
    dims = img_vtk.GetDimensions()
    arr = vtk_to_numpy(img_vtk.GetPointData().GetScalars()).reshape(dims[1], dims[0], 3)
    arr = np.flipud(arr)
    return Image.fromarray(arr)


def get_font(size: int, bold: bool = False):
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/bahnschrift.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for c in candidates:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def annotate_studio_hero(img: Image.Image, title: str, subtitle: str, footer_specs: str) -> Image.Image:
    draw = ImageDraw.Draw(img, "RGBA")
    W, H = img.size
    # Subtle top & bottom gradient bars
    draw.rectangle([0, H - 105, W, H], fill=(10, 14, 22, 205))
    draw.line([(60, H - 105), (W - 60, H - 105)], fill=(0, 180, 216, 160), width=2)

    f_tag = get_font(22, bold=True)
    f_title = get_font(44, bold=True)
    f_sub = get_font(24, bold=False)
    f_foot = get_font(22, bold=False)

    draw.text((64, 48), "SOLIDWORKS 3D CAD  ·  PBR STUDIO RENDER", fill=(0, 205, 225, 255), font=f_tag)
    draw.text((64, 80), title, fill=(242, 246, 255, 255), font=f_title)
    draw.text((64, 134), subtitle, fill=(165, 178, 204, 255), font=f_sub)
    draw.text((64, H - 68), footer_specs, fill=(220, 228, 245, 255), font=f_foot)
    draw.text((W - 64, H - 68), "DESIGNED BY HORENS.K", fill=(130, 145, 175, 255), font=f_foot, anchor="ra")
    return img


def render_multi_view_sheet(wheel_pd: vtk.vtkPolyData, edge_pd: vtk.vtkPolyData):
    """Create 4-view crisp studio CAD presentation sheet (2400x1400)."""
    views = [
        ("FRONT SPOKE FACE",      (0, 0, 1100),   (0, 1, 0), 275.0, False),
        ("SIDE BARREL PROFILE",   (1100, 0, 0),   (0, 1, 0), 275.0, False),
        ("REAR HUB & MOUNTING",   (0, 0, -1100),  (0, 1, 0), 275.0, False),
        ("ISOMETRIC CAD + EDGES", (760, 420, 780),(0, 1, 0), None,  True),
    ]
    sheet = Image.new("RGB", (2400, 1400), (247, 249, 251))
    draw = ImageDraw.Draw(sheet)
    f_h = get_font(42, bold=True)
    f_sub = get_font(22, bold=False)
    f_lbl = get_font(22, bold=True)

    draw.text((70, 44), "BMW ALLOY CAR WHEEL — MULTI-VIEW CAD VISUALIZATION", fill=(22, 27, 36), font=f_h)
    draw.text((70, 98), "19 × 10J Five-Spoke Split Alloy Rim  ·  SolidWorks Native Geometry (97,322 Triangles)", fill=(108, 120, 140), font=f_sub)
    draw.line([(70, 142), (2330, 142)], fill=(215, 222, 234), width=2)

    positions = [(70, 170), (1220, 170), (70, 775), (1220, 775)]
    pw, ph = 1110, 570
    for (lbl, pos, up, pscale, is_iso), (px, py) in zip(views, positions):
        panel = vtk_render_to_pil(
            wheel_pd, edge_pd, pw, ph,
            cam_pos=pos, cam_up=up, parallel_scale=pscale,
            bg_top=(0.985, 0.99, 0.995), bg_bot=(0.94, 0.955, 0.975),
            pbr_mode=True, show_edges=False, show_floor=False,
            wheel_color=(0.74, 0.78, 0.84) if not is_iso else (0.78, 0.82, 0.88),
        )
        sheet.paste(panel, (px, py))
        draw.rectangle([px, py, px + pw, py + ph], outline=(210, 218, 230), width=2)
        draw.text((px + 22, py + 18), lbl, fill=(22, 27, 36), font=f_lbl)

    sheet.save(IMG_DIR / "03_multi_view_showcase.png")


def vtk_blueprint_ortho(wheel_pd: vtk.vtkPolyData, width: int, height: int, cam_pos: tuple, pscale: float) -> Image.Image:
    """Render clean technical CAD silhouette + faint cel-shaded clay for blueprint sheets."""
    ren = vtk.vtkRenderer()
    ren.SetBackground(0.968, 0.976, 0.984)

    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputData(wheel_pd)
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    prop = actor.GetProperty()
    prop.SetColor(0.90, 0.93, 0.96)
    prop.SetInterpolationToPhong()
    prop.SetAmbient(0.55)
    prop.SetDiffuse(0.45)
    prop.SetSpecular(0.10)
    ren.AddActor(actor)

    cam = ren.GetActiveCamera()
    cam.SetPosition(*cam_pos)
    cam.SetFocalPoint(0, 0, 0)
    cam.SetViewUp(0, 1, 0)
    cam.ParallelProjectionOn()
    cam.SetParallelScale(pscale)

    sil = vtk.vtkPolyDataSilhouette()
    sil.SetInputData(wheel_pd)
    sil.SetCamera(cam)
    sil.SetEnableFeatureAngle(1)
    sil.SetFeatureAngle(24.0)
    smapper = vtk.vtkPolyDataMapper()
    smapper.SetInputConnection(sil.GetOutputPort())
    sactor = vtk.vtkActor()
    sactor.SetMapper(smapper)
    sactor.GetProperty().SetColor(0.08, 0.11, 0.16)
    sactor.GetProperty().LightingOff()
    sactor.GetProperty().SetLineWidth(1.5)
    ren.AddActor(sactor)

    ren.ResetCameraClippingRange()
    rw = vtk.vtkRenderWindow()
    rw.SetOffScreenRendering(1)
    rw.AddRenderer(ren)
    rw.SetSize(width, height)
    rw.SetMultiSamples(4)
    rw.Render()

    w2i = vtk.vtkWindowToImageFilter()
    w2i.SetInput(rw)
    w2i.SetInputBufferTypeToRGB()
    w2i.ReadFrontBufferOff()
    w2i.Update()
    img_vtk = w2i.GetOutput()
    dims = img_vtk.GetDimensions()
    arr = vtk_to_numpy(img_vtk.GetPointData().GetScalars()).reshape(dims[1], dims[0], 3)
    return Image.fromarray(np.flipud(arr))


def render_engineering_blueprint(wheel_pd: vtk.vtkPolyData):
    """Create crisp technical blueprint sheet with silhouette CAD views, dimensions & mass specs."""
    front_img = vtk_blueprint_ortho(wheel_pd, 1050, 1050, (0, 0, 1200), pscale=325.0)
    side_img = vtk_blueprint_ortho(wheel_pd, 900, 620, (1200, 0, 0), pscale=295.0)

    fig = plt.figure(figsize=(16, 9.33), dpi=150)
    fig.patch.set_facecolor("#f7f9fb")

    fig.text(0.045, 0.925, "BMW ALLOY CAR WHEEL  ·  TECHNICAL BLUEPRINT", color="#161b24", fontsize=21, fontweight="bold")
    fig.text(0.045, 0.895, "DIMENSIONS IN MILLIMETERS  ·  SOLIDWORKS CAD MODEL VERIFIED", color="#6d7a8e", fontsize=10.5, fontweight="bold")
    fig.text(0.955, 0.925, "SCALE 1:10  ·  SHEET 1", color="#00a896", fontsize=11.5, fontweight="bold", ha="right")

    # Left: Front Elevation Silhouette + Annotated Dimensions
    ax1 = fig.add_axes([0.045, 0.12, 0.45, 0.74])
    ax1.imshow(front_img, extent=[-325, 325, -325, 325])
    th = np.linspace(0, 2 * np.pi, 180)
    ax1.plot(70.0 * np.cos(th), 70.0 * np.sin(th), color="#00a896", ls="--", lw=1.2, zorder=4)
    ax1.plot(240.3 * np.cos(th), 240.3 * np.sin(th), color="#1d6fe8", ls="-", lw=0.9, alpha=0.55, zorder=4)

    def callout(ax, xy, xyt, txt, col="#00a896"):
        ax.scatter([xy[0]], [xy[1]], color="#161b24", s=18, zorder=6)
        ax.plot([xy[0], xyt[0]], [xy[1], xyt[1]], color="#7a889b", lw=1.0, zorder=5)
        ha = "left" if xyt[0] >= xy[0] else "right"
        ax.text(xyt[0], xyt[1], txt, color="#161b24", fontsize=8.4, fontweight="bold", ha=ha, va="center",
                bbox=dict(boxstyle="round,pad=0.22", facecolor="#ffffff", edgecolor=col, lw=1.0), zorder=7)

    callout(ax1, (0, 240.3), (-115, 290), "OD Ø 480.60 mm (19 in)", "#1d6fe8")
    callout(ax1, (-150, 150), (-155, 222), "INNER BARREL Ø 420.87 mm", "#161b24")
    callout(ax1, (49.5, 49.5), (125, 275), "PCD Ø 140.00 mm (5 × Ø12.00)", "#00a896")
    callout(ax1, (32.1, 0), (125, -275), "CENTER BORE Ø 64.24 / 72.50 mm", "#00a896")
    ax1.set_xlim(-395, 395)
    ax1.set_ylim(-330, 330)
    ax1.axis("off")
    ax1.set_title("FRONT ELEVATION (SPOKE FACE)", color="#161b24", fontsize=11, fontweight="bold")

    # Right-Top: Side Elevation Silhouette
    ax2 = fig.add_axes([0.52, 0.43, 0.43, 0.43])
    ax2.imshow(side_img, extent=[-428, 428, -295, 295])
    ax2.annotate("", xy=(-150.1, -268), xytext=(102.4, -268), arrowprops=dict(arrowstyle="<->", color="#00a896", lw=1.6))
    ax2.text(-24, -298, "RIM WIDTH: 252.50 mm (~10J)  ·  OVERALL DEPTH: 300.2 mm", color="#00a896", fontsize=9, fontweight="bold", ha="center")
    ax2.set_xlim(-360, 360)
    ax2.set_ylim(-325, 285)
    ax2.axis("off")
    ax2.set_title("SIDE PROFILE (BARREL & SPOKE CONCAVITY)", color="#161b24", fontsize=11, fontweight="bold")

    # Right-Bottom: Verified CAD & Physical Spec Card
    ax3 = fig.add_axes([0.52, 0.11, 0.43, 0.29])
    ax3.set_facecolor("#ffffff")
    for sp in ax3.spines.values():
        sp.set_color("#cfd7e3")
        sp.set_linewidth(1.2)
    ax3.set_xticks([]); ax3.set_yticks([])
    ax3.set_xlim(0, 10); ax3.set_ylim(0, 10)
    ax3.text(0.4, 8.6, "VERIFIED CAD & MASS PROPERTIES (SOLIDWORKS)", color="#00a896", fontsize=10.5, fontweight="bold")

    specs = [
        ("Outer Rim Diameter", "480.60 mm (19.0 in)"),
        ("Rim Width / Barrel Depth", "252.50 mm / 300.22 mm"),
        ("Bolt Pattern / Lug Holes", "5-Lug · PCD 140.00 mm · Ø12.00 mm"),
        ("Center Bore / Hub Stepped", "Ø64.24 / Ø72.50 / Ø80.50 mm"),
        ("Solid Volume / Surface Area", "5,920.86 cm³  /  1.2454 m²"),
        ("Est. Mass (Al 6061-T6 @ 2.70 g/cm³)", "15.99 kg (35.25 lb)"),
    ]
    for i, (k, v) in enumerate(specs):
        yy = 7.1 - i * 1.22
        ax3.text(0.4, yy, k, color="#6d7a8e", fontsize=9.2, fontweight="bold")
        ax3.text(5.4, yy, v, color="#161b24", fontsize=9.5, fontweight="bold")

    fig.text(0.045, 0.045, "ALLOY CAR WHEEL DESIGN", color="#161b24", fontsize=11, fontweight="bold")
    fig.text(0.955, 0.045, "DRAWN BY HORENS.K  ·  BMW WHEEL CAD", color="#161b24", fontsize=10.5, fontweight="bold", ha="right")
    fig.savefig(IMG_DIR / "04_engineering_blueprint_dims.png", dpi=150)
    plt.close(fig)


def render_turntable_gif(wheel_pd: vtk.vtkPolyData, edge_pd: vtk.vtkPolyData):
    """Render smooth 60-frame 360-degree studio turntable GIF (800x500)."""
    frames = []
    n_frames = 60
    r_cam = 820.0
    for k in range(n_frames):
        ang = 2.0 * np.pi * k / n_frames
        cx = r_cam * np.sin(ang)
        cz = r_cam * np.cos(ang)
        cy = 185.0
        fr = vtk_render_to_pil(
            wheel_pd, edge_pd, 800, 500,
            cam_pos=(cx, cy, cz),
            bg_top=(0.08, 0.10, 0.15), bg_bot=(0.03, 0.04, 0.06),
            pbr_mode=True, show_edges=False, show_floor=True,
            wheel_color=(0.79, 0.82, 0.87),
        )
        draw = ImageDraw.Draw(fr)
        draw.text((24, 20), "BMW ALLOY WHEEL · 360° CAD TURNTABLE", fill=(0, 210, 225), font=get_font(16, bold=True))
        frames.append(fr.convert("P", palette=Image.ADAPTIVE, colors=256))

    frames[0].save(
        IMG_DIR / "05_turntable_360.gif",
        save_all=True,
        append_images=frames[1:],
        duration=55,
        loop=0,
        optimize=True,
    )


def main():
    wheel_pd, edge_pd = load_centered_wheel()

    print("1/5 Rendering studio hero render...")
    hero = vtk_render_to_pil(
        wheel_pd, edge_pd, 2400, 1500,
        cam_pos=(660, 250, 740),
        cam_focal=(-40, 25, 0),
        bg_top=(0.09, 0.11, 0.16), bg_bot=(0.025, 0.03, 0.045),
        pbr_mode=True, show_edges=False, show_floor=True,
        wheel_color=(0.80, 0.83, 0.88),
    )
    hero = annotate_studio_hero(
        hero,
        "BMW ALLOY CAR WHEEL",
        "19 × 10J Five-Spoke Split Concave Forged Alloy Design",
        "OD 480.60 mm  |  Width 252.50 mm  |  PCD 140.00 mm (5-Lug)  |  Est. Al 6061-T6 Mass: 15.99 kg",
    )
    hero.save(IMG_DIR / "01_studio_hero_render.png")

    print("2/5 Rendering rear/barrel studio angle...")
    rear = vtk_render_to_pil(
        wheel_pd, edge_pd, 2000, 1350,
        cam_pos=(-680, 270, -730),
        cam_focal=(40, 35, 0),
        bg_top=(0.08, 0.10, 0.14), bg_bot=(0.025, 0.03, 0.045),
        pbr_mode=True, show_edges=False, show_floor=True,
        wheel_color=(0.76, 0.79, 0.84),
    )
    rear = annotate_studio_hero(
        rear,
        "INNER BARREL & HUB ARCHITECTURE",
        "Deep-Lip Drop Center Barrel with Weight-Reduction Back-Milling Pockets",
        "Inner Barrel Ø420.87 mm  |  Center Bore Ø72.50 mm  |  Volume 5,920.9 cm³  |  Area 1.245 m²",
    )
    rear.save(IMG_DIR / "02_studio_rear_barrel_angle.png")

    print("3/5 Rendering 4-view CAD presentation sheet...")
    render_multi_view_sheet(wheel_pd, edge_pd)

    print("4/5 Rendering engineering blueprint with dimensions...")
    render_engineering_blueprint(wheel_pd)

    print("5/5 Rendering 360-degree turntable GIF...")
    render_turntable_gif(wheel_pd, edge_pd)
    print("All BMW wheel visuals complete!")


if __name__ == "__main__":
    main()
