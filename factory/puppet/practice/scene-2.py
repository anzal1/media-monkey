card = mat('cardboard', '#b58e5e', dust=.3)
card2 = mat('cardboard', '#9f7a4e', dust=.4)
steel = mat('steel', '#9aa1a8', rust=.12, dust=.2)
steel2 = mat('steel', '#8d9399', rust=.3, dust=.3)
treacle = mat('glass', '#2e1505')
blue = mat('paint', '#3E6E9E', worn=.55, under='#b58e5e')
ceram = mat('ceramic', '#F6F1E7', dust=.15)
ink = mat('paint', '#1C1A1A', worn=.4, under='#b58e5e')
dough = mat('plaster', '#E3B872', dust=.35)

ground(60, 40, mat('cardboard', '#a07848', dust=.35))
for k in range(60):
    box(60, .06, .03, card2).at(0, -9 + k*.5, 0)
for k in range(16):
    box(60, .1, .02, card2).at(0, -8 + k*1.5 + rnd.uniform(-.1, .1), 0)
ground(60, 30, mat('cardboard', '#a88456', dust=.4)).at(0, 14, 14).turn(90)
text('DENSO WAVE', .9, ink, fit=6.5).at(1.8, 13.85, 7.2)
text('1994', .8, ink, fit=2.6).at(-3.5, 13.85, 5.8)
for z in (3.2, 6.2):
    box(16, 1.6, .3, card).at(0, 13, z)
    for k in range(7):
        x = -7 + k*2.2 + rnd.uniform(-.3, .3)
        box(.9, .9, rnd.uniform(.6, 1.4), card2).at(x, 12.9, z+.3).turn(0, 0, rnd.uniform(-8, 8))
box(14, 1, .4, card).at(0, 3, 9.3)
box(12, .3, .2, mat('glow', '#dfe8f0', power=8)).at(0, 3, 9.1)
bulb(0, 3, 8.9, 1.4, '#d6e0ea')

def hexring(R, t, m):
    h = R*.58
    o = [(R*cos(a*pi/3), R*sin(a*pi/3)) for a in range(7)]
    i = [(h*cos(-a*pi/8), h*sin(-a*pi/8)) for a in range(17)]
    return cut(o + i, t, m, bevel=.05*R)

def plug():
    thr = [(0, 0), (.7, 0)]
    for k in range(11):
        thr += [(.7, .15+k*.17), (.63, .235+k*.17)]
    body = lathe(thr + [(.78, 2.05), (.78, 2.15), (0, 2.15)], steel)
    hexp = cut([(1.05*cos(a*pi/3), 1.05*sin(a*pi/3)) for a in range(6)], 1.1, steel, bevel=.06).turn(90, 0, 0).at(0, 0, 2.7)
    crimp = lathe([(0, 3.2), (.9, 3.2), (.75, 3.5), (.62, 3.7), (0, 3.7)], steel)
    ins = [(0, 3.6), (.6, 3.6)]
    for k in range(6):
        ins += [(.6, 4.0+k*.45), (.52, 4.2+k*.45)]
    cer = lathe(ins + [(.5, 6.9), (.34, 7.2), (0, 7.2)], ceram)
    term = lathe([(0, 7.1), (.22, 7.1), (.22, 7.9), (.36, 8.0), (.36, 8.4), (.2, 8.55), (0, 8.55)], steel)
    elec = tube([(.55, 0, .02), (.55, 0, -.3), (0, 0, -.3)], .09, steel2)
    drip = blob([((.95, -.3, 3.0), .12), ((.98, -.35, 2.6), .09), ((.9, -.4, 2.2), .07)], treacle)
    return group(body, hexp, crimp, cer, term, elec, drip)

box(3, 3, .6, card2).at(3.6, 7, 0).turn(0, 0, 6)
plug().at(3.6, 7, .45).turn(0, 0, 14)
for k, z in enumerate((.8, 2.4, 4.0)):
    hexring(1.9, 1.6, steel).turn(90, 0, k*11 + 4).at(-3.2, 2.6, z)

box(24, 2.2, .15, card).at(0, 4, 1.45)
for s in (-1, 1):
    box(24, .15, .5, blue).at(0, 4 + s*1.15, 1.2)
    for x in range(-11, 12, 3):
        box(.3, .3, 1.1, card2).at(x, 4 + s*1.0, 0)
        ball(.07, steel).at(x+.4, 4 + s*1.24, 1.42)
for k in range(8):
    x = -9 + k*2.4 + rnd.uniform(-.4, .4)
    hexring(.45, .42, steel2).turn(0, rnd.uniform(0, 60), rnd.uniform(-10, 10)).at(x, 4 + rnd.uniform(-.5, .5), 1.99)
for k in range(5):
    x = -8 + k*3.5 + rnd.uniform(-.5, .5)
    rod(.22, 2.6, steel).turn(0, 90, rnd.uniform(-15, 15)).at(x, 4.3, 1.82)
ramp = group(box(3.9, 1.6, .3, card).at(0, 0, 0), box(3.9, .12, .45, blue).at(0, .85, 0), box(3.9, .12, .45, blue).at(0, -.85, 0))
ramp.turn(0, -40, 0).at(2.55, 4, 4.35)
box(.3, .3, 3.2, card2).at(1.3, 4.7, 0); box(.3, .3, 5.2, card2).at(3.7, 4.7, 0)

washer = lathe([(.3, 0), (.7, 0), (.7, .12), (.3, .12)], steel)
scatter(washer, 7, (-6, 6), (-2.5, 2.5))
scatter(hexring(.5, .46, steel2).turn(90, 0, 0).at(0, 0, .23), 6, (-6, 6), (-3, 3))
scatter(blob([((0, 0, .03), .05), ((.04, .02, .04), .035)], dough), 30, (-3, 3), (-2, 2))
for x, y in ((-1.6, 1.2), (2.3, -1.5), (-2.4, -.8), (.9, 2.0)):
    blob([((x + rnd.uniform(-.4, .4), y + rnd.uniform(-.3, .3), 0), rnd.uniform(.1, .18)) for k in range(9)], treacle)
spoon = group(blob([((0, 0, .15), .6), ((0, .9, .15), .6), ((0, 1.6, .12), .45)], steel), tube([(0, 2, .2), (.2, 6, .5), (.5, 12, .35)], .22, steel), blob([((0, .6, .4), .3), ((.1, 1.1, .38), .25)], treacle))
spoon.at(-4.2, -.5, 0).turn(0, 0, 58)
tube([(.9*cos(k*pi/6), .9*sin(k*pi/6), .25 + k*.06) for k in range(48)], .12, steel2).at(3.4, 1.5, 0)
box(3, 3, 2.5, card2).at(3.2, 9, 0).turn(0, 0, -9)
text('1994', .6, ink, fit=1.8).at(3.0, 7.45, 1.3)
sheet(1.8, 2.4, mat('paper', '#e9e1cf'), lines=['DENSO WAVE', '1994', 'CAR PARTS']).at(-1.9, 3.3, 1.2).turn(-8, 0, 12)
rod(.18, 2.2, mat('wood', '#c99a5a')).turn(0, 90, 30).at(1.9, 1.2, .18)
blob([((0, 0, .06), .07), ((.1, 0, .06), .05)], mat('plastic', '#1C1A1A')).at(-.9, 1.6, 0)
flurry(ball(.012, mat('plaster', '#d8d2c4')), 50, (-3, 3), (-2, 6), (0, 7), move=(0, 0, -.05), sway=.1, spin=30)

hexring(1.2, 1.1, steel2).at(-.3, -4.2, 1.04).turn(0, 0, 8)
rollnut = hexring(1.25, 1.0, steel)
rollnut.keys(at=[(0, (6.8, -1.2, 1.25)), (1.0, (6.8, -1.2, 1.25)), (1.8, (4.4, -1.2, 1.25), 'even'), (2.0, (4.4, -1.2, .5), 'drop')], turn=[(0, (0, 0, 0)), (1.0, (0, 0, 0)), (1.8, (0, -100, 0), 'even'), (2.0, (90, 0, 0), 'drop')], show=[(0, 0), (1.0, 1)])

nut = hexring(.98, .9, steel)
nut.keys(at=[(0, (3.86, 4, 6.7)), (3.08, (3.86, 4, 6.7)), (4.55, (.61, 4, 3.98), 'even'), (5.0, (.3, 4, 2.45), 'drop')], turn=[(0, (0, 0, 0)), (3.08, (0, 0, 0)), (4.55, (0, 250, 0), 'even'), (5.0, (0, 290, 0), 'drop')])

smear = blob([((.42, -.86, -.12), .12), ((.5, -.82, -.24), .1), ((.34, -.88, -.04), .08)], treacle)
hero.wear(smear, 'head')
bisc = group(prop(), blob([((-.3, -.32, 1.0), .12), ((-.15, -.33, .85), .1), ((-.4, -.32, .7), .08), ((-.35, -.3, .4), .06)], treacle))
hero.hold(bisc.size(.8), 'right', at=(1.0, -.2, -.85))
hero.at((0, 0, 0))
hero.right([(0, (.85, -.5, .9)), (3.5, (.85, -.5, .9)), (3.68, (.2, -.9, .85), 'pop'), (3.95, (.2, -.9, .85)), (4.3, (.85, -.5, .9), 'soft')])
hero.left([(0, 'rest'), (1.44, 'chin'), (2.82, 'rest')])
hero.look([(0, 'us'), (1.1, 'us'), (1.4, (4.4, -1.2, .8)), (2.6, 'us')])
hero.face([(0, 'calm'), (1.44, 'doubt'), (2.82, 'cross'), (3.68, 'shout'), (3.95, 'cross'), (4.5, 'doubt')])
hero.tilt([(0, 0), (1.44, 8), (2.52, 0), (4.0, 0), (4.2, -3), (4.4, 2), (4.6, -3), (4.8, 2), (5.0, -2), (5.2, 1)])
hero.blink([2.4])
for k in range(6):
    x, y = rnd.uniform(-.1, .4), rnd.uniform(-1.1, -.9)
    c = blob([((0, 0, 0), .06), ((.04, .02, .02), .04)], dough)
    c.keys(at=[(0, (x, y, 2.0)), (3.75, (x, y, 2.0)), (4.3 + k*.05, (x + rnd.uniform(-.4, .4), y - rnd.uniform(0, .5), .04), 'drop')], show=[(0, 0), (3.75, 1)])

sky('studio', .25, 30)
light(60, 40, 1.3, '#9fb4c8', soft=.2)
light(-150, 40, .35, '#8fa4c0')
mood = 'day'

camera = Lens([dict(t=0, look=(.9, 0, 2.5), high=5.8, turn=18, up=8), dict(t=3.5, look=(.8, 0, 2.5), high=5.0, turn=12, up=9), dict(t=d, look=(.7, 0, 2.5), high=4.5, turn=8, up=10)], mm=50, blur=.05, focus='hero')
