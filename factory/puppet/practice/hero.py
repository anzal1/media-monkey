tuft = False

def toque():
    wool = mat('cloth', '#F6F1E7', dust=.15)
    body = lathe([(0,.56),(.86,.56),(.9,.62),(.9,1.0),(.98,1.2),(1.1,1.55),(1.14,1.9),(1.08,2.2),(.86,2.4),(.45,2.5),(0,2.52)], wool)
    puffs = blob([((.78*cos(a*pi/4), .78*sin(a*pi/4), 2.2), .42) for a in range(8)] + [((0,0,2.35), .55)], wool)
    pleats = [tube([(1.0*cos(a*pi/6), 1.0*sin(a*pi/6), 1.08), (1.12*cos(a*pi/6), 1.12*sin(a*pi/6), 1.6), (1.08*cos(a*pi/6), 1.08*sin(a*pi/6), 2.1), (.7*cos(a*pi/6), .7*sin(a*pi/6), 2.45)], .05, wool) for a in range(12)]
    ribs = [tube([(.93*cos(k*pi/12), .93*sin(k*pi/12), z) for k in range(24)], .035, wool, closed=True) for z in (.64, .74, .84, .94)]
    return fuzz(group(body, puffs, pleats, ribs), '#F6F1E7', long=.045, many=2600)

def apron():
    towel = mat('cloth', '#F6F1E7', dust=.2)
    blue = mat('cloth', '#3E6E9E', dust=.2)
    panel = cut([(-.6,.22),(.6,.22),(.63,.86),(.3,.9),(.29,1.38),(-.29,1.38),(-.3,.9),(-.63,.86)], .04, towel, bevel=.01).at(0,-.64,0).turn(-6,0,0)
    def bar(x0, z0, x1, z1):
        return cut([(x0,z0),(x1,z0),(x1,z1),(x0,z1)], .06, blue, bevel=.005).at(0,-.69,0)
    stripes = [bar(x-.025, .22, x+.025, .86) for x in (-.46,-.36,.36,.46)]
    stripes += [bar(x-.02, .9, x+.02, 1.38) for x in (-.18,.18)]
    hem = [bar(-.6, .29, .6, .34), bar(-.6, .39, .6, .41), bar(-.29, 1.3, .29, 1.33)]
    pocket = cut([(-.22,.45),(.22,.45),(.22,.7),(-.22,.7)], .07, towel, bevel=.01).at(0,-.70,0)
    pstripe = cut([(-.22,.64),(.22,.64),(.22,.67),(-.22,.67)], .09, blue, bevel=.005).at(0,-.71,0)
    strap = tube([(-.27,-.67,1.36),(-.33,-.6,1.52),(-.5,-.2,1.78),(0,.56,1.86),(.5,-.2,1.78),(.33,-.6,1.52),(.27,-.67,1.36)], .03, blue)
    tie = tube([(.75*cos(k*pi/12), .71*sin(k*pi/12), .86) for k in range(24)], .03, blue, closed=True)
    bow = group(tube([(0,.72,.86),(-.15,.82,.95),(-.2,.8,.8),(0,.72,.86)], .028, blue), tube([(0,.72,.86),(.15,.82,.95),(.2,.8,.8),(0,.72,.86)], .028, blue), tube([(0,.73,.86),(-.06,.78,.6)], .025, blue), tube([(0,.73,.86),(.08,.77,.62)], .025, blue))
    return group(panel, stripes, hem, pocket, pstripe, strap, tie, bow)

def dress(h):
    h.wear(toque(), 'head')
    h.wear(apron(), 'body')

def prop():
    dough = mat('plaster', '#E3B872', dust=.35)
    white = mat('plaster', '#F6F1E7', dust=.08)
    black = mat('plaster', '#1C1A1A', dust=.05)
    def arc(r0, a0, a1, n):
        pts = []
        for k in range(n+1):
            a = (a0 + (a1-a0)*k/n)*pi/180
            r = r0 + .045*abs(sin(a*7))
            pts.append((1 + r*cos(a), r*sin(a)))
        return pts
    base = cut([(-1,0)] + arc(.6, 180, 90, 14) + [(1,2),(-1,2)], .45, dough, bevel=.12)
    icing = cut([(-.86,.14)] + arc(.74, 168, 100, 12) + [(.86,1.86),(-.86,1.86)], .5, white, bevel=.04).at(0,-.03,0)
    def sq(x0, z0, x1, z1):
        return cut([(x0,z0),(x1,z0),(x1,z1),(x0,z1)], .56, black, bevel=.02).at(0,-.06,0)
    m = 1.7/11
    def finder(cx, cz):
        o, t, c = .36, .1, .14
        return [sq(cx-o, cz+o-t, cx+o, cz+o), sq(cx-o, cz-o, cx+o, cz-o+t), sq(cx-o, cz-o, cx-o+t, cz+o), sq(cx+o-t, cz-o, cx+o, cz+o), sq(cx-c, cz-c, cx+c, cz+c)]
    fx0, fx1 = -.85+2.5*m, -.85+8.5*m
    fz0, fz1 = .15+2.5*m, .15+8.5*m
    finders = finder(fx0, fz1) + finder(fx1, fz1) + finder(fx0, fz0)
    dots = []
    for i in range(11):
        for j in range(11):
            if (i < 5 and j > 5) or (i > 5 and j > 5) or (i < 5 and j < 5):
                continue
            cx, cz = -.85+m*(i+.5), .15+m*(j+.5)
            if ((cx-1)**2 + cz**2)**.5 < .85:
                continue
            if (i*7 + j*13 + i*j) % 3 == 0 or (i+j) % 5 == 0:
                dots.append(sq(cx-.065, cz-.065, cx+.065, cz+.065))
    edge = [blob([((1+.62*cos(a*pi/180), rnd.uniform(-.12,.12), .62*sin(a*pi/180)), .05), ((1+.6*cos(a*pi/180), rnd.uniform(-.1,.1), .6*sin(a*pi/180)+.04), .035)], dough) for a in (110, 130, 150, 168)]
    crumbs = [blob([((x, y, .03), .05), ((x+.04, y+.02, .04), .035)], dough) for x, y in ((.55,-.35),(.8,-.2),(.2,-.45),(-.7,-.3),(.9,.3))]
    crumbs += [ball(.035, black).at(x, .0, z) for x, z in ((-.96,.5),(-.96,1.5),(.5,1.96),(-.5,1.96))]
    return group(base, icing, finders, dots, edge, crumbs)
