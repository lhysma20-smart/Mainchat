import os
from PIL import Image, ImageFilter
import numpy as np

src_path = "C:/Users/smart/.gemini/antigravity/brain/92c44a75-33c3-4d96-8bb1-74f3e2c4b5cc/.user_uploaded/media_1795397267601_3f376a80.jpg"
out_dir = "C:/MainPr/chatbot/mobile/assets/emoticons"
os.makedirs(out_dir, exist_ok=True)

img = Image.open(src_path).convert("RGBA")
w, h = img.size

labels = [
    # Row 0
    ("work", "열일"),
    ("dont_want_to_work", "일하기시러잉"),
    ("busy", "바쁘세요?"),
    ("angry", "화남"),
    ("todo", "할일"),
    ("done", "끝!"),
    # Row 1
    ("great", "대단해요!"),
    ("shy", "쑥스럽네용"),
    ("good_idea", "굿아이디어!"),
    ("leave_it_to_me", "맡겨주세요!"),
    ("im_fine", "난 괜찮아.."),
    ("endure", "견뎌"),
    # Row 2
    ("please_check", "확인부탁드립니다!"),
    ("checked", "확인했습니닷!"),
    ("on_my_way", "얼른 가겠습니닷!!"),
    ("safe_trip", "조심히 오세요"),
    ("important", "중요"),
    ("exhausted", "탈진"),
    # Row 3
    ("mirror", "거울보기"),
    ("resignation", "사직서"),
    ("see_you_tomorrow", "내일 뵙겠습니다"),
    ("goodbye", "들어가세요"),
    ("sleep", "취침"),
    ("wake_up", "기상"),
]

rows, cols = 4, 6
cell_w = w / cols
cell_h = h / rows

metadata = []

# Flood fill outer background to transparent
for idx, (ename, kname) in enumerate(labels):
    r = idx // cols
    c = idx % cols
    
    # Calculate bounding box with small margin adjustment
    left = int(c * cell_w)
    right = int((c + 1) * cell_w)
    top = int(r * cell_h)
    bottom = int((r + 1) * cell_h)
    
    cell = img.crop((left, top, right, bottom))
    
    # Let's crop tighter by detecting content (non-background)
    cell_np = np.array(cell)
    # Background color is around [245, 245, 245]
    diff = np.abs(cell_np[:, :, :3].astype(float) - np.array([245, 245, 245]))
    dist = np.max(diff, axis=2)
    # Mask of foreground
    fg = dist > 12
    
    # If foreground exists, find bounding box
    rows_fg = np.any(fg, axis=1)
    cols_fg = np.any(fg, axis=0)
    if np.any(rows_fg) and np.any(cols_fg):
        rmin, rmax = np.where(rows_fg)[0][[0, -1]]
        cmin, cmax = np.where(cols_fg)[0][[0, -1]]
        
        # Add padding of 4px
        pad = 4
        rmin = max(0, rmin - pad)
        rmax = min(cell.height, rmax + pad)
        cmin = max(0, cmin - pad)
        cmax = min(cell.width, cmax + pad)
        
        cell = cell.crop((cmin, rmin, cmax, rmax))
    
    # Now make background transparent using flood fill from edges
    cell_rgba = cell.convert("RGBA")
    arr = np.array(cell_rgba)
    h_c, w_c, _ = arr.shape
    
    # Create mask: pixels close to background color #F5F5F5
    bg_diff = np.max(np.abs(arr[:, :, :3].astype(float) - np.array([245, 245, 245])), axis=2)
    bg_cand = bg_diff <= 16
    
    # Flood fill from the 4 outer borders so we don't clear inner whites
    from collections import deque
    is_outer_bg = np.zeros((h_c, w_c), dtype=bool)
    q = deque()
    
    for y in range(h_c):
        if bg_cand[y, 0]:
            is_outer_bg[y, 0] = True
            q.append((y, 0))
        if bg_cand[y, w_c - 1]:
            is_outer_bg[y, w_c - 1] = True
            q.append((y, w_c - 1))
    for x in range(w_c):
        if bg_cand[0, x]:
            is_outer_bg[0, x] = True
            q.append((0, x))
        if bg_cand[h_c - 1, x]:
            is_outer_bg[h_c - 1, x] = True
            q.append((h_c - 1, x))
            
    while q:
        cy, cx = q.popleft()
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h_c and 0 <= nx < w_c:
                if not is_outer_bg[ny, nx] and bg_cand[ny, nx]:
                    is_outer_bg[ny, nx] = True
                    q.append((ny, nx))
                    
    # Set outer background alpha to 0
    # Soften edges slightly
    arr[is_outer_bg, 3] = 0
    # Soft alpha for boundary
    for cy in range(h_c):
        for cx in range(w_c):
            if is_outer_bg[cy, cx]:
                continue
            # If adjacent to outer_bg and very light, smooth alpha
            if bg_diff[cy, cx] <= 28:
                has_outer_neighbor = False
                for dy, dx in [(-1,0),(1,0),(0,-1),(0,1)]:
                    ny, nx = cy+dy, cx+dx
                    if 0 <= ny < h_c and 0 <= nx < w_c and is_outer_bg[ny, nx]:
                        has_outer_neighbor = True
                        break
                if has_outer_neighbor:
                    arr[cy, cx, 3] = int(255 * (bg_diff[cy, cx] / 28.0))
                    
    out_img = Image.fromarray(arr, "RGBA")
    file_name = f"{ename}.png"
    out_img.save(os.path.join(out_dir, file_name))
    
    metadata.append({
        "id": ename,
        "name": kname,
        "file": file_name,
        "width": out_img.width,
        "height": out_img.height,
    })

import json
meta_path = os.path.join(out_dir, "emoticons.json")
with open(meta_path, "w", encoding="utf-8") as f:
    json.dump(metadata, f, ensure_ascii=False, indent=2)

print(f"Extracted {len(metadata)} emoticons successfully to {out_dir}")
