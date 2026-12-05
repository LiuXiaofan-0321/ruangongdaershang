from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import pypdfium2 as pdf
from pypdf import PageObject, PdfReader, PdfWriter, Transformation
from pypdf.generic import ContentStream, NameObject, RectangleObject


ROOT = Path.cwd()
FOLDER = ROOT / "往年期中卷子"
SOURCE = FOLDER / "2023-2024学年上学期期中试卷.pdf"
SCRATCH = ROOT / ".codex-tmp-2023-exam"
SCALE = 1.15
RAW = SOURCE.read_bytes()
reader = PdfReader(BytesIO(RAW))
original = pdf.PdfDocument(RAW)

# Source bands measured in pixels from the reviewed renders, with top-left origin.
# Each band has its own destination Y position at the same scale.
layouts = [
    [
        (1, 48, 77, 48, 394),
        (1, 87, 109, 87, None),
        (1, 115, 184, 115, None),
        (1, 278, 345, 198, None),
        (1, 438, 506, 279, None),
        (1, 600, 686, 361, None),
        (1, 779, 828, 461, None),
        (2, 53, 121, 524, None),
        (2, 216, 284, 606, None),
        (2, 377, 445, 688, None),
        (2, 538, 626, 770, None),
        (2, 720, 769, 872, None),
    ],
    [
        (3, 63, 85, 48, None),
        (3, 90, 135, 78, None),
        (3, 228, 289, 134, None),
        (3, 384, 426, 206, None),
        (3, 520, 627, 259, None),
        (3, 722, 763, 377, None),
        (3, 858, 908, 433, None),
        (4, 46, 133, 483, None),
        (4, 143, 262, 580, None),
        (4, 664, 850, 732, None),
    ],
    [
        (5, 783, 894, 48, None),
        (6, 512, 671, 217, None),
        (7, 660, 899, 442, None),
        (8, 806, 897, 773, None),
    ],
]

types_by_op = {b"Tj": 1, b"f": 2, b"S": 2}
source_ops = {}
source_bounds = {}
for index in range(8):
    source_page = reader.pages[index]
    source_ops[index] = ContentStream(source_page["/Contents"], reader).operations
    source_bounds[index] = [
        (obj.type, obj.get_bounds()) for obj in original[index].get_objects(max_depth=1)
    ]
    assert Counter(types_by_op[op] for _, op in source_ops[index] if op in types_by_op) == Counter(
        kind for kind, bounds in source_bounds[index]
    ), index

writer = PdfWriter()
writer.add_metadata({"/Title": "2023-2024学年上学期期中试卷（A）"})
width, height = original[0].get_size()
for layout in layouts:
    target = writer.add_blank_page(width=width, height=height)
    for number, start, stop, destination, end_x in layout:
        index = number - 1
        lower, upper = height - stop / SCALE, height - start / SCALE
        right = width if end_x is None else end_x / SCALE
        source_page = reader.pages[index]
        selected = []
        cursor = iter(source_bounds[index])
        for args, op in source_ops[index]:
            if op in types_by_op:
                kind, (left, bottom, obj_right, top) = next(cursor)
                assert kind == types_by_op[op], (index, op)
                keep = lower - 0.4 <= bottom and top <= upper + 0.4 and obj_right <= right
                if not keep:
                    if kind == 2:
                        selected.append(([], b"n"))
                    continue
            if op not in (b"BDC", b"EMC"):
                selected.append((args, op))
        assert next(cursor, None) is None
        strip = PageObject.create_blank_page(width=width, height=height)
        stream = ContentStream(None, reader)
        stream.operations = selected
        strip[NameObject("/Contents")] = stream
        strip[NameObject("/Resources")] = source_page["/Resources"]
        strip.cropbox = RectangleObject((0, lower, right, upper))
        target.merge_transformed_page(
            strip, Transformation().translate(ty=(start - destination) / SCALE)
        )
    target.compress_content_streams()

draft = SCRATCH / "draft.pdf"
with draft.open("wb") as file:
    writer.write(file)

preview = pdf.PdfDocument(draft)
assert len(preview) == len(layouts)
for i, page in enumerate(preview, 1):
    page.render(scale=SCALE).to_pil().save(SCRATCH / f"draft-{i}.png")
    text = page.get_textpage().get_text_bounded()
    assert "含答案" not in text and "解：" not in text
    print(i, len(text))
    print("\n".join(line for line in text.splitlines() if line[:3].split(".")[0].isdigit()))
assert sha256(SOURCE.read_bytes()).digest() == sha256(RAW).digest()
