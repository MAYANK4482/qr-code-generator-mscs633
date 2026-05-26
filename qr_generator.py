from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Tuple
from urllib.parse import urlparse

import qrcode
from qrcode.constants import (
    ERROR_CORRECT_H,
    ERROR_CORRECT_L,
    ERROR_CORRECT_M,
    ERROR_CORRECT_Q,
)

# Map user-friendly error-correction labels to the library's integer constants.
# H gives ~30 % redundancy (best for printing / logo overlays),
# Q ~25 %, M ~15 %, L ~7 % (best when the payload is large and image must stay small).
ERROR_LEVELS = {
    "L": ERROR_CORRECT_L,
    "M": ERROR_CORRECT_M,
    "Q": ERROR_CORRECT_Q,
    "H": ERROR_CORRECT_H,
}

DEFAULT_OUTPUT = Path("qr_code.png")


def is_valid_url(candidate: str) -> bool:

    try:
        parsed = urlparse(candidate.strip())
    except (ValueError, AttributeError):
        return False
    return bool(parsed.scheme) and bool(parsed.netloc)


def build_qr(
    payload: str,
    *,
    version: int | None = None,
    error_correction: int = ERROR_CORRECT_H,
    box_size: int = 10,
    border: int = 4,
    fill_color: str = "black",
    back_color: str = "white",
) -> "qrcode.image.pil.PilImage":

    qr = qrcode.QRCode(
        version=version,
        error_correction=error_correction,
        box_size=box_size,
        border=border,
    )
    qr.add_data(payload)
    qr.make(fit=True)  # auto-size if version is None
    return qr.make_image(fill_color=fill_color, back_color=back_color)


def save_qr(image, output_path: Path) -> Path:

    output_path = output_path.expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path)
    return output_path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:

    parser = argparse.ArgumentParser(
        prog="qr_generator",
        description="Generate a scannable QR code (PNG) from a URL or text payload.",
        epilog="Example: python qr_generator.py --url https://example.com --out demo.png",
    )
    parser.add_argument(
        "--url",
        "-u",
        type=str,
        default=None,
        help="URL (or text) to encode. If omitted, the script prompts interactively.",
    )
    parser.add_argument(
        "--out",
        "-o",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Output PNG path (default: {DEFAULT_OUTPUT}).",
    )
    parser.add_argument(
        "--ec",
        type=str,
        choices=list(ERROR_LEVELS.keys()),
        default="H",
        help="Error-correction level: L (~7%%), M (~15%%), Q (~25%%), H (~30%%). Default: H.",
    )
    parser.add_argument(
        "--box-size",
        type=int,
        default=10,
        help="Pixel size of each QR module. Default: 10.",
    )
    parser.add_argument(
        "--border",
        type=int,
        default=4,
        help="Quiet-zone border width, in modules. Spec minimum is 4. Default: 4.",
    )
    parser.add_argument(
        "--fill",
        type=str,
        default="black",
        help="Foreground (module) colour. Accepts CSS names or hex. Default: black.",
    )
    parser.add_argument(
        "--bg",
        type=str,
        default="white",
        help="Background colour. Default: white.",
    )
    parser.add_argument(
        "--version",
        type=int,
        default=None,
        help="QR version 1-40 (controls capacity). Default: auto.",
    )
    return parser.parse_args(argv)


def prompt_for_url() -> str:

    print("=" * 60)
    print("  QR Code Generator — Interactive Mode")
    print("=" * 60)
    while True:
        candidate = input("Enter the URL to encode: ").strip()
        if not candidate:
            print("  ⚠️  Empty input — please type a URL (e.g. https://example.com).")
            continue
        if not is_valid_url(candidate):
            print(
                "  ⚠️  That does not look like a valid URL. "
                "Make sure it starts with http:// or https:// — try again."
            )
            continue
        return candidate


def run(argv: list[str] | None = None) -> Tuple[Path, str]:

    args = parse_args(argv)

    # Choose payload source: CLI flag wins; otherwise drop into interactive mode.
    payload = args.url.strip() if args.url else prompt_for_url()

    # If the CLI provided a payload, double-check it before we waste cycles.
    if args.url and not is_valid_url(payload):
        print(
            f"❌ Refusing to encode '{payload}' — it is not a recognisable URL.\n"
            "   (Pass plain text via the interactive prompt if you really want to.)",
            file=sys.stderr,
        )
        sys.exit(2)

    try:
        image = build_qr(
            payload,
            version=args.version,
            error_correction=ERROR_LEVELS[args.ec],
            box_size=args.box_size,
            border=args.border,
            fill_color=args.fill,
            back_color=args.bg,
        )
        written_to = save_qr(image, args.out)
    except (ValueError, OSError) as exc:
        # ValueError covers payload-too-large for chosen version;
        # OSError covers disk-full / permission-denied during the save.
        print(f"❌ Failed to generate QR code: {exc}", file=sys.stderr)
        sys.exit(1)

    print("✅ QR code generated successfully.")
    print(f"   Payload : {payload}")
    print(f"   Saved to: {written_to}")
    print(f"   Settings: EC={args.ec}, box_size={args.box_size}px, border={args.border} modules")
    return written_to, payload


if __name__ == "__main__":
    run()
