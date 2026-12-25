"""Who comes into the shop. Each entry returns a rig, its pieces and the figure behind them.

The faces are made from MakeHuman's sliders. They are nobody in particular: reference photographs only suggested
which haircuts, clothes, skin tones and face shapes are common on a street in Korea.
"""
import numpy as np
import clothes as made
import hair as hairdo
from people import Wardrobe, glasses, person

age = lambda years: {"young": 1 - (years - 25) / 65, "old": (years - 25) / 65} if years > 25 else {"young": 1}


BLACK, DARK, BROWN, CHESTNUT, ASH = (.19, .175, .17), (.26, .21, .19), (.36, .27, .21), (.46, .32, .24), (.56, .50, .45)
SILVER, GREY, WHITE = (.84, .845, .87), (.56, .55, .545), (.78, .775, .76)


def customers(w, lib):
    c, hair = lambda name, **kw: (w.find("clothes", name), kw), hairdo
    below, above = lambda z: lambda p: p[:, 2] < z, lambda z: lambda p: p[:, 2] > z
    out = {}

    def add(name, **kw):
        out[name] = lambda long_arms=False: person(w, lib, long_arms=long_arms, **kw)
        out[name].colours = kw.get("colours", {})

    add("customer_man", shape=dict(gender="male", age=age(40), weight=.52, muscle=.55, tall=1.75), skin=dict(photo=w.skin("middleage_asian_male"), stubble=.35, blush=.06, tired=.4, brow=(1.35, 1.2, .1)),
        face={"head/head-square": .35, "chin/chin-width-incr": .2, "eyes/*-eye-height2-decr": .25, "nose/nose-width2-incr": .15, "cheek/*-cheek-bones-incr": .2},
        clothes=[c("male_elegantsuit01", top=0, bottom=0, tone=(.9, .95, 1.1)), c("shoes03", top=0, bottom=0, rough=.35)], hair=lambda h, r, g: hair.short_hair(h, r, g, "part", .085, .03), colours=dict(hair=[BLACK, BLACK, DARK]), seed=3)

    add("customer_woman", shape=dict(gender="female", age=age(26), weight=.42, muscle=.4, tall=1.64), skin=dict(photo=w.skin("young_asian_female"), lips=(.62, .13, .17), blush=.09, moles=3, tone=(1.0, .985, .97), brow=(.95, .95, .25)),
        face={"head/head-oval": .5, "eyes/*-eye-epicanthus-in": .3, "chin/chin-width-decr": .25, "mouth/mouth-lowerlip-volume-incr": .15},
        clothes=[c("female_elegantsuit01", top=0, bottom=1), c("shoes04", top=0, bottom=0, rough=.3)], hair=lambda h, r, g: hair.long_hair(h, r, g, 0, .52), colours=dict(bottom=[(.20, .20, .22), (.17, .19, .28), (.32, .27, .24)], hair=[BLACK, DARK]), seed=5)

    # A driver who has been up since yesterday
    add("customer_trucker", shape=dict(gender="male", age=age(54), weight=.86, muscle=.6, tall=1.72, proportions=.45), skin=dict(photo=w.skin("middleage_asian_male"), tone=(.93, .87, .82), stubble=.75, goatee=.9, blush=.08, tired=.75, moles=7, brow=(1.55, 1.1, -.1)),
        face={"head/head-round": .55, "head/head-fat-incr": .55, "neck/neck-double-incr": .7, "eyes/*-eye-bag-incr": .6, "nose/nose-width3-incr": .5, "nose/nose-volume-incr": .35, "chin/chin-jaw-drop-incr": .3, "eyes/*-eye-height2-decr": .3, "mouth/mouth-laugh-lines-in": .6},
        clothes=[c("male_casualsuit05", top=1, bottom=0), c("shoes02", top=0, bottom=0, tone=(.6, .5, .42)), c("toigo_maga_hat", bare=True, top=0, bottom=1, flat=(.62, .62, .62), thread=("plain", .02, 1e-4), on="Head")],
        hair=lambda h, r, g: hair.short_hair(h, r, g, "back", .03, .018, thick=.6, volume=.003), colours=dict(top=[(.33, .34, .26), (.22, .25, .33), (.36, .30, .23)], bottom=[(.17, .17, .18), (.20, .24, .34), (.42, .17, .15)], hair=[DARK, BLACK]), seed=11)

    # Hood up, eyes down
    add("customer_hood", shape=dict(gender="male", age=age(22), weight=.40, muscle=.55, tall=1.78), skin=dict(photo=w.skin("young_asian_male"), tone=(.95, .90, .86), blush=.05, tired=.55, moles=4, brow=(1.2, 1.15, .05)),
        face={"head/head-diamond": .5, "cheek/*-cheek-volume-decr": .4, "cheek/*-cheek-bones-incr": .4, "eyes/*-eye-height2-decr": .4, "nose/nose-hump-incr": .3, "chin/chin-prominent-incr": .2},
        clothes=[c("male_casualsuit02", clean=[(.56, .165, .07)], top=1, bottom=0, thread=("knit", .10, 3e-4)), c("shoes05", top=0, bottom=0)],
        hair=lambda h, r, g: hair.short_hair(h, r, g, "fringe", .07, .02, thick=.8, volume=.004), only=lambda head, p: p[:, 1] > head.front - .07, extras=lambda h, r, head, s: made.hood_up(h, r, head, made.Fabric(folds=.006)), colours=dict(top=[(.17, .17, .18), (.48, .48, .49), (.20, .23, .32)], hair=[BLACK]), seed=17)

    # Up late with an exam tomorrow
    add("customer_student", shape=dict(gender="female", age=age(21), weight=.46, muscle=.4, tall=1.60), skin=dict(photo=w.skin("young_asian_female"), lips=(.66, .24, .24), blush=.14, moles=5, tone=(1.0, .975, .955), tired=.4, brow=(1.15, .9, .0)),
        face={"head/head-round": .65, "cheek/*-cheek-volume-incr": .35, "chin/chin-height-decr": .3, "eyes/*-eye-scale-incr": .15, "eyes/*-eye-trans-out": .15, "nose/nose-scale-vert-decr": .25, "nose/nose-width3-incr": .2, "mouth/mouth-scale-horiz-decr": .15},
        clothes=[c("male_casualsuit02", clean=[(.56, .165, .07)], top=1, bottom=0, thread=("knit", .10, 3e-4)), c("shoes05", top=0, bottom=0)],
        hair=lambda h, r, g: hair.bob(h, r, g), extras=lambda h, r, head, s: made.hood_down(h, r, head, made.Fabric(folds=.006)) + [glasses(h, r, "round", (.55, .5, .42), .0007, head)], colours=dict(top=[(.60, .60, .61), (.78, .74, .66), (.24, .27, .37), (.44, .50, .42)], hair=[BLACK, DARK]), seed=23)

    # On the way home from a long evening
    add("customer_bangs", shape=dict(gender="female", age=age(24), weight=.38, muscle=.38, tall=1.66), skin=dict(photo=w.skin("young_asian_female"), lips=(.70, .20, .20), blush=.16, moles=2, tone=(1.02, 1.0, .985), tired=.1, brow=(1.0, .7, .12)),
        face={"head/head-oval": .7, "head/head-scale-horiz-decr": .2, "chin/chin-triangle": .3, "eyes/*-eye-scale-incr": .3, "eyes/*-eye-corner2-up": .25, "nose/nose-width2-decr": .25, "mouth/mouth-upperlip-volume-incr": .2, "mouth/mouth-cupidsbow-incr": .3},
        clothes=[c("female_casualsuit01", keep="below", bottom=1, top=0), c("toigo_fisherman_sweater", top=1, bottom=0), c("toigo_ankle_boots_female", top=0, bottom=0, tone=(.42, .34, .3), rough=.45)],
        hair=lambda h, r, g: hair.long_hair(h, r, g, .008, .43, "thin", .004, volume=.009), colours=dict(top=[(.82, .78, .70), (.68, .50, .49), (.52, .60, .68), (.62, .54, .44)], bottom=[(.34, .42, .55), (.24, .29, .38), (.20, .20, .22)], hair=[CHESTNUT, BROWN, ASH]), seed=29)

    # Big, shy, here for noodles
    add("customer_glasses", shape=dict(gender="male", age=age(28), weight=.90, muscle=.42, tall=1.77, proportions=.4), skin=dict(photo=w.skin("young_asian_male"), blush=.10, tired=.3, moles=6, stubble=.3, tone=(1.0, .97, .95), brow=(1.25, 1.0, .0)),
        face={"head/head-round": .7, "head/head-fat-incr": .7, "cheek/*-cheek-volume-incr": .5, "neck/neck-double-incr": .6, "nose/nose-scale-horiz-incr": .3, "mouth/mouth-lowerlip-volume-incr": .2, "eyes/*-eye-height2-decr": .2},
        clothes=[c("male_casualsuit01", top=1, bottom=0), c("shoes06", top=0, bottom=0)],
        hair=lambda h, r, g: hair.short_hair(h, r, g, "fringe", .10, .032, thick=1.15, volume=.014), extras=lambda h, r, head, s: [glasses(h, r, "square", (.05, .05, .055), .0016, head)], colours=dict(top=[(.36, .45, .58), (.32, .40, .34), (.45, .28, .26), (.30, .30, .32)], hair=[BLACK]), seed=31)

    # Bleached hair, just off work at a bar
    add("customer_silver", shape=dict(gender="male", age=age(25), weight=.33, muscle=.5, tall=1.80), skin=dict(photo=w.skin("young_asian_male"), lips=(.68, .3, .29), blush=.05, tired=.2, moles=2, tone=(1.05, 1.03, 1.02), brow=(1.1, .8, .2)),
        face={"head/head-oval": .6, "chin/chin-triangle": .4, "cheek/*-cheek-volume-decr": .3, "eyes/*-eye-scale-incr": .15, "nose/nose-width2-decr": .3, "nose/nose-scale-depth-incr": .15, "chin/chin-width-decr": .3},
        clothes=[c("male_casualsuit05", top=1, bottom=1), c("toigo_ankle_boots_male", top=0, bottom=0, tone=(.35, .33, .32), rough=.4)],
        hair=lambda h, r, g: hair.short_hair(h, r, g, "fringe", .105, .034, thick=1.1, volume=.02, wild=.16), colours=dict(top=[(.13, .13, .135), (.36, .15, .17), (.28, .28, .30)], bottom=[(.12, .12, .125)], hair=[SILVER, (.88, .79, .62), SILVER]), seed=37)

    # Lives behind the station and never sleeps
    add("customer_granny", shape=dict(gender="female", age=age(80), weight=.62, muscle=.35, tall=1.52, proportions=.4), skin=dict(photo=w.skin("old_asian_female"), blush=.16, tired=.6, moles=9, tone=(1.06, 1.03, 1.01), brow=(.8, .5, -.1)),
        face={"head/head-round": .4, "eyes/*-eye-bag-incr": .4, "mouth/mouth-laugh-lines-in": .5, "eyes/*-eye-eyefold-down": .3},
        clothes=[c("toigo_harem_pants", top=0, bottom=0, keep="below"), c("toigo_fisherman_sweater", top=1, bottom=0), c("toigo_ballet_flats", top=0, bottom=0, flat=(.16, .13, .15), rough=.5)],
        hair=lambda h, r, g: hair.perm(h, r, g), colours=dict(top=[(.47, .32, .50), (.60, .27, .26), (.28, .46, .46), (.66, .45, .28)], hair=[GREY, DARK, WHITE]), seed=41)

    # Walks at night because of his knees
    add("customer_elder", shape=dict(gender="male", age=age(82), weight=.42, muscle=.35, tall=1.66), skin=dict(photo=w.skin("old_asian_male"), blush=.14, tired=.7, moles=11, stubble=.3, tone=(1.24, 1.27, 1.30), sallow=.42, brow=(1.4, .55, -.15)),
        face={"head/head-rectangular": .3, "cheek/*-cheek-volume-decr": .5, "cheek/*-cheek-bones-incr": .3, "eyes/*-eye-bag-incr": .5, "nose/nose-volume-incr": .3, "ears/*-ear-scale-incr": .25},
        clothes=[c("toigo_male_suit_tie_and_jacket", top=0, bottom=0, tone=(1.15, 1.05, .9)), c("shoes01", top=0, bottom=0, tone=(.6, .55, .5)), c("jujube_newsboy_cap", bare=True, top=0, bottom=1, thread=("plain", .02, 1.5e-4), on="Head")],
        hair=lambda h, r, g: hair.short_hair(h, r, g, "back", .035, .02, thick=.55, volume=.003), colours=dict(bottom=[(.40, .36, .30), (.30, .30, .32), (.27, .22, .19)], hair=[GREY, WHITE]), seed=43)

    # Runs when nobody else is out
    add("customer_runner", shape=dict(gender="female", age=age(31), weight=.36, muscle=.62, tall=1.68), skin=dict(photo=w.skin("young_asian_female"), blush=.18, moles=4, tone=(.95, .90, .865), tired=.15, brow=(1.2, 1.0, .2), lips=(.62, .27, .25)),
        face={"head/head-square": .25, "head/head-oval": .3, "cheek/*-cheek-bones-incr": .4, "chin/chin-width-incr": .15, "eyes/*-eye-corner2-up": .3, "nose/nose-width3-decr": .15, "mouth/mouth-scale-horiz-incr": .2},
        clothes=[c("female_sportsuit01", keep="below", top=0, bottom=0), c("male_casualsuit02", keep="above", clean=[(.56, .165, .07)], top=1, bottom=0, thread=("plain", .04, 3e-4), rough=.7), c("shoes05", top=0, bottom=0)],
        hair=lambda h, r, g: hair.tied(h, r, g), colours=dict(top=[(.80, .34, .28), (.26, .50, .52), (.78, .78, .77), (.35, .30, .48)], hair=[BLACK, DARK]), seed=47)
    return out
