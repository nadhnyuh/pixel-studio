"""make-post for test-pier-lantern (v2 scene). Run: python3 final/make_post.py"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent            # .../works/<w>/final
sys.path.insert(0, str(HERE.parent))               # so `scene_v2` resolves
sys.path.insert(0, str(HERE.parents[2]))           # repo root, for studio/

from scene_v2 import scene, LOOP, FPS              # v2 scene (scene.py is v1)
from studio import font
from studio.animate import render_loop, loop_seam_score
from studio.export import save_mp4, save_png, crop_master, compose_vertical

FINAL = HERE
TEXT = "One lantern keeps the harbour awake"
R = 1                                              # 8 s loop, one pass

frames = render_loop(scene, LOOP, FPS)
print("frames", len(frames), "seam", loop_seam_score(frames))
assert not font.missing(TEXT), font.missing(TEXT)

wide = [crop_master(f, "16x9") for f in frames]
save_mp4(wide, FINAL / "loop_16x9.mp4", fps=FPS, scale=6, repeat=R)

tall = [compose_vertical(crop_master(f, "9x16"), TEXT) for f in frames]   # already 1080x1920
save_mp4(tall, FINAL / "post.mp4", fps=FPS, scale=1, repeat=R)          # skill says scale=6: wrong

save_mp4([crop_master(f, "9x16") for f in frames], FINAL / "post_notext.mp4", fps=FPS, scale=6, repeat=R)
save_png(tall[0], FINAL / "cover.png")

p = tall[0].copy()
p.rect(60, 108, 876, 1332, "#ff0000", fill=False)
save_png(p, FINAL / "preview_safezone.png")
print("done")
