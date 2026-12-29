# plan.py: what a story may contain, and when everything in it happens. No Blender here, so the
# writer's checks, the picture (director.py) and the sound (sound_story.py) all read the same plan.
#   python plan.py story.json                 lists what is wrong with a story, exit 1 if anything is
import json, re, sys

ROOMS = ('shop', 'library', 'post', 'cafe', 'servers')
FACES = ('calm', 'wait', 'huh', 'proud', 'beam', 'grin', 'sly', 'stern', 'talk', 'busy', 'caught', 'horror', 'angry', 'sad', 'sleepy', 'wink')
LOOKS = ('camera', 'other', 'card', 'down', 'up', 'left', 'right')
MOVES = ('rest', 'press', 'mash', 'cheeks', 'shrug', 'wag', 'point', 'think', 'stop')
THINGS = ('box', 'coin', 'jar', 'book', 'key', 'lock', 'bulb', 'bell', 'clock', 'cup', 'phone', 'letter', 'server')
LAYOUTS = ('row', 'pile', 'tower')
COLOURS = ('ink', 'red', 'green', 'orange')
FRAMES = ('kid', 'other', 'both')
SHOCK = ('horror',)
MOST = dict(row=5, pile=14, tower=6)


def when(text, word, start, end, words=None):
    """The moment a word is said, from how far into the line it sits. Pauses at punctuation count."""
    if word in (None, '', 'start'): return None
    i = text.lower().find(word.lower())
    if i < 0: return None
    if words: return words[min(len(words) - 1, len(text[:i].split()) - (i > 0 and not text[i - 1].isspace()))][1]   # measured from the voice
    cost = lambda s: sum({',': 4, ';': 5, ':': 5, '.': 7, '?': 7, '!': 7}.get(c, 1) for c in s)
    return start + (end - start) * cost(text[:i]) / max(1, cost(text.rstrip('.?!')))


def tidy(s):
    """Drop the blanks a writer leaves in optional fields."""
    if isinstance(s, dict): return {k: tidy(v) for k, v in s.items() if v not in ('', None)}
    return [tidy(x) for x in s] if isinstance(s, list) else s


def faults(s):
    """Everything wrong with a story, in words its writer can act on."""
    s = tidy(s); bad, shots = [], s.get('shots') or []
    say = bad.append
    if s.get('room') not in ROOMS: say(f"room must be one of {', '.join(ROOMS)}")
    hook = s.get('hook', '')
    if not 6 <= len(hook) <= 26: say(f'hook "{hook}" must be 6 to 26 characters, it is {len(hook)}')
    if not 6 <= len(shots) <= 10: say(f'{len(shots)} shots: a story has 6 to 10')
    words = [len(x.get('say', '').split()) for x in shots]
    if not 55 <= sum(words) <= 90: say(f'{sum(words)} spoken words in all: the story needs 55 to 90')
    if words and words[0] > 9: say('shot 1: the first line must be 9 words or fewer, the problem has to land at once')
    if len({x.get('frame') for x in shots}) < 2: say('use at least two different frames')
    if not any(b.get('face') in SHOCK for x in shots[:4] for b in x.get('beats', [])): say('the big reaction (face "horror") must come in one of the first four shots')
    for n, x in enumerate(shots, 1):
        who_in = {'kid': ('kid',), 'other': ('other',), 'both': ('kid', 'other')}.get(x.get('frame'), ())
        p = f'shot {n}: '
        if not who_in: say(p + f"frame must be one of {', '.join(FRAMES)}"); continue
        line = x.get('say', '')
        if not 2 <= len(line.split()) <= 17: say(p + f'{len(line.split())} words, a line has 2 to 17')
        if re.search('[\u2014\u2013*_#]', line): say(p + 'no dashes or symbols in the spoken line')
        def heard(w, what):
            if w in (None, '', 'start'): return
            if w.lower() not in line.lower(): say(p + f'{what} happens on "{w}", which is not in the line "{line}"')
        cards, held = x.get('cards', []), {}
        for c in cards:
            by = c.get('by')
            if by not in who_in: say(p + f'a card is held by "{by}", who is not in this shot')
            held[by] = held.get(by, 0) + c.get('copies', 1)
            heard(c.get('on'), 'a card')
            L = c.get('lines', [])
            if not 1 <= len(L) <= 4: say(p + 'a card has 1 to 4 lines')
            for q in L:
                if not 1 <= len(q.get('text', '')) <= 14: say(p + f'card text "{q.get("text")}" must be 1 to 14 characters')
                if q.get('colour', 'ink') not in COLOURS: say(p + f"card colour must be one of {', '.join(COLOURS)}")
            st = c.get('stamp')
            if st:
                heard(st.get('on'), 'a stamp')
                if len(L) > 3: say(p + 'a stamped card has at most 3 lines')
                if not 2 <= len(st.get('text', '')) <= 12: say(p + f'stamp "{st.get("text")}" must be 2 to 12 characters')
        for w, k in held.items():
            if k > (1 if len(who_in) == 2 else 3): say(p + f'{w} holds {k} cards: 1 each when both are in the shot, up to 3 alone')
        m = x.get('machine')
        if m:
            if 'kid' not in who_in: say(p + 'the machine needs the kid in the shot')
            if held.get('kid') and len(who_in) == 1: say(p + 'the kid cannot hold a card behind the machine')
            for k, most in (('button', 8), ('screen', 9)):
                if not 1 <= len(m.get(k, '')) <= most: say(p + f'machine {k} "{m.get(k)}" must be 1 to {most} characters')
            for c in m.get('changes', []):
                heard(c.get('on'), 'the screen change')
                if not 1 <= len(c.get('screen', '')) <= 9: say(p + f'machine screen "{c.get("screen")}" must be 1 to 9 characters')
        for h in x.get('things', []):
            heard(h.get('on'), 'a thing')
            if h.get('kind') not in THINGS: say(p + f"no such thing as \"{h.get('kind')}\", use {', '.join(THINGS)}")
            lay = h.get('layout', 'row')
            if lay not in LAYOUTS: say(p + f"layout must be one of {', '.join(LAYOUTS)}")
            elif not 1 <= h.get('n', 1) <= MOST[lay]: say(p + f'a {lay} holds 1 to {MOST[lay]}')
            if len(h.get('label', '')) > 8: say(p + f'label "{h["label"]}" must be 8 characters or fewer')
        if len(x.get('things', [])) > 2: say(p + 'at most 2 kinds of thing in a shot')
        if m and x.get('things') and len(who_in) == 1: say(p + 'the machine fills the counter, take the things away')
        fly = x.get('fly')
        if fly:
            heard(fly.get('on'), 'the paper plane')
            if len(who_in) < 2: say(p + 'the paper plane needs both in the shot')
            if held.get('other'): say(p + 'the other one throws the plane, so cannot hold a card too')
            if len(fly.get('text', '')) > 8: say(p + 'the word on the plane must be 8 characters or fewer')
        first = {q: False for q in who_in}
        for b in x.get('beats', []):
            w = b.get('who')
            if w not in who_in: say(p + f'a beat is for "{w}", who is not in this shot'); continue
            heard(b.get('on'), 'a beat')
            if b.get('on') in (None, '', 'start'): first[w] = True
            if b.get('face') and b['face'] not in FACES: say(p + f'no face "{b["face"]}"')
            if b.get('look') and b['look'] not in LOOKS: say(p + f'no look "{b["look"]}"')
            if b.get('look') == 'other' and len(who_in) < 2: say(p + f'{w} looks at the other, who is not in this shot')
            if b.get('look') == 'card' and not cards: say(p + 'nobody has a card to look at')
            do = b.get('do')
            if do and do not in MOVES: say(p + f'no move "{do}"')
            if do in ('press', 'mash') and not (m and w == 'kid'): say(p + f'"{do}" is for the kid at the machine')
            if do and do != 'rest' and held.get(w) and len(who_in) == 1: say(p + f'{w} has both hands on the card, so cannot "{do}"')
            if do == 'point' and len(who_in) < 2: say(p + '"point" points at the other, who is not in this shot')
            if do == 'point' and held.get(w): say(p + f'{w} points with the hand that holds the card')
        for q, ok in first.items():
            if not ok: say(p + f'{q} needs a beat on "start" with a face')
    return bad


def resolve(s, tl):
    """Every beat and prop with its time in seconds, plus the list of sounds they make."""
    s = tidy(s); out, ev, T = [], [], tl['lines']
    cut = [0] + [T[i]['start'] - .16 for i in range(1, len(T))] + [tl['duration']]
    for i, (x, l) in enumerate(zip(s['shots'], T)):
        t0, t1 = cut[i], cut[i + 1]
        at = lambda w, d=0: t0 if when(l['say'], w, l['start'], l['end'], l.get('words')) is None else max(t0 + .05, when(l['say'], w, l['start'], l['end'], l.get('words')) + d)
        pan = lambda w: 0 if x['frame'] != 'both' else (-.4 if w == 'kid' else .4)
        beats = sorted(({**b, 't': at(b.get('on'), -.06)} for b in x.get('beats', [])), key=lambda b: b['t'])
        cards = [{**c, 't': at(c.get('on'), -.12), 'copies': c.get('copies', 1), 'stamp': c.get('stamp') and {**c['stamp'], 't': max(at(c['stamp'].get('on')), at(c.get('on'), -.12) + .40)}} for c in x.get('cards', [])]
        things = [{**h, 't': at(h.get('on'), -.10), 'n': h.get('n', 1), 'layout': h.get('layout', 'row')} for h in x.get('things', [])]
        m = x.get('machine'); m = m and {**m, 'changes': [{**c, 't': at(c.get('on'))} for c in m.get('changes', [])]}
        fly = x.get('fly') and {**x['fly'], 't': max(at(x['fly'].get('on')), t0 + .55)}
        for c in cards:
            for k in range(c['copies']): ev.append((c['t'] + k * .22, 'paper', pan(c['by']) + (k - 1) * .3 * (c['copies'] > 1)))
            if c['stamp']: ev.append((c['stamp']['t'], 'stamp', pan(c['by'])))
        for h in things:
            for k in range(h['n']): ev.append((h['t'] + fall(k, h['n']) + .16, 'drop', (k % 5 - 2) * .2))
        for b in beats:
            if b.get('do') == 'press': ev.append((b['t'] + .14, 'tap', .1))
            if b.get('do') == 'mash': ev += [(b['t'] + .13 + k * .27, 'tap', .1) for k in range(3)]
            if b.get('face') in SHOCK: ev.append((b['t'], 'shock', pan(b['who'])))
        for c in (m or {}).get('changes', []): ev.append((c['t'], 'beep', .1))
        if fly: ev.append((fly['t'], 'fly', .3))
        faces = [b['face'] for b in beats if b.get('face')]
        mood = 'tense' if any(f in ('angry', 'stern', 'horror', 'sad', 'caught') for f in faces) else 'bright' if any(f in ('beam', 'grin', 'proud', 'wink') for f in faces) else 'tiptoe'
        out.append(dict(i=i, t0=t0, t1=t1, frame=x['frame'], push=x.get('push') and at(x['push']), beats=beats, cards=cards, things=things, machine=m, fly=fly, mood=mood))
    return dict(duration=tl['duration'], room=s['room'], other=s.get('other', {}), shots=out, sounds=sorted(ev))


def fall(k, n):
    """When the k-th of n things lands after the first: a pile speeds up as it grows."""
    return 0 if n < 2 else min(1.6, .16 * n) * (k / (n - 1)) ** .8


if __name__ == '__main__':
    bad = faults(json.load(open(sys.argv[1])))
    print('\n'.join(bad) or 'story ok'); sys.exit(bool(bad))
