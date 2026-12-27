#nullable enable
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using ManagedDoom;

namespace DoomedSpire.Host;

/// <summary>
/// What the player set in DOOM and finds again in the next game: how fast the mouse turns, the screen size (both in DOOM's Options menu) and the brightness (F11).
/// Kept in a small text file, one "name = number" a line. Godot-free (the tests use it).
/// </summary>
internal sealed record DoomOptions(int MouseSensitivity, int ScreenSize, int Brightness)
{
	/// <summary>
	/// What a player starts with. The mouse: the engine's own scale is 0 to 15 and its default 8; the owner found that too fast with this mouse handling and brought it down in
	/// steps (8, then 5, now 1). The rest is the engine's.
	/// </summary>
	public static readonly DoomOptions Default = new(1, new Config().video_gamescreensize, new Config().video_gammacorrection);

	/// <summary>The options in the file. What is missing or makes no sense there is the default; the engine keeps each number in its range.</summary>
	public static DoomOptions Load(string path)
	{
		if (!File.Exists(path))
		{
			return Default;
		}
		var found = new Dictionary<string, int>();
		foreach (var line in File.ReadAllLines(path))
		{
			var parts = line.Split('=');
			if (parts.Length == 2 && int.TryParse(parts[1], NumberStyles.Integer, CultureInfo.InvariantCulture, out var number))
			{
				found[parts[0].Trim()] = number;
			}
		}
		return new DoomOptions(
			Math.Clamp(found.GetValueOrDefault("mouse_sensitivity", Default.MouseSensitivity), 0, 15),
			found.GetValueOrDefault("screen_size", Default.ScreenSize),
			found.GetValueOrDefault("brightness", Default.Brightness));
	}

	public void Save(string path)
	{
		Directory.CreateDirectory(Path.GetDirectoryName(path)!);
		File.WriteAllText(path, FormattableString.Invariant($"mouse_sensitivity = {MouseSensitivity}\nscreen_size = {ScreenSize}\nbrightness = {Brightness}\n"));
	}
}
