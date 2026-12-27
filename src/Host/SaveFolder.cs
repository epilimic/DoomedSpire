#nullable enable
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ManagedDoom;

namespace DoomedSpire.Host;

/// <summary>
/// Where DOOM's own saves (its Save Game menu, doomsav0.dsg to doomsav5.dsg) are kept: a folder for each game (WAD), named after its file. The engine kept them all in one
/// place, next to the program, where a save of one game could be loaded in another whose levels are different, which breaks the game for good.
/// Godot-free (the tests use it).
/// </summary>
internal static class SaveFolder
{
	/// <summary>The engine's six slots (SaveSlots.cs).</summary>
	private const int Slots = 6;

	/// <summary>The folder for the saves of the game at <paramref name="iwadPath"/>, in <paramref name="root"/>.</summary>
	public static string For(string root, string iwadPath) => Path.Combine(root, Path.GetFileNameWithoutExtension(iwadPath));

	public static string SlotFile(string folder, int slot) => Path.Combine(folder, "doomsav" + slot + ".dsg");

	/// <summary>
	/// Makes <paramref name="folder"/> if it is not there yet. The first time, the saves an older version of the mod left in <paramref name="oldFolder"/> are copied into it, each
	/// only if it can be loaded in this game (<paramref name="content"/>): a save does not say which game it is from. The old files stay where they are.
	/// </summary>
	public static void Prepare(string folder, string? oldFolder, GameContent content, Action<string>? report = null)
	{
		if (Directory.Exists(folder))
		{
			return;
		}
		var fitting = new List<int>();
		if (oldFolder != null)
		{
			foreach (var slot in Enumerable.Range(0, Slots).Where(slot => File.Exists(SlotFile(oldFolder, slot))))
			{
				var problem = WhyNot(SlotFile(oldFolder, slot), content);
				if (problem == null)
				{
					fitting.Add(slot);
				}
				report?.Invoke($"the save in slot {slot + 1} from before {(problem == null ? "is copied to this game's own saves" : $"is not one of this game's ({problem})")}");
			}
		}

		// Filled under another name first, so that a copy that was cut short is done again the next time.
		var unfinished = folder + ".new";
		if (Directory.Exists(unfinished))
		{
			Directory.Delete(unfinished, recursive: true);
		}
		Directory.CreateDirectory(unfinished);
		foreach (var slot in fitting)
		{
			File.Copy(SlotFile(oldFolder!, slot), SlotFile(unfinished, slot));
		}
		Directory.Move(unfinished, folder);
	}

	/// <summary>Loads a save into a game of its own that nobody sees. Null if that works, or the kind of error: for a save of another game that is what is expected, so it is not told as a failure.</summary>
	private static string? WhyNot(string save, GameContent content)
	{
		try
		{
			var options = new GameOptions(new CommandLineArgs(Array.Empty<string>()), content);
			SaveAndLoad.Load(new DoomGame(content, options), save);
			return null;
		}
		catch (Exception e)
		{
			return e.GetType().Name;
		}
	}
}
