import json
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response, FileResponse
import os
from PIL import Image
import io
import cairosvg
from xml.dom import minidom

app = FastAPI(title="Hanzi SVG/GIF API")

# -------------------------------
# 1. Đường dẫn tuyệt đối
# -------------------------------
BASE_DIR = "/Applications/MAMP/htdocs/projectX/makemeahanzi"
DICT_PATH = os.path.join(BASE_DIR, "dictionary.txt")
SVGS_DIR = os.path.join(BASE_DIR, "svgs")

# -------------------------------
# 2. Load dictionary
# -------------------------------
dict_data = {}
with open(DICT_PATH, encoding="utf-8") as f:
    for line in f:
        item = json.loads(line)
        dict_data[item["character"]] = item

# -------------------------------
# 3. JSON endpoint
# -------------------------------
@app.get("/char/{ch}")
def get_char(ch: str):
    if ch not in dict_data:
        raise HTTPException(status_code=404, detail="Character not found")
    return {
        "character": ch,
        "info": dict_data[ch]
    }

# -------------------------------
# 4. SVG endpoint
# -------------------------------
@app.get("/char/{ch}/svg")
def get_svg(ch: str):
    # file SVG theo unicode codepoint
    codepoint = f"{ord(ch):05d}"
    svg_path = os.path.join(SVGS_DIR, f"{codepoint}.svg")
    if not os.path.exists(svg_path):
        raise HTTPException(status_code=404, detail="SVG not found")
    return FileResponse(svg_path, media_type="image/svg+xml")

# -------------------------------
# 5. GIF endpoint từ SVG
# -------------------------------
@app.get("/char/{ch}/gif")
def get_gif(ch: str):
    codepoint = f"{ord(ch):05d}"
    svg_path = os.path.join(SVGS_DIR, f"{codepoint}.svg")
    if not os.path.exists(svg_path):
        raise HTTPException(status_code=404, detail="SVG not found")

    # Đọc SVG và phân tích các <path> để tạo frame từng nét
    doc = minidom.parse(svg_path)
    path_elements = doc.getElementsByTagName("path")
    frames = []
    canvas_size = 256

    # Vẽ từng frame: mỗi frame thêm một path
    for i in range(1, len(path_elements)+1):
        # Lấy SVG chỉ chứa các path từ 0..i-1
        new_svg = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1024 1024'>"
        for p in path_elements[:i]:
            d = p.getAttribute("d")
            new_svg += f"<path d='{d}' fill='none' stroke='black' stroke-width='40'/>"
        new_svg += "</svg>"

        # Convert SVG frame sang PNG bằng cairosvg
        png_bytes = cairosvg.svg2png(bytestring=new_svg.encode("utf-8"), output_width=canvas_size, output_height=canvas_size)
        img = Image.open(io.BytesIO(png_bytes))
        frames.append(img)

    # Xuất GIF vào memory
    gif_bytes = io.BytesIO()
    frames[0].save(
        gif_bytes,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=300,
        loop=0
    )
    gif_bytes.seek(0)
    return Response(content=gif_bytes.getvalue(), media_type="image/gif")

