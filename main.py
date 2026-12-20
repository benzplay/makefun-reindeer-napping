import math, os, struct, zlib

W = H = 1024
px = bytearray(W * H * 3)

def setp(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i+3] = bytes(c)

def blend(x, y, c, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        for k in range(3):
            px[i+k] = int(px[i+k] * (1-a) + c[k] * a)

def ellipse(cx, cy, rx, ry, c, rot=0.0):
    co, si = math.cos(rot), math.sin(rot)
    R = int(max(rx, ry)) + 2
    for y in range(int(cy-R), int(cy+R+1)):
        for x in range(int(cx-R), int(cx+R+1)):
            dx, dy = x-cx, y-cy
            u = (dx*co + dy*si) / rx
            v = (-dx*si + dy*co) / ry
            if u*u + v*v <= 1:
                setp(x, y, c)

def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)

def poly(pts, c):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)+1)):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i+1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y-y1) * (x2-x1) / (y2-y1))
        nodes.sort()
        for i in range(0, len(nodes)-1, 2):
            for x in range(int(nodes[i]), int(nodes[i+1]+1)):
                setp(x, y, c)

def line(x1, y1, x2, y2, w, c):
    steps = int(max(abs(x2-x1), abs(y2-y1))) + 1
    for i in range(steps+1):
        t = i / steps
        circle(x1+(x2-x1)*t, y1+(y2-y1)*t, w/2, c)

def arc(cx, cy, r, a1, a2, w, c):
    steps = 90
    prev = None
    for i in range(steps+1):
        a = a1 + (a2-a1) * i / steps
        p = (cx + r*math.cos(a), cy + r*math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p

# sky gradient
for y in range(H):
    t = y / H
    c = (int(16+30*t), int(28+42*t), int(72+58*t))
    for x in range(W):
        setp(x, y, c)
# stars (deterministic)
seed = 12345
for _ in range(170):
    seed = (seed * 1103515245 + 12345) % (2**31)
    x = seed % W
    seed = (seed * 1103515245 + 12345) % (2**31)
    y = seed % 560
    r = 2 + seed % 3
    circle(x, y, r, (255, 244, 190))
# moon + glow
for y in range(0, 410):
    for x in range(650, W):
        d = math.hypot(x-875, y-185)
        if d < 215:
            blend(x, y, (255, 238, 170), 0.24 * (1 - d/215) ** 2)
circle(875, 185, 82, (255, 240, 185))
circle(845, 160, 14, (238, 220, 160)); circle(900, 215, 10, (238, 220, 160))
# distant pines
for bx, s in [(60,1.0),(150,.75),(935,.9),(1000,.7)]:
    poly([(bx,640-210*s),(bx-58*s,640),(bx+58*s,640)], (18,74,58))
    poly([(bx,560-210*s),(bx-46*s,560),(bx+46*s,560)], (22,92,68))
    poly([(bx,640),(bx-8,640),(bx+8,640),(bx+8,680),(bx-8,680)], (90,55,30))
# snow ground
ellipse(512, 1080, 760, 430, (238,246,255))
ellipse(150, 1010, 420, 240, (222,236,250))
ellipse(900, 1020, 430, 250, (228,240,252))

BROWN=(150,92,52); DARK=(105,60,34); TAN=(226,178,124); CREAM=(255,232,196)
RED=(196,38,44); GOLD=(245,184,64); GREEN=(34,120,74)

# sleigh (right, waiting)
line(650, 782, 955, 782, 14, GOLD)                 # runner
arc(955, 748, 38, -1.2, 1.4, 13, GOLD)
line(700, 782, 725, 700, 12, GOLD); line(900, 782, 885, 700, 12, GOLD)
poly([(665,700),(945,700),(905,640),(700,640)], RED)   # body
poly([(665,700),(945,700),(930,668),(680,668)], (150,24,32))
line(700, 640, 905, 640, 16, GOLD)
# gift sack in sleigh
ellipse(805, 585, 105, 92, GREEN)
poly([(760,520),(850,520),(825,470),(785,470)], (26,96,58))
for (gx,gy,gc) in [(745,585,RED),(805,545,GOLD),(860,600,(70,130,220)),(790,625,(240,120,170))]:
    poly([(gx-26,gy-24),(gx+26,gy-24),(gx+26,gy+24),(gx-26,gy+24)], gc)
    line(gx, gy-24, gx, gy+24, 8, CREAM); line(gx-26, gy, gx+26, gy, 8, CREAM)
# Santa standing impatient, arms crossed, beside sleigh
circle(628, 470, 42, (255,205,170))                # face
ellipse(628, 535, 58, 62, (245,245,245))           # beard
poly([(578,452),(678,452),(640,368)], RED)         # hat
ellipse(628, 452, 56, 16, (255,255,255)); circle(642, 372, 20, (255,255,255))
circle(612, 472, 6, (40,30,30)); circle(645, 472, 6, (40,30,30))
line(596, 456, 620, 466, 8, (90,80,80))            # angled impatient brows
line(660, 456, 637, 466, 8, (90,80,80))
line(608, 500, 648, 500, 7, (150,70,60))           # flat, unimpressed mouth
line(608, 500, 602, 506, 6, (150,70,60)); line(648, 500, 654, 506, 6, (150,70,60))
ellipse(628, 640, 72, 105, RED)                    # coat
line(628, 545, 628, 735, 18, (255,255,255))
line(570, 610, 690, 660, 34, (165,28,36))          # crossed arms
line(690, 610, 570, 660, 34, (180,32,40))
circle(578, 652, 17, (255,205,170)); circle(682, 652, 17, (255,205,170))
line(600, 735, 595, 800, 36, (60,45,45)); line(660, 735, 672, 800, 36, (60,45,45))
ellipse(592, 808, 34, 14, (35,28,28)); ellipse(680, 808, 34, 14, (35,28,28))
# tapping boot motion arcs
arc(700, 800, 34, -0.7, 0.8, 6, (120,150,190))
arc(700, 800, 54, -0.7, 0.8, 6, (150,180,215))

# pillow gift under reindeer head
poly([(38,758),(248,758),(248,852),(38,852)], (70,130,220))
line(105, 758, 105, 852, 14, GOLD); line(38, 805, 248, 805, 14, GOLD)
ellipse(72, 744, 32, 17, GOLD, .6); ellipse(122, 744, 32, 17, GOLD, -.6)
circle(97, 748, 11, (215,150,40))

# reindeer lying curled, centre-left
ellipse(390, 745, 235, 105, BROWN, -0.06)          # body
ellipse(405, 775, 190, 72, TAN, -0.04)             # belly
# folded legs
line(270, 820, 420, 838, 42, DARK); line(430, 835, 565, 818, 42, DARK)
ellipse(430, 840, 34, 18, (60,38,26)); ellipse(572, 816, 34, 18, (60,38,26))
# tail
ellipse(598, 712, 24, 15, CREAM, .6)
# neck + head resting on pillow
line(250, 700, 215, 660, 92, BROWN)
ellipse(205, 650, 105, 78, BROWN, -0.35)           # head
ellipse(138, 690, 58, 40, TAN, -0.35)              # muzzle
circle(92, 706, 24, (215,45,52))                   # red nose, dimmed by sleep
circle(84, 698, 7, (255,150,150))
# closed eye + peaceful mouth
arc(205, 640, 30, 0.15*math.pi, 0.85*math.pi, 9, (45,28,20))
arc(140, 712, 20, 0.1*math.pi, 0.7*math.pi, 6, (90,50,35))
ellipse(258, 612, 20, 34, TAN, .7)                 # ear flopped
# antlers
for sx, flip in [(235,1),(275,1)]:
    line(sx, 585, sx+38, 470, 15, (120,82,48))
    line(sx+18, 530, sx-28, 478, 11, (120,82,48))
    line(sx+30, 495, sx+78, 452, 11, (120,82,48))
    line(sx+38, 470, sx+30, 415, 10, (120,82,48))
# harness HALF on: one strap buckled over shoulder...
arc(330, 735, 118, -1.35, 1.25, 26, RED)
for a in [-0.9,-0.35,0.25,0.8]:
    circle(330+118*math.cos(a), 735+118*math.sin(a), 13, GOLD)
# ...other strap loose, dangling in snow toward sleigh, unbuckled
pts=[(455,660),(545,705),(578,792),(542,866),(472,896)]
for i in range(len(pts)-1):
    line(pts[i][0],pts[i][1],pts[i+1][0],pts[i+1][1],24,RED)
for (bx,by) in [(545,705),(568,812),(512,884)]:
    circle(bx,by,12,GOLD)
# open buckle at loose end
line(472,872,416,872,10,GOLD); line(416,872,416,922,10,GOLD)
line(416,922,472,922,10,GOLD); line(472,922,472,872,10,GOLD)
line(416,897,448,897,8,GOLD)  # buckle tongue, unfastened
# sleep bubbles rising (wordless)
for (bx,by,br) in [(150,560,16),(120,505,24),(160,435,34),(130,350,46)]:
    circle(bx,by,br,(210,230,255))
    circle(bx-br//3,by-br//3,max(4,br//4),(255,255,255))
# crescent in biggest bubble
circle(142,342,26,GOLD); circle(158,334,23,(210,230,255))
# snow sparkles foreground
seed=999
for _ in range(90):
    seed=(seed*1103515245+12345)%(2**31); x=seed%W
    seed=(seed*1103515245+12345)%(2**31); y=700+seed%300
    circle(x,y,3,(255,255,255))

out = os.environ.get("OUTPUT", "/output/entry.png")
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
raw = b"".join(b"\x00" + bytes(px[y*W*3:(y+1)*W*3]) for y in range(H))
def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag+data) & 0xffffffff)
png = b"\x89PNG\r\n\x1a\n"
png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
png += chunk(b"IDAT", zlib.compress(raw, 9))
png += chunk(b"IEND", b"")
with open(out, "wb") as f:
    f.write(png)
print(out, len(png))
