import os

os.environ["PADDLE_PDX_ENABLE_MKLDNN_BYDEFAULT"] = "0"

from paddleocr import PaddleOCR

def box_center_y(box):
    return sum(point[1] for point in box) / 4

def box_left_x(box):
    return min(point[0] for point in box)

def collect_lines(page, y_threshold=10):
    blocks = []

    polys = page.get("rec_polys") or page.get("dt_polys")
    texts = page["rec_texts"]

    for box, text in zip(polys, texts):
        cy = box_center_y(box)
        x = box_left_x(box)

        blocks.append({
            "text": text,
            "cy": cy,
            "x": x,
        })

    blocks.sort(key=lambda b: b["cy"])

    lines = []

    for block in blocks:
        for line in lines:
            if abs(block["cy"] - line["cy"]) <= y_threshold:
                line["blocks"].append(block)
                line["cy"] = sum(b["cy"] for b in line["blocks"]) / len(line["blocks"])
                break
        else:
            lines.append({
                "cy": block["cy"],
                "blocks": [block],
            })

    result_lines = []

    for line in lines:
        line["blocks"].sort(key=lambda b: b["x"])
        result_lines.append(" ".join(b["text"] for b in line["blocks"]))

    return result_lines

class OCRService:
    def __init__(self, lang="ru", use_textline_orientation=True):
        self.ocr = PaddleOCR(lang=lang, use_textline_orientation=use_textline_orientation)

    def extract_text(self, image_path: str | bytes) -> str:
        result = self.ocr.predict(image_path)
        if not result or not result[0]:
            return ""
        page = result[0]
        lines = collect_lines(page)
        return "\n".join(lines)
