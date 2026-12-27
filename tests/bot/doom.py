"""DOOM on the map screen: the button opens it, keys and mouse play it, it stands still while it is closed, and the run goes on after it"""

import time
from pathlib import Path

# Only what the key for opening and closing holds on to leads to the window's own numbers.
VIEW = "DoomedSpire.ToggleHotkey.toggle.Target.view"
MUSIC = ("MegaCrit.Sts2.Core.Nodes.Audio.NAudioManager.Instance._audioNode.Get(Godot.StringName.op_Implicit(\"bgm_bus\")).AsGodotObject()"
         ".Get(Godot.StringName.op_Implicit(\"volume\")).AsDouble()")
OPTIONS = ["MouseSensitivity", "ScreenSize", "Brightness"]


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


def test_music(game):
    """The game's own music is silent while DOOM runs, and as loud as before when it is closed"""
    game.begin("IRONCLAD", "DOOM1")
    game.do("click", part="NTopBarMapButton")
    game.wait(1)
    before = game.read(MUSIC)
    game.check(before > 0, "the game's music can be heard on the map")
    if not opened(game):
        return
    game.same(game.read(MUSIC), 0, "the volume of the game's music while DOOM runs")
    game.do("key", name="Quoteleft", hold=0.1)
    until(game, lambda: not shown(game), 3)
    game.same(game.read(MUSIC), before, "its volume after DOOM is closed")


def test_kept(game):
    """The mouse speed, the screen size and the brightness are there again in the next game, and so is a save, in the folder of the game it is from"""
    game.begin("IRONCLAD", "DOOM1")
    game.do("click", part="NTopBarMapButton")
    game.wait(1)
    if not opened(game):
        return
    new_game(game)
    first = [doom(game, f"Options.{what}") for what in OPTIONS]
    game.do("key", name="W", hold=0.7)
    place = stands(game)
    # Options in DOOM's menu: the third line is the screen size, the fourth the mouse.
    for key in ["Escape", "Down", "Enter", "Down", "Down", "Left", "Down", "Right", "Right", "Escape", "F11"]:
        game.do("key", name=key)
        game.wait(0.3)
    changed = [doom(game, f"Options.{what}") for what in OPTIONS]
    game.same(changed, [first[0] + 2, first[1] - 1, first[2] + 1], "the mouse, the screen size and the brightness after changing them")
    for key in ["F2", "Down", "Enter", "S", "P", "I", "R", "E", "Enter"]:
        game.do("key", name=key)
        game.wait(0.3)
    folder = Path(game.read("DoomedSpire.BuiltInWad.DataFolder")) / "saves" / "doom1-shareware-1.9"
    game.check(until(game, lambda: (folder / "doomsav1.dsg").exists(), 3), "the save is in the folder of this game")

    for key in ["F10", "Y"]:
        game.do("key", name=key)
        game.wait(0.5)
    game.check(until(game, lambda: not shown(game), 5), "Quit in DOOM's menu closes it")
    if not opened(game):
        return
    game.same([doom(game, f"Options.{what}") for what in OPTIONS], changed, "the same in the next game")
    until(game, lambda: not doom(game, "Wiping") and doom(game, "doom.Game.World.LevelTime") > 35)
    game.check(doom(game, "PlayerState") != place, "the next game starts at the beginning")
    for key in ["F3", "Down"]:
        game.do("key", name=key)
        game.wait(0.3)
    game.shot("saves")
    game.do("key", name="Enter")
    game.check(until(game, lambda: doom(game, "PlayerState") == place, 5), "the save puts the player back where they were")
    game.shot("loaded")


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
