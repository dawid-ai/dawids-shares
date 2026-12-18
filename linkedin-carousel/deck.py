"""Optional drawing and export helpers for a custom carousel. No built-in story."""
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO

from PIL import Image, ImageDraw


class Deck:
    """Create a page with page(), or add finished artwork with add()."""

    def __init__(self, size=(2160, 2700), background="#ffffff"):
        self.size = size
        self.background = background
        self.pages = []

    def page(self, background=None):
        """Return the new image and a drawing context. No mandatory elements."""
        image = Image.new("RGB", self.size, background or self.background)
        self.pages.append(image)
        return image, ImageDraw.Draw(image)

    def add(self, image):
        """Include artwork from any rendering method without resizing or cropping."""
        if image.size != self.size:
            raise ValueError(f"Expected {self.size}, received {image.size}")
        canvas, _ = self.page()
        rgba = image.convert("RGBA")
        canvas.paste(rgba, mask=rgba.getchannel("A"))

    def save(self, out, title="", author=""):
        """Export only the explicitly added pages, in order."""
        if not self.pages:
            raise ValueError("Add at least one page before exporting.")
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        with ZipFile(out / "slides.zip", "w") as archive:
            for i, image in enumerate(self.pages, 1):
                buf = BytesIO()
                image.save(buf, "PNG")
                archive.writestr(f"{i:03}.png", buf.getvalue())
        self.pages[0].save(out / "carousel.pdf", save_all=True,
                           append_images=self.pages[1:], resolution=180,
                           quality=95, title=title, author=author)
