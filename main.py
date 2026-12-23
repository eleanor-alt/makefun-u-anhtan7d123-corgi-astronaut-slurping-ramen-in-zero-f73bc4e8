#!/usr/bin/env python3
"""Zero-G Ramen Break: a corgi astronaut slurping ramen by a window over Earth.
Dependency-free (stdlib only), deterministic. Writes /output/entry.png 1024x1024.
Rendered at 2x and box-downsampled for anti-aliasing."""
import math, os, struct, zlib

S = 2            # supersample
W = H = 1024
CW = W * S
buf = bytearray(CW * CW * 3)
clip = None      # (cx, cy, r) in canvas coords

def C(hexs):
    return tuple(int(hexs[i:i+2], 16) for i in (0, 2, 4))

INK   = C("26324a"); NAVY = C("0b1e3a"); SPACE = C("07142e")
WALL1 = C("2e5f6b"); WALL2 = C("173f4c"); PANEL = C("3d7a86")
CREAM = C("fff3d6"); WHITE = C("ffffff"); SUIT = C("f4f7fb"); SHADE = C("c9d6e8")
ORANGE= C("e8893a"); ORANGE2=C("c96a24"); TAN = C("f7c873"); PINK = C("f6a8b8")
RED   = C("d93a3a"); RED2 = C("a8232e"); TEAL = C("2bb3a3"); GOLD = C("ffc93c")
NOODLE= C("ffd76e"); NOODLE2=C("f2b84b"); BROTH=C("b85c28")
EARTH = C("2e7fd9"); EARTH2=C("1b5cb8"); LAND=C("43b581"); LAND2=C("2e8f66")
GREY  = C("8fa3b8"); DARK = C("1c2739")

def hline(y, x0, x1, col):
    if y < 0 or y >= CW: return
    if clip:
        cx, cy, r = clip
        dy = y - cy
        if abs(dy) > r: return
        dx = math.sqrt(r*r - dy*dy)
        x0 = max(x0, int(cx-dx)); x1 = min(x1, int(cx+dx))
    x0 = max(0, x0); x1 = min(CW-1, x1)
    if x1 < x0: return
    i = (y*CW + x0)*3
    buf[i:i+(x1-x0+1)*3] = bytes(col)*(x1-x0+1)

def ellipse(cx, cy, rx, ry, col, rot=0.0):
    cx, cy, rx, ry = cx*S, cy*S, rx*S, ry*S
    if rot == 0:
        for y in range(int(cy-ry), int(cy+ry)+1):
            t = (y-cy)/ry
            if abs(t) > 1: continue
            dx = rx*math.sqrt(1-t*t)
            hline(y, int(cx-dx), int(cx+dx), col)
    else:
        pts = []
        for i in range(72):
            a = 2*math.pi*i/72
            x, y = rx*math.cos(a), ry*math.sin(a)
            pts.append(((cx + x*math.cos(rot)-y*math.sin(rot))/S,
                        (cy + x*math.sin(rot)+y*math.cos(rot))/S))
        poly(pts, col)

def circle(cx, cy, r, col): ellipse(cx, cy, r, r, col)

def ring(cx, cy, r, wdt, col, a0=0, a1=360):
    steps = max(24, int(abs(a1-a0)*2))
    pts = [(cx+r*math.cos(math.radians(a0+(a1-a0)*i/steps)),
            cy+r*math.sin(math.radians(a0+(a1-a0)*i/steps))) for i in range(steps+1)]
    line(pts, wdt, col)

def poly(pts, col):
    pts = [(x*S, y*S) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys))+1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i+1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y-y1)*(x2-x1)/(y2-y1))
        xs.sort()
        for i in range(0, len(xs)-1, 2):
            hline(y, int(xs[i]), int(xs[i+1]), col)

def rrect(x, y, w, h, r, col):
    poly([(x+r,y),(x+w-r,y),(x+w,y+r),(x+w,y+h-r),(x+w-r,y+h),(x+r,y+h),(x,y+h-r),(x,y+r)], col)
    for cx, cy in [(x+r,y+r),(x+w-r,y+r),(x+r,y+h-r),(x+w-r,y+h-r)]:
        circle(cx, cy, r, col)

def line(pts, wdt, col):
    r = wdt/2
    for i in range(len(pts)-1):
        (x1,y1),(x2,y2) = pts[i], pts[i+1]
        d = math.hypot(x2-x1, y2-y1)
        steps = max(1, int(d/2))
        for j in range(steps+1):
            t = j/steps
            circle(x1+(x2-x1)*t, y1+(y2-y1)*t, r, col)

def bez(p0, p1, p2, p3, n=40):
    pts = []
    for i in range(n+1):
        t = i/n; u = 1-t
        pts.append((u**3*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t**3*p3[0],
                    u**3*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t**3*p3[1]))
    return pts

def star(cx, cy, r, col):
    poly([(cx,cy-r),(cx+r*0.28,cy-r*0.28),(cx+r,cy),(cx+r*0.28,cy+r*0.28),
          (cx,cy+r),(cx-r*0.28,cy+r*0.28),(cx-r,cy),(cx-r*0.28,cy-r*0.28)], col)

# tiny 5x7 font for the wall plaque
FONT = {
 'Z':"1111100010001000010001000100011111",'E':"11111100001000011110100001000011111",
 'R':"11110100011000111110101001001010001",'O':"01110100011000110001100011000101110",
 '-':"00000000000000001110000000000000000",'G':"01110100011000010111100011000101111",
 'A':"01110100011000111111100011000110001",'M':"10001110111010110101100011000110001",
 'N':"10001110011010110011100011000110001",'B':"11110100011000111110100011000111110",
 'K':"10001100101010011000101001001010001",'!':"00100001000010000100001000000000100",
 ' ':"00000000000000000000000000000000000"}
def text(x, y, s, scale, col):
    for ch in s:
        g = FONT[ch]
        for i, b in enumerate(g):
            if b == '1':
                rrect(x+(i % 5)*scale, y+(i//5)*scale, scale, scale, scale*0.3, col)
        x += 6*scale

# ---------- cabin wall ----------
for y in range(H):
    t = y/H
    col = tuple(int(WALL1[i]*(1-t)+WALL2[i]*t) for i in range(3))
    for yy in range(y*S, (y+1)*S):
        hline(yy, 0, CW-1, col)
# wall panels + rivets
for (x, y, w, h) in [(36,36,250,180),(36,760,300,210),(820,700,170,270),(36,250,150,300)]:
    rrect(x, y, w, h, 18, PANEL); rrect(x+8, y+8, w-16, h-16, 14, WALL1)
    for (rx, ry) in [(x+20,y+20),(x+w-20,y+20),(x+20,y+h-20),(x+w-20,y+h-20)]:
        circle(rx, ry, 6, GREY); circle(rx-2, ry-2, 2, WHITE)
# hazard stripe, bottom right
for i in range(6):
    poly([(760+i*46,1024),(806+i*46,1024),(766+i*46,964),(720+i*46,964)],
         GOLD if i % 2 == 0 else DARK)
# plaque
rrect(48, 852, 430, 92, 16, INK); rrect(58, 862, 410, 72, 12, CREAM)
text(92, 884, "ZERO-G RAMEN!", 5, RED2)
# floating wall clock / gauge
circle(140, 330, 52, INK); circle(140, 330, 44, CREAM)
line([(140,330),(140,300)], 7, INK); line([(140,330),(164,342)], 7, RED)
circle(140, 330, 7, INK)
for a in range(0, 360, 30):
    circle(140+36*math.cos(math.radians(a)), 330+36*math.sin(math.radians(a)), 3, INK)
# sticky note
poly([(70,470),(180,455),(190,560),(80,575)], GOLD)
line([(95,495),(165,487)], 6, ORANGE2); line([(97,520),(150,514)], 6, ORANGE2)
circle(128, 468, 9, RED)

# ---------- window with Earth ----------
WX, WY = 705, 335
circle(WX, WY, 308, INK); circle(WX, WY, 296, GREY); circle(WX, WY, 278, INK)
for a in range(0, 360, 30):   # bolts
    bx, by = WX+287*math.cos(math.radians(a)), WY+287*math.sin(math.radians(a))
    circle(bx, by, 9, DARK); circle(bx-3, by-3, 3, WHITE)
clip = (WX*S, WY*S, 262*S)
circle(WX, WY, 262, SPACE)
# stars in window (deterministic pseudo-random)
seed = 42
for _ in range(130):
    seed = (seed*1103515245 + 12345) % (2**31); sx = WX-250 + seed % 500
    seed = (seed*1103515245 + 12345) % (2**31); sy = WY-250 + seed % 330
    seed = (seed*1103515245 + 12345) % (2**31); sr = 1.5 + (seed % 3)
    circle(sx, sy, sr, WHITE if seed % 4 else GOLD)
star(540, 170, 14, GOLD); star(880, 150, 11, WHITE); star(830, 300, 9, GOLD)
# Earth limb
circle(WX, 800, 470, C("7fd4ff"))          # atmosphere glow
circle(WX, 812, 462, EARTH2)
circle(WX, 824, 462, EARTH)
# continents (blobs on the limb)
for (cx, cy, rx, ry, rot) in [(560,470,95,42,-0.3),(735,430,120,50,0.15),
                              (880,500,80,38,0.4),(640,545,70,30,0.2),(800,560,90,34,-0.2)]:
    ellipse(cx, cy, rx, ry, LAND, rot)
    ellipse(cx-14, cy-8, rx*0.55, ry*0.6, LAND2, rot)
# clouds
for (cx, cy, rx) in [(520,520,80),(700,500,110),(870,450,70),(620,600,95),(820,620,100),(480,430,55)]:
    ellipse(cx, cy, rx, 17, WHITE); ellipse(cx+30, cy-12, rx*0.55, 14, WHITE)
# tiny satellite
rrect(812, 205, 34, 22, 5, GREY); poly([(846,207),(888,193),(892,209),(848,221)], EARTH)
poly([(812,207),(770,193),(766,209),(810,221)], EARTH); circle(829, 216, 5, RED)
clip = None
# glass sheen on window
ring(WX, WY, 240, 16, C("bfe9ff"), 115, 175)
ring(WX, WY, 205, 9, C("8fd0f2"), 125, 165)

# ---------- corgi astronaut (floating, tilted) ----------
# backpack
rrect(150, 470, 120, 210, 34, INK); rrect(162, 482, 96, 186, 28, TEAL)
rrect(182, 510, 56, 90, 14, C("1f8a7d"))
circle(210, 635, 14, GOLD); circle(210, 635, 7, RED)
line([(235,485),(300,420)], 10, GREY); circle(303, 416, 12, RED)  # antenna
# tail (fluffy, poking out left)
ellipse(238, 745, 62, 44, INK, -0.5); ellipse(238, 745, 52, 35, ORANGE, -0.5)
ellipse(212, 730, 30, 22, CREAM, -0.5)
# legs kicking (behind body bottom)
line([(350,740),(300,825)], 74, INK); line([(350,740),(300,825)], 60, SUIT)
ellipse(288, 845, 52, 34, INK, 0.5); ellipse(288, 845, 43, 26, RED, 0.5)
ellipse(262, 862, 26, 14, CREAM, 0.5)
line([(480,745),(545,820)], 74, INK); line([(480,745),(545,820)], 60, SUIT)
ellipse(562, 838, 52, 34, INK, -0.4); ellipse(562, 838, 43, 26, RED, -0.4)
ellipse(590, 852, 26, 14, CREAM, -0.4)
# body suit
ellipse(415, 640, 185, 155, INK, -0.12); ellipse(415, 640, 172, 143, SUIT, -0.12)
ellipse(455, 690, 130, 95, SHADE, -0.12); ellipse(415, 628, 160, 132, SUIT, -0.12)
# belly patch + belt
ellipse(445, 725, 80, 48, CREAM, -0.1)
line(bez((300,715),(400,755),(500,750),(545,700)), 20, GOLD)
circle(430, 742, 17, INK); circle(430, 742, 12, GOLD); star(430, 742, 8, RED2)
# chest control panel
rrect(345, 607, 150, 92, 18, INK); rrect(355, 617, 130, 72, 14, NAVY)
for i, col in enumerate([RED, GOLD, TEAL]):
    circle(385+i*38, 642, 13, col); circle(380+i*38, 637, 4, WHITE)
rrect(372, 665, 96, 13, 6, TEAL); rrect(372, 665, 62, 13, 6, GOLD)
# mission patch
circle(545, 585, 30, INK); circle(545, 585, 25, EARTH)
ellipse(538, 592, 15, 8, LAND, -0.4); star(556, 572, 7, GOLD)

# left arm waving / balancing
line([(300,600),(205,545)], 72, INK); line([(300,600),(205,545)], 58, SUIT)
circle(192, 538, 42, INK); circle(192, 538, 34, SUIT)
for (px, py) in [(172,522),(192,514),(212,522)]:
    ellipse(px, py, 11, 15, PINK)
ellipse(192, 548, 16, 12, PINK)
# right arm reaching to chopsticks
line([(540,610),(625,575)], 72, INK); line([(540,610),(625,575)], 58, SUIT)
circle(640, 570, 40, INK); circle(640, 570, 32, SUIT)

# ---------- head inside helmet ----------
HX, HY = 400, 405
# ears
for sgn in (-1, 1):
    ex = HX + sgn*88
    poly([(ex-52,HY-58),(ex+sgn*6,HY-168),(ex+58,HY-52)], INK)
    poly([(ex-40,HY-60),(ex+sgn*4,HY-148),(ex+45,HY-54)], ORANGE)
    poly([(ex-20,HY-68),(ex+sgn*3,HY-122),(ex+24,HY-64)], PINK)
# head
ellipse(HX, HY, 138, 118, INK); ellipse(HX, HY, 128, 109, ORANGE)
ellipse(HX, HY, 128, 109, ORANGE)
# white blaze + muzzle
poly([(HX-26,HY-108),(HX+26,HY-108),(HX+40,HY+30),(HX-40,HY+30)], CREAM)
ellipse(HX+8, HY+58, 88, 58, CREAM)
ellipse(HX-78, HY+38, 42, 34, CREAM); ellipse(HX+92, HY+38, 42, 34, CREAM)
# blush
ellipse(HX-92, HY+52, 24, 14, PINK); ellipse(HX+104, HY+52, 24, 14, PINK)
# happy eyes looking right toward noodles
for sgn in (-1, 1):
    ex = HX + sgn*58 + 14
    ellipse(ex, HY-8, 17, 22, INK); ellipse(ex, HY-8, 13, 18, DARK)
    circle(ex+5, HY-16, 6, WHITE); circle(ex-4, HY+2, 3, WHITE)
    ring(ex, HY-34, 24, 7, ORANGE2, 200, 335)          # brow arc
# nose + slurping mouth (small O, offset right)
ellipse(HX+22, HY+38, 26, 19, INK); ellipse(HX+14, HY+31, 9, 6, GREY)
circle(HX+62, HY+78, 17, INK); circle(HX+62, HY+78, 12, C("7a2e35"))
ellipse(HX+62, HY+84, 8, 5, PINK)                      # tongue tip
# freckles
for (fx, fy) in [(-38,58),(-22,66),(66,58),(80,66)]:
    circle(HX+fx, HY+fy, 3, ORANGE2)
# helmet bubble (ring + sheen, head visible)
ring(HX, HY-8, 178, 15, INK)
ring(HX, HY-8, 178, 7, C("bfe9ff"))
ring(HX, HY-8, 150, 13, WHITE, 128, 178)
ring(HX, HY-8, 128, 8, C("dff4ff"), 140, 172)
# helmet base collar
ellipse(HX+10, HY+168, 118, 34, INK); ellipse(HX+10, HY+164, 108, 27, GREY)
ellipse(HX+10, HY+158, 92, 20, SHADE)
circle(HX-78, HY+160, 9, RED); circle(HX+98, HY+160, 9, TEAL)

# ---------- ramen cup, floating ----------
CX, CY = 700, 715
# escaped noodle loops in the air (behind cup)
for pts, wdt, col in [
    (bez((610,610),(560,540),(640,500),(600,440)), 11, NOODLE2),
    (bez((610,610),(560,540),(640,500),(600,440)), 6, NOODLE),
    (bez((800,640),(870,580),(820,510),(885,465)), 11, NOODLE2),
    (bez((800,640),(870,580),(820,510),(885,465)), 6, NOODLE)]:
    line(pts, wdt, col)
# cup body
poly([(CX-118,CY-58),(CX+118,CY-58),(CX+88,CY+118),(CX-88,CY+118)], INK)
poly([(CX-106,CY-52),(CX+106,CY-52),(CX+79,CY+108),(CX-79,CY+108)], RED)
poly([(CX-106,CY-52),(CX-40,CY-52),(CX-52,CY+108),(CX-79,CY+108)], RED2)
# cup label: cream band + mini corgi face + stripes
poly([(CX-98,CY+2),(CX+98,CY+2),(CX+90,CY+62),(CX-90,CY+62)], CREAM)
circle(CX, CY+32, 27, ORANGE)
poly([(CX-24,CY+18),(CX-16,CY-4),(CX-4,CY+14)], ORANGE)
poly([(CX+24,CY+18),(CX+16,CY-4),(CX+4,CY+14)], ORANGE)
circle(CX-10, CY+30, 4, INK); circle(CX+10, CY+30, 4, INK)
ellipse(CX, CY+42, 7, 5, INK)
for dx in (-72, -52, 52, 72):
    line([(CX+dx,CY+12),(CX+dx-4,CY+52)], 8, GOLD)
# rim + broth + noodle mound
ellipse(CX, CY-58, 122, 40, INK); ellipse(CX, CY-60, 114, 35, CREAM)
ellipse(CX, CY-60, 102, 29, BROTH)
for (nx, ny, nr) in [(-55,-72,34),(-15,-82,40),(30,-78,38),(62,-68,30),(0,-64,44)]:
    ellipse(CX+nx, CY+ny, nr, nr*0.45, NOODLE)
    ring(CX+nx, CY+ny, nr*0.55, 5, NOODLE2, 0, 300)
# toppings: egg half, narutomaki, greens
ellipse(CX-62, CY-78, 26, 17, WHITE); circle(CX-62, CY-80, 11, GOLD)
circle(CX+58, CY-84, 19, WHITE); ring(CX+58, CY-84, 10, 6, PINK, 0, 320)
for (gx, gy) in [(-25,-92),(18,-96),(42,-70),(-42,-62)]:
    circle(CX+gx, CY+gy, 7, LAND); circle(CX+gx, CY+gy, 3, CREAM)
# steam curls (they float too!)
for pts in [bez((CX-50,CY-110),(CX-80,CY-150),(CX-20,CY-180),(CX-45,CY-220)),
            bez((CX+45,CY-112),(CX+15,CY-152),(CX+75,CY-182),(CX+50,CY-222))]:
    line(pts, 11, WHITE)

# chopsticks from paw to lifted noodles
line([(648,558),(742,470)], 13, INK); line([(648,558),(742,470)], 8, C("a86a35"))
line([(662,582),(768,500)], 13, INK); line([(662,582),(768,500)], 8, C("c07f42"))
# paw fingers over sticks
for (px, py) in [(640,552),(656,566),(648,584)]:
    ellipse(px, py, 13, 10, SHADE)
# lifted noodle bundle hanging from chopstick tips
for k in range(5):
    x0 = 738 + k*8
    line(bez((x0,478+k*5),(x0-26,545),(x0+22,600),(x0-6,CY-88)), 9, NOODLE2)
    line(bez((x0,478+k*5),(x0-26,545),(x0+22,600),(x0-6,CY-88)), 5, NOODLE)
# THE slurp strand: wavy noodle from bundle to mouth
mouth = (HX+62, HY+78)
for wdt, col in [(13, NOODLE2), (8, NOODLE)]:
    line(bez((740,492),(640,430),(560,560),mouth), wdt, col)
    line(bez((752,505),(655,455),(575,575),(mouth[0]+4,mouth[1]+8)), wdt-3, col)
# broth droplets flying off the strand
for (dx, dy, dr) in [(600,478,13),(548,520,10),(660,452,9),(700,540,11),(520,470,8)]:
    circle(dx, dy, dr, BROTH); circle(dx-dr*0.35, dy-dr*0.35, dr*0.35, GOLD)

# ---------- floating extras ----------
# escaped egg + narutomaki + green onions drifting
ellipse(905, 640, 34, 24, INK, 0.4); ellipse(905, 640, 28, 19, WHITE, 0.4)
circle(905, 638, 12, GOLD); circle(900, 633, 4, CREAM)
circle(150, 660, 26, INK); circle(150, 660, 21, WHITE); ring(150, 660, 11, 7, PINK, 0, 320)
for (gx, gy) in [(860,760),(120,760),(920,420),(250,300),(600,250)]:
    circle(gx, gy, 10, LAND); circle(gx, gy, 4, CREAM)
# broth spheres with highlights
for (dx, dy, dr) in [(840,700,17),(205,420,13),(905,545,12),(330,215,11),(640,855,14),(120,880,10)]:
    circle(dx, dy, dr, BROTH); circle(dx-dr*0.35, dy-dr*0.35, dr*0.38, GOLD)
# sparkles
for (sx, sy, sr) in [(250,160,16),(620,120,13),(930,880,15),(90,620,12),(520,900,12)]:
    star(sx, sy, sr, GOLD)
# motion arcs around corgi (gentle spin)
ring(700, 715, 165, 7, C("9fd8e8"), 25, 70)

# ---------- downsample + write PNG ----------
out = bytearray(W*H*3)
for y in range(H):
    r0 = (2*y)*CW*3; r1 = (2*y+1)*CW*3; o = y*W*3
    for x in range(W):
        i0 = r0 + 6*x; i1 = r1 + 6*x
        out[o+3*x]   = (buf[i0]+buf[i0+3]+buf[i1]+buf[i1+3])//4
        out[o+3*x+1] = (buf[i0+1]+buf[i0+4]+buf[i1+1]+buf[i1+4])//4
        out[o+3*x+2] = (buf[i0+2]+buf[i0+5]+buf[i1+2]+buf[i1+5])//4

def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag+data) & 0xffffffff))

raw = b"".join(b"\x00" + bytes(out[y*W*3:(y+1)*W*3]) for y in range(H))
png = (b"\x89PNG\r\n\x1a\n" +
       chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
       chunk(b"IDAT", zlib.compress(raw, 9)) +
       chunk(b"IEND", b""))
os.makedirs("/output", exist_ok=True)
with open("/output/entry.png", "wb") as f:
    f.write(png)
print("wrote /output/entry.png", len(png), "bytes")
