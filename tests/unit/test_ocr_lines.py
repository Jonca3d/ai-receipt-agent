import pytest
from receiptflow.ocr.paddle_service import collect_lines

def test_collect_lines():
    # Mock PaddleOCR output page
    page = {
        "rec_polys": [
            [[10, 10], [50, 10], [50, 20], [10, 20]],
            [[60, 10], [100, 10], [100, 20], [60, 20]],
            [[10, 30], [50, 30], [50, 40], [10, 40]]
        ],
        "rec_texts": [
            "Hello",
            "World",
            "Test"
        ]
    }
    
    lines = collect_lines(page, y_threshold=10)
    assert len(lines) == 2
    assert lines[0] == "Hello World"
    assert lines[1] == "Test"
