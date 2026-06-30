// Copyright BrawlArena. All Rights Reserved.

using UnrealBuildTool;
using System.Collections.Generic;

public class BrawlArenaTarget : TargetRules
{
	public BrawlArenaTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.V7;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("BrawlArena");
	}
}
