using MegaCrit.Sts2.Core.Nodes.Audio;
using MegaCrit.Sts2.Core.Saves;

namespace DoomedSpire;

/// <summary>
/// The game's own music is silent while DOOM runs, so that it does not play through DOOM's. Only the volume is turned down, the way the game's music slider does it
/// (NBgmVolumeSlider.cs:55): the music itself goes on unheard and nothing is saved. Its sounds and the ambience of the act are left alone.
/// </summary>
internal static class GameMusic
{
	public static void Silence() => ModLog.Try("audio", "silencing the game's music", () => NAudioManager.Instance?.SetBgmVol(0f));

	/// <summary>Back to what the player has set in the game's settings.</summary>
	public static void Restore() => ModLog.Try("audio", "bringing the game's music back", () => NAudioManager.Instance?.SetBgmVol(SaveManager.Instance.SettingsSave.VolumeBgm));
}
