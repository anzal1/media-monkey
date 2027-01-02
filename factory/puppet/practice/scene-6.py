ground(80, 60, mat('stone', '#d8d2c6', dust=.2))
ground(140, 70, mat('plaster', '#c9bfa9')).at(0, 48, 30).turn(90)
paper = mat('paper', '#EDE6D8', dust=.1)
spaper = mat('paper', '#F6F1E7', dust=.05)
ink = mat('paper', '#1C1A1A')
pist = mat('paper', '#9CC98A')
brown = mat('ink', '#5a3a22')
cx, cy = -2.6, 3.3
def R(z):
    return 3.2 + .096*z
cupb = lathe([(0,0),(3.2,0),(3.22,.08),(R(12),12),(4.5,12.08),(4.56,12.2),(4.48,12.32),(4.3,12.3),(R(12)-.05,11.9),(3.15,.35),(0,.35)], paper)
lid = lathe([(R(12)-.1,12.2),(4.62,12.25),(4.64,12.7),(4.3,12.85),(3.9,13.35),(1.4,13.45),(0,13.45)], mat('plastic', '#2a2626'))
sleeve = lathe([(R(6)+.02,6),(R(6)+.14,6),(R(9.6)+.14,9.6),(R(9.6)+.02,9.6)], mat('cardboard', '#a8804f', dust=.2))
band = tube([((R(5.75)+.03)*cos(k*pi/18), (R(5.75)+.03)*sin(k*pi/18), 5.75) for k in range(36)], .05, mat('paint', '#9CC98A', worn=.3), closed=True)
cupG = group(cupb, lid, sleeve, band)
cupG.at(cx, cy, 0)
copy(cupG, 12, 26, 0, turn=30)
drip = tube([(cx+(R(z)+.03)*sin(-.95), cy-(R(z)+.03)*cos(-.95), z) for z in (12.1, 11.4, 10.8, 10.3, 9.95)], .06, brown, radii=[.07,.06,.055,.05,.07])
def onc(u, z, w, h, m, off):
    r = R(z+h/2) + off
    a = u/r
    return box(w, .02, h, m, bevel=.005).at(cx + r*sin(a), cy - r*cos(a), z).turn(0, 0, a*180/pi)
strips = [onc(-2.3 + (k+.5)*4.6/24, .7, .2, 4.6, spaper, .03) for k in range(24)]
s, z0 = .19, 1.0
def fin(r, c):
    return (r < 7 and c < 7) or (r < 7 and c > 13) or (r > 13 and c < 7)
def finblack(r, c):
    rr = r if r < 7 else r-14
    cc = c if c < 7 else c-14
    return rr in (0,6) or cc in (0,6) or (2 <= rr <= 4 and 2 <= cc <= 4)
mods = []
for r in range(21):
    for c in range(21):
        if fin(r, c):
            b = finblack(r, c)
        elif (r < 8 and c < 8) or (r < 8 and c > 12) or (r > 12 and c < 8):
            b = False
        elif r == 6:
            b = c % 2 == 0
        elif c == 6:
            b = r % 2 == 0
        else:
            b = rnd.random() < .47
        if b:
            mods.append(onc((c-10)*s, z0+(20-r)*s, s+.005, s+.005, ink, .05))
sticker = group(strips, mods)
def flag():
    return group(rod(.022, 1.35, mat('wood', '#d9bd8c')), cut([(0,.82),(.6,1.05),(0,1.3)], .015, pist, bevel=.003), ball(.06, mat('brass', rust=.2)))
for k, (u, z) in enumerate([(-1.33, 4.325), (1.33, 4.325), (-1.33, 1.665)]):
    onc(u, z-.12, .3, .18, mat('paper', '#e8e1d2'), .07)
    r = R(z) + .1
    a = u/r
    ad = a*180/pi
    t = 3.46 + k*.1
    flag().at(cx + r*sin(a), cy - r*cos(a), z).keys(turn=[(0,(90,0,ad)),(t,(90,0,ad)),(t+.24,(0,0,ad),'pop')], size=[(0,.001),(t-.01,.001),(t,1,'cut')])
def banana():
    outer = [(.85*cos(a*pi/180), .6+.6*sin(a*pi/180)) for a in range(200, 345, 18)]
    inner = [(.6*cos(a*pi/180), .78+.5*sin(a*pi/180)) for a in range(330, 205, -18)]
    skin = cut(outer + inner, .04, mat('paper', '#E3B872'), bevel=.01, smooth=True)
    stem = cut([(.7,.52),(.9,.66),(.86,.72),(.66,.58)], .016, mat('paper', '#6b4a2a'), bevel=.003)
    tip = ball(.05, mat('paper', '#4a3420')).at(-.8, 0, .4)
    return group(skin, stem, tip)
held = banana().size(2.0)
hero.hold(held, 'right', at=(.5,-.35,-.2), frm=0, to=99)


cut([(0,.35),(.12,.22),(.45,.7),(.6,.62),(.12,0),(-.15,.25)], .05, pist, bevel=.01).turn(0, 0, -28).at(-4.32, .09, 2.6).keys(size=[(0,.001),(2.95,.001),(3.05,1,'pop')])
sugar = mat('sand', '#F6F1E7', dust=.1)
box(1.6, 1.6, 1.6, sugar, bevel=.08).at(2.9, 1.4, 0).turn(0, 0, 17)
box(1.6, 1.6, 1.6, sugar, bevel=.08).at(4.6, 3.0, 0).turn(0, 0, -9)
def packet():
    return group(box(5, 3.8, .25, spaper, bevel=.05), box(5, .5, .26, mat('paper', '#3E6E9E'), bevel=.01).at(0, .9, 0))
packet().at(5.2, 5.5, 0).turn(0, 0, 28)
packet().at(-8.0, 1.2, 0).turn(0, 0, -14)
box(14, .6, .12, mat('wood', '#cfae7c')).at(3.5, 8.0, 0).turn(0, 0, -18)
steel = mat('steel', dust=.1)
group(tube([(0,0,.08),(6,0,.1),(9,0,.2)], .14, steel), blob([((10.6,0,.3),1.0)], steel).size(1)).at(6.5, 0.5, 0).turn(0, 0, 62)
prop().turn(-90, 0, 0).at(2.2, -.6, .28).turn(0, 0, -24)
dough = mat('plaster', '#E3B872', dust=.35)
scatter(blob([((0,0,.05),.08),((.06,.03,.06),.05)], dough), 40, (-5, 5), (-3, 4))
scatter(box(.07, .07, .07, mat('glass', '#ffffff')), 70, (-4, 6), (-3, 5))
tube([(5.5+2.6*cos(k*pi/18), 9+2.6*sin(k*pi/18), .005) for k in range(36)], .06, brown, closed=True)
blob([((5.8,6.2,.01),.25),((6.0,6.0,.01),.15)], brown)
box(10, 10, .3, mat('cloth', '#eeeae0'), bevel=.1).at(-10, 9, 0).turn(0, 0, 12)
cer = mat('ceramic', '#F6F1E7')
lathe([(0,0),(3,0),(7,.6),(7,.9),(2.8,.35),(0,.35)], cer).at(5, 14, 0)
lathe([(0,0),(2,0),(3,5.5),(2.7,5.5),(1.8,.4),(0,.4)], cer).at(5, 14, .35)
tube([(7.8,14,3.5),(8.8,14,3.2),(8.6,14,1.6),(7.4,14,1.6)], .25, cer)
lathe([(0,0),(2.6,0),(2.8,8),(2.6,8),(2.4,.4),(0,.4)], mat('glass', '#e6ece6')).at(-7, 12, 0)
lathe([(0,.4),(2.4,.4),(2.55,5),(0,5)], sugar).at(-7, 12, 0)
lathe([(2.7,8),(2.9,8),(2.4,10),(.4,10.6),(0,10.6)], mat('chrome')).at(-7, 12, 0)
lathe([(0,0),(1.4,0),(1.8,3),(.7,6),(.8,7),(0,7)], mat('ceramic', '#3E6E9E')).at(1.5, 18, 0)
tube([(1.5,18,6.5),(1.8,18,9),(1.4,18.3,11)], .07, mat('wood', '#5c6e3a'))
blob([((1.4,18.3,11.3),.7),((1.8,18.2,11.6),.5)], mat('cloth', '#e8d9c8'))
box(7, 15, .8, mat('plastic', '#1C1A1A'), bevel=.3).at(9, 7, 0).turn(0, 0, -20)
blob([((-4.8,-1.9,.08),.08),((-4.7,-1.9,.09),.06)], ink)
box(.3, .12, .01, mat('glass', '#c8d0d8')).at(-4.78, -1.82, .12).turn(0, 0, 30)
cut([(0,0),(2.2,0),(2.2,.3),(2.6,.3),(2.6,-.5),(3.6,-.5),(3.6,.7),(2.6,.7),(2.6,.4),(0,.4)], .08, mat('brass', rust=.3)).turn(-90, 0, 0).at(5, -1.8, .04).turn(0, 0, 35)
lathe([(0,0),(2.8,0),(3.0,6),(2.8,6),(2.6,.5),(0,.5)], mat('glass', '#e8efe8')).at(-13, -5.6, 0)
lathe([(0,.5),(2.6,.5),(2.75,4.2),(0,4.2)], mat('water', '#d9e6e0')).at(-13, -5.6, 0)
hero.at((-2.0, -1.0, 0))
hero.turn([(0,0),(.9,-10),(3.4,-14),(4.2,-6)])
hero.look([(0,'us'),(.9,(-2,-.2,2.9)),(1.9,'us'),(2.74,(-2,-.2,2.9)),(3.6,(-1.3,-.2,1.8)),(4.2,'us')])
hero.face([(0,'calm'),(.42,'doubt'),(1.32,'proud'),(2.74,'cross'),(3.46,'calm'),(4.4,'doubt')])
hero.left([(0,'chest'),(3.3,'chest'),(3.6,'point','pop')])
hero.right([(0,(.55,-.2,1.3)),(2.4,(.6,-.1,1.6)),(2.74,(.5,.2,1.8),'pop'),(3.3,(.6,-.1,1.6)),(4.6,(.6,-.2,1.4))])
hero.tilt([(0,0),(.42,6),(1.2,0),(3.9,-5)])
sky('courtyard', .65, 30)
light(-55, 40, 2.1, 'day', soft=.3)
light(150, 30, .6, 'warm', soft=.2)
mood = 'day'
camera = Lens([dict(t=0, look=(-2.4,1.5,4.3), high=9, turn=30, up=5), dict(t=d, look=(-2.2,1.2,3.8), high=8.2, turn=24, up=5)], mm=40, blur=.035, focus='hero')
