velvet = mat('cloth', '#0b0e18', dust=.25)
ground(90, 60, velvet, bumps=.15)
ground(90, 50, velvet).at(0, 28, 22).turn(90)
starm = mat('glow', '#dde5ff', power=14)
star = ball(.05, starm)
for k in range(150):
    copy(star, rnd.uniform(-30, 30), 27.7, rnd.uniform(1, 38), size=rnd.uniform(.5, 1.6))
for k in range(40):
    copy(star, rnd.uniform(-20, 20), rnd.uniform(9, 26), .04, size=rnd.uniform(.4, 1.1))

foil = mat('tin', '#d3d1cb', dust=.1)
strainer = mat('steel', '#c7c9cc', rust=.05, dust=.12)
black = mat('paint', '#121420', worn=.1)
gold = mat('gold', '#E3B872', rust=.1)

H = 4.9
rod(.35, 3.5, black)
bus = box(3.2, 3.2, 1.4, foil, bevel=.08).at(0, 0, 3.5).turn(0, 0, 4)
crinkles = [blob([((rnd.uniform(-1.5, 1.5), -1.62, rnd.uniform(3.6, 4.8)), rnd.uniform(.08, .16))], foil) for k in range(14)]
crinkles += [blob([((1.62, rnd.uniform(-1.5, 1.5), rnd.uniform(3.6, 4.8)), rnd.uniform(.08, .16))], foil) for k in range(10)]
record = lathe([(0, 0), (.62, 0), (.62, .04), (.1, .05), (0, .05)], gold).turn(90, 0, 0).at(.5, -1.64, 4.2)

prof = [(0, 0), (1.2, .05), (2.4, .35), (3.2, .85), (3.6, 1.5), (3.65, 1.6)]
inner = [(3.6, 1.6), (3.55, 1.5), (3.15, .88), (2.35, .4), (1.2, .1), (0, .06)]
bowl = lathe(prof + inner, strainer)
rings = [tube([(r*cos(k*pi/18), r*sin(k*pi/18), z+.02) for k in range(36)], .025, strainer, closed=True) for r, z in ((1.2, .1), (1.8, .22), (2.4, .4), (2.8, .6), (3.2, .88), (3.45, 1.2))]
wires = [tube([(r*cos(a*pi/12), r*sin(a*pi/12), z+.03) for r, z in inner[1:-1]], .018, strainer) for a in range(24)]
rim = tube([(3.66*cos(k*pi/20), 3.66*sin(k*pi/20), 1.6) for k in range(40)], .09, strainer, closed=True)
handle = tube([(3.6, 0, 1.6), (5.2, .2, 1.8), (7.4, .4, 2.0)], .12, strainer, radii=[.12, .16, .2])
hook = tube([(-3.6, 0, 1.6), (-4.2, 0, 1.7), (-4.3, 0, 1.4)], .07, strainer)
feed = group(tube([(3.6, 0, 1.4), (0, 0, -.7)], .04, foil), tube([(-1.8, 3.1, 1.4), (0, 0, -.7)], .04, foil), tube([(-1.8, -3.1, 1.4), (0, 0, -.7)], .04, foil), ball(.14, foil).at(0, 0, -.7))
dish = group(bowl, rings, wires, rim, handle, hook, feed).at(0, 0, H)

rtg = group(tube([(1.6, 0, 4.2), (5.5, 1.2, 4.0)], .06, foil), [rod(.32, .7, foil).turn(0, 90, 0).at(3.4+.8*i, .6+.24*i, 4.1) for i in range(3)], [cut([(0, 0), (.5, 0), (.5, .06), (0, .06)], .02, foil).turn(0, 0, 18).at(3.5+.8*i, .6+.24*i, 4.4) for i in range(3)])
sci = group(tube([(-1.5, 1, 4.4), (-4, 3.6, 4.8)], .06, foil), box(.9, .7, .6, foil).at(-4.2, 3.8, 4.5).turn(0, 0, 20), rod(.12, .4, black).turn(0, 90, 20).at(-4.6, 3.6, 4.8))
mag = group(tube([(-1.2, -1.4, 4.0), (-2.6, -3.8, 3.5), (-3.6, -6, 3.1)], .09, foil), box(.6, .6, .5, foil).at(-3.6, -6, 2.85).turn(0, 0, 30))
ant = group(tube([(-2, 2.9, H+1.6), (-2.6, 3.8, H+.9)], .025, foil), tube([(2.3, 2.6, H+1.6), (3.0, 3.4, H+.9)], .025, foil))

z0 = H+.06
napkin = box(1.8, 1.5, .02, mat('cloth', '#F6F1E7', dust=.2), bevel=.005).at(.1, -.1, z0).turn(0, 0, 9)
checks = [box(.2, 1.5, .022, mat('cloth', '#9CC98A'), bevel=.002).at(-.6+.35*i, -.1, z0).turn(0, 0, 9) for i in range(5)]
thimble = lathe([(0, 0), (.28, 0), (.3, .45), (.25, .5), (.22, .48), (.24, .05), (0, .05)], mat('brass', rust=.2)).at(.95, -.55, z0)
cube = box(.42, .42, .42, mat('plaster', '#F6F1E7', dust=.3), bevel=.02).at(-.75, .45, z0).turn(0, 0, 21)
candle = group(rod(.07, .6, mat('wax', '#F6F1E7')), blob([((0, 0, .72), .06), ((0, 0, .82), .035)], mat('glow', '#ffc46b', power=20))).at(-.95, -.55, z0)
crumb = blob([((0, 0, .03), .05), ((.03, .02, .04), .03)], mat('plaster', '#E3B872', dust=.4))
for x, y in ((.5, -.7), (.3, .6), (-.3, -.8), (.8, .3), (-.5, .1), (1.2, -.1)):
    copy(crumb, x, y, z0, turn=rnd.uniform(0, 90))
pick = rod(.025, 1.4, mat('wood', '#c9a46a')).turn(0, 84, 30).at(.6, .5, z0+.05)
sequin = lathe([(0, 0), (.15, 0), (.15, .02), (0, .02)], mat('chrome', '#b9c4d8'))
scatter(sequin, 14, (-9, 9), (-3, 12))
scatter(crumb, 10, (-6, 6), (-2, 8))
pinf = group(rod(.02, 2.6, strainer), ball(.09, mat('glass', '#9CC98A'))).turn(0, 88, 40).at(3.5, -1.5, .03)

wire = tube([(-7, 7, 0), (-6, 3, 3.5), (-3.6, -.6, 4.3)], .03, black)
pinstars = [copy(star, rnd.uniform(-7, -1), 5, rnd.uniform(3, 8), size=rnd.uniform(1, 2)) for k in range(12)]
nep = group(ball(.85, mat('plastic', '#3f86d6')), ball(.62, mat('paint', '#4f8fd0', worn=0)),
    tube([(.86*cos(k*pi/10), .86*sin(k*pi/10), .25+.06*sin(k*1.3)) for k in range(20)], .035, mat('paint', '#cfdcea'), closed=True),
    tube([(.82*cos(k*pi/10), .82*sin(k*pi/10), -.3+.05*cos(k*.9)) for k in range(20)], .03, mat('paint', '#cfdcea'), closed=True),
    blob([((.55, -.6, -.05), .14), ((.5, -.65, .02), .1)], mat('paint', '#1f3a5c')))
nep.at(-1.5, .7, 7.3).size(.62).keys(turn=[(0, (0, 0, 0)), (2.38, (0, 0, 0)), (d, (0, 0, 75), 'soft')])

cookie = prop().size(.7)
target = (-2.4, -2.6, 7.0)
napkin2 = box(1.3, .9, .05, mat('cloth', '#F6F1E7', dust=.2), bevel=.02).at(.9, -.9, z0).turn(0, 0, -14)
hero.at((0, 0, z0+.02)).sit(1).turn(-32)
hero.hold(cookie, 'right', at=(.5, -.3, -.6))
hero.right([(0, 'belly'), (.5, 'chest', 'soft'), (.95, 'belly', 'soft')])
hero.left([(0, 'rest'), (2.5, 'cheek', 'soft')])
hero.look([(0, 'us'), (.9, target), (1.76, 'us'), (2.38, target)])
hero.face([(0, 'calm'), (.9, 'doubt'), (1.76, 'smug'), (2.38, 'shock')])
hero.tilt([(0, 0), (2.5, -6)])

sky('night', .1, 0)
sparkle(20)
light(-60, 35, 1.3, 'moon', soft=.12)
light(150, 30, .55, 'warm', soft=.2)
light(-60, 35, 1.2, '#8fb0ff', soft=.15)
bulb(-.95, -.55, z0+.8, .6, 'candle').flicker(.2)
bulb(-3, -3.2, 6, 1.2, '#7fa2d8')
bulb(-2.1, -.7, 8.0, .9, '#bcd6ff')
light(-100, 20, .8, '#9fbfff', soft=.1)
mood = 'night'

camera = Lens([dict(t=0, look=(-.3, 0, 6.6), high=8.5, turn=-22, up=16), dict(t=d, look=(-.3, 0, 6.7), high=7.2, turn=-14, up=14)], mm=50, blur=.06, focus='hero')
