"""Script de preparación automática para AETHER-X.

Crea la estructura de directorios requerida, genera LICENSE.txt y dibuja
un icono vectorial moderno con Pillow en assets/aetherx.ico (#0A0A0C + 'X' #10B981).
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter


LICENSE_TEXT = """LICENCIA DE SOFTWARE GRATUITO - AETHER-X
Copyright (c) 2026 AETHER-X Project.

Se concede permiso gratuito, libre de regalías y no exclusivo a cualquier persona
que obtenga una copia de este software y de los archivos de documentación asociados
(el "Software"), para utilizar, copiar y distribuir el Software sin restricciones
con fines personales, educativos o de juego en PC.

CONDICIONES:
1. Este Software se distribuye de forma gratuita ("Freeware").
2. El aviso de copyright anterior y este aviso de permiso se incluirán en todas
   las copias o partes sustanciales del Software.
3. EL SOFTWARE SE PROPORCIONA "TAL CUAL", SIN GARANTÍA DE NINGÚN TIPO, EXPRESA O
   IMPLÍCITA, INCLUYENDO PERO NO LIMITADO A GARANTÍAS DE COMERCIALIZACIÓN O
   IDONEIDAD PARA UN PROPÓSITO PARTICULAR.
"""

DEFAULT_BUILD_PROP = """# AETHER-X Virtual Android build.prop
ro.product.brand=asus
ro.product.manufacturer=ASUSTeK COMPUTER INC.
ro.product.model=ASUS_AI2401_A
ro.product.marketname=ASUS ROG Phone 8 Pro
ro.product.device=AI2401
ro.build.version.release=14
ro.build.version.sdk=34
ro.sf.lcd_density=440
dalvik.vm.heapsize=1024m
persist.sys.aether.cpu_cores=4
persist.sys.aether.ram_mb=4096
persist.sys.aether.max_fps=120
"""


def generate_emerald_icon(png_path: Path, ico_path: Path) -> None:
    """Dibuja un icono vectorial con fondo #0A0A0C y una 'X' geométrica en #10B981."""
    size = 512
    cx = cy = size / 2.0

    # Lienzo transparente con placa redondeada en negro profundo #0A0A0C
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    base_draw = ImageDraw.Draw(img)
    pad = 24
    base_draw.rounded_rectangle(
        (pad, pad, size - pad, size - pad),
        radius=108,
        fill=(10, 10, 12, 255),
        outline=(16, 185, 129, 95),
        width=6,
    )

    # Resplandor sutil esmeralda #10B981 detrás de la 'X'
    glow_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_layer)
    arm = 134
    glow_draw.line([(cx - arm, cy - arm), (cx + arm, cy + arm)], fill=(16, 185, 129, 175), width=56)
    glow_draw.line([(cx + arm, cy - arm), (cx - arm, cy + arm)], fill=(16, 185, 129, 175), width=56)
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=18))
    img = Image.alpha_composite(img, glow_layer)

    draw = ImageDraw.Draw(img)

    # Anillo octogonal geométrico sutil de encuadre
    ring_r = 186
    oct_pts = [
        (
            cx + ring_r * math.cos(math.radians(45 * i + 22.5)),
            cy + ring_r * math.sin(math.radians(45 * i + 22.5)),
        )
        for i in range(8)
    ]
    draw.polygon(oct_pts, outline=(16, 185, 129, 110), width=4)

    # 'X' geométrica biselada en verde esmeralda #10B981
    w = 34
    # Diagonal principal (\)
    slash_1 = [
        (cx - arm - w * 0.45, cy - arm + w * 0.45),
        (cx - arm + w * 0.45, cy - arm - w * 0.45),
        (cx + arm + w * 0.45, cy + arm - w * 0.45),
        (cx + arm - w * 0.45, cy + arm + w * 0.45),
    ]
    # Diagonal secundaria (/)
    slash_2 = [
        (cx + arm - w * 0.45, cy - arm - w * 0.45),
        (cx + arm + w * 0.45, cy - arm + w * 0.45),
        (cx - arm + w * 0.45, cy + arm + w * 0.45),
        (cx - arm - w * 0.45, cy + arm - w * 0.45),
    ]
    draw.polygon(slash_1, fill=(16, 185, 129, 255))
    draw.polygon(slash_2, fill=(52, 211, 153, 255))

    # Núcleo central limpio para contraste geométrico
    core = 20
    draw.polygon(
        [(cx, cy - core), (cx + core, cy), (cx, cy + core), (cx - core, cy)],
        fill=(10, 10, 12, 255),
        outline=(16, 185, 129, 255),
        width=4,
    )

    img.save(png_path, format="PNG")
    img.save(
        ico_path,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )


def main() -> None:
    root = Path(__file__).resolve().parent
    required_dirs = [
        "apks",
        "system_image",
        "platform-tools",
        "icons_cache",
        "shared",
        "assets",
        "release",
        "installer",
    ]
    for folder in required_dirs:
        (root / folder).mkdir(parents=True, exist_ok=True)
        print(f"[OK] Carpeta verificada: /{folder}")

    license_file = root / "LICENSE.txt"
    license_file.write_text(LICENSE_TEXT, encoding="utf-8")
    print("[OK] LICENSE.txt generado.")

    build_prop = root / "system_image" / "build.prop"
    if not build_prop.exists():
        build_prop.write_text(DEFAULT_BUILD_PROP, encoding="utf-8")
        print("[OK] system_image/build.prop inicializado.")

    tools_note = root / "platform-tools" / "README.txt"
    if not tools_note.exists():
        tools_note.write_text(
            "Coloca aquí adb.exe, aapt.exe y scrcpy.exe de Android Platform-Tools para conexión física/AVD.\n",
            encoding="utf-8",
        )

    png_path = root / "assets" / "aetherx.png"
    ico_path = root / "assets" / "aetherx.ico"
    generate_emerald_icon(png_path, ico_path)
    print(f"[OK] Icono generado correctamente en: {ico_path}")


if __name__ == "__main__":
    main()
