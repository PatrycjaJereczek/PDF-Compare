
import fitz
import numpy as np


DPI = 200
DARK_THRESHOLD = 220


class PDFCompareEngine:

    def __init__(self, pdf1, pdf2):
        self.pdf1 = fitz.open(pdf1)
        self.pdf2 = fitz.open(pdf2)

        if len(self.pdf1) != len(self.pdf2):
            self.close()
            raise ValueError(
                "Dokumenty mają różną liczbę stron."
            )

        self.page_count = len(self.pdf1)

        for i in range(self.page_count):
            a = self.pdf1[i].rect
            b = self.pdf2[i].rect

            if not np.allclose(
                [a.width, a.height],
                [b.width, b.height],
                atol=0.1
            ):
                self.close()
                raise ValueError(
                    f"Różne rozmiary stron: {i + 1}"
                )

    def render_page(self, document, page_number):

        page = document[page_number]

        pix = page.get_pixmap(
            matrix=fitz.Matrix(DPI / 72, DPI / 72),
            colorspace=fitz.csGRAY,
            alpha=False
        )

        return np.frombuffer(
            pix.samples,
            dtype=np.uint8
        ).reshape(pix.height, pix.width)

    def compare_page(self, page_number):

        image_a = self.render_page(
            self.pdf1, page_number
        )

        image_b = self.render_page(
            self.pdf2, page_number
        )

        mask_a = image_a < DARK_THRESHOLD
        mask_b = image_b < DARK_THRESHOLD

        # Dokładne porównanie położenia pikseli
        common = mask_a & mask_b
        only_a = mask_a & ~mask_b
        only_b = mask_b & ~mask_a

        # Białe tło
        result = np.full(
            (image_a.shape[0], image_a.shape[1], 3),
            255,
            dtype=np.uint8
        )

        # Wspólne elementy – czarne
        result[common] = [0, 0, 0]

        # PDF 1 – czerwony
        result[only_a] = [220, 30, 30]

        # PDF 2 – niebieski
        result[only_b] = [30, 90, 230]

        return result

    def close(self):
        if hasattr(self, "pdf1"):
            self.pdf1.close()

        if hasattr(self, "pdf2"):
            self.pdf2.close()
