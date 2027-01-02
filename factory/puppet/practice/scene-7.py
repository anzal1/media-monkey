dress(hero)

def arc(cx, cz, r0, a0, a1, n):
    pts = []
    for k in range(n+1):
        a = (a0 + (a1-a0)*k/n)*pi/180
        r = r0 + .045*abs(sin(a*7))
        pts.append((cx + r*cos(a), cz + r*sin(a)))
    return pts

def biscuit():
    dough = mat('plaster', '#E3B872', dust=.35)
    white = mat('plaster', '#F6F1E7', dust=.08)
    black = mat('plaster', '#1C1A1A', dust=.05)
    base = cut([(-1,0)] + arc(1,0,.6,180,90,10) + arc(1,2,.92,270,180,12) + [(-1,2)], .45, dough, bevel=.12)
    icing = cut([(-.86,.14)] + arc(1,0,.74,168,100,10) + arc(1,2,1.06,262,188,10) + [(-.86,1.86)], .5, white, bevel=.04).at(0,-.03,0)
    def sq(x0, z0, x1, z1):
        return cut([(x0,z0),(x1,z0),(x1,z1),(x0,z1)], .56, black, bevel=.02).at(0,-.06,0)
    m = 1.7/11
    def finder(cx, cz):
        o, t, c = .36, .1, .14
        return [sq(cx-o, cz+o-t, cx+o, cz+o), sq(cx-o, cz-o, cx+o, cz-o+t), sq(cx-o, cz-o, cx-o+t, cz+o), sq(cx+o-t, cz-o, cx+o, cz+o), sq(cx-c, cz-c, cx+c, cz+c)]
    fx0, fx1 = -.85+2.5*m, -.85+8.5*m
    fz0, fz1 = .15+2.5*m, .15+8.5*m
    parts = finder(fx0, fz1) + finder(fx0, fz0)
    parts += [sq(fx1-.36, fz1-.36, fx1-.26, fz1-.12), sq(fx1-.36, fz1-.36, fx1-.08, fz1-.26)]
    for i in range(11):
        for j in range(11):
            if (i < 5 and j > 5) or (i > 5 and j > 5) or (i < 5 and j < 5):
                continue
            cx, cz = -.85+m*(i+.5), .15+m*(j+.5)
            if ((cx-1)**2 + cz**2)**.5 < .85 or ((cx-1)**2 + (cz-2)**2)**.5 < 1.15:
                continue
            if (i*7 + j*13 + i*j) % 3 == 0 or (i+j) % 5 == 0:
                parts.append(sq(cx-.065, cz-.065, cx+.065, cz+.065))
    for a in (192, 205, 220, 236, 250, 264):
        x, z = 1+.93*cos(a*pi/180), 2+.93*sin(a*pi/180)
        parts.append(blob([((x, rnd.uniform(-.12,.12), z), .05), ((x+.03, rnd.uniform(-.1,.1), z-.03), .035)], dough))
    for a in (110, 135, 160):
        parts.append(blob([((1+.62*cos(a*pi/180), rnd.uniform(-.12,.12), .62*sin(a*pi/180)), .05)], dough))
    parts += [ball(.03, black).at(.35, -.2, 1.3), ball(.025, white).at(.5, -.25, 1.2)]
    return group(base, icing, parts)

ground(80, 60, mat('wood', '#4e3120', dust=.25))
ground(80, 40, mat('plaster', '#5b4d44')).at(0, 30, 18).turn(90)
cloth(30, 20, mat('cloth', '#d9cdb8', dust=.1), folds=8, deep=.8).at(-34, 26, 20)

pb = book(11, 18, 2.5, '#3E6E9E', 'SPARE PARTS').at(-2.5, 7, 0).turn(0, 0, -4)
lathe([(0,0),(4,0),(4.2,9),(3.8,9),(3.6,.5),(0,.5)], mat('ceramic', '#e8dcc6', dust=.2)).at(3, 21.5, 0)

ph = mat('plastic', '#1C1A1A')
body = box(7.4, .85, 15, ph, bevel=.35)
glassf = box(7.0, .05, 14.6, mat('glass', '#1C1A1A')).at(0, -.44, .2)
green = screen(6.6, 13.6, [''], '#9CC98A').at(0, -.48, 7.5).keys(show=[(0,1),(.36,0,'cut')])
cm = mat('plaster', '#F6F1E7', dust=.08)
red = group(screen(6.6, 13.6, [''], '#D8402F').at(0, -.49, 7.5), box(5, .12, .8, cm).turn(0, 45, 0).at(0, -.56, 7.5), box(5, .12, .8, cm).turn(0, -45, 0).at(0, -.56, 7.5)).keys(show=[(0,0),(.36,1,'cut')])
bump = box(2.2, .2, 2.4, ph, bevel=.2).at(-2, .45, 11.6)
lens1 = rod(.5, .15, mat('glass', '#1C1A1A')).turn(90, 0, 0).at(-2.4, .6, 12.2)
phone = group(body, glassf, green, red, bump, lens1).at(-5.5, 15, 2.5).turn(-14, 0, 6)
phone.keys(turn=[(0,(-14,0,6)),(1.02,(-14,0,6)),(1.4,(-3,0,6),'soft'),(2.05,(88,0,6),'drop')])
tube([(2.6,15.5,2.6),(2.8,14.6,2.55),(4.5,12,2.55),(8.2,11,2.2),(9.4,10.5,.15),(14,9,.15),(19,12,.15)], .18, mat('rubber', '#F6F1E7', dust=.2))

glow_g = bulb(-5.5, 12, 8, 2, '#9CC98A').keys([(0,1),(.36,0)])
glow_r = bulb(-5.5, 12, 8, 2.5, '#D8402F').keys([(0,0),(.36,1),(1.5,1),(2.05,0)])

clay = mat('ceramic', '#c99a4a', dust=.2)
lathe([(0,0),(7,0),(7.2,1.5),(5,3),(1.2,4),(1.2,20),(0,20)], clay).at(-16, 14, 0)
lathe([(8,0),(12,16),(11.8,16),(7.8,.2)], mat('paper', '#e9cf9a')).at(-16, 14, 18)
bulb(-16, 14, 25, 4, '#ffb45a')

steel = mat('steel', '#8d8f92', dust=.2)
for sx in (-1.6, 1.6):
    tube([(sx+2.1*cos(k*pi/12), 2.1*sin(k*pi/12)*.8, .2) for k in range(24)], .14, mat('plastic', '#2b2523'), closed=True).at(-6.5, 5, 0)
tube([(-7.2,5,.3),(-6.5,5.3,.45),(-5.8,5,.3)], .12, mat('plastic', '#2b2523'))
tube([(-10.3,5,.2),(-11,9,.2),(-11.5,13,.2)], .11, mat('plastic', '#2b2523'))
coin = lathe([(0,0),(1.15,0),(1.15,.2),(0,.2)], mat('copper', rust=.2, dust=.3))
for x, y, t in ((6.5,2.5,10),(8.5,3.5,40),(7.4,4.8,75)):
    copy(coin, x, y, 0, turn=t)
blis = box(5, 9, .2, mat('tin', '#c8c8c8'), bevel=.05).at(-11, 1, 0).turn(0, 0, 18)
for i in range(2):
    for j in range(4):
        ball(.55, mat('plastic', '#F6F1E7'), squash=(1,1,.5)).at(-12.3+2.6*i+.9*j*.3, -1.6+2*j, .25)
tube([(3.6+.9*cos(k*pi/10), -3+.9*sin(k*pi/10), .12) for k in range(20)], .14, mat('rubber', '#1C1A1A'), closed=True)
rod(.38, 3.2, mat('paint', '#d9b44a', worn=.5, under='#a07a4e')).turn(90, 0, 0).at(-4.2, -1.5, .38).turn(0, 0, 62)
blob([((5,2,.1),.18),((5.25,2.1,.1),.14),((5.1,2.35,.05),.05)], mat('wax', '#3a302a', dust=.6))
rod(.75, 4.8, mat('plastic', '#F6F1E7', dust=.2)).turn(90, 0, 0).at(-8, 8.5, .75).turn(0, 0, 25)
blob([((-10+rnd.uniform(-1.6,1.6), -3+rnd.uniform(-1.6,1.6), rnd.uniform(.4,1.3)), rnd.uniform(.6,1.1)) for k in range(10)], mat('paper', '#f3ede2'))
tube([(8+1.5*cos(k*pi/12), 7+1.5*sin(k*pi/12), .15) for k in range(24)], .18, steel, closed=True)
lathe([(0,0),(1.2,0),(1.2,.35),(0,.35)], mat('glass', '#d8d2c2')).at(8, 7, 0)
blob([((-5.5,12,.5),.5),((-5,12.2,.45),.45)], mat('rubber', '#d8c27a'))
crumb = blob([((0,0,.04),.07),((.05,.03,.05),.05)], mat('plaster', '#E3B872', dust=.4))
scatter(crumb, 40, (-3, 3), (-1.5, 2), z=2.5, keep=.9)

lathe([(0,0),(3.3,0),(3.5,10),(3.2,10),(3.05,.4),(0,.4)], mat('glass', '#d6e0dc')).at(-11, -5, 0)
lathe([(0,.4),(3.04,.4),(3.1,6),(0,6)], mat('water', '#c8d6cf')).at(-11, -5, 0)

lip = group(blob([((.12,-.8,-.32),.05),((.16,-.79,-.34),.035)], mat('plaster', '#E3B872', dust=.4)), ball(.03, mat('plaster', '#F6F1E7')).at(-.1,-.8,-.33))
hero.wear(lip, 'head')

b = biscuit().size(.7)
hero.at((0,0,2.5)).turn(0)
hero.hold(b, 'right', at=(.1,-.3,-.4))
hero.right([(0,(1.3,-.6,1.7)),(.36,(1.32,-.65,1.85),'pop'),(1.02,(1.3,-.6,1.75),'soft')])
hero.left([(0,'rest'),(.8,'chin','soft'),(1.9,'chin')])
hero.look('us')
hero.face([(0,'doubt'),(.36,'shock'),(1.02,'worry'),(2.1,'cross')])
hero.tilt([(0,0),(.36,-4),(1.02,3),(2.1,-2)])
hero.lean([(0,(0,0)),(.36,(-4,0)),(2.05,(3,0))])
hero.blink([1.9])

sky('interior', .1, -40)
light(58, 32, 2.4, 'lamp', soft=.3)
bulb(-1.2, -3.5, 5.7, 1.2, 'lamp')
light(-150, 30, .5, 'moon')
sparkle(8)
mood = 'night'

camera = Lens([dict(t=0, look=(1.4,-.2,5.4), high=6.2, turn=-14, up=8), dict(t=1.1, look=(.95,-.2,5.45), high=5.8, turn=-8, up=9), dict(t=d, look=(.9,-.2,5.5), high=5.4, turn=-2, up=11)], mm=40, blur=.07, focus='hero')
