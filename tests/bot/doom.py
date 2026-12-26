"""DOOM on the map screen: the button opens it, keys and mouse play it, it stands still while it is closed, and the run goes on after it"""

import time

# Only what the key for opening and closing holds on to leads to the window's own numbers.
VIEW = "DoomedSpire.ToggleHotkey.toggle.Target.view"


def doom(game, what):
    return game.read(f"{VIEW}.session.{what}")


def until(game, done, seconds=20):
    end = time.monotonic() + seconds
    while not done() and time.monotonic() < end:
        game.wait(0.2)
    return done()


def shown(game):
    return any(one["shows"] for one in game.do("look", part="DoomedSpireMonitor"))


def stands(game):
    """Where the one in DOOM comes to rest: after a step they slide on for a moment"""
    place = doom(game, "PlayerState")
    for _ in range(20):
        game.wait(0.3)
        before, place = place, doom(game, "PlayerState")
        if before == place:
            break
    return place


def opened(game):
    game.do("click", part="DoomedSpireButton")
    return game.check(until(game, lambda: game.read(f"{VIEW}.active")), "DOOM runs after a click on its button")


def new_game(game):
    for key in ["Escape", "Enter", "Enter", "Enter"]:
        game.do("key", name=key)
        game.wait(0.5)
    level = until(game, lambda: not doom(game, "MenuActive") and not doom(game, "Wiping") and doom(game, "doom.Game.World.LevelTime") > 35)
    game.check(level, "a new game starts from DOOM's menu")


def test_plays(game):
    """A new game, a few steps; closed it stands still, opened again it goes on, and a shot costs a bullet; then the run goes on"""
    game.begin("IRONCLAD", "DOOM1")
    game.do("click", part="NTopBarMapButton")
    game.wait(1)
    if not opened(game):
        return
    new_game(game)
    game.shot("doom")

    before = doom(game, "PlayerState")
    game.do("key", name="W", hold=0.7)
    place = stands(game)
    game.check(place != before, "W walks")

    game.do("key", name="Quoteleft", hold=0.1)
    game.check(until(game, lambda: not shown(game), 3), "the key left of 1 closes it")
    tic = doom(game, "doom.Game.World.LevelTime")
    game.wait(1)
    game.same(doom(game, "doom.Game.World.LevelTime"), tic, "DOOM's clock while it is closed")
    game.do("key", name="Quoteleft", hold=0.1)
    game.check(until(game, lambda: shown(game), 3), "the same key opens it again")
    game.check(until(game, lambda: doom(game, "doom.Game.World.LevelTime") > tic, 3), "DOOM's clock goes on then")
    game.same(doom(game, "PlayerState"), place, "where the player stands after that")

    # Last: it wakes the monsters.
    bullets = doom(game, "Ammo")
    game.do("click", at="960,540")
    game.wait(0.5)
    game.same(doom(game, "Ammo"), bullets - 1, "bullets left after one shot")
    game.shot("played")
    game.do("key", name="Quoteleft", hold=0.1)
    until(game, lambda: not shown(game), 3)

    game.do("speed", times=4)
    game.do("auto", until="floor", floors=2, health=400)
    game.do("speed", times=1)


def test_faces(game):
    """Everybody has a face of their own in the bar at the bottom"""
    for who in ["IRONCLAD", "SILENT", "DEFECT", "REGENT", "NECROBINDER", "FOOL"]:
        game.begin(who, "DOOM1")
        game.do("click", part="NTopBarMapButton")
        game.wait(1)
        if opened(game):
            new_game(game)
            game.shot(f"face-{who.lower()}", part="DoomedSpireMonitor")
            game.do("key", name="Quoteleft", hold=0.1)
            game.check(until(game, lambda: not shown(game), 3), f"it closes ({who})")
