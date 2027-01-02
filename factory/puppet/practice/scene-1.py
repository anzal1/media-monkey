def circ(cx, cz, r, n=16):
    return [(cx + r*cos(2*pi*k/n), cz + r*sin(2*pi*k/n)) for k in range(n)]

def rect(x0, z0, x1, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]

ground(90, 60, mat('wood', '#b0875a', dust=.2))
ground(90, 45, mat('tile', '#eee4cf', w=15, h=7.5, dust=.2)).at(0, 22, 22).turn(90)
win = group(box(18, .3, 22, mat('glow', '#ffe4a6', power=7)), box(19.5, .6, 1, mat('paint', '#F6F1E7', worn=.3)).at(0, 0, 22), box(19.5, .6, 1, mat('paint', '#F6F1E7', worn=.3)).at(0, 0, -.5), box(.8, .6, 22, mat('paint', '#F6F1E7', worn=.3)).at(0, 0, 0))
win.at(12, 21.6, 9)
toaster = group(box(26, 14, 17, mat('chrome', '#bdb7ab', dust=.3), bevel=1.5), box(20, 2, .5, mat('iron', '#1C1A1A')).at(0, -2.5, 16.8), box(20, 2, .5, mat('iron', '#1C1A1A')).at(0, 2.5, 16.8), box(1.2, 3, 1, mat('plastic', '#1C1A1A')).at(13.2, 0, 10))
toaster.at(-16, 14, 0).turn(0, 0, 6)

def phone():
    body = box(7.1, .8, 14.7, mat('plastic', '#1C1A1A'), bevel=.45)
    band = box(7.22, .62, 14.82, mat('steel', '#8d9094'), bevel=.5)
    scr = screen(6.5, 14.0, [''], '#F6F1E7').at(0, -.42, 7.35)
    def px(pts, col, p=2.5):
        return cut(pts, .02, mat('glow', col, power=p), bevel=.005).at(0, -.45, 0)
    img = [px(rect(-3.2, 8.2, -.2, 13.6), '#e9cf8f', 3), px(rect(-3.2, .6, 3.2, 2.0), '#a27c4f'),
           px(rect(-2.4, 2.0, -.6, 3.6), '#6b4f3a'), px(circ(-1.5, 4.2, .8), '#6b4f3a'),
           px(rect(-2.1, 2.1, -.9, 3.4), '#3E6E9E'), px(circ(-1.5, 5.6, .75), '#F6F1E7'),
           px(rect(-2.2, 4.8, -.8, 5.3), '#F6F1E7'), px(circ(-1.2, 4.3, .12, 8), '#1C1A1A', 1),
           px(rect(.4, 3.2, 2.2, 5.0), '#E3B872'), px(rect(.55, 3.35, 2.05, 4.85), '#F6F1E7'),
           px(rect(.6, 4.3, 1.1, 4.8), '#1C1A1A', 1), px(rect(1.5, 4.3, 2.0, 4.8), '#1C1A1A', 1), px(rect(.6, 3.4, 1.1, 3.9), '#1C1A1A', 1)]
    ring = tube([(.55*cos(k*pi/8), -.47, 1.3 + .55*sin(k*pi/8)) for k in range(16)], .07, mat('plastic', '#F6F1E7'), closed=True)
    notch = ball(.18, mat('glass', '#111111')).at(0, -.44, 14.0)
    btn = box(.16, .35, 1.6, mat('steel', '#8d9094')).at(3.62, 0, 10)
    return group(body, band, scr, img, ring, notch, btn)

phone().size(.6).turn(-12, 0, -15).at(3.7, 1.9, 0)
bulb(3.7, .6, 4, 2, 'screen')

glass = mat('glass', '#eef0ea', dust=.3)
jar = group(lathe([(0, 0), (4, 0), (4, 10.4), (3.5, 11), (3.5, 11.4), (3.1, 11.4), (3.1, 10.8), (3.6, 10.3), (3.6, .4), (0, .4)], glass),
            lathe([(0, .4), (3.55, .4), (3.55, 7.4), (1.5, 7.9), (0, 8)], mat('sand', '#f4efe4')),
            lathe([(0, 11.2), (3.8, 11.2), (3.85, 11.5), (3.85, 12.6), (0, 12.7)], mat('tin', '#c9c2b2', rust=.15)))
jar.at(5, 6.6, 0)

plate = lathe([(0, 0), (3, 0), (5.5, .6), (6, .9), (5.7, .95), (3, .35), (0, .35)], mat('ceramic', '#f2ecdf'))
plate.at(-4.5, 9, 0)
def plain():
    return group(box(2, 2, .45, mat('plaster', '#E3B872', dust=.35), bevel=.1), box(1.7, 1.7, .12, mat('plaster', '#F6F1E7'), bevel=.05).at(0, 0, .45))
for i, (x, y, z, t) in enumerate([(-5.5, 8.6, .35, 12), (-3.6, 9.4, .35, -20), (-4.6, 10.3, .35, 40), (-4.9, 9.2, .92, 65)]):
    copy(plain(), x, y, z, turn=t)

jam = group(lathe([(0, 0), (3, 0), (3.2, .5), (3.2, 7), (2.7, 7.6), (2.7, 8), (0, 8)], mat('glass', '#e8ddc8')), lathe([(0, .3), (3, .3), (3, 5.5), (0, 5.6)], mat('wax', '#c98a3a')), lathe([(0, 7.8), (2.9, 7.8), (2.9, 8.9), (0, 8.9)], mat('tin', '#bfae88')))
jam.at(-9, 5.5, 0)
eggcup = group(lathe([(0, 0), (1.6, 0), (1.6, .3), (.6, .8), (.6, 1.6), (1.7, 2.6), (1.8, 3.6), (1.5, 3.6), (0, 2.2)], mat('ceramic', '#e9e1cf')), ball(2.0, mat('plaster', '#c9a27a', dust=.2), squash=(1, 1, 1.3)).at(0, 0, 4.9))
eggcup.at(10, 4.5, 0)
butter = group(box(12, 9, .012, mat('paper', '#ede0bd')), box(5, 3.2, 2.4, mat('wax', '#f0dc8c'), bevel=.15).at(0, 0, .012).turn(0, 0, 9))
butter.at(-9, -1, 0).turn(0, 0, -14)

box(16, 11, .012, mat('paper', '#efe2bf', dust=.2)).at(.6, .4, 0).turn(0, 0, 7)
tube([(-1.5 + 3*cos(k*pi/12), 5 + 3*sin(k*pi/12), .01) for k in range(24)], .06, mat('ink', '#8a5a30'), closed=True)
s = mat('steel', '#a8aaa8', dust=.2)
group(tube([(0, 0, .1), (3.5, 0, .12), (5.2, 0, .18)], .1, s, radii=[.09, .12, .16]), ball(.75, s, squash=(1.4, 1, .25)).at(6.1, 0, .18)).at(.6, -2.8, 0).turn(0, 0, 22)
br = mat('brass', '#b08d4a', rust=.2)
group(tube([(.6*cos(k*pi/8), .6*sin(k*pi/8), .08) for k in range(16)], .1, br, closed=True), box(2.2, .35, .15, br).at(1.7, 0, 0), box(.3, .3, .15, br).at(2.5, -.3, 0), box(.25, .25, .15, br).at(2.1, -.28, 0)).at(-1.6, -2.2, 0).turn(0, 0, -28)
group(blob([((0, 0, .1), .11), ((.15, 0, .1), .09)], mat('rubber', '#1C1A1A')), box(.3, .15, .01, mat('glass', '#d8dde0')).at(.08, .14, .16).turn(0, 0, 20)).at(5.6, -1.8, 0)
group(box(4, 5.5, .25, mat('paper', '#e3d6ba', dust=.3), bevel=.1), tube([(0, 2.7, .25), (.8, 4, .05), (1.5, 6, .02)], .02, mat('cloth', '#F6F1E7')), box(1.3, 1.6, .02, mat('paper', '#F6F1E7')).at(1.6, 6.6, 0)).at(-5, 2.8, 0).turn(0, 0, 21)
group(rod(.35, 3.6, mat('paint', '#E3B872', worn=.3)), lathe([(.35, 0), (0, 1)], mat('wood', '#d2b48a')).at(0, 0, 3.6)).turn(0, 90, 0).at(6.8, -.6, .35).turn(0, 0, -16)
sugar = mat('sand', '#f3eee2')
for x, y, z, t in [(7.0, 2.4, 0, 17), (8.1, 3.5, 0, -8), (7.4, 3.0, 1.5, 33)]:
    copy(box(1.5, 1.5, 1.5, sugar, bevel=.08), x, y, z, turn=t)
scatter(blob([((0, 0, .05), .08), ((.06, .03, .06), .05)], mat('plaster', '#d9a867', dust=.4)), 70, (-3, 6), (-3, 5), keep=1.3)
scatter(ball(.04, mat('glass', '#f4f1ea')), 180, (1, 8), (0, 5), z=.02, keep=1.3)

mug = group(lathe([(0, 0), (4.0, 0), (4.2, .3), (4.2, 9.5), (3.8, 9.5), (3.8, .7), (0, .7)], mat('ceramic', '#d8ccb4', dust=.2)), tube([(-4.1, 0, 7.5), (-6, 0, 7), (-6.2, 0, 4), (-4.1, 0, 3)], .45, mat('ceramic', '#d8ccb4')))
mug.at(-7.8, -5.5, 0).size(.75)

tick = cut([(-2.1, -.1), (-1.5, .5), (-.6, -.4), (1.5, 1.7), (2.1, 1.1), (-.6, -1.6)], .06, mat('glow', '#9CC98A', power=14), bevel=.03)
tick.turn(-12, 0, -15).at(3.25, 2.0, 5.0).keys(size=[(0, .01), (.76, .01), (.98, .6, 'pop')], show=[(0, 0), (.78, 1, 'cut')])
flash = box(3.84, .02, 8.3, mat('glow', '#9CC98A', power=6)).turn(-12, 0, -15).at(3.63, 1.66, .25)
flash.keys(show=[(0, 0), (.78, 1, 'cut'), (.92, 0, 'cut')])
bulb(3.5, .5, 4.5, 1.2, '#9CC98A').keys([(0, 0), (.77, 0), (.82, 1), (1.3, .35), (d, .3)])
crumb = blob([((0, 0, .06), .09), ((.07, .02, .07), .06)], mat('plaster', '#E3B872', dust=.4))
crumb.keys(at=[(0, (1.9, 1.2, 1.35)), (.52, (1.9, 1.2, 1.35)), (.95, (2.1, 1.0, .012), 'drop')], show=[(0, 0), (.52, 1, 'cut')])

hero.at((0, 0, 0)).turn(12)
hero.hold(prop(), 'right', at=(.95, -.3, -.9))
hero.right([(0, (1.0, -.5, 1.5)), (.35, (1.1, -.55, 1.8), 'soft')])
hero.left([(0, (.1, -.7, 1.3)), (.35, (.2, -.75, 1.5), 'soft')])
hero.look([(0, 'us'), (.8, 'us'), (1.0, (3.8, 2.2, 4.6)), (1.4, 'us')])
hero.face([(0, 'calm'), (.52, 'doubt'), (.9, 'shock'), (1.4, 'smug')])
hero.tilt([(0, 0), (1.36, -6), (d, -6)])

sky('interior', .35, 60)
light(60, 30, 1.4, '#ffd98a', soft=.3)
light(-150, 35, .5, 'day')
mood = 'day'

camera = Lens([dict(t=0, look=(1.7, 0, 4.2), high=11, turn=2, up=7), dict(t=d, look=(1.7, 0, 3.7), high=9.4, turn=9, up=8)], mm=50, blur=.05, focus='hero')
