"""DOOM takes the keyboard while it runs over the map. Some mods ask the keyboard by themselves, where its lock on keys does not reach."""
import time

from runner.tests import needs

VIEW = "DoomedSpire.ToggleHotkey.toggle.Target.view"
RACE = "RelicRace.RelicRaceRound"
HANDS = "ChudHud.ChudHudCode.TeamHands"
MENU = "VfxSpawner.VfxSpawnerCode.VfxSpawnerMenu"


def until(game, done, seconds=20):
    end = time.monotonic() + seconds
    while not done() and time.monotonic() < end:
        game.wait(0.2)
    return done()


def doom(one, what):
    return one.read(f"{VIEW}.session.{what}")


def play_doom(one, how="DoomedSpireButton"):
    """DOOM over the map, in its first level."""
    one.do("click", part=how)
    until(one, lambda: one.read(f"{VIEW}.active"))
    for key in ["Escape", "Enter", "Enter", "Enter"]:
        one.do("key", name=key)
        one.wait(0.5)
    return until(one, lambda: not doom(one, "MenuActive") and not doom(one, "Wiping") and doom(one, "doom.Game.World.LevelTime") > 35)


def menu_shows(one):
    return one.read(f"{MENU}._layer") is not None and one.read(f"{MENU}._layer.Visible")


@needs(everything=True)
def test_doom_keys(game):
    """F9, R and V do what their mods want on the map, and nothing of that while DOOM runs over it"""
    game.begin("IRONCLAD", "KEYS")
    game.write("RelicRace.RelicRaceConfig.RaceHotkey", True)
    game.do("key", name="M")
    game.wait(1)

    game.do("key", name="F9", hold=0.1)
    game.wait(0.5)
    game.check(menu_shows(game), "F9 shows VfxSpawner's menu on the map")
    game.do("key", name="F9", hold=0.1)
    game.wait(0.5)
    game.check(not menu_shows(game), "F9 hides it again")
    game.do("key", name="V")
    game.wait(0.5)
    game.check(game.read("OhWheely.Store.LastPlayed") is not None, "a tap of V plays an emote on the map")
    game.wait(3)
    game.do("key", name="R", hold=0.1)
    game.wait(1)
    game.check(game.read(f"{RACE}._picking"), "R starts a race on the map")
    game.do("click", part=game.do("ui", part="RelicRaceMenu")[1]["path"])
    game.wait(1)
    game.same(game.read(f"{RACE}.IsRunning"), False, "a race after Close")

    if not game.check(play_doom(game), "DOOM runs"):
        return
    game.write("OhWheely.Store._lastPlayed", "untouched")
    tic = doom(game, "doom.Game.World.LevelTime")
    game.do("key", name="V", hold=0.6)
    game.wait(0.5)
    game.same(game.read("OhWheely.Store.LastPlayed"), "untouched", "the emote played by V in DOOM")
    game.do("key", name="R", hold=0.1)
    game.wait(1)
    game.same([game.read(f"{RACE}._picking"), game.read(f"{RACE}.IsRunning")], [False, False], "a race started by R in DOOM")
    game.shot("doom-after-r")
    game.check(doom(game, "doom.Game.World.LevelTime") > tic, "DOOM's clock goes on")
    game.do("key", name="F9", hold=0.1)
    game.wait(0.5)
    game.check(not menu_shows(game), "F9 in DOOM does not show VfxSpawner's menu")
    game.shot("doom-after-f9")


@needs(players=2, everything=True)
def test_doom_keys_in_a_fight(game):
    """C hides and shows the others' cards in a fight, also with the map open, but not while DOOM runs over it"""
    game.begin("FOOL,IRONCLAD", "KEYS")
    game.meet("CULTISTS_NORMAL")
    game.wait(3)
    one = game.players[0]
    shown = one.read(f"{HANDS}._shown")
    one.do("key", name="M")
    one.wait(1)
    one.do("key", name="C", hold=0.1)
    one.wait(0.5)
    game.same(one.read(f"{HANDS}._shown"), not shown, "the others' cards after C on the map")
    one.do("key", name="C", hold=0.1)
    one.wait(0.5)
    game.same(one.read(f"{HANDS}._shown"), shown, "the others' cards after C once more")
    if not game.check(play_doom(one), "DOOM runs"):
        return
    one.do("shot", name="doom-in-a-fight")
    one.do("key", name="C", hold=0.1)
    one.wait(0.5)
    game.same(one.read(f"{HANDS}._shown"), shown, "the others' cards after C in DOOM")
