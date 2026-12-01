import sys, os
from PIL import Image, ImageOps
src, out = sys.argv[1], sys.argv[2]
# name: (frame, crop box as fractions l,t,r,b)
picks = {
 "steve-in-conversation": ("00464", (0,0,1,1)),
 "steve-listening": ("00433", (0,0,1,1)),
 "steve-portrait": ("00363", (0.10,0.0,0.64,0.92)),
 "steve-questionnaire-window": ("00041", (0.04,0,1,1)),
 "steve-explaining": ("00497", (0.37,0,1,1)),
 "vo2-max-mask": ("00673", (0,0,1,1)),
 "treadmill-stride": ("00715", (0,0,1,1)),
 "questionnaire-hands": ("00009", (0.0,0.23,0.78,1.0)),
 "blood-draw": ("00178", (0,0,1,1)),
 "pulse-oximeter": ("00123", (0,0,1,1)),
 "reviewing-dexa-report": ("00947", (0,0,1,1)),
}
for name,(frame,(l,t,r,b)) in picks.items():
    im = ImageOps.exif_transpose(Image.open(os.path.join(src, f"2023-12-08-Dominic-James-{frame}.jpg"))).convert("RGB")
    w,h = im.size; im = im.crop((int(l*w),int(t*h),int(r*w),int(b*h)))
    for width in (1600, 800):
        k = im.copy(); k.thumbnail((width, 10000), Image.LANCZOS)
        p = os.path.join(out, f"{name}-{width}.jpg"); k.save(p, quality=80, optimize=True, progressive=True)
        print(name, width, k.size, os.path.getsize(p)//1024, "KB")
