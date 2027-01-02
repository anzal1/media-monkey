wood = mat('wood', '#5e3f2a', dust=.3)
wood2 = mat('wood', '#7a5436', dust=.25)
plaster = mat('plaster', '#b9a39e', dust=.2)
brass = mat('brass', '#b8914a', rust=.15)
steel = mat('steel', '#8d9196', rust=.1)
iron = mat('iron', '#3a3836', rust=.3)
glass = mat('glass', '#e8eef0')
card = mat('cardboard', '#d9c29a', dust=.2)
inner = mat('cardboard', '#c4a983', dust=.2)
blk = mat('plaster', '#1C1A1A', dust=.05)
wht = mat('plaster', '#F6F1E7', dust=.08)
dough = mat('plaster', '#E3B872', dust=.35)
ink = mat('ink', '#1C1A1A')

ground(70, 50, wood)
ground(70, 30, plaster).at(0, 17, 14).turn(90)
box(16, .1, 9, mat('glow', '#f4c4c0', power=8)).at(-5, 16.8, 5)
wb = mat('paint', '#d9d0c4', worn=.4, under='#7a6a5a')
for x in (-13, -5, 3):
    box(.5, .3, 9.6, wb).at(x, 16.7, 4.7)
for z in (4.7, 9.2, 14.0):
    box(16.5, .3, .5, wb).at(-5, 16.7, z)
box(40, 3, .8, wood2).at(0, 13, 6).turn(0, 0, 1)
for i, x in enumerate((-9, -5.5, -2, 4, 8)):
    h = rnd.uniform(2.5, 4)
    lathe([(0,0),(1,0),(1.05,h),(.7,h+.4),(.7,h+.8),(.62,h+.8),(.62,h+.4),(.95,h),(.9,.1),(0,.1)], glass).at(x, 13.2, 6.8)
    lathe([(0,0),(.78,0),(.78,.5),(0,.5)], brass).at(x, 13.2, 7.6+h)
cab = group(box(7, 4, 8, wood2), [box(2, .15, 1.7, mat('paint', '#4a5a52', worn=.5, under='#7a5436')).at(-2.3+2.3*i, -2.05, .2+1.9*j) for i in range(3) for j in range(4)], [ball(.16, brass).at(-2.3+2.3*i, -2.2, 1.05+1.9*j) for i in range(3) for j in range(4)])
cab.at(7.5, 9.5, 0).turn(0, 0, -8)
for i, x in enumerate((-10, -9.2, -8.5)):
    rod(.15, 10, steel, top=.05).at(x, 15.6, 0).turn(-6, 0, i*4-4)
lamp = group(lathe([(0,0),(1.5,0),(1.5,.3),(.3,.5),(0,.5)], iron), tube([(0,0,.4),(0,0,6),(1.5,-.5,8),(3,-1,7.5)], .12, iron), lathe([(.3,1.6),(1.8,0),(1.7,0),(.25,1.5)], mat('paint', '#2e2f2c', worn=.3)).at(3, -1, 6))
lamp.at(-9, 7, 0).turn(0, 0, 20)
bulb(-6.2, 6.2, 6.6, .25, 'lamp')

def sleeve():
    parts = [box(3.6, 5.3, .05, card), box(3.6, 5.3, .05, card).at(0, 0, 1.55), box(.05, 5.3, 1.6, card).at(-1.78, 0, 0), box(.05, 5.3, 1.6, card).at(1.78, 0, 0)]
    parts += [box(.02, 4.8, 1.1, mat('paper', '#5a3a2a')).at(1.81, 0, .25), box(2.9, 4.4, .01, mat('paper', '#F6F1E7', dust=.2)).at(0, 0, 1.6)]
    parts += [text('SPARE PARTS', .42, ink, fit=2.6, face='Bebas Neue').turn(-90).at(0, -.5, 1.62), text('1960', .34, ink, fit=1.2, face='Bebas Neue').turn(-90).at(0, .8, 1.62)]
    return group(parts)
sleeve().turn(0, 0, -30).at(2.07, 5.33, 0)

tray = [box(3.44, 5.16, .05, card), box(.05, 5.16, 1.42, card).at(-1.7, 0, 0), box(.05, 5.16, 1.42, card).at(1.7, 0, 0), box(3.44, .05, 1.42, card).at(0, -2.56, 0), box(3.44, .05, 1.42, card).at(0, 2.56, 0), box(3.3, 5.0, .95, inner).at(0, 0, .05)]
cubes = []
for i in range(7):
    for j in range(8):
        cubes.append(box(.38, .38, .4, rnd.choice([blk, wht, blk]), bevel=.05).at(-1.32+.44*i+rnd.uniform(-.02,.02), -2.15+.44*j, 1.0).turn(0, 0, rnd.uniform(-5, 5)))
drawer = group(tray, cubes).turn(0, 0, -30).at(2.07, 5.33, .05)
drawer.keys(at=[(0, (2.07, 5.33, .05)), (4.62, (2.07, 5.33, .05)), (5.15, (1.07, 3.59, .05), 'soft')])

lathe([(0,0),(1.1,0),(1.1,.35),(.4,.5),(0,.5)], iron).at(-2.6, .3, 0)
tube([(-2.6,.3,.4),(-2.6,.3,3.0),(-2.5,.2,4.1),(-2.2,-.1,4.3),(-2.0,-.35,3.7),(-1.95,-.45,3.0)], .09, brass)
ring = group(tube([(.8*cos(k*pi/12), .8*sin(k*pi/12), 0) for k in range(24)], .09, brass, closed=True), lathe([(0,-.05),(.76,-.02),(.76,.02),(0,.05)], glass), ball(.12, brass).at(-.56, .56, 0))
ring.turn(-72, 0, 0).size(1.6).at(-1.0, -1.0, 3.0)
prop().turn(-62, 0, -30).at(-1.4, -1.0, 0)
bulb(-1.0, -1.6, .3, 3, '#e8a0a8')
bulb(1.0, -1.8, .3, 1.5, '#e8a0a8')

def gear(r, n, m):
    pts = [((r if k % 4 in (0, 1) else r*.8)*cos(2*pi*k/(n*4)), (r if k % 4 in (0, 1) else r*.8)*sin(2*pi*k/(n*4))) for k in range(n*4)]
    return cut(pts, .05, m, bevel=.01).turn(-90)
scatter(gear(.3, 10, brass), 9, (-5, 6), (-3, 4), keep=1.5)
scatter(group(rod(.035, .35, steel), rod(.08, .05, steel).at(0, 0, .35)).turn(0, 90, 0).at(0, 0, .08), 16, (-5, 6), (-3, 4), keep=1.5)
scatter(blob([((0,0,.04), .07), ((.05,.03,.05), .05)], dough), 22, (-3, 2), (-2.5, 1), keep=1.2)
scatter(ball(.035, wht), 30, (-4, 4), (-3, 3), keep=1.2)
tube([(.45*cos(k*pi/10), .45*sin(k*pi/10), .07) for k in range(20)], .07, mat('gold', '#c9a24a'), closed=True).at(3.0, 1.8, 0)
ball(.14, glass).at(3.45, 1.8, .16)
group(rod(.35, 2.4, mat('paint', '#b89a4e', worn=.5, under='#d8c29a')), rod(.35, .9, wood2, top=.05).at(0, 0, 2.4)).turn(0, 90, 24).at(2.4, -2.2, .35)
tube([(0,0,.05),(1.8,.2,.12),(3.4,.1,.05)], .05, steel).at(3.2, -.6, 0)
tube([(0,0,.05),(1.8,-.1,.14),(3.4,.02,.05)], .05, steel).at(3.2, -.6, 0)
blob([((0,0,.08), .09), ((.14,0,.08), .07)], mat('plastic', '#1C1A1A')).at(-3.6, 1.4, 0).turn(0, 0, 30)
group(lathe([(0,0),(1.6,0),(1.6,.25),(0,.25)], brass), [gear(rr, nn, brass).at(x, y, .28) for rr, nn, x, y in ((.5, 12, -.4, .3), (.35, 9, .5, -.2), (.25, 8, .2, .7))]).at(4.4, 3.4, 0)
lathe([(0,0),(.9,0),(.9,.3),(.75,.4),(.3,4),(0,4)], steel).at(-5.2, -3.6, 0)
for z in ():
    tube([((.9-.068*z)*cos(k*pi/10), (.9-.068*z)*sin(k*pi/10), z) for k in range(20)], .02, steel, closed=True).at(-2.6, -3.8, 0)

hero.at((1.0, -.4, 0)).turn(-22)
hero.look([(0, (-1.2,-1.0,1.2)), (1.3, (-1.2,-1.0,1.2)), (1.5, 'us')])
hero.face([(0, 'calm'), (1.5, 'doubt'), (4.6, 'proud')])
hero.tilt(0)
hero.lean([(0, (0,0)), (1.82, (.12,0)), (2.8, (.12,0)), (3.0, (0,0))])
hero.left([(0, 'rest'), (1.82, 'point'), (2.8, 'rest'), (4.9, 'out'), (5.6, 'rest')])
hero.right([(0, 'rest'), (3.62, 'chin'), (4.7, 'rest')])

sky('sunrise', .3, -70)
light(-60, 28, 1.2, '#f2b3ad', soft=.35)
light(150, 35, .6, 'day', soft=.2)
mood = 'evening'

camera = Lens([dict(t=0, look=(-.6,-.5,2.8), high=7.6, turn=-38, up=12), dict(t=2.9, look=(-.3,-.4,2.9), high=7.0, turn=-30, up=15), dict(t=d, look=(0,-.3,3.0), high=6.6, turn=-22, up=18)], mm=50, blur=.05, focus='hero')
