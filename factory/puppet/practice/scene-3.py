desk = mat('wood', '#4a2c1c', dust=.25)
ground(130, 100, desk).at(0, 22, 0)
ground(130, 70, mat('plaster', '#3b3346', dust=.3)).at(0, 50, 30).turn(90)
box(34, .6, 20, mat('glow', '#7a4f72', power=1.2)).at(20, 49.4, 12)
box(1.2, 1, 21, mat('paint', '#2a2530', worn=.3)).at(20, 49, 11.5)

def player():
    shell = box(40, 28, 9, mat('paint', '#24222a', worn=.25, under='#6a6a70'), bevel=.25)
    face = box(40.4, .6, 8.4, mat('steel', '#3a3840', rust=.1), bevel=.1).at(0, -14, .3)
    slot = box(15.8, .8, 1.7, mat('plastic', '#0c0b0d')).at(2, -14.3, 4.4)
    disp = box(9, .4, 2.4, mat('glass', '#10141a')).at(-11, -14.5, 4.9)
    num = text('1982', 1.1, mat('glow', '#9CC98A', power=6), fit=6, face='Press Start 2P').at(-11, -14.8, 6.1)
    btn = [box(1.7, .7, .8, mat('plastic', '#4a4850'), bevel=.1).at(10 + 2.2*i, -14.5, 5.6) for i in range(4)]
    knob = lathe([(0,0),(1.6,0),(1.6,.9),(1.4,1.2),(0,1.2)], mat('steel', '#8a8790')).turn(90, 0, 0).at(15, -14.3, 3)
    led = ball(.15, mat('glow', '#9CC98A', power=8)).at(-17, -14.4, 3)
    feet = [rod(1, .4, mat('rubber', '#111111')).at(x, y, -.4) for x in (-17, 17) for y in (-11, 11)]
    return group(shell, face, slot, disp, num, btn, knob, led, feet).at(0, 0, .4)
player().at(-3, 30, 0)

def tray():
    blk = mat('plastic', '#1a191c', dust=.3)
    plate = box(14.6, 12, .9, blk)
    well = lathe([(0,0),(6.1,0),(6.1,.03),(0,.03)], mat('plastic', '#0d0c0f')).at(0, -.3, .9)
    small = lathe([(0,0),(4,0),(4,.05),(0,.05)], mat('plastic', '#121114')).at(0, -.3, .9)
    spin = rod(.7, .4, mat('steel', '#6d6a72')).at(0, -.3, .9)
    lip = box(15.2, .8, 1.5, mat('paint', '#24222a', worn=.2)).at(0, -6, -.2)
    return group(plate, well, small, spin, lip)
t = tray().at(-1, 10.5, 4.8)
t.keys(at=[(0, (-1, 10.5, 4.8)), (4.32, (-1, 10.5, 4.8)), (5.1, (-1, 22.5, 4.8), 'soft')])

cd = mat('chrome', '#b9b2cc', dust=.05)
parts = [lathe([(.75,0),(6,0),(6,.12),(.75,.12)], cd)]
parts.append(lathe([(.75,0),(1.7,0),(1.7,.125),(.75,.125)], mat('glass', '#cfd3da')))
parts.append(tube([(6*cos(k*pi/24), 6*sin(k*pi/24), .06) for k in range(48)], .06, mat('plastic', '#b9b6c0'), closed=True))
for r, col in ((2.2,'#d9d2ec'),(3.0,'#d2e2e8'),(3.7,'#e4e6d4'),(4.4,'#ecdcd4'),(5.2,'#e0d4ea')):
    parts.append(lathe([(r,.121),(r+.7,.121),(r+.7,.122),(r,.122)], mat('glass', col, dust=.05)))
group(parts).at(0, 4, 0)
ball(.9, mat('glass', '#e4e0ea'), squash=(1.4, 1, .02)).at(-2.4, 5.5, .125)

P = [(2.1,-1.4),(1.7,-.5),(1.35,.8),(1.5,2.2),(2.1,3.4)]
pts = []
for a, b in zip(P[:-1], P[1:]):
    for k in range(10):
        q = k/10
        pts.append((a[0]+(b[0]-a[0])*q + rnd.uniform(-.03,.03), a[1]+(b[1]-a[1])*q))
pts.append(P[-1])
groove = mat('steel', '#5a5462', rust=.2)
for x, y in pts:
    ball(.5, groove, squash=(1, 1, .05)).at(x, y, .125)
burr = mat('chrome', '#9e99ab')
for s in (1, -1):
    line = []
    for i in range(len(pts)):
        a = pts[max(i-1, 0)]; b = pts[min(i+1, len(pts)-1)]
        dx, dy = b[0]-a[0], b[1]-a[1]; L = (dx*dx + dy*dy)**.5
        line.append((pts[i][0] - s*.38*dy/L + rnd.uniform(-.02,.02), pts[i][1] + s*.38*dx/L, .15))
    tube(line, .05, burr)
for k in range(14):
    x, y = rnd.choice(pts)
    box(.14, .08, .02, burr).at(x + rnd.uniform(-.6,.6), y + rnd.uniform(-.3,.3), .12).turn(0, 0, rnd.uniform(0,180))

dough = mat('plaster', '#E3B872', dust=.35)
scatter(ball(.04, mat('plaster', '#c8c0b4')), 50, (-3.5, 3.5), (1, 7.5), z=.12)
scatter(blob([((0,0,.03),.06),((.05,.02,.04),.04)], dough), 7, (-1.5, 1.5), (-1, 1), z=.12)

for i in range(5):
    box(14.2, 12.5, 1, mat('glass', '#d9dde6', dust=.3), bevel=.1).at(-17, 10, i*1.02).turn(0, 0, rnd.uniform(-7, 7))
box(12.5, 12.5, .05, mat('paper', '#e8dfcf', dust=.2)).at(13, 11, 0).turn(0, 0, 11)
rod(.35, 17, mat('paint', '#3E6E9E', worn=.4, under='#c9a070')).turn(0, 90, 0).at(10, -3.5, .35).turn(0, 0, -18)
for x, y, a in ((7.4, -.8, 20), (8.1, .6, -35), (-7.6, 2.4, 60)):
    tube([(0,0,.03),(1.6,0,.03),(1.6,.5,.03),(.2,.5,.03),(.2,.15,.03),(1.3,.15,.03)], .03, mat('steel', '#a9a7ad')).at(x, y, 0).turn(0, 0, a)
for x, y in ((7.2, 3.1), (8.4, 4.2)):
    lathe([(0,0),(1.15,0),(1.15,.2),(0,.2)], mat('copper', rust=.3)).at(x, y, 0)
cut([(0,0),(1.2,.1),(.7,1.3)], .08, mat('plastic', '#6b4a8a'), smooth=True).turn(-90, 0, 0).at(-7.5, -.5, 0).turn(0, 0, 25)
tube([(1.2*cos(k*pi/10), .8*sin(k*pi/10), .04) for k in range(20)], .04, mat('rubber', '#a8784a'), closed=True).at(9, 7)
group(rod(.5, .15, mat('brass', rust=.4)), box(2.2, .3, .15, mat('brass', rust=.4)).at(1.1, 0, 0)).at(-8.5, 6, 0).turn(0, 0, -30)
blob([((0,0,.05),.09),((.12,0,.05),.07),((.06,.09,.07),.06),((.06,-.09,.07),.06)], mat('plaster', '#141214')).at(6.8, 3.6, 0)
tube([(-14,16,.2),(-10,13,.2),(-6,14,.2),(-4,12,.2),(2,13.5,.2)], .2, mat('rubber', '#1b1a1d'))
lamp = group(lathe([(0,0),(3,0),(3,.6),(.5,1),(0,1)], mat('brass', rust=.2)), tube([(0,0,1),(0,0,9),(2,0,12)], .2, mat('brass', rust=.2)), lathe([(.6,3),(2.6,0),(2.5,0),(.5,2.9)], mat('paint', '#2f3b33', worn=.3)).at(2, 0, 9))
lamp.at(-20, 18, 0)

mug = lathe([(0,0),(4,0),(4.1,8.8),(4,9),(3.6,9),(3.6,.5),(0,.5)], mat('ceramic', '#cfc6b4', dust=.2))
group(mug, tube([(-3.9,0,7),(-6,0,6.5),(-6,0,3),(-3.9,0,2.5)], .45, mat('ceramic', '#cfc6b4'))).at(-9, -5, 0)

b = prop().size(.45)
hero.hold(b, 'left', at=(-.2, -.15, -.3))
bit = blob([((0,0,0),.06),((.04,.02,.02),.045)], dough)
hero.hold(bit, 'right', at=(0, -.12, 0), frm=3.0, to=3.38)
fall = blob([((0,0,0),.06),((.04,.02,.02),.045)], dough)
fall.keys(at=[(0, (1.15, -.5, 1.13)), (3.38, (1.15, -.5, 1.13)), (3.9, (1.65, -.5, .17), 'drop')], show=[(0, 0), (3.38, 1)])

hero.at((0, 0, .12))
hero.look([(0,'us'), (.22,(0,1.5,.12)), (1.3,(0,1.5,.12)), (1.56,'us'), (2.98,(1.7,-.5,.12)), (3.7,'us')])
hero.face([(0,'calm'), (.54,'doubt'), (1.56,'proud'), (2.98,'worry'), (3.7,'doubt'), (4.32,'shock'), (4.9,'cross')])
hero.left((-.75, -.5, 1.15))
hero.right([(0,'rest'), (2.98,(-.35,-.55,1.3)), (3.2,(-.35,-.55,1.3)), (3.38,(1.15,-.5,1.25)), (3.9,(1.15,-.5,1.25)), (4.32,'chest','pop')])
hero.lean([(0,(0,0)), (3.0,(6,0)), (3.9,(0,0))])
hero.tilt([(0,0), (3.7,-8), (4.32,0)])

sky('sunset', .2, 70)
light(-60, 25, 1.6, '#b48cff', soft=.25)
light(60, 30, 1.2, '#a98ce0', soft=.25)
light(170, 40, .6, '#f0e6ff', soft=.4)
light(-150, 35, .7, 'lamp')
bulb(-18, 18, 10, 2, 'lamp')
bulb(-14, 15.5, 6, .3, '#9CC98A')
sparkle(12)
mood = 'evening'

camera = Lens([dict(t=0, look=(0,6,3.5), high=22, turn=-12, up=18), dict(t=d, look=(.3,5,3), high=17, turn=14, up=15)], mm=35, blur=.03, focus='hero')
