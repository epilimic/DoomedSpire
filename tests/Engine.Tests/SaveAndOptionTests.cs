// Our own tests (not from upstream): a folder of saves for each game (src/Host/SaveFolder.cs) and the options kept for the next game (src/Host/DoomOptions.cs).
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using DoomedSpire.Host;
using ManagedDoom;
using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace ManagedDoomTest
{
    [TestClass]
    public class SaveAndOptionTests
    {
        private static string NewFolder() => Path.Combine(Path.GetTempPath(), "doomedspire-test-" + Guid.NewGuid().ToString("N"));

        private static Doom EngineOf(DoomSession session) => (Doom)typeof(DoomSession).GetField("doom", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(session);

        private static void Run(DoomSession session, int tics)
        {
            for (var i = 0; i < tics; i++) session.Tick();
        }

        /// <summary>A game in its first level, walked forward a little, saved in this slot.</summary>
        private static (int X, int Y, uint Angle) Save(string wad, string folder, int slot)
        {
            using (var session = DoomSession.Create(wad, saveFolder: folder))
            {
                Run(session, 60);
                session.PostKey(DoomKey.W, true);
                Run(session, 20);
                session.ReleaseAllInput();
                Run(session, 300); // until the player has come to rest
                EngineOf(session).SaveGame(slot, "test");
                Run(session, 2);
                Assert.IsTrue(File.Exists(SaveFolder.SlotFile(folder, slot)), "the save is in the folder");
                return session.PlayerState;
            }
        }

        [TestMethod]
        public void EveryGameHasAFolderOfItsOwn()
        {
            var root = NewFolder();
            var names = new[] { "DOOM.WAD", "DOOM2.WAD", "doom1-shareware-1.9.wad" }.Select(name => SaveFolder.For(root, Path.Combine("wads", name))).ToList();
            Assert.AreEqual(Path.Combine(root, "DOOM"), names[0]);
            Assert.AreEqual(3, names.Distinct(StringComparer.OrdinalIgnoreCase).Count());
        }

        [TestMethod]
        public void ASavedGameIsLoadedFromItsFolder()
        {
            var folder = SaveFolder.For(NewFolder(), WadPath.Doom1Shareware);
            var saved = Save(WadPath.Doom1Shareware, folder, 2);
            using (var session = DoomSession.Create(WadPath.Doom1Shareware, saveFolder: folder))
            {
                Run(session, 60);
                Assert.IsFalse(session.PlayerState == saved, "a new game starts elsewhere");
                EngineOf(session).LoadGame(2);
                Run(session, 1);
                Assert.AreEqual((saved.X, saved.Y), (session.PlayerState.X, session.PlayerState.Y));
                Assert.AreEqual("TEST", EngineOf(session).Menu.SaveSlots[2], "the menu shows it");
                Assert.IsTrue(EngineOf(session).Menu.SaveSlots[0] == null);
            }
        }

        [TestMethod]
        public void SavesFromBeforeGoToTheGameTheyAreFromAndStayWhereTheyWere()
        {
            var old = NewFolder();
            var games = new[] { WadPath.Doom1Shareware, WadPath.Doom1, WadPath.Doom2 };
            for (var i = 0; i < games.Length; i++) Save(games[i], old, i);
            File.WriteAllText(SaveFolder.SlotFile(old, 5), "this is not a save");
            var before = Directory.GetFiles(old).OrderBy(f => f).Select(f => (f, Convert.ToBase64String(File.ReadAllBytes(f)))).ToList();

            for (var i = 0; i < games.Length; i++)
            {
                var folder = SaveFolder.For(NewFolder(), games[i]);
                var said = new List<string>();
                using (var content = new GameContent(new CommandLineArgs(new[] { "-iwad", games[i] })))
                {
                    SaveFolder.Prepare(folder, old, content, said.Add);
                }
                var only = Directory.GetFiles(folder);
                Assert.AreEqual(1, only.Length, $"game {i}: only its own save is copied ({string.Join("; ", said)})");
                Assert.AreEqual(SaveFolder.SlotFile(folder, i), only[0], "in the slot it was in");
                Assert.IsTrue(File.ReadAllBytes(only[0]).SequenceEqual(File.ReadAllBytes(SaveFolder.SlotFile(old, i))));
                Assert.AreEqual(4, said.Count);
            }
            Assert.IsTrue(before.SequenceEqual(Directory.GetFiles(old).OrderBy(f => f).Select(f => (f, Convert.ToBase64String(File.ReadAllBytes(f))))), "nothing changed in the old folder");
        }

        [TestMethod]
        public void SavesFromBeforeAreCopiedOnlyOnce()
        {
            var old = NewFolder();
            Save(WadPath.Doom1Shareware, old, 0);
            var folder = SaveFolder.For(NewFolder(), WadPath.Doom1Shareware);
            Directory.CreateDirectory(folder + ".new"); // left by a copy that was cut short
            File.WriteAllText(SaveFolder.SlotFile(folder + ".new", 3), "half");
            using (var content = new GameContent(new CommandLineArgs(new[] { "-iwad", WadPath.Doom1Shareware })))
            {
                SaveFolder.Prepare(folder, old, content);
                Assert.IsTrue(Directory.GetFiles(folder).SequenceEqual(new[] { SaveFolder.SlotFile(folder, 0) }));
                File.WriteAllText(SaveFolder.SlotFile(folder, 0), "newer");
                SaveFolder.Prepare(folder, old, content);
                Assert.AreEqual("newer", File.ReadAllText(SaveFolder.SlotFile(folder, 0)));
            }
        }

        [TestMethod]
        public void OptionsAreThereAgainInTheNextGame()
        {
            var file = Path.Combine(NewFolder(), "data", "options.txt");
            Assert.AreEqual(DoomOptions.Default, DoomOptions.Load(file), "no file yet");
            using (var session = DoomSession.Create(WadPath.Doom1Shareware, options: DoomOptions.Load(file)))
            {
                Assert.AreEqual(DoomOptions.Default, session.Options);
                var options = EngineOf(session).Options;
                options.UserInput.MouseSensitivity = 4;
                options.Video.WindowSize = 5;
                options.Video.GammaCorrectionLevel = 7;
                session.Options.Save(file);
            }
            using (var session = DoomSession.Create(WadPath.Doom1Shareware, options: DoomOptions.Load(file)))
            {
                var options = EngineOf(session).Options;
                Assert.AreEqual((4, 5, 7), (options.UserInput.MouseSensitivity, options.Video.WindowSize, options.Video.GammaCorrectionLevel));
            }
        }

        [TestMethod]
        public void OptionsThatMakeNoSenseDoNotStopTheGame()
        {
            var file = NewFolder();
            File.WriteAllText(file, "mouse_sensitivity = 900\nscreen_size = -3\nbrightness = lots\nnonsense\n");
            using (var session = DoomSession.Create(WadPath.Doom1Shareware, options: DoomOptions.Load(file)))
            {
                Run(session, 60);
                session.RenderTo(new byte[session.Width * session.Height * 4]);
                Assert.AreEqual(new DoomOptions(15, 0, DoomOptions.Default.Brightness), session.Options);
            }
        }
    }
}
