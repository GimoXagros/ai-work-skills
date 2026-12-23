#!/usr/bin/env python3
"""Rasterize explicit font glyphs into fixed cells with coverage and clipping checks."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile


def rasterize(font_path, spec, output):
    import png
    import uharfbuzz as hb
    import fontTools
    from fontTools.ttLib import TTFont

    font_path, output = Path(font_path), Path(output)
    chars = spec['chars']
    if not isinstance(chars, list) or not chars or any(not isinstance(c, str) or len(c) != 1 for c in chars):
        raise ValueError('chars must contain individual Unicode code points; shaping is unsupported')
    if len(set(chars)) != len(chars):
        raise ValueError('Duplicate characters')
    size, width, height = spec['size'], spec['cell_width'], spec['cell_height']
    baseline, x_offset, threshold = spec['baseline'], spec.get('x_offset', 0), spec.get('threshold', 128)
    if any(type(v) is not int or not 1 <= v <= 512 for v in (size, width, height)):
        raise ValueError('size and cell dimensions must be integers 1..512')
    if type(baseline) is not int or not 0 <= baseline <= height or type(x_offset) is not int:
        raise ValueError('Invalid baseline or x_offset')
    if type(threshold) is not int or not 1 <= threshold <= 255:
        raise ValueError('threshold must be 1..255')
    allow_empty = spec.get('allow_empty', [])
    if not isinstance(allow_empty, list) or any(c not in chars for c in allow_empty):
        raise ValueError('allow_empty must be a subset of chars')
    if output.exists():
        raise ValueError('Output directory already exists; choose a new path')
    with TTFont(font_path, fontNumber=0) as ttfont:
        cmap = ttfont.getBestCmap() or {}
        missing = [f'U+{ord(c):04X}' for c in chars if not cmap.get(ord(c)) or cmap[ord(c)] == '.notdef']
    if missing:
        raise ValueError('Font lacks glyphs: ' + ', '.join(missing))
    font = hb.Font(hb.Face(font_path.read_bytes(), 0))
    font.scale = (size * 64, size * 64)
    columns = min(16, len(chars))
    atlas_width = columns * width
    atlas_height = ((len(chars) + columns - 1) // columns) * height
    atlas = [bytearray(atlas_width) for _ in range(atlas_height)]
    records = []
    for glyph_id, char in enumerate(chars):
        index = font.get_nominal_glyph(ord(char))
        draw = hb.RasterDraw()
        draw.scale_factor = (64, 64)
        if not index or not draw.draw_glyph_or_fail(font, index):
            raise ValueError(f'Unsupported outline for U+{ord(char):04X}')
        image = draw.render()
        if image is None:
            raise ValueError('Glyph rasterization failed')
        ext, pixels = image.extents, image.buffer
        left, top, right, bottom = width, height, 0, 0
        # A8 rows run bottom up. Ignore padding and check clipping before thresholding.
        for row in range(ext.height):
            y = baseline - ext.y_origin - row - 1
            start = row * ext.stride
            for col, alpha in enumerate(pixels[start:start + ext.width]):
                if not alpha:
                    continue
                x = x_offset + ext.x_origin + col
                if not (0 <= x < width and 0 <= y < height):
                    raise ValueError(f'Glyph U+{ord(char):04X} clips the cell; adjust dimensions or baseline explicitly')
                if alpha >= threshold:
                    atlas[glyph_id // columns * height + y][glyph_id % columns * width + x] = 255
                    left, top = min(x, left), min(y, top)
                    right, bottom = max(x + 1, right), max(y + 1, bottom)
        if not right and char not in allow_empty:
            raise ValueError(f'Glyph U+{ord(char):04X} has no visible pixels; explicitly allow intended blank glyphs')
        records.append({'glyph_id': glyph_id, 'char': char, 'codepoint': f'U+{ord(char):04X}',
                        'ink_bbox': (left, top, right, bottom) if right else None,
                        'font_advance_px': font.get_glyph_h_advance(index) / 64})
    manifest = {'schema_version': 1, 'font_sha256': hashlib.sha256(font_path.read_bytes()).hexdigest(),
                'settings': spec, 'columns': columns, 'glyphs': records,
                'uharfbuzz': hb.__version__, 'harfbuzz': hb.version_string(), 'pypng': png.__version__, 'fonttools': fontTools.__version__,
                'note': 'Atlas contains binary luminance pixels; console tile packing is a separate operation.'}
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.glyph-stage-', dir=output.parent) as temporary:
        stage = Path(temporary) / 'result'
        stage.mkdir()
        with (stage / 'atlas.png').open('wb') as stream:
            png.Writer(atlas_width, atlas_height, greyscale=True, bitdepth=8).write(stream, atlas)
        (stage / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        stage.rename(output)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font', type=Path, required=True)
    parser.add_argument('--spec', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = rasterize(args.font, json.loads(args.spec.read_text(encoding='utf-8-sig')), args.output)
        print(json.dumps({'output': str(args.output.resolve()), 'glyph_count': len(result['glyphs'])}))
    except (ValueError, KeyError, TypeError, OSError, ImportError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
